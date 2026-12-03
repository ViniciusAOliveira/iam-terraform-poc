output "configured_resource_counts" {
  description = "Number of configured instances in each migration category."
  value = {
    group_members        = length(azuread_group_member.membership)
    groups               = length(azuread_group_without_members.group)
    service_principals   = length(azuread_service_principal.service_principal)
    application_owners   = length(azuread_application_owner.owner)
    app_role_assignments = length(azuread_app_role_assignment.assignment)
    application_roles    = length(azuread_application_app_role.role)
  }
}
