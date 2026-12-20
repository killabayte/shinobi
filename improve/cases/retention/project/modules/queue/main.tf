locals {
  # Somebody should look at a message that has used half of its time.
  alarm_age = floor(var.retention_seconds / 2)
}

resource "aws_sqs_queue" "this" {
  name                      = var.name
  message_retention_seconds = var.retention_seconds
}

resource "aws_cloudwatch_metric_alarm" "age" {
  alarm_name          = "${var.name}-age"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateAgeOfOldestMessage"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  period              = 300
  statistic           = "Maximum"
  threshold           = local.alarm_age
  dimensions          = { QueueName = aws_sqs_queue.this.name }
}
