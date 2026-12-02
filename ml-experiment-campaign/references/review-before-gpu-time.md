# Review before GPU time

A wrong evaluation wastes more GPU time than a slow one. Before any run beyond M0, someone other
than the author of the code reads it. The reviewer reads the code and the plan side by side and
answers the questions below in writing.

## Who reviews

A reviewer subagent that is not the agent that wrote the code, running under the same model and
data restrictions as this chat and never a more permissive setup. If a reviewer cannot be started,
say so in the plan and in the report, and have the person read the checklist instead. Do not skip
the review quietly.

The reviewer is given the plan, the method description and the code. It is not given the results it
is meant to agree with.

## Checklist

1. **Code matches method.** Each step of the method description appears in the code, with the
   loss, the data flow and the update rule the description names.
2. **Hyperparameters are exposed.** Every value the plan states is a command-line or config
   setting, none is buried in the code, and the run writes the values it actually used.
3. **Seeds are recorded.** The seed is settable, reaches every source of randomness (data order,
   initialisation, augmentation, dropout, sampling), and is written to the run's result file.
4. **Ground truth is the dataset's own.** Every method, baseline included, is scored against the
   labels from the dataset split, never against another model's output. Where the dataset has an
   official evaluation script, every method uses that script. If a proxy is used on purpose, it is
   declared in the plan as a proxy.
5. **The metric is the same for every method.** Same script, same filtering, same handling of
   failures and empty outputs. A method that fails on an input is scored as failing on it, not
   dropped from its own average.
6. **Splits and leakage.** Train, tuning and test are disjoint by the right unit: person, patient,
   subject, site, scene, document, molecule scaffold or time. Near duplicates and related records
   stay on one side. Normalisation, feature selection and any fitted preprocessing use the training
   split only. No test label, test statistic or test-derived threshold appears in training or
   tuning.
7. **Results are saved in a parseable form.** JSON or CSV with the metric, the seed and the
   configuration, written by the run, not copied from a terminal.
8. **Resources are bounded.** Memory, time limit, checkpoint size and disk are estimated, and the
   run resumes from a checkpoint instead of restarting.
9. **No hidden network or credentials.** The run does not download weights or data unless the plan
   says so, and no credential is read from or written to a script, a log or a command line.

## Review output

Each issue is marked critical (changes a number), major (could change a number) or minor, with the
exact fix. The reviewer says plainly when something is correct and does not invent findings.

- No critical issue: proceed.
- Critical issues: fix them and resubmit. Two review rounds at most. If a critical issue is still
  open, stop and tell the person.

## What the reviewer should not add

The campaign is a research workflow on the person's own compute, so keep fixes in proportion.
Do not add hashing schemes, migration layers, flags or wrappers unless a real defect needs them.
Report a rare case if the project actually produces it, and leave out exotic ones that cannot arise
here. A clear sentence a person reads is better than a scoring table nobody maintains. Anything
that runs remote commands, starts a service or installs software on the person's machine under
their credentials is the exception: treat its trust boundary strictly.
