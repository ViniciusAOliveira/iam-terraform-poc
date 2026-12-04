resource "azuread_group_member" "membership" {
  for_each = var.group_members

  group_object_id  = each.value.group_object_id
  member_object_id = each.value.member_object_id
}

resource "azuread_group_without_members" "group" {
  for_each = var.groups

  display_name     = each.value.display_name
  security_enabled = true
  owners           = each.value.owners

  lifecycle {
    prevent_destroy = true

    precondition {
      condition     = var.allow_whole_object_management
      error_message = "Whole-object management requires explicit approval and allow_whole_object_management = true."
    }
  }
}

resource "azuread_service_principal" "service_principal" {
  for_each = var.service_principals

  client_id                    = each.value.client_id
  owners                       = each.value.owners
  account_enabled              = each.value.account_enabled
  app_role_assignment_required = each.value.app_role_assignment_required

  lifecycle {
    prevent_destroy = true

    precondition {
      condition     = var.allow_whole_object_management
      error_message = "Whole-object management requires explicit approval and allow_whole_object_management = true."
    }
  }
}

resource "azuread_application_owner" "owner" {
  for_each = var.application_owners

  application_id  = "/applications/${each.value.application_object_id}"
  owner_object_id = each.value.owner_object_id
}

resource "azuread_app_role_assignment" "assignment" {
  for_each = var.app_role_assignments

  resource_object_id  = each.value.resource_object_id
  principal_object_id = each.value.principal_object_id
  app_role_id         = each.value.app_role_id
}

resource "azuread_application_app_role" "role" {
  for_each = var.application_roles

  application_id       = "/applications/${each.value.application_object_id}"
  role_id              = each.value.role_id
  allowed_member_types = each.value.allowed_member_types
  description          = each.value.description
  display_name         = each.value.display_name
  value                = each.value.value
}
