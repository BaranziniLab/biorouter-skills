<!-- Written for Biorouter. The idea of grouping environment variables into families that change what a program trusts or runs comes from the sec-default mod in anthropics/claude-code (commit 2287e8c, proprietary; ideas only, no text, code or list taken; see PROVENANCE.md). Every variable name below was read in the documentation of the tool that owns it, cited beside it. -->

# Environment variable families

Use this with the security pass when the reviewed change, extension, hook, package or script sets, passes on or reads an environment variable. A variable is part of the program's input. Its value can come from a model's tool call, a project file, an extension manifest or a marketplace listing, and none of those is trusted.

**Precedence.** For harness, extension, MCP launch, hook and skill code, an environment value that comes from any of those sources is untrusted. An override of a certificate bundle or a certificate check is disabled TLS, not "missing HTTPS". A fixed "trusted because it is an environment variable" ground never applies here, and the refute stage of the security pass may not use it.

**Match names in either case** (`https_proxy` and `HTTPS_PROXY` are both read by programs). The only safe shape for a child process is an allowlist: start it with a cleared environment and pass the named keys it needs.

The list is a set of examples taken from each tool's own documentation, not the vendor's list of any product. An unlisted name that does the same job is the same finding.

| Family | What it changes | Examples, with where each is documented |
|---|---|---|
| Certificate trust | Which authorities a client believes, or whether it checks at all | `SSL_CERT_FILE`, `SSL_CERT_DIR` (OpenSSL, `openssl-env(7)`); `NODE_EXTRA_CA_CERTS`, `NODE_TLS_REJECT_UNAUTHORIZED` (Node.js command line options); `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE` (Requests, advanced usage); `GIT_SSL_CAINFO` and `GIT_SSL_NO_VERIFY` (Git, `git-config` and `git`); `AWS_CA_BUNDLE` (AWS CLI environment variables) |
| Proxies | Where traffic goes | `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY` in either case (curl manual) |
| Name resolution | What a host name means | `HOSTALIASES` (`hostname(7)`); `LOCALDOMAIN`, `RES_OPTIONS` (`resolv.conf(5)`) |
| Package sources | Where installs come from | pip reads a `PIP_<OPTION NAME>` variable for every option, so `--index-url` is `PIP_INDEX_URL` (pip configuration and `pip install` reference); `UV_INDEX_URL` (uv environment reference); `npm_config_registry` (npm config: any `npm_config_` variable sets a config key); `CONDARC` (conda `.condarc` guide) |
| Program loaders | What code is loaded into a program before its own | `LD_AUDIT`, `LD_PRELOAD` (`ld.so(8)`); `DYLD_INSERT_LIBRARIES`, `DYLD_FRAMEWORK_PATH` (`dyld(1)`); `DYLD_LIBRARY_PATH`, `DYLD_FALLBACK_LIBRARY_PATH` (Apple dynamic library guide); `JAVA_TOOL_OPTIONS` (JVM tool interface), `JDK_JAVA_OPTIONS` (`java` command) |
| Shell startup and prompts | What runs when a shell starts or prints a prompt | `ZDOTDIR` (zsh startup files); `PROMPT_COMMAND` (Bash variables) |
| Interpreter startup | What runs when an interpreter starts | `R_PROFILE_USER`, `R_ENVIRON_USER`, `R_LIBS_USER` (R, `?Startup`); `PYTHONSTARTUP` (Python command line and environment) |
| Git as a program launcher | Commands Git runs for the person | `GIT_ASKPASS` (Git), `SSH_ASKPASS` (`ssh(1)`), `GIT_PROXY_COMMAND` (`git-config`, `core.gitProxy`); `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>`, `GIT_CONFIG_VALUE_<n>` set any configuration key by environment (`git-config`), which includes the keys that name commands |
| Electron | Whether the app binary acts as plain Node | `ELECTRON_RUN_AS_NODE` (Electron environment variables) |

## What to flag

- Code that sets one of these for a child process from a value it did not write, or that copies the whole environment into a child.
- A manifest, hook or skill that sets one of them for the person's own shell, or writes it to a login file.
- Any "temporary" override of a certificate bundle or a certificate check outside a test that sits on a loopback address.
- A reviewed change that stops clearing the environment for a child process it used to clear it for.

## What to ask in the refute stage

Who writes the value, and which program reads it with more authority than the writer has? If the writer is the same person and process, the variable is the person's own business. If the writer is a model, a project file, a package or a listing, and the reader is the person's shell, Git, a loader or a program run on their account, it is not.

## Biorouter's own variables

When the reviewed change is to Biorouter or to something that starts it, also check the ones that move its store, its secret storage, its model routing, its binaries and its update feed (for example `BIOROUTER_PATH_ROOT`, `BIOROUTER_DISABLE_KEYRING`, `OLLAMA_HOST`, `BIOROUTER_PROVIDER`, `BIOROUTER_MODEL`, `BIOROUTER_UPDATE_FEED_URL`). Read the project's own documentation for the current list; it changes more often than this file.
