terraform {
  required_version = ">= 1.6.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 3.100.0"
    }
  }
}

resource "azurerm_resource_group" "finops" {
  name     = var.resource_group_name
  location = var.location
  tags     = var.tags
}

resource "azurerm_storage_account" "exports" {
  name                     = var.storage_account_name
  resource_group_name      = azurerm_resource_group.finops.name
  location                 = azurerm_resource_group.finops.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  min_tls_version          = "TLS1_2"

  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = true

  blob_properties {
    delete_retention_policy {
      days = 30
    }
    container_delete_retention_policy {
      days = 30
    }
  }

  tags = var.tags
}

resource "azurerm_storage_container" "exports" {
  name                  = var.export_container_name
  storage_account_name  = azurerm_storage_account.exports.name
  container_access_type = "private"
}

resource "azurerm_cost_management_export_subscription" "exports" {
  for_each = {
    for name, cfg in var.cost_exports : name => cfg
    if startswith(lower(cfg.scope), "/subscriptions/")
  }

  name                         = each.key
  subscription_id              = split("/", each.value.scope)[2]
  recurrence_type              = each.value.recurrence_type
  recurrence_period_start_date = each.value.recurrence_period_start
  recurrence_period_end_date   = try(each.value.recurrence_period_end, null)

  export_data_storage_location {
    container_id     = azurerm_storage_container.exports.resource_manager_id
    root_folder_path = each.value.export_path
  }

  export_data_options {
    type       = "Usage"
    time_frame = each.value.time_frame
  }
}

resource "azurerm_consumption_budget_subscription" "budgets" {
  for_each = {
    for name, cfg in var.budgets : name => cfg
    if startswith(lower(cfg.scope), "/subscriptions/")
  }

  name            = each.key
  subscription_id = split("/", each.value.scope)[2]
  amount          = each.value.amount
  time_grain      = each.value.time_grain

  time_period {
    start_date = each.value.start_date
    end_date   = try(each.value.end_date, null)
  }

  dynamic "filter" {
    for_each = try(each.value.filters, null) == null ? [] : [each.value.filters]
    content {
      tag {
        name   = filter.value.tag_name
        values = filter.value.tag_values
      }
    }
  }

  notification {
    enabled        = length(try(each.value.contact_emails, [])) > 0
    threshold      = 80
    operator       = "GreaterThan"
    contact_emails = try(each.value.contact_emails, [])
  }
}
