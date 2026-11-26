# Terraform workspace

This directory is intentionally a skeleton. Provider-specific resources are gated by unresolved decisions.

## Intended layout

```text
terraform/
├── modules/                  # Reusable intent-focused modules
└── environments/
    ├── environment-a/        # Rename after D-003
    └── environment-b/        # Rename after D-003
```

## Rules for future implementation

- Pin Terraform and provider versions after D-008.
- Never commit credentials, plan files containing secrets, or local state.
- Start by modeling the synthetic inventory.
- Separate AWS and Azure provider semantics; do not force a false universal module.
- Document import/adoption commands before managing pre-existing resources.
- Require review of destructive plans.
- Keep Kubernetes application manifests out of Terraform unless a bootstrap exception is explicitly decided.
