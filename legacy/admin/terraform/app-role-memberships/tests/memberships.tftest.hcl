mock_provider "azuread" {}

run "desired_assignments" {
  command = apply

  assert {
    condition = toset([
      for assignment in azuread_app_role_assignment.membership :
      "${assignment.resource_object_id}:${assignment.app_role_id}:${assignment.principal_object_id}"
      ]) == toset([
      "30000000-0000-4000-8000-000000000001:70000000-0000-4000-8000-000000000001:20000000-0000-4000-8000-000000000003",
      "30000000-0000-4000-8000-000000000001:70000000-0000-4000-8000-000000000001:20000000-0000-4000-8000-000000000004",
      "30000000-0000-4000-8000-000000000001:70000000-0000-4000-8000-000000000002:20000000-0000-4000-8000-000000000002",
      "30000000-0000-4000-8000-000000000001:70000000-0000-4000-8000-000000000002:10000000-0000-4000-8000-000000000003",
      "30000000-0000-4000-8000-000000000001:70000000-0000-4000-8000-000000000003:20000000-0000-4000-8000-000000000001",
      "30000000-0000-4000-8000-000000000002:70000000-0000-4000-8000-000000000011:20000000-0000-4000-8000-000000000003",
      "30000000-0000-4000-8000-000000000002:70000000-0000-4000-8000-000000000011:20000000-0000-4000-8000-000000000005",
      "30000000-0000-4000-8000-000000000002:70000000-0000-4000-8000-000000000013:20000000-0000-4000-8000-000000000001",
    ])
    error_message = "The assignments must match the Bash scenario, including an empty production editor role."
  }
}

run "empty_membership_removes_managed_assignments" {
  command = plan

  variables {
    memberships = {
      dev_portal = {
        "portal.reader" = []
      }
    }
  }

  assert {
    condition     = length(azuread_app_role_assignment.membership) == 0
    error_message = "An empty membership must leave no managed assignments in the desired plan."
  }
}

run "reject_unknown_empty_role" {
  command = plan

  variables {
    memberships = {
      dev_portal = {
        "portal.unknown" = []
      }
    }
  }

  expect_failures = [var.memberships]
}

run "reject_unknown_populated_role" {
  command = plan

  variables {
    memberships = {
      dev_portal = {
        "portal.unknown" = ["10000000-0000-4000-8000-000000000003"]
      }
    }
  }

  expect_failures = [var.memberships]
}

run "reject_unknown_principal" {
  command = plan

  variables {
    memberships = {
      dev_portal = {
        "portal.reader" = ["10000000-0000-4000-8000-000000000099"]
      }
    }
  }

  expect_failures = [var.memberships]
}
