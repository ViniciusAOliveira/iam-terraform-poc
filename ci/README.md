# Synthetic IAM GitHub Actions

The workflow runs on pull requests, pushes to `main`, and manual dispatch. It
uses only fictional identities and the dev lab. Pull requests and pushes stop
at **plan**. A listed reviewer can manually start a separate synthetic apply
after reviewing a saved plan.

```text
checks: fmt -> validate -> TFLint -> mocked IAM plans -> backend tests
                                                          |
plan:                 seeded simulator -> simulated HTTP state -> saved plan
                                                          |
apply (separate manual run):      review -> manual action -> apply saved plan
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
   synthetic runtime as the `synthetic-plan-<run>-<attempt>` artifact. The
   current dev configuration plans four users, six memberships and four
   app-role assignments from empty Terraform state.
4. That plan uses Terraform's HTTP backend against a loopback-only service
   started for the job. The service supplies a seeded **empty Terraform
   state** and simulates lock/unlock. It rejects state writes during planning.
   The simulator seed contains fictional users and groups, but their existence
   does not imply they have been imported into Terraform state.
5. A reviewer can manually dispatch an apply run, supplying the ID of the
   reviewed plan run. The job checks the simulated reviewer allowlist and the
   selected run, then restores its runtime and applies its saved plan without
   re-planning. The service accepts locked state writes only during apply;
   the simulator and backend state are discarded afterward.

Each run starts with fresh state. The IAM module mock plan and the
local-provider backend plan are
**separate** exercises. Neither proves real AzureAD provider, import,
permissions, drift, locking, or unmanaged-membership behavior.

## Manual review and synthetic apply

1. Run the workflow with `operation = plan`. Open its summary to review the
   complete readable plan and note its run ID and attempt number;
   `plan.tar.txt` is also in that attempt's artifact.
2. To approve it, a user listed in `ci/synthetic-reviewers.json` selects
   **Run workflow**, chooses the same branch, selects `operation = apply`, and
   enters the reviewed plan's numeric `plan_run_id` and `plan_attempt`. GitHub
   requires the user to have permission to dispatch the workflow. To reject
   the plan, do not start an apply. The selected branch must have this
   workflow version; until it is merged to the default branch, the UI may
   show older inputs.
3. The apply run checks the actor, source workflow, successful plan job,
   source run and attempt, repository, branch, commit and unexpired artifact.
   It checks the binary plan's checksum and runtime paths before applying
   that exact plan. The artifact expires after one day. Re-runs cannot apply; start a new
   manual apply run instead. If the branch commit changes, create and review
   a new plan. Each plan attempt has its own artifact: review and select the
   same attempt, not merely the same run ID.

This is a **simulation**, not a GitHub team or environment protection rule.
The same user can plan and approve; no independent approval is enforced.
Anyone able to modify the workflow or allowlist can bypass this simulation.
Protect those files and branches, and use real deployment protections before
considering real infrastructure. No real Azure apply is authorized here.

## Security

- Never put real users, directory IDs, credentials, or real state in this lab.
  The expanded seed uses reserved `.invalid` addresses and fictional IDs.
- The workflow requires no repository secrets. The apply job additionally
  has `actions: read` to verify and download the selected run's artifact;
  checkout does not persist the token.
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
python3 -m unittest ci.test_plan_synthetic ci.test_synthetic_review -v
python3 ci/plan_synthetic.py plan --runtime /tmp/synthetic-iam-runtime --bundle /tmp/synthetic-plan/plan.tar.gz
# Inspect /tmp/synthetic-plan/plan.tar.txt before an optional local apply:
python3 ci/plan_synthetic.py apply --runtime /tmp/synthetic-iam-runtime --bundle /tmp/synthetic-plan/plan.tar.gz
```

Use unused paths for the runtime and bundle. The helper removes its runtime
after each command and leaves the plan bundle for review; it does not modify
existing local lab state. Local apply does not enforce GitHub approval.
The draft AzureAD root and module are in this repository; the simulated plan
uses the separate local-provider dev root and cannot apply the AzureAD root.
