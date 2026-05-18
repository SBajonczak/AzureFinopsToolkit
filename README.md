# Azure FinOps Toolkit

Azure FinOps Toolkit is a practical starter kit for Azure cost allocation, chargeback/showback and reseller invoice reconciliation.

It combines:

- Terraform modules for FinOps foundation resources
- Azure tagging and policy guardrails
- Cost Management exports into a storage account
- budget and anomaly-friendly baseline configuration
- a small Python report generator that joins Azure cost exports, cost-center mappings and external/reseller invoice rows
- examples for landing zone aligned subscription structures

The opinionated part: do not try to solve chargeback with a spreadsheet at the end of the month. Build a cost allocation model into your landing zone, enforce the tags that matter, export raw cost data, then make every manual correction explicit and reviewable.

## Architecture

```mermaid
flowchart LR
    A[Azure subscriptions<br/>landing zones] --> B[Required tags<br/>cost_center, application, environment, owner]
    A --> C[Azure Cost Management<br/>scheduled exports]
    B --> C
    C --> D[(Storage account<br/>FinOps export container)]
    E[Indirect reseller<br/>or third party invoices] --> F[Invoice CSV]
    G[Cost allocation rules<br/>YAML] --> H[Report generator]
    D --> H
    F --> H
    H --> I[Chargeback CSV]
    H --> J[Cost-center summary]
    H --> K[Variance report]
```

## Repository layout

```text
.
├── examples/
│   ├── landing-zone-chargeback/   # runnable Terraform example
│   ├── mappings/                  # cost-center mapping and invoice samples
│   └── reports/                   # generated report examples
├── modules/
│   ├── finops-foundation/         # storage, exports, policy assignments, budgets
│   └── tag-policy/                # reusable required-tag policy initiative
├── scripts/
│   └── generate_chargeback_report.py
└── docs/
    ├── landing-zones.md
    └── cost-allocation-model.md
```

## What the toolkit provisions

The Terraform example deploys or configures:

1. A storage account and container for Cost Management export files.
2. Cost Management exports per subscription.
3. Required tag policies for the dimensions used in reporting.
4. Optional budgets per cost center.
5. Managed identity friendly storage access patterns.

The reporting script then turns exported usage into chargeback reports.

## Cost allocation model

The default model uses these dimensions:

| Dimension | Source | Purpose |
| --- | --- | --- |
| `cost_center` | required Azure tag or mapping fallback | recipient of internal chargeback |
| `application` | required Azure tag | system or product owning the resource |
| `environment` | required Azure tag | prod/dev/test split |
| `owner` | required Azure tag | accountable team or person |
| `subscription_id` | Azure export | landing zone and account boundary |
| `publisher_type` | Azure export | Azure, Marketplace, reservation, savings plan |
| `invoice_source` | reseller invoice import | Azure native vs. third-party adjustments |

If a tag is missing, the script can use `examples/mappings/cost-centers.yaml` as a fallback. Missing mappings are reported explicitly instead of being silently grouped into a fake bucket.

## Quick start

### 1. Configure Terraform

```bash
cd examples/landing-zone-chargeback
cp terraform.tfvars.example terraform.tfvars
# edit tenant_id, billing/export scope and subscriptions
terraform init
terraform plan
```

### 2. Run the report locally

Use the sample data first:

```bash
python3 scripts/generate_chargeback_report.py \
  --cost-export examples/mappings/sample-azure-cost-export.csv \
  --invoice examples/mappings/sample-reseller-invoice.csv \
  --mapping examples/mappings/cost-centers.yaml \
  --output-dir examples/reports
```

Expected output:

- `chargeback-detailed.csv`
- `chargeback-summary.csv`
- `variance-report.csv`
- `unallocated-costs.csv`

### 3. Replace sample input with Azure exports

Cost Management exports usually land as CSV files in a dated folder inside the configured storage container. Download or mount them in CI, then pass one or multiple files:

```bash
python3 scripts/generate_chargeback_report.py \
  --cost-export ./exports/2026-05/*.csv \
  --invoice ./invoices/reseller-may.csv \
  --mapping ./mappings/cost-centers.yaml \
  --output-dir ./reports/2026-05
```

## Landing zone note

Landing zones matter because subscriptions are not just billing containers. They are governance, policy and blast-radius boundaries. A clean chargeback model usually starts with subscription placement:

```mermaid
flowchart TB
    P[Platform management group] --> C[Connectivity subscription]
    P --> I[Identity subscription]
    L[Landing zones management group] --> A[App A prod subscription]
    L --> B[App A nonprod subscription]
    L --> D[Shared services subscription]
    A --> A1[Tags + export + budget]
    B --> B1[Tags + export + budget]
    D --> D1[Allocation rules for shared cost]
```

See `docs/landing-zones.md` for the full explanation.

## Reporting flow

```mermaid
sequenceDiagram
    participant Azure as Azure Cost Management
    participant Storage as Export Storage
    participant Invoice as Reseller Invoice
    participant Rules as Mapping YAML
    participant Report as Report Generator
    Azure->>Storage: Scheduled cost export CSV
    Invoice->>Report: Provider invoice lines
    Rules->>Report: Cost center and allocation rules
    Storage->>Report: Usage rows
    Report->>Report: Normalize, enrich, allocate
    Report->>Report: Compare Azure cost vs invoice cost
    Report-->>Finance: Chargeback summary CSV
    Report-->>Ops: Unallocated and variance CSV
```

## Design principles

- Tags are contracts, not decoration.
- Subscription structure should match ownership and cost accountability.
- Shared services need explicit allocation rules.
- Third-party invoice deltas must be visible, not hidden in manual journal entries.
- Reports should fail loudly when ownership data is missing.

## License

MIT
