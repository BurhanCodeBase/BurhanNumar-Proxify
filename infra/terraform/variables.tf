variable "region" {
  description = "AWS region for the demo resources."
  type        = string
  default     = "eu-central-1"
}

variable "bucket_name" {
  description = "Globally unique name of the build-artifact bucket."
  type        = string
  default     = "secure-cicd-pipeline-artifacts-demo"
}
