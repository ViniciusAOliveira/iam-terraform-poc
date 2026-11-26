# Vendor-neutral CI/CD contract

The pipeline implementation waits for D-002. Regardless of vendor, the intended stages are:

1. **Static checks:** formatting, shell syntax, YAML parsing, secret scanning.
2. **Terraform validate:** initialize without backend where possible and validate selected roots.
3. **Terraform plan:** produce a reviewed plan for changes to infrastructure/IAM.
4. **Policy/security checks:** least privilege, forbidden resources, and risky changes.
5. **Protected Terraform apply:** manual/approved and environment-scoped.
6. **Kubernetes manifest validation:** render Kustomize overlays and validate schemas.
7. **Application delivery:** update Git-tracked desired state; Argo CD performs reconciliation.

## Separation rule

The pipeline must not routinely run `kubectl apply` for resources owned by Argo CD. Terraform apply and Argo CD sync are different control loops and need separate evidence and permissions.
