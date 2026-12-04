terraform {
  required_providers {
    localiam = {
      source = "local/localiam"
    }
  }
}

variable "users" {
  type = map(object({
    name = string
    upn  = string
  }))
}
