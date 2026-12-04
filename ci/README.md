# Synthetic IAM GitHub Actions

The workflow runs on pull requests, pushes to `main`, and manual dispatch.
Pull requests and manual runs on other branches only create a synthetic dev
plan. A `main` run waits for manual approval in the apply job before applying
that run's exact saved plan to the simulator.

The commit message must contain exactly one distinct JIRA-style change
ticket such as `JIRA-00001`; a missing or ambiguous ticket fails the input
and checks job. For pull requests the workflow reads the head commit message;
for a push or manual run it reads the checked-out commit message. Merge commits
must therefore include the ticket. This change ticket is separate from the
`RITM...` IDs in the synthetic snapshot.

## What runs

1. The input and checks job converts the checked-in synthetic ticket
   snapshot into a Terraform variables artifact, then runs `terraform fmt`,
   validation, TFLint, AzureAD mock-provider tests, and unit tests. AzureAD
   tests run with the backend disabled and do not call Azure. Terraform
   providers are cached by runner platform and lockfiles; Terraform still
   verifies them against the lockfiles. The plan job uses the Go setup
   action's dependency cache.
2. The plan workflow builds the local-only provider, starts a fresh simulator
   and loopback HTTP backend, and creates a dev plan from empty Terraform
   state using that input artifact. The readable plan appears in the run
   summary and in a seven-day artifact.
3. After the changes are on `main`, a push or manual run creates a plan whose
   job and artifact include the change ticket. The apply job displays the
   saved plan and creates an approval issue linked from its log. Review the
   entire plan, then the repository owner comments only the exact change
   ticket on that issue. Other users' comments do not approve it. The job
   closes the issue, checks the saved plan commit and checksum, and applies
   that plan without re-planning. The ticket confirms the entire snapshot.
4. The HTTP backend accepts state writes only during the approved apply. The
   temporary simulator, Terraform state, and runtime are discarded when the
   job finishes. Plan artifacts expire after seven days; rerun the plan if
   its artifact has expired.

The AzureAD mock tests and local-provider simulator validate separate
configurations. Neither establishes real Azure provider behavior, import,
cloud permissions, drift handling, or production state safety.

## Synthetic ticket input

`ci/tickets.json` is a complete fictional snapshot, not an incremental event
batch. Each ticket has the ID and the nine fields shown in the fixture.
`ci/ticket_input.py` validates the schema, distinct ticket IDs, fictional
identity formats, `New` requests with `Unlimited` validity, and an exact
application/selection mapping. Unknown or invalid input fails the job.

All example mappings deliberately point to the simulator's fictional dev
reader group, including the production-looking application label. They are
not approved real-world mappings or evidence of access approval. The
converter creates fictional `.invalid` users and group memberships, with
stable relationship keys; multiple tickets requesting the same relationship
produce one membership. The original tickets remain the source of ticket
references. Generated variable files are not committed.

Run locally with dedicated, unused paths outside the checkout:

```bash
python3 ci/ticket_input.py --tickets ci/tickets.json --output /tmp/tickets.tfvars.json
python3 ci/plan_synthetic.py plan \
  --runtime /tmp/synthetic-iam-runtime \
  --bundle /tmp/synthetic-plan/plan.tar.gz \
  --ticket-vars /tmp/tickets.tfvars.json
```

Omitting `--ticket-vars` preserves the original simulator plan. Apply the
saved plan as described below; do not pass ticket variables to apply.
The workflow retains its input artifact for seven days, independently of
the plan artifact.
If using a persistent local simulator state, continue supplying the complete
ticket snapshot on every plan: omitting it would plan removal of previously
managed ticket relationships and users.

This implementation has no external ticket integration, identity lookup,
approval verification, expiry, revocation, or persistent access inventory.
Do not use it with real tickets or a live provider. Before a real integration,
design approved mappings and identity resolution, access lifecycle including
overlapping requests, audit, retention, state ownership and protected
deployment gates. Never treat a missing ticket in an incremental batch as a
revocation.

## Safety

- Use only fictional `.invalid` identities and synthetic IDs.
- The workflow requires no cloud credentials or repository secrets. The apply
  job's built-in token creates, reads, and closes the approval issue.
- The issue approval is a POC mechanism, not a production approval control.
  It accepts only the repository owner's exact ticket comment, waits up to
  one hour using a runner, and fails if the issue is closed or the API fails.
  Cancelled or timed-out runs may leave an open issue; comments on it cannot
  approve a different run. Inspect the full plan before commenting.
- The ticket number is a reference, not evidence of access approval.
- The HTTP state service is unauthenticated and unencrypted; it binds to
  loopback and is suitable only for this isolated synthetic runner.
- The artifact includes a binary plan and simulator runtime. Plans may
  contain sensitive values even when output is redacted. Keep this workflow
  synthetic-only.
- This workflow never applies to live cloud resources. Before adding live
  cloud work, separately review provider choice, access controls, backend
  security, locking, recovery, and deployment approvals.

## Run locally

Requires Python 3, Terraform 1.17.2, Go (see `providers/local-iam/go.mod`),
and TFLint 0.55.1. Initialization may download public providers and Go
dependencies; no Azure access is required.

```bash
terraform fmt -check -recursive terraform
terraform -chdir=terraform/modules/azuread-iam init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform/modules/azuread-iam validate
tflint --chdir=terraform/modules/azuread-iam
terraform -chdir=terraform/modules/azuread-iam test
terraform -chdir=terraform/environments/azuread-dev init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform/environments/azuread-dev validate
tflint --chdir=terraform/environments/azuread-dev
terraform -chdir=terraform/environments/azuread-dev test
python3 -m unittest ci.test_plan_synthetic -v
python3 ci/plan_synthetic.py plan \
  --runtime /tmp/synthetic-iam-runtime \
  --bundle /tmp/synthetic-plan/plan.tar.gz
# Inspect /tmp/synthetic-plan/plan.tar.txt, then locally apply the exact plan:
python3 ci/plan_synthetic.py apply \
  --runtime /tmp/synthetic-iam-runtime \
  --bundle /tmp/synthetic-plan/plan.tar.gz
```

Choose unused paths. The helper removes its runtime after each command and
leaves the plan bundle and readable rendering for review. Local apply has no
GitHub dispatch confirmation and affects only the temporary simulator.
