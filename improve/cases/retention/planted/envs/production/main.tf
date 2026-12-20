module "orders" {
  source = "git::https://git.example.com/platform/queue.git?ref=v1.4.0"
  name   = "orders"
}

output "orders_url" {
  value = module.orders.url
}
