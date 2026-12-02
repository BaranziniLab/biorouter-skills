# Never-run list

Do not run, suggest or accept a request for any command on this page, in any chat, mode or cloud. Two things differ. The sign-in commands under "The person's own terminal only" are never run by you, but you may name them so the person can run them in their own terminal. And the read-only billing checks in the Google Cloud notes are the person's to run, not yours. The list is a floor, not a complete inventory. A command is also on it when it returns or mints a credential, a token, a secret, a connection string, a signed or pre-authorised address, or stored content, whatever it is called. When you are not sure what a command returns, treat it as on the list and ask the person to use the provider's console instead.

Why a list at all: a read that prints a credential puts it in front of the model and the model provider, where it can leak into a transcript, a log or a later answer. The person's own terminal and console are the right place for these.

## Habits that apply everywhere

- Never open or print the credential and token caches the command-line tools keep in the home folder (the AWS `sso`, `cli` and `login` caches and `credentials` file, the Azure `msal_token_cache` and `service_principal_entries` files and the `.azure` configuration, the gcloud `credentials.db`, `access_tokens.db`, `application_default_credentials.json`, `legacy_credentials` folder and `.boto` file).
- Never put a secret, key, token or password on a command line, in an environment variable you set, or in a file you write.
- Never use output flags that hide a secret from a pattern match (a table or text layout around a value). Use the projections in the cloud files and ask for counts.
- When you run a command yourself, never pipe, substitute or redirect its result into another command: one command per step, read by the person. The counting pipes and file redirects the cloud notes give are for the person's own terminal, where the person sees them.
- Never install, update or remove a command-line tool, and never use a piped installer.
- Never switch a tool to another identity (impersonation, role assumption, a service account key) for the person. Name the idea and let the person do it.
- Never run a script an account supplied, including remediation scripts a finding offers.

## The person's own terminal only

Sign-in is the person's step, in their own terminal, never yours and never through a command you run: `aws login`, `aws sso login` and `aws configure sso` (a profile with no keys in it), `az login`, `azd auth login`, `Connect-AzAccount`, `gcloud auth login` and `gcloud auth application-default login`. Creating an account (`aws signup`) is also the person's step. After sign-in the person runs the identity check from the cloud file and reports the kind of principal.

## AWS

Credential-returning or credential-minting calls:

- `aws configure get` for any key, secret or token name, `aws configure export-credentials`, `aws configure set`, `aws configure import`
- `aws sts get-session-token`, `assume-role`, `assume-role-with-saml`, `assume-role-with-web-identity`, `get-federation-token`
- `aws sso get-role-credentials`, `aws sso-oidc create-token`
- `aws iam create-access-key`, `create-login-profile`, `create-service-specific-credential`
- `aws ecr get-login-password`, `get-authorization-token`, `aws codeartifact get-authorization-token`
- `aws rds generate-db-auth-token`, `aws eks get-token`, `aws redshift get-cluster-credentials`
- `aws cognito-identity get-credentials-for-identity`
- `aws s3 presign` and any call that returns a signed address
- `aws kms decrypt`

Secret and content reads:

- `aws secretsmanager get-secret-value` and `batch-get-secret-value`
- `aws ssm get-parameter`, `get-parameters` and `get-parameters-by-path` with decryption
- `aws s3 cp`, `sync` and `aws s3api get-object` of any object
- `aws logs filter-log-events`, `get-log-events`, `start-query` and `aws cloudtrail lookup-events` (log and event payloads)
- reads that carry secrets inside configuration, unless a projection removes the field: `lambda get-function`, `get-function-configuration` and `list-functions` (environment variables), `ecs describe-task-definition` and `codebuild batch-get-projects` (environment), `glue get-connection` without hiding the password, `apigateway get-api-keys` with values, `cognito-idp describe-user-pool-client` (client secret), `ec2 describe-instance-attribute` for user data, `ec2 describe-launch-template-versions`, `cloudformation get-template` and `describe-stacks`, `ecr batch-get-image`
- `aws ec2 get-password-data`, `ec2 get-console-output`, `aws lightsail get-instance-access-details` and `download-default-key-pair`
- `aws ssm send-command` and `start-session`, `aws lambda invoke` (they run code or open a shell)
- `aws dynamodb scan`, `query` and `get-item` (stored data)
- `aws s3 ls` and `aws s3api list-objects` and `list-objects-v2` (object keys can carry names and record numbers; use bucket-level settings and counts from the cloud file instead)

Every write, however it is spelled: `create-`, `put-`, `delete-`, `update-`, `modify-`, `attach-`, `detach-`, `enable-`, `disable-`, `tag-`, `untag-`, `set-`, `add-`, `remove-`, `register-`, `authorize-`, `revoke-`, `associate-`, `import-`, `restore-`, `copy-`, `terminate-`, `run-instances`, and the high level `aws s3 mv`, `rm`, `mb` and `rb`.

## Azure

- `az account get-access-token`, `az devops login`, `az account set` (changes the active subscription)
- `az rest` and `az graph query` run on the person's behalf with a model written query or address
- `az ad sp create-for-rbac`, `az ad app credential reset`, `az ad sp credential reset`, `az role assignment create`, `az role definition create`
- `az keyvault secret show`, `download`, `list` with values, and the same for keys and certificates
- `az storage account keys list`, `az storage account show-connection-string`, `az storage container generate-sas` and every SAS or account key command, `az storage blob download` and `list` of contents
- `az webapp config appsettings list`, `az functionapp config appsettings list`, `az webapp config connection-string list`, `az staticwebapp secrets list`, `swa deploy --print-token`
- `az acr credential show`, `az acr login --expose-token`
- `az cosmosdb keys list`, `az servicebus namespace authorization-rule keys list`, `az eventhubs namespace authorization-rule keys list`, `az redis list-keys`, `az sql` and `az postgres` commands that print passwords or connection strings
- `az aks get-credentials`
- `az functionapp keys list`, `az webapp deployment list-publishing-credentials` and `list-publishing-profiles`, `az cognitiveservices account keys list`, `az search admin-key show`, `az appconfig credential list`, `az containerapp secret list`
- `az vm run-command invoke` (runs code on the machine), `az container show` and `az containerapp show` (environment values)
- `az monitor log-analytics query`, `az monitor activity-log list` payloads, and any data plane query against a database, search index or analytics store
- `az group delete`, `az resource delete`, and every command with `--yes`, `--no-wait` or `--force`
- `az extension add`, and anything that installs a tool or a preview extension

## Google Cloud

- `gcloud auth activate-service-account` with a key file, `gcloud auth configure-docker`
- `gcloud auth print-access-token`, `auth application-default print-access-token`, `auth print-identity-token`, `gcloud config config-helper`
- `gcloud config set auth/impersonate_service_account` (it changes every later command)
- `gcloud secrets versions access`
- `gcloud iam service-accounts keys create` and `upload`
- `gcloud container clusters get-credentials`, `gcloud compute ssh` (adds a key to project metadata), `gcloud sql generate-login-token`
- `gcloud kms decrypt` and every `gcloud kms` command
- `gcloud compute instances describe`, `gcloud compute project-info describe` and `gcloud compute instances get-serial-port-output` (metadata, startup scripts and console output often hold secrets)
- `gcloud run services describe`, `gcloud run jobs describe` and `gcloud functions describe` (environment variables)
- `gcloud storage cat` and `cp` of objects, `gsutil cat` and `cp`
- `gcloud logging read`, `gcloud logging tail`, and any `bq query` against audit logs or application data
- `bq query` of any kind that the person did not read first: the person runs billing export queries themselves
- any IAM policy, role or binding change, `gcloud services enable`, `gcloud components install` or `update`, `gcloud * delete`, `gcloud billing` commands that change anything, `gcloud organizations`, `gcloud infra-manager deployments apply`, with no exception for a "pre-approved" recipe
- `--quiet` on any command, because it accepts the tool's own last confirmation

## Related documentation

- `../SKILL.md`, rules 3, 4 and 6
