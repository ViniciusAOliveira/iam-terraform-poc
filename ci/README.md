# Synthetic IAM GitHub Actions

The plan workflow runs on pull requests, pushes to `main`, and manual
dispatch. It checks the Terraform configuration and creates a synthetic dev
plan; it never applies. A separate manual workflow applies an exact saved
plan to the simulator only after someone reviews it and dispatches the apply
workflow with the successful `main` run ID and the confirmation `APPLY`.

The manual workflow must be merged to the default branch before it can be
dispatched from GitHub Actions. Its manual dispatch is the approval action;
no GitHub Environment protection rule is required.

## What runs

1. Checks run `terraform fmt`, validation, TFLint, AzureAD mock-provider tests,
   and unit tests for the HTTP backend. AzureAD tests run with the backend
   disabled and do not call Azure.
2. The plan workflow builds the local-only provider, starts a fresh simulator
   and loopback HTTP backend, and creates a dev plan from empty Terraform
   state. The readable plan appears in the run summary and in a seven-day
   artifact.
3. After the changes are on `main`, inspect a successful plan run and note
   its run ID. In Actions, dispatch **Synthetic IAM Apply** with that run ID
   and enter `APPLY`. The workflow accepts only a successful plan run from
   `main`, downloads the artifact from that run attempt, checks the saved
   plan commit and checksum, then applies the plan without re-planning.
4. The HTTP backend accepts state writes only during manual apply. The
   temporary simulator, Terraform state, and runtime are discarded when the
   job finishes. Plan artifacts expire after seven days; rerun the plan if
   its artifact has expired.

The AzureAD mock tests and local-provider simulator validate separate
configurations. Neither establishes real Azure provider behavior, import,
cloud permissions, drift handling, or production state safety.

## Safety

- Use only fictional `.invalid` identities and synthetic IDs.
- The workflows require no cloud credentials or repository secrets.
- The apply workflow uses the built-in token only to read a successful plan
  run's artifact. The manual dispatcher is the explicit approval action.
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
