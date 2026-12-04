resource "localiam_user" "this" {
  for_each = var.users

  name = each.value.name
  upn  = each.value.upn
}
