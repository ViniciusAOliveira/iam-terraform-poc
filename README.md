# IAM Terraform POC

A synthetic proof of concept for migrating IAM automation to Terraform and
validating the migration through GitHub Actions.

## Scope and safeguards

- IAM migration only; Kubernetes and Argo CD are out of scope.
- Uses fictional identities and local simulator data. It does not use company
  data, cloud credentials, or live cloud resources.
- An input job converts ten synthetic JSON tickets into Terraform variable
  data for the simulator plan. The sample application names are labels only;
  their mappings do not describe real entitlements.
- CI formats, validates, lints, runs mock and unit tests, and creates a plan.
  Apply is a separate manual workflow: review a successful plan on `main`,
  then dispatch the workflow with its run ID and the exact `APPLY`
  confirmation. It applies only to a temporary simulator.
- Production provider selection and state management are not part of this
  POC.

## Repository structure

```text
.
├── legacy/admin/                 # Source IAM scripts and local simulator
├── providers/local-iam/          # Local-only Terraform provider
├── terraform/
│   ├── environments/dev/         # Synthetic IAM migration
│   ├── environments/azuread-dev/ # AzureAD draft; mock checks only
│   └── modules/                  # IAM modules
├── ci/                           # Plan/apply helper and tests
├── .github/workflows/            # Validation, plan, and manual apply
├── scripts/check.sh              # Local non-cloud checks
└── Makefile
```

## Review workflow

1. Read the [source simulator overview](legacy/admin/README.md) for its
   operation and safety boundaries.
2. Read the [dev migration guide](terraform/LOCAL-IAM.md) for Terraform
   resources, state moves, and local validation.
3. Read the [GitHub Actions workflow guide](ci/README.md) for CI checks and
   the manual apply procedure.
4. Run `make check` for local checks. GitHub Actions also formats, validates,
   and lints Terraform, runs provider and simulator tests, and creates a
   synthetic dev plan.

The [input stage guide](ci/README.md#synthetic-ticket-input) describes the
ticket contract, mappings, and local conversion.

The manual apply workflow must be merged to the default branch before it can
be dispatched. It validates the selected successful plan run and applies
that exact saved plan. Do not add real identities, credentials, remote state,
or live-cloud apply steps without separate review and approval.
