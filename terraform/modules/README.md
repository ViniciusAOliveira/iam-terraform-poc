# Terraform modules

The local-provider modules (`users`, `group-memberships`, and
`app-role-memberships`) support the synthetic dev migration. The
`azuread-iam` module is a provider-specific draft covered by mock-provider
tests only.

AWS-versus-Azure implementation order and any production module interfaces
remain open. Keep each cloud's IAM semantics provider-specific until that
choice is reviewed.
