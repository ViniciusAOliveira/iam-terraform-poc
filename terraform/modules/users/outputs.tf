output "user_ids" {
  value = {
    for key, user in localiam_user.this : key => user.id
  }
}
