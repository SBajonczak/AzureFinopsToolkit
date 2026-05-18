# Landing zones and FinOps

A landing zone is the point where platform engineering and finance meet. If every workload lands in a random subscription, cost reporting becomes archaeology. You can still export data, but you will spend the month guessing who owns what.

## Recommended hierarchy

```mermaid
flowchart TB
    Root[Tenant root group]
    Root --> Platform[Platform]
    Root --> LandingZones[Landing zones]
    Root --> Sandbox[Sandbox]
    Platform --> Mgmt[Management subscription]
    Platform --> Conn[Connectivity subscription]
    Platform --> Identity[Identity subscription]
    LandingZones --> Corp[Corp workloads]
    LandingZones --> Online[Online workloads]
    Corp --> AppProd[Application prod subscription]
    Corp --> AppNonProd[Application nonprod subscription]
```

## FinOps boundaries

Use subscription boundaries when one of these is true:

- a workload has a clear owner and budget
- production and non-production need separate controls
- compliance requirements differ
- the workload needs separate policy or RBAC
- the cost center needs direct chargeback

Use tags when you need dimensions inside a boundary:

- application or component
- environment
- owner or product team
- cost center
- data classification

Do not rely only on tags for hard isolation. Tags are metadata; subscriptions and management groups are control planes.

## Shared services

Shared services are where most chargeback models get messy. Connectivity, monitoring, identity and backup costs rarely belong to one consumer. Treat them as shared pools and allocate them using rules:

```yaml
shared_services:
  connectivity:
    allocation_method: percentage
    allocations:
      CC1001: 0.45
      CC1002: 0.35
      CC2001: 0.20
```

The report generator supports direct cost-center ownership and allocation rules. Start simple, then add better drivers later, for example user count, transaction volume or resource consumption.

## Minimum tag set

| Tag | Required | Example | Why it matters |
| --- | --- | --- | --- |
| `cost_center` | yes | `CC1001` | finance owner |
| `application` | yes | `payments-api` | system owner |
| `environment` | yes | `prod` | prod/nonprod split |
| `owner` | yes | `team-platform` | accountable team |

## Operational advice

Apply policies at management group or subscription scope. Deny policies are tempting, but start with audit/modify where legacy resources exist. Once teams understand the model, move critical tags to deny for new resources.
