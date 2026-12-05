import { readFileSync } from 'node:fs';
import { applyBaseline, COMPONENT_STATUS_PATTERN, ruleG1, STATUS_PATTERN } from './lib/catalog-rules.mjs';
import { ruleH19 } from './lib/hygiene-rules.mjs';

const read = (path) => JSON.parse(readFileSync(path, 'utf8'));
const object = (value, name) => {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error(`${name} must be an object`);
  return value;
};
const array = (value, name) => {
  if (!Array.isArray(value)) throw new Error(`${name} must be an array`);
  return value;
};
const string = (value, name) => {
  if (typeof value !== 'string' || !value) throw new Error(`${name} must be a nonempty string`);
};
const optionalString = (value, name) => {
  if (value != null) string(value, name);
};
function validateBaseline(doc, name) {
  for (const b of array(doc.baseline_violations, `${name}.baseline_violations`)) {
    object(b, `${name} baseline entry`);
    for (const key of ['rule', 'subject', 'wp']) string(b[key], `${name} baseline ${key}`);
  }
}
function validateDone(doc, name) {
  for (const wp of array(doc.done_work_packages, `${name}.done_work_packages`)) string(wp, `${name} work package`);
}
function metadataItems(rows, kind) {
  const items = [];
  array(rows, `${kind}.items`);
  if (!rows.length) throw new Error(`${kind}.items must be nonempty`);
  for (const row of rows) {
    object(row, `${kind} row`);
    for (const key of ['id', 'status', 'job']) string(row[key], `${kind} ${key}`);
    if (!STATUS_PATTERN.test(row.status)) throw new Error(`invalid ${kind} status: ${row.status}`);
    if (kind === 'skill' && !['skill', 'bundle'].includes(row.kind)) throw new Error('invalid skill kind');
    items.push({ ref: `${kind}:${row.id}`, kind: kind === 'skill' ? row.kind : 'extension', id: row.id, status: row.status, job: row.job });
    if (kind === 'skill' && row.components != null) {
      object(row.components, 'skill components');
      if (row.kind !== 'bundle') throw new Error('components require a bundle');
      for (const [folder, entry] of Object.entries(row.components)) {
        string(folder, 'component folder'); object(entry, 'component');
        string(entry.status, 'component status'); string(entry.job, 'component job');
        if (!COMPONENT_STATUS_PATTERN.test(entry.status)) throw new Error(`invalid component status: ${entry.status}`);
        const id = `${row.id}/${folder}`;
        items.push({ ref: `component:${id}`, kind: 'component', id, status: row.status === 'retired' ? 'retired' : entry.status, job: entry.job });
      }
    }
    if (kind === 'extension' && row.bundled_skills != null) {
      for (const entry of array(row.bundled_skills, 'bundled_skills')) {
        object(entry, 'bundled skill'); string(entry.name, 'bundled skill name'); string(entry.job, 'bundled skill job');
        items.push({ ref: `bundled:${row.id}/${entry.name}`, kind: 'bundled-skill', id: entry.name, status: row.status, job: entry.job });
      }
    }
  }
  return items;
}

try {
  if (process.argv.length !== 4) throw new Error('usage: node scripts/live-app-catalog-metadata.mjs <jobs.json> <extensions.json>');
  const catalog = object(read('catalog.json'), 'catalog');
  const provenance = object(read('provenance-baseline.json'), 'provenance');
  const hygiene = object(read('scripts/hygiene-baseline.json'), 'hygiene');
  const jobs = object(read(process.argv[2]), 'jobs');
  const extensions = object(read(process.argv[3]), 'extensions');
  for (const [name, doc] of [['catalog', catalog], ['hygiene', hygiene], ['extensions', extensions]]) validateBaseline(doc, name);
  for (const [name, doc] of [['catalog', catalog], ['provenance', provenance], ['extensions', extensions]]) validateDone(doc, name);
  const domains = array(object(jobs.vocabulary, 'vocabulary').domains, 'vocabulary.domains');
  if (!domains.length) throw new Error('vocabulary.domains must be nonempty');
  for (const domain of domains) string(domain, 'domain');
  const required = array(jobs.required, 'jobs.required');
  if (!required.length) throw new Error('jobs.required must be nonempty');
  for (const entry of required) {
    object(entry, 'required job'); string(entry.job, 'required job key');
    optionalString(entry.owner, 'required job owner'); optionalString(entry.planned, 'required job plan');
  }
  const skills = metadataItems(catalog.items, 'skill');
  const extensionItems = metadataItems(extensions.items, 'extension');
  const h19 = ruleH19(catalog.items, jobs, required.map((entry) => entry.job));
  const g1 = ruleG1([...skills, ...extensionItems], required);
  const done = [...catalog.done_work_packages, ...provenance.done_work_packages, ...extensions.done_work_packages];
  const results = [
    ['H19', applyBaseline(h19, hygiene.baseline_violations.filter((b) => b.rule === 'H19'), done)],
    ['G1', applyBaseline(g1.failures, [...catalog.baseline_violations, ...extensions.baseline_violations].filter((b) => b.rule === 'G1'), done)],
  ];
  for (const warning of g1.warnings) console.warn(`warning: ${warning}`);
  for (const [name, result] of results) {
    for (const finding of result.accepted) console.log(`${name} accepted (${finding.wp}): ${finding.message}`);
    for (const finding of result.errors) console.error(`${name}: ${finding.message}`);
    console.log(`${name}: ${result.errors.length} errors, ${result.accepted.length} accepted baseline findings`);
  }
  process.exitCode = results.some(([, result]) => result.errors.length) ? 1 : 0;
} catch (error) {
  console.error(error.stack || error.message);
  process.exitCode = 2;
}
