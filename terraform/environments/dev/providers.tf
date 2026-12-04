terraform {
  required_version = "~> 1.17.2"

  required_providers {
    localiam = {
      source  = "local/localiam"
      version = "0.1.0"
    }
  }
}

variable "simulator_path" {
  type    = string
  default = "../../../legacy/admin/simulator/provider_api.py"
}

provider "localiam" {
  simulator_path              = abspath(var.simulator_path)
  allowed_resource_object_ids = ["30000000-0000-4000-8000-000000000001"]
  allowed_group_object_ids = [
    "20000000-0000-4000-8000-000000000002",
    "20000000-0000-4000-8000-000000000004",
    "20000000-0000-4000-8000-000000000006",
  ]
}
