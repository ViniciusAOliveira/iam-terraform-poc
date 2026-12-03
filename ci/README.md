# Synthetic IAM GitHub Actions: plan only

The workflow runs on pull requests, pushes to `main`, and manual dispatch.
It stops at **plan**: it has no apply, state publication, artifact upload, or
cloud credentials. It uses only fictional identities and the dev lab.

```text
checkout -> fmt -> validate -> TFLint -> mocked IAM plans
                                                |
              seeded local simulator -> ephemeral HTTP state -> dev plan
```

## What runs

1. `terraform fmt -check` checks the Terraform files; `terraform validate`
   and TFLint check the copied `terraform/modules/azuread-iam` module.
2. `terraform test` uses `mock_provider "azuread"` and synthetic identifiers
   to check the module's variables, safety gates and configured resource
   counts. This is a mock plan, not an actual AzureAD plan.
3. `ci/plan_synthetic.py` initializes a fresh fictional simulator using
   `legacy/admin/simulator/seed.json`. It builds the local-only IAM provider
   and runs a real dev Terraform plan in a temporary directory.
4. That plan uses Terraform's HTTP backend against a loopback-only service
   started for the job. The service supplies a seeded **empty Terraform
   state** and simulates lock/unlock. It rejects state writes and is stopped
   after the plan. The simulator seed contains fictional users and groups,
   but their existence does not imply they have been imported into Terraform
   state.

The state, simulator and provider build are discarded after the job; each run
starts fresh. The IAM module mock plan and the local-provider backend plan are
**separate** exercises. Neither proves real AzureAD provider, import,
permissions, drift, locking, or unmanaged-membership behavior.

## Security

- Never put real users, directory IDs, credentials, or real state in this lab.
  The expanded seed uses reserved `.invalid` addresses and fictional IDs.
- The workflow requires no repository secrets and grants only `contents:
  read`; checkout does not persist the token. Untrusted PRs must never receive
  cloud credentials. The ephemeral HTTP service has no authentication or
  encryption and is suitable only on its isolated runner.
- No plans or state are uploaded. Actions logs contain fictional plan data;
  treat logs and retention as public to anyone with repository access.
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
python3 -m unittest ci.test_plan_synthetic -v
python3 ci/plan_synthetic.py
```

The plan helper copies only the synthetic dev configuration to a temporary
directory, so existing local lab state is not modified. The AzureAD module is
a lab copy of the migration module; changes to one do not automatically
update the other.
