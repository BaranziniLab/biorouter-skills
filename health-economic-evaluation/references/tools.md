# Tools

## What is bundled and what is not

- The bundled Python template (`scripts/markov_cohort_psa.py`) is original and has no dependencies.
- `heemod`, `hesim` and `dampack` are R packages published under the GNU General Public License.
  The person installs them. This skill does not bundle or copy their code or their documentation,
  and nothing here is adapted from them. Check each package's current licence and documentation
  on CRAN or its project page, since versions change. Function names and arguments below are
  pointers to look up in the installed version, not a substitute for its help pages.
- Installing a package is a decision for the person. Say which packages would be installed and from
  where, and let them run the install themselves. A common route is `install.packages()` from
  CRAN in R. Do not run installers on someone's behalf without being asked.

## What each tool is for

| Tool | Language | Use it for |
| --- | --- | --- |
| heemod | R | Markov cohort models, defined as states, transitions and strategies, with deterministic and probabilistic sensitivity analysis, from a spreadsheet-like specification |
| hesim | R | Cohort and individual-level state-transition models (discrete and continuous time), simulation of costs and QALYs, and cost-effectiveness output; built for models with fitted regression or survival inputs |
| dampack | R | Analysing model output rather than building models: ICERs and the frontier, one-way and two-way analysis, PSA objects, the plane, CEAC, EVPI and a regression-based EVPPI |
| BCEA | R | Bayesian cost-effectiveness: summarising PSA or posterior samples, the plane, CEAC, EVPI and EVPPI |
| flexsurv, survival | R | Fitting and extrapolating survival curves |
| darthtools and the DARTH group's tutorials | R | Worked examples and tested helper functions for state-transition models, plus a coding framework for transparent models |
| SimPy | Python | Discrete-event simulation. See the `simulation-optimization` skill |
| This skill's script | Python | A small three-state cohort model, PSA, CEAC and EVPI for teaching and cross-checking |

A spreadsheet model with a documented probabilistic analysis is acceptable if it is verified as
carefully as code. Version control and a recorded seed are the main gains from code.

## Using an installed package well

1. Pick the tool that matches the model type. Do not stretch a cohort package to a microsimulation.
2. Read the package vignettes for the installed version.
3. Build the input table first and feed the model from it.
4. Build the base case and match it to a second implementation (the template script or a
   spreadsheet) before adding the probabilistic analysis.
5. Pass the PSA results to an analysis package (dampack, BCEA or hesim's own output) to get the
   frontier, plane, CEAC and value of information. Check that costs and effects are labelled
   per strategy the way the package expects.
6. Record package names and versions in the report (CHEERS item 16).
7. If the package prints a warning about an input, read it. Do not suppress it.

## What to avoid

- Copying package source or vignette text into a project or a skill. Run the package instead.
- Reporting a package's default threshold or discount rate as if it were a choice. State yours.
- Treating agreement between two tools as proof when both use the same wrong input.
