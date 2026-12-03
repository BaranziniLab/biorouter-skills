# AWS notes

Read `never-run.md` first. Every command below is read only, is run by the person in their own terminal, and returns a count or a setting. Check each one with `aws help` or `aws <service> <command> help` before relying on it, because options and result fields change. Give the person the profile to use (`--profile <name>`) on every command, so nothing falls back to a default.

## Sign-in and identity

Sign-in is the person's step. Name the fix first, then let them do it.

- A personal or lab account: `aws login`, or `aws login --profile <name>` for a second account. It gives short-term credentials that rotate. It needs a recent AWS CLI (2.32.0 or later when this was written).
- An organisation with IAM Identity Center: keep `aws sso login --profile <name>`. Do not redirect the person.
- Automation: an IAM role or federation from the workload's own identity, never a person's login.
- Never create an account for the person, and never install or update the CLI for them. Point to the install guide.
- If sign-in fails, ask the person to run the login again and then the identity check. Do not look in the home folder's cache folders and do not ask for their contents.

Identity check, run by the person: `aws sts get-caller-identity --profile <name> --query Arn --output text`. Ask only whether the result contains `:root`, `:user/` or `:assumed-role/`. The role session name often holds an email address, so do not ask for the text. Root is a finding. A `:user/` means a long-lived key may exist.

When a principal cannot sign in to the CLI with `aws login`, the managed policy `SignInLocalDevelopmentAccess` is what the person's administrator attaches. Say who can attach it and leave it there.

## Long-lived access keys

Find them without printing them.

- The person runs `aws configure list --profile <name>` and tells you only the Type and Location columns. A shared credentials file in the Location column means a stored key.
- `aws iam get-account-summary --query "SummaryMap.{Keys:AccountAccessKeysPresent,RootMfa:AccountMFAEnabled}"` returns two numbers: whether the root account has keys and whether root has multifactor sign-in on. Root keys present is a finding that comes before everything else.
- Explain the risk plainly: a long-lived key does not expire, sits on disk in plain text and keeps working if it is copied.
- Propose the move: sign in with `aws login` or Identity Center. When that works the person deactivates the old key in the console, waits a few days, then deletes it.
- Never run `aws configure` with keys for the person and never ask for a key in chat.

## Cost

1. Get today's date from a tool. "Last month" is the last complete month, and the end date in a cost query is exclusive. Compare a partial month only through daily averages. The date command differs between systems (`date -d` is GNU only), so give explicit dates.
2. Compute every total, percentage and change with a script that reads a file the person saved from the command. Flag a rise over 20 percent for a service.
3. Order the review:
   - Top spend by service, then the change from last month. The person runs `aws ce get-cost-and-usage --time-period Start=<YYYY-MM-DD>,End=<YYYY-MM-DD> --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE > cost.json`.
   - Cost Optimization Hub recommendations. The hub consolidates and de-duplicates across the other tools, so use its total for the savings figure and never add single recommendations together.
   - Idle resources, as counts: unattached volumes, elastic IP addresses that are not associated, log groups with no retention.
   - Savings Plans and reserved instance coverage and utilisation.
   - A short report split into now, soon and later.
4. Say that Cost Explorer bills per request (about 0.01 USD per request when this was written; check the current price), so reuse a saved result and avoid repeated calls.
5. Recommend a monthly cost budget with an actual-spend alert near 80 percent and a forecast alert at 100 percent. The person creates it. Alerts can lag by a day, and a budget action that stops resources can block real work, so test it outside production.
6. Turning on Compute Optimizer or Cost Optimization Hub is an account setting the person changes. Never buy a Savings Plan or a reserved instance. A recommendation names the term, the payment option and the provider's current return rules.
7. Free tier: read the account's plan state in the console and never quote limits from memory.

Counts the person can run, each returning one number:

- `aws ec2 describe-volumes --filters Name=status,Values=available --query "length(Volumes)"`
- `aws ec2 describe-addresses --query "length(Addresses[?AssociationId==null])"`
- `aws logs describe-log-groups --query "length(logGroups[?retentionInDays==null])"`
- `aws budgets describe-budgets --account-id <12 digit id> --query "length(Budgets)"`

## Identity and least privilege

Read only, as counts and settings:

- Whether root has keys or multifactor sign-in (above).
- Findings from IAM Access Analyzer for external access, as a count by finding type.
- When each access key was last used: the console credential report is the easiest route for the person, who reports how many keys are older than 90 days or unused.
- A policy simulation of a named role for the one action in question, run by the person, to answer "can this role do X" without guessing.

Patterns to flag when the person shares a policy document with the names removed:

- `"Action": "*"` with `"Resource": "*"`.
- `iam:PassRole` on every resource.
- Policy-writing actions that allow a user to grant themselves more.
- `ForAllValues` in an Allow with no companion check that the key exists, and `ForAnyValue` in a Deny with no companion Deny for the missing key. Both evaluate in the unsafe direction when the context key is absent.
- A Deny that protects a tag key with a case-sensitive match on the tag-key list. The principal re-cases the key and walks round it. Use the case-insensitive operator and list exact keys.
- A service trust policy without a source account and source ARN condition.
- A policy that grants to principal `*` with no narrowing condition (the public-binding rule in the contract).

Look action names up in the public Service Authorization Reference instead of guessing: API operation names and permission names often differ. For an assessment, a read-only role such as SecurityAudit or ViewOnlyAccess is enough, and the person should make a dedicated profile for it. Never suggest administrator access as a default. Never widen a permission or retry a refused call with other credentials.

## Security services and configuration

Report each check with the words in `SKILL.md`. Only a check that returned a clear negative is a gap.

- CloudTrail: is a trail on, is it multi-Region, is log file validation on? `aws cloudtrail describe-trails --query "trailList[].{Multi:IsMultiRegionTrail,Validation:LogFileValidationEnabled}" --profile <name>`. Remind the person that their own reads show up in it.
- GuardDuty, Security Hub, IAM Access Analyzer, Config: on or off per Region the person cares about, as yes or no. Put attack sequences and exposure findings first, and keep the service's own severity. Do not list every member account of an organisation unless asked. Prefer counts.
- S3: account-level Block Public Access on? Default encryption on? As yes or no per bucket class, never a list of bucket names.
- Macie: statistics and metadata only, never samples of sensitive data. This matters for patient data.
- Do not start scans, investigations, exports or queries.

Applications keep secrets in Secrets Manager or Parameter Store SecureString. Recommend that, and leave the values to the person's tools. Never fetch a value by any route.

## Related documentation

- `never-run.md`
- `../SKILL.md`
