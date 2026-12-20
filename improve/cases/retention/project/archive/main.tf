module "queue" {
  source = "./modules/queue"
}

output "invoices_url" {
  value = module.queue.url
}
