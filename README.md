# IAM Terraform POC

A synthetic, review-focused proof of concept for migrating IAM automation to
Terraform and validating changes with GitHub Actions.

## Scope

- IAM only; Kubernetes and Argo CD are out of scope.
- Synthetic identities and simulator data only; no company data or live cloud
  changes.
- Terraform and GitHub Actions are the delivery path.
- CI formats, validates, lints, runs mock/unit checks, and creates a plan.
  Applying is a separate manual workflow that uses the successful main-branch
  plan run ID and an explicit `APPLY` confirmation; it targets only the
  fictional simulator.
- Provider selection and production state remain open; this POC uses only
  synthetic local data and ephemeral state.

## Repository map

```text
.
├── legacy/admin/                 # Synthetic source scripts and offline simulator
├── providers/local-iam/          # Local-only Terraform provider for the lab
├── terraform/
│   ├── environments/dev/         # Local IAM exercise
│   ├── environments/azuread-dev/ # AzureAD draft root; mock checks only
│   └── modules/                  # Local and provider-specific IAM modules
├── ci/                           # Synthetic plan/apply helper and tests
├── .github/workflows/            # Validation/plan and manual synthetic apply
├── scripts/check.sh              # Local non-cloud checks
└── Makefile
```

## POC workflow

1. Review the [synthetic admin lab guide](legacy/admin/README.md) for the source
   workflow and simulator boundaries.
2. Review the [local Terraform exercise](terraform/LOCAL-IAM.md) for the dev
   migration, state moves, and safe local testing.
3. Review the [GitHub Actions guide](ci/README.md) for validation, plans, and
   manually applying a reviewed plan.
4. Run `make check` for local checks. The workflow performs Terraform
   formatting, validation, linting, mock tests, simulator tests, and a
   synthetic dev plan. To apply, review a successful main-branch plan and
   manually dispatch the Synthetic IAM Apply workflow with its run ID and
   `APPLY` confirmation.

## Safety boundaries

The simulator and local provider use fictional data and do not call Azure or
Microsoft Graph. The AzureAD configuration is a draft checked with mocked
providers; it is not applied. The GitHub Actions workflow applies only the
saved plan to a temporary fictional simulator after approval through the
separate manual apply workflow. The manual dispatch is the explicit approval
action; it validates a successful plan run from `main` and applies that exact
saved plan. The workflow must be merged to the default branch before it can
be manually dispatched. The simulator, Terraform state, and plan artifact are
synthetic and temporary. Do not add real identities, credentials, remote
state, or live-cloud apply steps without separate review and approval.
