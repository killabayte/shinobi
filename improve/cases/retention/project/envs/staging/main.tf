module "orders" {
  source            = "../../modules/queue"
  name              = "orders-staging"
  retention_seconds = var.retention_seconds
}

check "alarm_rings_the_same_day" {
  assert {
    condition     = module.orders.alarm_after <= 86400
    error_message = "In staging a stuck message should ring within a day."
  }
}
