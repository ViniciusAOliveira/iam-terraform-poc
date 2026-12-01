# Terraform workspace

Real-cloud provider configuration is gated by unresolved decisions. The
[local IAM exercise](LOCAL-IAM.md) uses separate dev/prod roots and a local
provider against the fictional persistent simulator.

## Intended layout

```text
terraform/
├── modules/                  # Reusable intent-focused modules
└── environments/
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
