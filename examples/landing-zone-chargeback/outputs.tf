output "export_storage_account" {
  value = module.finops_foundation.storage_account_name
}

output "export_container" {
  value = module.finops_foundation.export_container_name
}

output "policy_assignment_id" {
  value = module.required_tag_policy.policy_assignment_id
}
