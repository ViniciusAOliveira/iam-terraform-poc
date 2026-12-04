variable "tenant_id" {
  description = "Approved Microsoft Entra tenant ID; supplied by the deployment pipeline."
  type        = string
  nullable    = false
}

provider "azuread" {
  tenant_id = var.tenant_id
}

module "iam" {
  source = "../../modules/azuread-iam"

  group_members                 = local.group_members
  groups                        = local.groups
  service_principals            = local.service_principals
  application_owners            = local.application_owners
  app_role_assignments          = local.app_role_assignments
  application_roles             = local.application_roles
  allow_whole_object_management = local.allow_whole_object_management
}

output "configured_resource_counts" {
  description = "Number of configured instances in each migration category."
  value       = module.iam.configured_resource_counts
}
