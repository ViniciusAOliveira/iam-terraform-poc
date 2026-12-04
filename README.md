# IAM Terraform POC

A synthetic, review-focused proof of concept for migrating IAM automation to
Terraform and validating changes with GitHub Actions.

## Scope

- IAM only; Kubernetes and Argo CD are out of scope.
- Synthetic identities and simulator data only; no company data or live cloud
  changes.
- Terraform and GitHub Actions are the delivery path.
- CI formats, validates, lints, runs mock/unit checks, and creates a plan.
  Every successful plan queues an environment-gated apply to the fictional
  simulator; no cloud apply is configured.
- AWS-versus-Azure provider order and a production state backend remain open;
  see [the decision log](docs/02-decision-log.md).

## Repository map

```text
.
├── docs/                         # Validated scope and current decisions
├── legacy/admin/                 # Synthetic source scripts and offline simulator
├── providers/local-iam/          # Local-only Terraform provider for the lab
├── terraform/
│   ├── environments/dev/         # Local IAM exercise
│   ├── environments/azuread-dev/ # AzureAD draft root; mock checks only
│   └── modules/                  # Local and provider-specific IAM modules
├── ci/                           # Synthetic plan/apply helper and tests
├── .github/workflows/            # Validation, plan, and approval-gated apply
├── scripts/check.sh              # Local non-cloud checks
└── Makefile
```

## Start here

1. Read [the validated scope](docs/00-validated-scope.md) and
   [the decision log](docs/02-decision-log.md).
2. Read the [synthetic admin lab guide](legacy/admin/README.md) for the source
   workflow and simulator boundaries.
3. Read the [local Terraform exercise](terraform/LOCAL-IAM.md) for the dev
   migration, state moves, and safe local testing.
4. Read the [GitHub Actions guide](ci/README.md) for validation, plan, and
   approval-gated apply behavior.
5. Run `make check` for local checks. The workflow performs Terraform
   formatting, validation, linting, mock tests, simulator tests, and a
   synthetic dev plan. After a successful plan, the apply job waits for
   approval before applying that exact plan to the simulator.

## Safety boundaries

The simulator and local provider use fictional data and do not call Azure or
Microsoft Graph. The AzureAD configuration is a draft checked with mocked
providers; it is not applied. The GitHub Actions workflow applies only the
saved plan to a temporary fictional simulator after approval through the
`synthetic-iam-apply` environment.

Before running the workflow, configure **Settings > Environments >
synthetic-iam-apply** with required reviewers. Enable **Prevent self-review**
if the plan author must not approve their own apply. Without required
reviewers, GitHub will not pause the apply job. The simulator, Terraform
state, and plan artifact are synthetic and temporary. Do not add real
identities, credentials, remote state, or live-cloud apply steps without
separate review and approval.
