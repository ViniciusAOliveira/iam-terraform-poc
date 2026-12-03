# Terraform workspace

Real-cloud provider configuration is gated by unresolved decisions. The
[local IAM exercise](LOCAL-IAM.md) uses separate dev/prod roots and a local
provider against the fictional persistent simulator.

The draft AzureAD migration root is `environments/azuread-dev` and uses the
shared `modules/azuread-iam` module. Its resource maps are empty and its
`azurerm` backend is intentionally incomplete. CI initializes it with
`-backend=false` and runs mocked tests only. Do not initialize a live backend,
import, plan against Azure or apply without separate approval and a verified
inventory, state ownership, backend and protected deployment process.

The AzureAD mock tests exercise this same module; the saved synthetic plan is
for the separate local-provider dev root, not an AzureAD plan. Preserve
unmanaged memberships and review whole-object owner updates carefully:
`prevent_destroy` does not prevent owner removals or other updates.

## Intended layout

```text
terraform/
├── modules/                  # Reusable intent-focused modules
└── environments/
    ├── azuread-dev/          # Draft AzureAD root; mock tests only
    ├── dev/                  # Local IAM dev root
    ├── prod/                 # Local IAM prod root
    ├── environment-a/        # Rename after D-003
    └── environment-b/        # Rename after D-003
```

## Rules for future implementation

- Pin Terraform and provider versions for each exercise.
- Never commit credentials, plan files containing secrets, or local state.
- Start by modeling the synthetic inventory.
- Separate AWS and Azure provider semantics; do not force a false universal module.
- Document import/adoption commands before managing pre-existing resources.
- Require review of destructive plans.
- Keep Kubernetes application manifests out of Terraform unless a bootstrap exception is explicitly decided.
