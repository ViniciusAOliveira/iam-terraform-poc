variable "group_members" {
  description = "Individual direct group membership relationships, keyed by stable aliases."
  type = map(object({
    group_object_id  = string
    member_object_id = string
  }))
  default = {}

  validation {
    condition = length(distinct([
      for relationship in values(var.group_members) :
      lower("${relationship.group_object_id}/${relationship.member_object_id}")
    ])) == length(var.group_members)
    error_message = "A group membership must not be declared more than once in this root."
  }
}

variable "groups" {
  description = "Whole security groups, including the complete authoritative owner list."
  type = map(object({
    display_name = string
    owners       = set(string)
  }))
  default = {}

  validation {
    condition     = alltrue([for group in values(var.groups) : length(group.owners) > 0])
    error_message = "Every group must have at least one explicitly configured owner."
  }
}

variable "service_principals" {
  description = "Whole service principals, including the complete authoritative owner list."
  type = map(object({
    client_id                    = string
    owners                       = set(string)
    account_enabled              = bool
    app_role_assignment_required = bool
  }))
  default = {}

  validation {
    condition     = alltrue([for principal in values(var.service_principals) : length(principal.owners) > 0])
    error_message = "Every service principal must have at least one explicitly configured owner."
  }

  validation {
    condition = length(distinct([
      for principal in values(var.service_principals) : lower(principal.client_id)
    ])) == length(var.service_principals)
    error_message = "A service principal client ID must not be declared more than once in this root."
  }
}

variable "application_owners" {
  description = "Individual application-registration owner relationships."
  type = map(object({
    application_object_id = string
    owner_object_id       = string
  }))
  default = {}

  validation {
    condition = length(distinct([
      for relationship in values(var.application_owners) :
      lower("${relationship.application_object_id}/${relationship.owner_object_id}")
    ])) == length(var.application_owners)
    error_message = "An application owner relationship must not be declared more than once in this root."
  }
}

variable "app_role_assignments" {
  description = "Individual app-role assignments on resource service principals."
  type = map(object({
    resource_object_id  = string
    principal_object_id = string
    app_role_id         = string
  }))
  default = {}

  validation {
    condition = length(distinct([
      for assignment in values(var.app_role_assignments) :
      lower("${assignment.resource_object_id}/${assignment.principal_object_id}/${assignment.app_role_id}")
    ])) == length(var.app_role_assignments)
    error_message = "An app-role assignment must not be declared more than once in this root."
  }
}

variable "application_roles" {
  description = "Individual application-registration app-role definitions."
  type = map(object({
    application_object_id = string
    role_id               = string
    allowed_member_types  = set(string)
    description           = string
    display_name          = string
    value                 = string
  }))
  default = {}

  validation {
    condition = length(distinct([
      for role in values(var.application_roles) :
      lower("${role.application_object_id}/${role.role_id}")
    ])) == length(var.application_roles)
    error_message = "An application role must not be declared more than once in this root."
  }
}

variable "allow_whole_object_management" {
  description = "Explicitly acknowledge whole-object group and service-principal ownership."
  type        = bool
  default     = false
}
