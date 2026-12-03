# Synthetic IAM GitHub Actions

The workflow runs on pull requests, pushes to `main`, and manual dispatch. It
uses only fictional identities and the dev lab. Pull requests and pushes stop
at **plan**. A manual run can request a synthetic apply, subject to approval.

```text
checks: fmt -> validate -> TFLint -> mocked IAM plans -> backend tests
                                                          |
plan:                 seeded simulator -> simulated HTTP state -> saved plan
                                                          |
apply (manual opt-in only):       review -> approval -> apply the saved plan
```

## What runs

1. `terraform fmt -check` checks the Terraform files; `terraform validate`
   and TFLint check the `terraform/modules/azuread-iam` module and the
   `terraform/environments/azuread-dev` draft root. Both are initialized with
   `-backend=false`, without connecting to Azure.
2. `terraform test` uses `mock_provider "azuread"` and synthetic identifiers
   to check the module's variables, safety gates and configured resource
   counts, and that the draft dev root is empty. These are mock plans, not
   actual AzureAD plans.
3. The separate plan job initializes a fresh fictional simulator using
   `legacy/admin/simulator/seed.json`. It builds the local-only IAM provider
   and saves a real dev Terraform plan, a readable rendering, and its
   synthetic runtime as the `synthetic-plan-<run>-<attempt>` artifact.
4. That plan uses Terraform's HTTP backend against a loopback-only service
   started for the job. The service supplies a seeded **empty Terraform
   state** and simulates lock/unlock. It rejects state writes during planning.
   The simulator seed contains fictional users and groups, but their existence
   does not imply they have been imported into Terraform state.
5. If explicitly requested in a manual dispatch, the apply job waits on the
   `synthetic-iam-apply` GitHub environment. After approval, it checks that
   required reviewers are configured and that this run has an approval for
   that environment. It restores the same runtime and applies the saved plan,
   without re-planning. The service accepts locked state writes only during
   apply; the simulator and backend state are discarded afterward.

Each run starts with fresh state. The IAM module mock plan and the
local-provider backend plan are
**separate** exercises. Neither proves real AzureAD provider, import,
permissions, drift, locking, or unmanaged-membership behavior.

## Manual review and synthetic apply

Before requesting an apply, a repository administrator must create the
`synthetic-iam-apply` environment in GitHub and configure at least one required
reviewer. Disable administrator bypass; optionally prevent self-review if an
independent reviewer is required. GitHub's availability of required reviewers
for private repositories depends on the repository's plan. Without a working
reviewer rule, the apply fails closed; an environment name alone is not an
approval. Protect workflow changes and environment settings from unauthorized
modification.

Run this workflow on the intended branch with `apply_synthetic` enabled. Once
the plan job succeeds, download `plan.tar.txt` from that run's artifact and
review it **before** approving its pending environment deployment. The apply
job uses that run and attempt's immutable artifact, checks the plan checksum,
commit and runtime paths, and executes the binary plan it contains. The
artifact expires after one day; a missing or expired artifact fails the job.
Review and approve a new plan for each run. Re-runs cannot apply: start a new
workflow run instead, so an earlier approval cannot be reused.

## Security

- Never put real users, directory IDs, credentials, or real state in this lab.
  The expanded seed uses reserved `.invalid` addresses and fictional IDs.
- The workflow requires no repository secrets. The apply job additionally
  has `actions: read` to verify approval; checkout does not persist the token.
  Untrusted PRs must never receive cloud credentials. The ephemeral HTTP
  service has no authentication or encryption and is suitable only on its
  isolated runner.
- The artifact contains the binary plan, provider, configuration and simulated
  state; plans can contain sensitive values even when output is redacted.
  Logs and artifacts are visible to users with repository access. This
  artifact design is **only** for synthetic data, not real identities or state.
- GitHub secrets are not a substitute for state security. Before using a real
  backend, separately design access controls, authentication, locking,
  encryption, retention, recovery and protected deployment approvals. Prefer
  short-lived credentials over stored secrets.
- The older `iam-poc-state` branch, if it exists, is not read, modified or
  deleted by this workflow. Until this workflow change is merged, the
  previously deployed workflow may still contain apply/initialization jobs.

## Run locally in WSL

Requires Python 3, Terraform 1.17.2, Go (see `providers/local-iam/go.mod`)
and TFLint 0.55.1. The first initialization may download public providers and
Go dependencies; no Azure access is required.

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
python3 ci/plan_synthetic.py plan --runtime /tmp/synthetic-iam-runtime --bundle /tmp/synthetic-plan/plan.tar.gz
# Inspect /tmp/synthetic-plan/plan.tar.txt before an optional local apply:
python3 ci/plan_synthetic.py apply --runtime /tmp/synthetic-iam-runtime --bundle /tmp/synthetic-plan/plan.tar.gz
```

Use unused paths for the runtime and bundle. The helper removes its runtime
after each command and leaves the plan bundle for review; it does not modify
existing local lab state. Local apply does not enforce GitHub approval.
The draft AzureAD root and module are in this repository; the simulated plan
uses the separate local-provider dev root and cannot apply the AzureAD root.
