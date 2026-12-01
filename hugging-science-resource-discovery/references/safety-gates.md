# Safety gates

Written for Biorouter. Each gate is a decision rule with the reason behind it, so that a blocked
resource can be explained to the person in a sentence.

| Gate | Blocks when | Why | If blocked |
| --- | --- | --- | --- |
| Weights format | only pickle-based files (`.bin`, `.pt`, `.pth`, `.pkl`, `.ckpt`) exist | Unpickling executes code chosen by the file's author | Look for a safetensors file or a converted repository from a source the person trusts; otherwise ask. Never load as a workaround. |
| Custom code | the config has an `auto_map`, or the repository carries `.py` files the loader would import | `trust_remote_code=True` executes that code with the person's permissions | List the files, read them at the pinned commit, and ask the person. Prefer a model whose architecture the installed library already supports. |
| Dataset scripts | a dataset repository holds a loading script (`.py`) | The script runs on load | Use a data-only revision or a Parquet export; read the files with a plain reader. |
| Licence | none stated, `other`, or a restricted-use licence | Reuse and redistribution rights are unclear | State the problem and what the author would have to clarify. Do not recommend for the use. |
| Gated | `gated` is `auto` or `manual` | Terms bind the person, not the agent | Give the page; the person accepts with their own account and then downloads themselves or tells you to proceed. |
| Token | any step would read, print or pass a token | A token is the person's identity and may allow writes | Do not. `HF_HUB_DISABLE_IMPLICIT_TOKEN=1`. |
| Remote execution | a command would start a Job, run a script from a URL, or pipe a download into a shell | Runs unreviewed code, possibly on paid compute under the person's account | Not performed under this skill. |
| Write actions | any upload, repository creation, deletion, tagging or login | Changes a public account and cannot be undone by the agent | Not performed under this skill. |
| Archives | a zip, tar or gz in a dataset | Extraction can overwrite files or fill the disk | Hash first, list the contents, extract into a new empty folder. |
| Data egress | a Space or endpoint call would receive the person's data | The data leaves the machine | Run locally from pinned weights, or use public example data only. |
| Revision | no commit hash recorded | The resource can change under the same name | Pin before use. |

## Spaces

A Space call can forward the caller's token to the Space owner's server, which is a third party. Hugging Face's own MCP server documents an anonymous tool set (public reads) and token-bearing tool sets that reach Spaces; only the anonymous kind belongs in this skill.

A Space is someone's running application. Open its page, read its README and licence, and use its
documented public interface only with public example inputs. Do not clone and run a Space's
code without review; it can start servers, read files and download more code.

## Models that may touch patients or clinical data

Treat a model for clinical use as research support. Check whether the card describes a validation
population, whether it ever saw the person's institution's data, and whether the licence allows the
setting. Never fine-tune or evaluate on identifiable data inside a Space or a hosted endpoint.

## Contamination and leakage

List the model's stated training data and the benchmark or dataset the person plans to test on. A
benchmark that was part of pretraining or fine-tuning gives inflated numbers. If the card does not
say, say that it cannot be assessed.

## After using a resource

Record: repository, full commit hash, licence at that commit, file hashes, the library versions, and
the date. Cite the model or dataset, and any paper its card names, in the work that used it.
