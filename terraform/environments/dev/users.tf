resource "localiam_user" "jordan" {
  name = "Jordan"
  upn  = "jordan@example.invalid"
}

resource "localiam_group_membership" "jordan_dev_app_users" {
  group_object_id = "20000000-0000-4000-8000-000000000004"
  user_object_id  = localiam_user.jordan.id
}
