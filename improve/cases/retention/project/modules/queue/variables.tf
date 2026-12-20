variable "name" {
  type = string
}

variable "retention_seconds" {
  description = "How long a message waits for a consumer."
  type        = number
  default     = 345600
}
