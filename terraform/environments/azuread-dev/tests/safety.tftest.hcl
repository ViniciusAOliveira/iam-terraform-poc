mock_provider "azuread" {}

variables {
  tenant_id = "00000000-0000-0000-0000-000000000001"
}

run "empty_root_has_no_managed_resources" {
  command = plan

  assert {
    condition     = alltrue([for count in values(output.configured_resource_counts) : count == 0])
    error_message = "The initial root must not manage any IAM objects or relationships."
  }
}
