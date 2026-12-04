mock_provider "azuread" {}

run "whole_group_requires_explicit_approval" {
  command = plan

  variables {
    groups = {
      example = {
        display_name = "example"
        owners       = ["00000000-0000-0000-0000-000000000001"]
      }
    }
  }

  expect_failures = [azuread_group_without_members.group["example"]]
}

run "whole_service_principal_requires_explicit_approval" {
  command = plan

  variables {
    service_principals = {
      example = {
        client_id                    = "00000000-0000-0000-0000-000000000002"
        owners                       = ["00000000-0000-0000-0000-000000000001"]
        account_enabled              = true
        app_role_assignment_required = true
      }
    }
  }

  expect_failures = [azuread_service_principal.service_principal["example"]]
}

run "duplicate_memberships_are_rejected" {
  command = plan

  variables {
    group_members = {
      first = {
        group_object_id  = "00000000-0000-0000-0000-000000000001"
        member_object_id = "00000000-0000-0000-0000-000000000002"
      }
      second = {
        group_object_id  = "00000000-0000-0000-0000-000000000001"
        member_object_id = "00000000-0000-0000-0000-000000000002"
      }
    }
  }

  expect_failures = [var.group_members]
}

run "duplicate_service_principals_are_rejected" {
  command = plan

  variables {
    service_principals = {
      first = {
        client_id                    = "00000000-0000-0000-0000-000000000003"
        owners                       = ["00000000-0000-0000-0000-000000000001"]
        account_enabled              = true
        app_role_assignment_required = true
      }
      second = {
        client_id                    = "00000000-0000-0000-0000-000000000003"
        owners                       = ["00000000-0000-0000-0000-000000000002"]
        account_enabled              = true
        app_role_assignment_required = true
      }
    }
  }

  expect_failures = [var.service_principals]
}

run "multiple_groups_and_members_are_independent" {
  command = plan

  variables {
    group_members = {
      reader_emery = {
        group_object_id  = "20000000-0000-4000-8000-000000000006"
        member_object_id = "10000000-0000-4000-8000-000000000005"
      }
      reader_finley = {
        group_object_id  = "20000000-0000-4000-8000-000000000006"
        member_object_id = "10000000-0000-4000-8000-000000000006"
      }
      developers_emery = {
        group_object_id  = "20000000-0000-4000-8000-000000000002"
        member_object_id = "10000000-0000-4000-8000-000000000005"
      }
    }
  }

  assert {
    condition     = output.configured_resource_counts.group_members == 3 && output.configured_resource_counts.groups == 0
    error_message = "Expected three independent memberships and no whole-group resources."
  }
}

run "each_relationship_type_can_be_configured" {
  command = plan

  variables {
    allow_whole_object_management = true
    group_members = {
      example = {
        group_object_id  = "00000000-0000-0000-0000-000000000001"
        member_object_id = "00000000-0000-0000-0000-000000000002"
      }
    }
    groups = {
      example = {
        display_name = "example"
        owners       = ["00000000-0000-0000-0000-000000000002"]
      }
    }
    service_principals = {
      example = {
        client_id                    = "00000000-0000-0000-0000-000000000003"
        owners                       = ["00000000-0000-0000-0000-000000000002"]
        account_enabled              = true
        app_role_assignment_required = true
      }
    }
    application_owners = {
      example = {
        application_object_id = "00000000-0000-0000-0000-000000000004"
        owner_object_id       = "00000000-0000-0000-0000-000000000002"
      }
    }
    app_role_assignments = {
      example = {
        resource_object_id  = "00000000-0000-0000-0000-000000000005"
        principal_object_id = "00000000-0000-0000-0000-000000000002"
        app_role_id         = "00000000-0000-0000-0000-000000000006"
      }
    }
    application_roles = {
      example = {
        application_object_id = "00000000-0000-0000-0000-000000000004"
        role_id               = "00000000-0000-0000-0000-000000000006"
        allowed_member_types  = ["User"]
        description           = "Example role"
        display_name          = "Example"
        value                 = "example"
      }
    }
  }

  assert {
    condition     = alltrue([for count in values(output.configured_resource_counts) : count == 1])
    error_message = "Each supplied relationship category must produce one configured instance."
  }
}
