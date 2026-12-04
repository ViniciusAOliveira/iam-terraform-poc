# Synthetic IAM GitHub Actions

The workflow runs on pull requests, pushes to `main`, and manual dispatch.
Every successful plan queues the apply job. That job waits for approval
through a protected GitHub Environment, then applies the exact saved plan to
the fictional simulator. There is no conditional input or event branch that
skips the apply job after a successful plan; failed checks or plans correctly
prevent it from running.

## Required repository setup

Create the GitHub Environment named `synthetic-iam-apply` and configure
required reviewers. Enable **Prevent self-review** if the plan author must not
approve their own apply. Without required reviewers on this environment,
GitHub will not pause the apply job for approval.

## What runs

1. Checks run `terraform fmt`, validation, TFLint, AzureAD mock-provider tests,
   and unit tests for the HTTP backend. AzureAD tests run with the backend
   disabled and do not call Azure.
2. The plan job builds the local-only provider, starts a fresh simulator and
   loopback HTTP backend, and creates a dev plan from empty Terraform state.
   The readable plan is included in the run summary and in a seven-day artifact.
3. The apply job is queued after a successful plan and pauses at
   `synthetic-iam-apply`. After approval, it downloads and verifies the plan
   artifact, then applies that exact saved plan to the simulator without
   re-planning. The HTTP backend accepts state writes only during this job.
4. The temporary simulator, Terraform state, and runtime are discarded when
   the job finishes. The plan artifact is synthetic-only and expires after
   seven days.

The AzureAD mock tests and local-provider simulator are separate exercises.
Neither establishes real Azure provider behavior, import, cloud permissions,
drift handling, or production state safety.

## Safety

- Use only fictional `.invalid` identities and synthetic IDs.
- The workflow requires no cloud credentials or repository secrets.
- The HTTP state service is unauthenticated and unencrypted; it binds to
  loopback and is suitable only for this isolated synthetic runner.
- The artifact includes a binary plan and simulator runtime. Plans may
  contain sensitive values even when output is redacted. Keep this workflow
  synthetic-only.
- Approval gates this simulator apply; it does not authorize or configure a
  live-cloud apply.
- Before adding live cloud work, separately review provider choice, access
  controls, backend security, locking, recovery, and deployment approvals.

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
GitHub approval gate and affects only the temporary simulator.
