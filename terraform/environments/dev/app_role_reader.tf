locals {
  reader_assignments = {
    portal_reader_viewers = {
      resource_object_id  = "30000000-0000-4000-8000-000000000001"
      app_role_id         = "70000000-0000-4000-8000-000000000001"
      principal_object_id = "20000000-0000-4000-8000-000000000003"
    }

    portal_reader_dev_readers = {
      resource_object_id  = "30000000-0000-4000-8000-000000000001"
      app_role_id         = "70000000-0000-4000-8000-000000000001"
      principal_object_id = "20000000-0000-4000-8000-000000000006"
    }
  }
}
