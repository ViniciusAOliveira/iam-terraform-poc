resource "localiam_user" "jordan" {
  name = "Jordan"
  upn  = "jordan@example.invalid"
}

resource "localiam_user" "kai" {
  name = "Kai"
  upn  = "kai@example.invalid"
}

resource "localiam_user" "logan" {
  name = "Logan"
  upn  = "logan@example.invalid"
}

resource "localiam_user" "morgan" {
  name = "Morgan"
  upn  = "morgan@example.invalid"
}

resource "localiam_group_membership" "jordan_dev_app_users" {
  group_object_id = "20000000-0000-4000-8000-000000000004"
  user_object_id  = localiam_user.jordan.id
}

resource "localiam_group_membership" "kai_dev_app_users" {
  group_object_id = "20000000-0000-4000-8000-000000000004"
  user_object_id  = localiam_user.kai.id
}

resource "localiam_group_membership" "kai_dev_readers" {
  group_object_id = "20000000-0000-4000-8000-000000000006"
  user_object_id  = localiam_user.kai.id
}

resource "localiam_group_membership" "logan_developers" {
  group_object_id = "20000000-0000-4000-8000-000000000002"
  user_object_id  = localiam_user.logan.id
}

resource "localiam_group_membership" "morgan_developers" {
  group_object_id = "20000000-0000-4000-8000-000000000002"
  user_object_id  = localiam_user.morgan.id
}

resource "localiam_group_membership" "morgan_dev_readers" {
  group_object_id = "20000000-0000-4000-8000-000000000006"
  user_object_id  = localiam_user.morgan.id
}
