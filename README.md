# IAM Terraform POC

A synthetic proof of concept for migrating IAM automation to Terraform and
validating the migration through GitHub Actions.

## Objects

- Fictional **users** belong to existing simulator **groups** through
  individually managed memberships. Groups can also receive portal
  **app-role assignments** (reader or editor).
- The dev root supplies data to reusable Terraform modules. The separate
  AzureAD module is a draft tested with mock providers only.
- Synthetic tickets become user and group-membership inputs; application
  labels and mappings are examples, not real entitlements.

## Repository structure

```text
.
├── legacy/admin/                 # Source IAM scripts and local simulator
├── providers/local-iam/          # Local-only Terraform provider
├── terraform/
│   ├── environments/dev/         # Synthetic IAM migration
│   └── modules/                  # IAM modules
├── ci/                           # Plan/apply helper and tests
├── .github/workflows/            # Validation, plan, and manual apply
├── scripts/check.sh              # Local non-cloud checks
└── Makefile
```

## Pipeline

1. **Input and checks:** validate the change ticket in the commit message,
   convert the complete synthetic ticket snapshot to Terraform variables,
   and run formatting, validation, lint, mock and unit tests.
2. **Plan:** build the local provider and plan against a fresh simulator and
   temporary state. Publish the readable and saved plan for review.
3. **Apply:** on a push or manual run on `main` only, the repository owner
   approves the entire plan by commenting the exact change ticket on the
   approval issue. CI verifies and applies that saved plan without re-planning.

Pull requests and other manual runs only plan. The simulator and state are
discarded after the run. See the [pipeline guide](ci/README.md) and
[Terraform guide](terraform/README.md); run `make check` for local checks.

This is IAM-only: Kubernetes and Argo CD are out of scope. Use fictional
data only; live providers, production state and approval controls require
separate review.
