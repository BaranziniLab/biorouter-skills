# Bayesian and surrogate optimisation

Optimise something expensive to evaluate: an experiment that takes a day, a simulation that
takes an hour, an assay with a costly reagent. A probabilistic surrogate (usually a Gaussian
process) is fitted to the evaluations so far, and an acquisition function proposes the next
settings, trading off trying the most promising region against exploring the uncertain one.
It is a way to spend a small budget of evaluations well. It is not a way to avoid thinking
about the problem.

## 1. Is this the right tool?

| Situation | Use |
| --- | --- |
| Each evaluation takes minutes to days, budget of tens to a few hundred evaluations, up to about 20 continuous inputs | Bayesian optimisation (this guide) |
| Evaluations are cheap (seconds) and you can afford thousands | A logged sweep or evolutionary search: `black-box-sweep-loop.md`, `pymoo.md` |
| The problem is linear, integer-linear or smooth with known structure | `mathematical-programming.md`; exact methods beat a surrogate |
| You first need to know which inputs matter | `global-sensitivity-analysis.md`, then tune only those |
| You need to choose a design to estimate effects, not to find an optimum | `experimental-design` |
| Several objectives that conflict | Multi-objective acquisition (BoTorch `qLogNEHVI`) and a decision step, as in `pymoo.md` |

## 2. The loop

1. **Register** (see `mathematical-programming.md`, section 2): inputs with units, bounds
   and types; the objective with unit and direction; constraints; what a failed run means.
2. **Starting design.** Space-filling points before any model: about 2 x D to 10 x D
   points, Sobol' or Latin hypercube, never just the corners. Include the current best known
   setting as one point so the baseline is measured the same way.
3. **Fit the surrogate** on inputs scaled to the unit cube and the output standardised (log
   first if it is positive and spans decades). A Matern 5/2 kernel is a sound default. Check
   the fit with leave-one-out predictions before trusting a proposal.
4. **Propose** with expected improvement, or its numerically stable "log" form, or for noisy
   outputs a noisy variant; ask for a **batch** if you can run several at once.
5. **Evaluate** the proposals (this is where a person approves, for anything physical; see
   section 4) and add the results.
6. **Stop** on a budget, on no meaningful improvement over a stated number of rounds, or on
   reaching the target. Decide these before starting.
7. **Confirm.** Re-measure the recommended setting with replicates, and the baseline in the
   same session, in randomised order. The best observed value of a noisy process is biased
   upward (the winner's curse); the replicate is the number you report.

Compare with a fair control: the same number of random or space-filling evaluations. If the
surrogate loop is not clearly ahead after the budget, say so.

## 3. Libraries

BoTorch (MIT) builds on PyTorch and gives full control. Ax (MIT) wraps it with experiment
tracking, mixed and categorical search spaces, constraints and an ask-and-tell service
interface; the names of its calls have changed between releases, so check the version you
have (`get_next_trial` and `complete_trial` in the older service client, `get_next_trials`
and `complete_trial` in the newer one). BoTorch maximises, so negate a loss.

```python
# not run here: needs torch, gpytorch and botorch; check names against your installed version
import torch
from botorch.models import SingleTaskGP
from botorch.models.transforms import Normalize, Standardize
from botorch.fit import fit_gpytorch_mll
from gpytorch.mlls import ExactMarginalLogLikelihood
from botorch.acquisition import qLogExpectedImprovement
from botorch.optim import optimize_acqf

bounds = torch.tensor([[20.0, 6.5], [40.0, 8.0]], dtype=torch.double)     # 2 x d: lower row, upper row
train_X = torch.tensor(observed_settings, dtype=torch.double)             # n x d, raw units
train_Y = torch.tensor(observed_yield, dtype=torch.double).unsqueeze(-1)  # n x 1, larger is better
model = SingleTaskGP(train_X, train_Y,
                     input_transform=Normalize(d=2, bounds=bounds), outcome_transform=Standardize(m=1))
fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood, model))
acq = qLogExpectedImprovement(model, best_f=train_Y.max())
candidates, _ = optimize_acqf(acq, bounds=bounds, q=2, num_restarts=10, raw_samples=256)
print(candidates)        # two proposed settings to hand to a person for approval, not to run
```

Integer and categorical inputs, outcome constraints, noise, batches and multi-objective
problems are what these libraries are for. Round integer proposals only through the library's
own handling or by re-fitting with the rounded values; do not round and pretend the model saw
the rounded point.

`scripts/ask_tell_bo.py` is a small, dependency-light loop (NumPy only: a Gaussian process
with a squared-exponential kernel and expected improvement over a random candidate pool,
continuous box inputs, minimisation). It exists to show the ask, approve, tell shape and to
test a gate; for real problems use BoTorch or Ax with the same gate.

## 4. Closed-loop experiments: the person approves each physical step

When the evaluation is a real experiment, the optimiser's proposals are instructions to
change what happens in a laboratory. Plan the experiments themselves with
`laboratory-automation-planning`; this guide supplies the optimisation loop around them. The
rules:

1. **The optimiser proposes; it never executes.** No code in the loop calls a pipetting
   robot, dispenser, incubator, instrument or purchasing system. A proposal is a table of
   settings with units.
2. **A person approves every batch before any physical step starts.** The approval screen
   shows the settings in units, the reagents and volumes they imply, the expected hazards,
   the instrument and plate or position, and the cost in time and material. The person who
   runs the experiment decides. Approval is per batch, not per campaign: approving round 1
   is not approving round 5.
3. **Hard limits come from the register, not from the model.** Proposals are clipped to or
   rejected outside the validated ranges, the safety limits, the protocol's allowed
   reagents and the instrument's specification. The optimiser may not extrapolate to a new
   hazard, a new reagent or an untested instrument mode because the surrogate suggests it.
4. **Record who approved and when**, with the proposals, before the run. Record the result
   with its source (instrument export file, or the person who typed it).
5. **Results come back as data, not as the optimiser's inference.** A failed or invalid
   run (contamination, instrument fault) is entered as a failure with its reason; it is not
   deleted and it is not imputed as a good or bad value.
6. **Controls and randomisation stay in the design.** Run positive and negative controls and
   the baseline setting in every batch, randomise run order, and watch for drift between
   batches: an apparent improvement that tracks the date is a batch effect. Include the batch
   as an input or fit it out before the surrogate sees the data.
7. **Stop rules and an off switch.** State the maximum number of rounds, material and time.
   The person can stop the loop at any point without a reason.
8. **An agent never approves.** An approval given by anything but the person responsible for
   the experiment is not an approval.

`scripts/ask_tell_bo.py` implements the gate as separate commands so the gate cannot
be skipped by accident:

```bash
# a person or agent asks for proposals; this writes a file and runs nothing
python3 -I scripts/ask_tell_bo.py ask state.json --n 2 --bounds-file bounds.json --seed 0
# bounds.json: {"names": ["temp_C", "ph"], "bounds": [[20, 40], [6.5, 8.0]], "initial": 4}

# ONLY THE PERSON runs this, after reading the proposals and the physical plan
python3 -I scripts/ask_tell_bo.py approve state.json --ids 1,2 --by "Name of the person"

# after the experiment is done: record the measured value (refused unless approved)
python3 -I scripts/ask_tell_bo.py tell state.json --id 1 --value 0.81
python3 -I scripts/ask_tell_bo.py tell state.json --id 2 --value 0.64
# a run that failed or was invalid is recorded with its reason, never imputed (refused unless approved)
python3 -I scripts/ask_tell_bo.py fail state.json --id 3 --reason "sample contaminated"
# a proposal that was never run is withdrawn with its reason
python3 -I scripts/ask_tell_bo.py withdraw state.json --ids 4 --reason "step cancelled"
python3 -I scripts/ask_tell_bo.py status state.json     # lists everything; best is the lowest value
```

A new `ask` is refused while earlier proposals are unapproved or unmeasured; a proposal
that is told, failed or withdrawn counts as finished. Failed and withdrawn proposals stay in
the file and are left out of the model fit. The script
minimises: record a loss, or negate a yield. This is an accident-prevention gate for a
cooperating team, not a security control; a determined user can edit the state file, so keep
the approval record in the lab notebook or ELN as well.

## 5. Checks before trusting a recommendation

- **Surrogate quality.** Leave-one-out prediction error is small relative to the spread of
  the outputs, and predicted intervals cover the held-out points about as often as stated.
- **Boundary optimum.** If the best point sits on a bound, the real optimum may lie outside;
  say so, and widen the range only if the register allows it.
- **Noise.** Estimate it from replicates. If noise is as large as the effect of the inputs,
  the loop is fitting noise; add replicates before more exploration.
- **Reproduction.** The recommended setting, replicated and compared with the baseline in
  the same session, beats the baseline by more than the replicate spread.
- **Sensitivity.** Check how fast the output degrades around the optimum; a sharp peak is a
  fragile recipe.

## 6. Report

State the register, the starting design and its seeds, the surrogate and acquisition used and
their library versions, the number of evaluations, the approvals (who, when), failed runs, the
comparison with random search, the confirmation replicates and the limits of the range
tested. For surrogate optimisation of a simulation (no physical step) the same report applies
without the approvals.

## Scope

The method follows the standard Gaussian-process and expected-improvement formulation as
documented by the BoTorch and Ax projects (MIT). The text and code are written for
Biorouter. Library code marked "not run here" was not executed when this guide was written.
