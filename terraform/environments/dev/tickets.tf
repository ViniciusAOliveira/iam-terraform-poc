variable "ticket_users" {
  type = map(object({
    name = string
    upn  = string
  }))
  default = {}
}

variable "ticket_group_memberships" {
  type = map(object({
    group_object_id = string
    user_key        = string
  }))
  default = {}
}
