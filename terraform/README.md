# Terraform workspace

`environments/dev` is the synthetic root: its `.tf` files are loaded
together and call modules in `modules/`. It uses a local provider and
simulator; the separate AzureAD module is a draft tested with mock providers.

```text
terraform/
├── environments/
│   └── dev/                  # Local synthetic IAM migration
└── modules/
    ├── app-role-memberships/ # Local provider
    ├── group-memberships/    # Local provider
    ├── users/                # Local provider
    └── azuread-iam/          # AzureAD draft module
```

## Structure and decisions

- `users.tf` defines keyed users; `group_*.tf` holds membership data per
  group; `app_role_*.tf` holds assignments per role. `memberships.tf`
  merges those maps and calls the modules.
- Modules use `for_each` with stable keys; `moved.tf` preserves prior state
  addresses after the refactor. Group files organize memberships, not group
  creation. Existing unmanaged simulator relationships remain unmanaged.
- `tickets.tf` accepts generated input data rather than generated Terraform
  resources. Keep provider-specific semantics separate; production provider
  choice and state management remain open.

## Add users and groups

1. Add a uniquely keyed user with a fictional `.invalid` UPN to `users.tf`.
2. Add a uniquely keyed membership to the relevant `group_*.tf` map, using
   that user key and an existing simulator group object ID.
3. For a new group, add it to `legacy/admin/simulator/seed.json` for fresh
   simulators, then allow its ID in `providers.tf`, create a group membership
   map, and merge it in `memberships.tf`. Add a role assignment in
   `app_role_*.tf` if needed. The seed does not update existing simulator state.
4. Keep keys stable and review the plan; renames may require `moved` blocks.
   Ticket-driven additions use the complete snapshot and mappings described in
   the [input guide](../ci/README.md#synthetic-ticket-input).

See [LOCAL-IAM.md](LOCAL-IAM.md) for local setup, imports and limitations.
Do not use live cloud resources or manage the same relationships with both
Terraform and legacy scripts.
