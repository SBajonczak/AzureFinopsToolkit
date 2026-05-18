# Cost allocation model

The toolkit supports four cost classes.

## 1. Direct Azure resource cost

A usage row with a valid `cost_center` tag is charged directly to that cost center.

```mermaid
flowchart LR
    Resource[Tagged resource] --> Export[Cost export row]
    Export --> Report[Report generator]
    Report --> CC[Cost center]
```

## 2. Subscription fallback

If a resource tag is missing, the toolkit can map the subscription to a default cost center. This is useful for subscriptions that exist for one business unit.

```yaml
subscription_defaults:
  00000000-0000-0000-0000-000000000001: CC1001
```

## 3. Shared service allocation

Shared services can be distributed by percentage. The script records the original amount and the allocated amount so finance can audit the split.

## 4. Reseller and third-party invoices

Indirect CSP or reseller invoices often do not match the Azure cost export one-to-one. The toolkit imports invoice rows and produces a variance report:

```text
variance = reseller_invoice_amount - azure_export_amount
```

You can use that variance to allocate reseller fees, marketplace charges or manual adjustments.

## Required report outputs

| Report | Purpose |
| --- | --- |
| `chargeback-detailed.csv` | row-level allocation for finance review |
| `chargeback-summary.csv` | monthly total by cost center/application/environment |
| `variance-report.csv` | comparison between Azure export and invoice rows |
| `unallocated-costs.csv` | missing tag or missing mapping backlog |
