# Terraform workspace

This workspace contains two isolated Terraform roots:

- `environments/dev` uses the local-only provider and fictional simulator for
  the IAM migration.
- `environments/azuread-dev` is a draft AzureAD root using
  `modules/azuread-iam`; it is checked with mock providers only and has no
  live backend.

The GitHub Actions plan and separately dispatched apply workflow target only
the local-provider dev root and its fictional simulator. The apply workflow
uses the saved artifact from a successful `main` plan run; it does not
re-plan. The AzureAD module tests do not call Azure, and the draft root's
backend is not configured. Do not initialize a live backend, import real
resources, or apply to a cloud.

```text
terraform/
├── environments/
│   ├── dev/                  # Local synthetic IAM migration
│   └── azuread-dev/          # Draft root; mock tests only
└── modules/
    ├── app-role-memberships/ # Local provider
    ├── group-memberships/    # Local provider
    ├── users/                # Local provider
    └── azuread-iam/          # AzureAD draft module
```

Keep provider semantics explicit; do not combine AWS and Azure behind a
pretend universal module. Preserve unmanaged simulator assignments and review
updates to owners carefully: `prevent_destroy` does not prevent owner removal
or other in-place updates.
