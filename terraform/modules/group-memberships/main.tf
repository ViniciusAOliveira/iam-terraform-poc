resource "localiam_group_membership" "this" {
  for_each = var.memberships

  group_object_id = each.value.group_object_id
  user_object_id  = var.user_ids[each.value.user_key]
}
