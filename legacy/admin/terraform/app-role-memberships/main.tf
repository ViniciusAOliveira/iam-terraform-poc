terraform {
  required_version = "~> 1.17.2"

  required_providers {
    azuread = {
      source  = "hashicorp/azuread"
      version = "= 3.10.0"
    }
  }
}

locals {
  seed = jsondecode(file("${path.module}/../../simulator/seed.json"))

  service_principals = {
    dev_portal  = "30000000-0000-4000-8000-000000000001"
    prod_portal = "30000000-0000-4000-8000-000000000002"
  }

  role_ids = {
    for name, object_id in local.service_principals : name => {
      for role in local.seed.applications[local.seed.service_principals[object_id].clientId].roles :
      role.value => role.id if role.isEnabled && contains(role.allowedMemberTypes, "User")
    }
  }

  assignments = {
    for assignment in flatten([
      for service, roles in var.memberships : [
        for role, principals in roles : [
          for principal in principals : {
            key                 = jsonencode([service, role, principal])
            resource_object_id  = local.service_principals[service]
            app_role_id         = local.role_ids[service][role]
            principal_object_id = principal
          }
        ]
      ]
    ]) : assignment.key => assignment
  }
}

resource "azuread_app_role_assignment" "membership" {
  for_each = local.assignments

  resource_object_id  = each.value.resource_object_id
  app_role_id         = each.value.app_role_id
  principal_object_id = each.value.principal_object_id
}
