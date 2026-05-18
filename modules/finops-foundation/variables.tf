variable "location" {
  description = "Azure region for FinOps storage resources."
  type        = string
  default     = "westeurope"
}

variable "resource_group_name" {
  description = "Resource group name for the FinOps foundation resources."
  type        = string
}

variable "storage_account_name" {
  description = "Globally unique storage account name for Cost Management exports."
  type        = string
}

variable "export_container_name" {
  description = "Blob container for Azure Cost Management exports."
  type        = string
  default     = "cost-exports"
}

variable "tags" {
  description = "Tags applied to FinOps foundation resources."
  type        = map(string)
  default     = {}
}

variable "cost_exports" {
  description = "Cost Management exports to create. Keys are logical names."
  type = map(object({
    scope              = string
    time_frame         = optional(string, "MonthToDate")
    recurrence_type    = optional(string, "Daily")
    recurrence_period_start = string
    recurrence_period_end   = optional(string)
    export_path        = optional(string, "exports")
  }))
  default = {}
}

variable "budgets" {
  description = "Subscription budget definitions by logical name."
  type = map(object({
    scope        = string
    amount       = number
    time_grain   = optional(string, "Monthly")
    start_date   = string
    end_date     = optional(string)
    contact_emails = optional(list(string), [])
    filters = optional(object({
      tag_name   = string
      tag_values = list(string)
    }))
  }))
  default = {}
}
