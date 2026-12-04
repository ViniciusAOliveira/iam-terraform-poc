moved {
  from = localiam_user.jordan
  to   = module.users.localiam_user.this["jordan"]
}

moved {
  from = localiam_user.kai
  to   = module.users.localiam_user.this["kai"]
}

moved {
  from = localiam_user.logan
  to   = module.users.localiam_user.this["logan"]
}

moved {
  from = localiam_user.morgan
  to   = module.users.localiam_user.this["morgan"]
}

moved {
  from = localiam_group_membership.jordan_dev_app_users
  to   = module.group_memberships.localiam_group_membership.this["jordan_dev_app_users"]
}

moved {
  from = localiam_group_membership.kai_dev_app_users
  to   = module.group_memberships.localiam_group_membership.this["kai_dev_app_users"]
}

moved {
  from = localiam_group_membership.kai_dev_readers
  to   = module.group_memberships.localiam_group_membership.this["kai_dev_readers"]
}

moved {
  from = localiam_group_membership.logan_developers
  to   = module.group_memberships.localiam_group_membership.this["logan_developers"]
}

moved {
  from = localiam_group_membership.morgan_developers
  to   = module.group_memberships.localiam_group_membership.this["morgan_developers"]
}

moved {
  from = localiam_group_membership.morgan_dev_readers
  to   = module.group_memberships.localiam_group_membership.this["morgan_dev_readers"]
}
