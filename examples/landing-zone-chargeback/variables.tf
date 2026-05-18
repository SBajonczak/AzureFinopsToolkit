variable "location" {
  type    = string
  default = "westeurope"
}

variable "resource_group_name" {
  type    = string
  default = "rg-finops-toolkit"
}

variable "storage_account_name" {
  type        = string
  description = "Globally unique storage account name, lowercase letters and numbers only."
}

variable "policy_assignment_scope" {
  type        = string
  description = "Scope for tag policies, for example /subscriptions/<id> or /providers/Microsoft.Management/managementGroups/<name>."
}

variable "cost_exports" {
  type = map(object({
    scope                   = string
    time_frame              = optional(string, "MonthToDate")
    recurrence_type         = optional(string, "Daily")
    recurrence_period_start = string
    recurrence_period_end   = optional(string)
    export_path             = optional(string, "exports")
  }))
}

variable "budgets" {
  type = map(object({
    scope          = string
    amount         = number
    time_grain     = optional(string, "Monthly")
    start_date     = string
    end_date       = optional(string)
    contact_emails = optional(list(string), [])
    filters = optional(object({
      tag_name   = string
      tag_values = list(string)
    }))
  }))
  default = {}
}
