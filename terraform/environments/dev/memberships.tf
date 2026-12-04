locals {
  assignments = merge(local.reader_assignments, local.editor_assignments)
  group_memberships = merge(
    local.dev_app_users_memberships,
    local.dev_readers_memberships,
    local.developers_memberships,
    var.ticket_group_memberships,
  )
}

module "group_memberships" {
  source      = "../../modules/group-memberships"
  memberships = local.group_memberships
  user_ids    = module.users.user_ids
}

module "app_role_memberships" {
  source      = "../../modules/app-role-memberships"
  assignments = local.assignments
}
