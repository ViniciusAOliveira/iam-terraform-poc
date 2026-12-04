terraform {
  required_providers {
    localiam = {
      source = "local/localiam"
    }
  }
}

variable "assignments" {
  type = map(object({
    resource_object_id  = string
    app_role_id         = string
    principal_object_id = string
  }))
}

resource "localiam_app_role_assignment" "membership" {
  for_each = var.assignments

  resource_object_id  = each.value.resource_object_id
  app_role_id         = each.value.app_role_id
  principal_object_id = each.value.principal_object_id
}
