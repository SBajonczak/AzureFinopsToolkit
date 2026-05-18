module "required_tag_policy" {
  source = "../../modules/tag-policy"

  policy_assignment_scope = var.policy_assignment_scope
  required_tags           = ["cost_center", "application", "environment", "owner"]
  effect                  = "Audit"
}

module "finops_foundation" {
  source = "../../modules/finops-foundation"

  location             = var.location
  resource_group_name  = var.resource_group_name
  storage_account_name = var.storage_account_name
  cost_exports         = var.cost_exports
  budgets              = var.budgets

  tags = {
    cost_center = "FINOPS"
    application = "azure-finops-toolkit"
    environment = "prod"
    owner       = "platform-team"
  }
}
