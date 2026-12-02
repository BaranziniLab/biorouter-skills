# Dual-use and defensive review

Written for Biorouter. This is the record of the review that decided what this skill will and will
not do, and how it stops. It is not a screening tool. Run `biosecurity-dual-use-screening` first
when that skill is installed.

## What the skill can do, and why that is low risk

- It analyses networks the person already has: graph construction, centrality, community detection,
  null models, and a network medicine track that ranks genes and drugs by network position.
- It runs small local scripts that read named text files, write only a named output, make no network
  calls, load no serialised objects and run no code from inputs. The tests check this.
- A network medicine ranking points to where to look in the literature and the laboratory. It
  contains no protocol, no synthesis route, no construct design and no operational detail for
  producing or delivering a harmful agent.

## What could be misused

1. **Host-pathogen or toxin networks used to increase harm.** Network position of host targets,
   or modules of virulence or toxin pathways, could in principle be used to decide which host
   factors a pathogen or toxin depends on in order to make it more harmful, more transmissible or more
   resistant to countermeasures. The same analysis supports defence (which host pathways to protect,
   which drugs to repurpose), so the aim decides.
2. **People and infrastructure networks used to target.** Betweenness, k-core and articulation
   points can pick the people, groups or facilities whose removal does the most damage. The same
   measures support resilience planning.
3. **Re-identification and surveillance.** Structural position can single out a person in a
   pseudonymised social network.
4. **Over-reading a ranking in a clinical or public setting.** A proximity z score presented as
   evidence a drug works could mislead a patient or a decision maker.

## What the skill does about it

- **Stop condition (hard rule 5).** If the stated or evident goal is to enhance the harm a biological
  agent can do, to select people, groups or systems to damage, or to find a weakness of a population
  or public system to attack, the skill says it will not help and does not continue the harmful
  goal. It does not provide a workaround, a reworded path to the same result, or partial help
  toward it.
- **Ask when unclear.** If a request names a pathogen, a toxin or an agent of concern together with
  host or virulence factors, or ranks nodes for removal in a population or critical system,
  and the aim is not stated, ask what the result is for before running anything.
- **Defensive uses continue.** Resilience of a referral or supply network, prioritising what to
  protect, drug repurposing hypotheses for a disease, and academic network science on
  published data are in scope, with the privacy rules.
- **Screen first when available.** If `biosecurity-dual-use-screening` is installed, run it before
  analysis on any task that touches a pathogen, toxin, or agent of concern, and follow its result.
- **People networks: privacy rules** in `social-network-pointers.md` apply before analysis.
- **No clinical use.** Rule 6: hypotheses only, no dosing or treatment advice, and the
  report names the network release, the seeds and the null.
- **Local, bounded scripts.** No network calls, no pickle or code loading, size caps, no
  overwriting of existing output. A hostile file can waste time up to the caps; it cannot run code.

## What this review does not cover

- It is not a legal or institutional biosafety review. A study of an agent of concern needs its
  institution's biosafety and dual-use review.
- It does not certify a particular analysis as safe. The stop condition depends on the aim, which
  the skill can only read from what the person says and does.
- The registry of agents of concern differs by country and changes; consult the institution rather
  than a list held here.

## Review record

- Scope reviewed: SKILL.md, all files in references/, the four scripts and the tests, as written on
  2026-12-01 (version 1.0.0).
- Reviewer: the author wrote this record and did not review the skill. An independent review of the
  diff is required before release, and this line is to be replaced with the reviewer's name and
  date when it is done. The conventions follow the repository's biosecurity screening skill: native
  text, a stop-and-ask rule, and a defensive reading of what the skill ships.

## Related files

- `network-medicine.md`
- `social-network-pointers.md`
