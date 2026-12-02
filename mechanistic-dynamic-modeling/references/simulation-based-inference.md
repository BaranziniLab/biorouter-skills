# Simulation-based inference

Use it when the model can be simulated but its likelihood cannot be written down or computed: stochastic dynamics with hidden states, agent-based models, detailed biophysical simulators. The idea (Cranmer, Brehmer and Louppe, 2020) is to learn the relation between parameters and data from simulations drawn from a prior, then condition on the observed data.

If the likelihood is available (an ODE with Gaussian noise, a Poisson count model), use it: fitting, profile likelihood and ordinary Bayesian sampling are cheaper and better understood. Reach for simulation-based inference when they are not.

## The workflow

1. **Prior.** Write a prior for every parameter, with the reason. It is an assumption and part of the result. Check it first by simulating from it (a prior predictive check): do the simulated data cover the observed data and also include implausible values, or is the prior already excluding the truth or admitting nonsense?
2. **Simulator.** A function from parameters to data or summary statistics, with every random draw taken from a stream derived from a recorded master seed. Check it by hand on a case with a known answer. Test that it returns finite values for any prior draw; a simulator that fails for part of the prior biases whatever is trained on the rest, so report the failure share and do not silently drop failures.
3. **Summary statistics.** Hand-built (counts, peak, time to peak, autocorrelation) or learned. Say what was thrown away. If the posterior is as wide as the prior, the summaries are uninformative, or the parameter is not identifiable from this kind of data.
4. **Budget.** The number of simulations, their cost, workers and the disk for the outputs, stated before launching (see `safety-and-data.md`). A few thousand simulations suit two or three parameters; many more are needed for more parameters or multimodal posteriors. Training an amortised estimator uses only simulations, so it can run on any machine the person approves; the observed data and the final conditioning step stay where the data are approved to live.
5. **Method.** Neural posterior estimation (NPE) learns the posterior directly and is amortised, so it can be applied to many datasets. Neural likelihood estimation (NLE) and neural ratio estimation (NRE) learn the likelihood or a likelihood-to-evidence ratio and are sampled afterwards. Approximate Bayesian computation (ABC), for example with pyABC's sequential Monte Carlo, needs no network but many simulations and a distance with a tolerance. The sbi toolkit (Tejero-Cantero and colleagues, 2020) implements the neural methods. Sequential rounds that refocus the simulations need care; the training objective changes between rounds, and current guidance favours truncated sequential schemes over the older multi-round posterior estimation.
6. **Posterior checks, all of them.**
   - **Calibration.** Simulation-based calibration (Talts and colleagues, 2018): draw parameters from the prior, simulate, infer, and check that the rank of the true value in the posterior is uniform. Coverage tests such as TARP check the same thing from a different angle. A posterior that fails them is not usable, whatever it looks like.
   - **Posterior predictive check.** Simulate from the posterior and compare with the observed data in the quantities that matter. Never report a posterior without one.
   - **Posterior against prior.** A posterior much narrower than the prior needs a check that it is not overfitting noise; test it on simulated data with a known truth. A posterior piled against a prior boundary says the prior excludes where the data point, or that the parameter is not determined; revising the prior after seeing it is a forking path, so log the change, justify it on scientific grounds and rerun everything.
   - **Model comparison** across model classes or numbers of states uses held-out predictive performance and calibration, not training loss or the final training objective.
7. **Report** the prior and why, the simulator and its version, the summaries, the budget and seeds, the calibration results, the posterior predictive check, and the limits.

## Seeds

One master seed, recorded. Derive a distinct stream for each simulation batch and each restart (`numpy.random.SeedSequence(master).spawn(n)`). A single seed shared by all restarts makes them identical and looks like agreement.

## ABC with pyABC

pyABC (BSD-3-Clause) runs ABC-SMC. Use its single-core sampler. Its multicore, Dask and Redis samplers run the simulator in other processes, and the Redis workers load the simulator from the Redis server, so anyone who can write to that server can run code on every worker; the worker commands also take a password on the command line, where `ps` shows it to every user on the node. Any such sampler needs the person's go-ahead, a loopback or authenticated server, and a secret passed through the environment or a file with owner-only permissions. Keep the history database at a project path, not in a shared temporary folder.

## Dependencies and files

Pin the packages in a project environment (sbi, PyTorch, pyABC, SALib) from PyPI or conda-forge. A trained posterior is a serialised object: load only files this project wrote, never a posterior or checkpoint from anyone else (see `safety-and-data.md`). sbi writes training logs to a local folder by default; point them at a project path or keep them out of an export. Do not install compilers or system packages without asking.

## Neuroscience simulators (Brian2, NEURON)

These are mechanistic simulators that often sit behind simulation-based inference. Treat them as code that runs code: Brian2 evaluates preference files at import and compiles generated C++ or Cython; NEURON's hoc can call the system shell and NMODL `VERBATIM` blocks are raw C. Rule 2 in `SKILL.md` applies: run `preflight_untrusted.py --brian2` on the folder, set preferences in the script, never write `~/.brian/user_preferences`, never take a build command from outside text, keep generated code and caches inside the project, and use a new dedicated build folder, never an existing one. Snapshots stay in memory or at a project path.

## References

- Cranmer K, Brehmer J, Louppe G. The frontier of simulation-based inference. Proceedings of the National Academy of Sciences 117(48):30055-30062 (2020).
- Talts S, Betancourt M, Simpson D, Vehtari A, Gelman A. Validating Bayesian inference algorithms with simulation-based calibration. arXiv:1804.06788 (2018).
- Tejero-Cantero A and colleagues. sbi: a toolkit for simulation-based inference. Journal of Open Source Software 5(52):2505 (2020).
