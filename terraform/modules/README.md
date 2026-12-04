# Terraform modules

The local-provider modules (`users`, `group-memberships`, and
`app-role-memberships`) support the synthetic dev migration. The
`azuread-iam` module is a provider-specific draft covered by mock-provider
tests only.

Each module separates resource logic from the environment's data: users
produce IDs, group memberships reference those IDs, and app-role memberships
assign principals to roles. Maps and `for_each` give resources stable keys.
See the [Terraform guide](../README.md) for adding users and groups.

AWS-versus-Azure implementation order and any production module interfaces
remain open. Keep each cloud's IAM semantics provider-specific until that
choice is reviewed. In the AzureAD draft, `prevent_destroy` does not prevent
owner removal or other in-place updates; review those changes carefully.
