# No cloud account needed: terraform_data is built in, so CI can plan and apply it for free.
terraform {
  required_version = ">= 1.6"
}

variable "environment" {
  description = "Name of the environment"
  type        = string
  default     = "ci"
}

resource "terraform_data" "release" {
  input = {
    environment = var.environment
  }
}

output "release_id" {
  description = "ID of the release marker"
  value       = terraform_data.release.id
}
