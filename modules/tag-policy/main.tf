terraform {
  required_version = ">= 1.6.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 3.100.0"
    }
  }
}

resource "azurerm_policy_definition" "required_tag" {
  for_each = toset(var.required_tags)

  name         = "finops-require-tag-${each.key}"
  policy_type  = "Custom"
  mode         = "Indexed"
  display_name = "FinOps: require ${each.key} tag"
  description  = "Audits or denies resources that do not carry the ${each.key} tag used by FinOps chargeback reporting."

  parameters = jsonencode({
    effect = {
      type          = "String"
      defaultValue  = var.effect
      allowedValues = ["Audit", "Deny", "Disabled"]
    }
  })

  policy_rule = jsonencode({
    if = {
      field  = "tags['${each.key}']"
      exists = "false"
    }
    then = {
      effect = "[parameters('effect')]"
    }
  })
}

resource "azurerm_policy_set_definition" "finops_required_tags" {
  name         = "finops-required-tags"
  policy_type  = "Custom"
  display_name = "FinOps required tags"
  description  = "Required tags for cost allocation and ownership reporting."

  dynamic "policy_definition_reference" {
    for_each = azurerm_policy_definition.required_tag
    content {
      policy_definition_id = policy_definition_reference.value.id
      parameter_values = jsonencode({
        effect = {
          value = var.effect
        }
      })
    }
  }
}

resource "azurerm_policy_assignment" "finops_required_tags" {
  name                 = "finops-required-tags"
  scope                = var.policy_assignment_scope
  policy_definition_id = azurerm_policy_set_definition.finops_required_tags.id
  display_name         = "FinOps required tags"
  description          = "Enforces the metadata required for Azure FinOps chargeback reports."

  parameters = jsonencode({})
}
