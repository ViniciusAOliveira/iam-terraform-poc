terraform {
  required_providers {
    localiam = {
      source = "local/localiam"
    }
  }
}

variable "memberships" {
  type = map(object({
    group_object_id = string
    user_key        = string
  }))
}

variable "user_ids" {
  type = map(string)
}
