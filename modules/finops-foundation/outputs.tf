output "resource_group_name" {
  value       = azurerm_resource_group.finops.name
  description = "Resource group containing FinOps foundation resources."
}

output "storage_account_name" {
  value       = azurerm_storage_account.exports.name
  description = "Storage account receiving Cost Management exports."
}

output "export_container_name" {
  value       = azurerm_storage_container.exports.name
  description = "Blob container receiving Cost Management exports."
}

output "subscription_export_ids" {
  value       = { for k, v in azurerm_cost_management_export_subscription.exports : k => v.id }
  description = "Created subscription Cost Management export IDs."
}

output "budget_ids" {
  value       = { for k, v in azurerm_consumption_budget_subscription.budgets : k => v.id }
  description = "Created budget IDs."
}
