output "url" {
  value = aws_sqs_queue.this.url
}

output "alarm_after" {
  description = "Age in seconds at which the alarm rings."
  value       = aws_cloudwatch_metric_alarm.age.threshold
}
