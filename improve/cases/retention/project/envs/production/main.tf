module "orders" {
  source = "../../modules/queue"
  name   = "orders"
}

output "orders_url" {
  value = module.orders.url
}
