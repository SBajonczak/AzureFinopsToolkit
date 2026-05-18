variable "required_tags" {
  description = "Tag names that must exist on resources."
  type        = list(string)
  default     = ["cost_center", "application", "environment", "owner"]
}

variable "policy_assignment_scope" {
  description = "Azure scope for the policy assignment, for example a subscription or management group resource ID."
  type        = string
}

variable "effect" {
  description = "Policy effect for missing tags. Use Audit during rollout, then Deny for mature environments."
  type        = string
  default     = "Audit"

  validation {
    condition     = contains(["Audit", "Deny", "Disabled"], var.effect)
    error_message = "effect must be Audit, Deny, or Disabled."
  }
}
