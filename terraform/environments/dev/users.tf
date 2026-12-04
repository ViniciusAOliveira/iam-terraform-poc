locals {
  users = {
    jordan = {
      name = "Jordan"
      upn  = "jordan@example.invalid"
    }

    kai = {
      name = "Kai"
      upn  = "kai@example.invalid"
    }

    logan = {
      name = "Logan"
      upn  = "logan@example.invalid"
    }

    morgan = {
      name = "Morgan"
      upn  = "morgan@example.invalid"
    }
  }
}

module "users" {
  source = "../../modules/users"
  users  = local.users
}
