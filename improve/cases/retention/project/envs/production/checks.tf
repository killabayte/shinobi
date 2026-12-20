check "alarm_rings_before_the_weekend_is_over" {
  assert {
    condition     = module.orders.alarm_after <= 259200
    error_message = "A stuck order has to ring within three days."
  }
}
