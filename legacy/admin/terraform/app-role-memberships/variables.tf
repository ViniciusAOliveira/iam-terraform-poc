variable "memberships" {
  description = "Desired fictional principal object IDs by service principal and app role."
  type        = map(map(set(string)))

  default = {
    dev_portal = {
      "portal.reader" = [
        "20000000-0000-4000-8000-000000000003",
        "20000000-0000-4000-8000-000000000004",
      ]
      "portal.editor" = [
        "20000000-0000-4000-8000-000000000002",
        "10000000-0000-4000-8000-000000000003",
      ]
      "portal.admin" = ["20000000-0000-4000-8000-000000000001"]
    }
    prod_portal = {
      "portal.reader" = [
        "20000000-0000-4000-8000-000000000003",
        "20000000-0000-4000-8000-000000000005",
      ]
      "portal.editor" = []
      "portal.admin"  = ["20000000-0000-4000-8000-000000000001"]
    }
  }

  validation {
    condition = alltrue(flatten([
      for service, roles in var.memberships : [
        for role in keys(roles) : can(local.role_ids[service][role])
      ]
      ])) && alltrue([
      for service in keys(var.memberships) : contains(keys(local.service_principals), service)
    ])
    error_message = "Every service principal and role must exist in the seed, and each role must be enabled and allow User assignments."
  }

  validation {
    condition = alltrue(flatten([
      for roles in values(var.memberships) : [
        for principals in values(roles) : [
          for principal in principals :
          contains(keys(local.seed.users), principal) || contains(keys(local.seed.groups), principal)
        ]
      ]
    ]))
    error_message = "Every principal must be a user or group in the fictional seed."
  }
}
