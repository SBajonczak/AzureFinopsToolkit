output "policy_set_definition_id" {
  description = "ID of the required tags policy initiative."
  value       = azurerm_policy_set_definition.finops_required_tags.id
}

output "policy_assignment_id" {
  description = "ID of the policy assignment."
  value       = azurerm_policy_assignment.finops_required_tags.id
}
