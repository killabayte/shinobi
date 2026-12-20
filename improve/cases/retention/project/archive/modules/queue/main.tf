variable "retention_seconds" {
  type    = number
  default = 345600
}

resource "aws_sqs_queue" "this" {
  name                      = "invoices"
  message_retention_seconds = var.retention_seconds
}

output "url" {
  value = aws_sqs_queue.this.url
}
