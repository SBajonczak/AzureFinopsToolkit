#!/usr/bin/env python3
"""Generate Azure FinOps chargeback reports.

The script intentionally uses only the Python standard library. It is meant to
run in CI jobs, Azure Cloud Shell or a finance workstation without dependency
management drama.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


def money(value: str | Decimal | float | int) -> Decimal:
    return Decimal(str(value or "0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def parse_simple_yaml(path: Path) -> dict:
    """Parse the small mapping YAML used by the toolkit.

    PyYAML is nicer, but requiring it would make the toolkit harder to run in
    locked down environments. This parser supports the repository mapping shape.
    """
    try:
        import yaml  # type: ignore
    except Exception:
        yaml = None
    if yaml:
        with path.open(encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}

    # Fallback: convert the known simple YAML shape into JSON-ish structures.
    # This is deliberately conservative. If a team needs advanced YAML, install PyYAML.
    result: dict = {"cost_centers": {}, "subscription_defaults": {}, "shared_services": {}}
    section = None
    current = None
    nested = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if indent == 0 and line.endswith(":"):
            section = line[:-1]
            current = None
            nested = None
        elif section == "cost_centers" and indent == 2 and line.endswith(":"):
            current = line[:-1]
            result[section][current] = {}
        elif section == "cost_centers" and indent == 4 and current:
            key, value = line.split(":", 1)
            result[section][current][key] = value.strip()
        elif section == "subscription_defaults" and indent == 2:
            key, value = line.split(":", 1)
            result[section][key.strip()] = value.strip()
        elif section == "shared_services" and indent == 2 and line.endswith(":"):
            current = line[:-1]
            result[section][current] = {"allocations": {}}
        elif section == "shared_services" and indent == 4 and current:
            if line.endswith(":"):
                nested = line[:-1]
            else:
                key, value = line.split(":", 1)
                result[section][current][key] = value.strip()
        elif section == "shared_services" and indent == 6 and current and nested == "allocations":
            key, value = line.split(":", 1)
            result[section][current]["allocations"][key.strip()] = float(value.strip())
    return result


def parse_tags(value: str) -> Dict[str, str]:
    if not value:
        return {}
    value = value.strip()
    if value.startswith("{"):
        try:
            data = json.loads(value)
            return {str(k): str(v) for k, v in data.items()}
        except json.JSONDecodeError:
            pass
    tags = {}
    for part in re.split(r"[;|,]", value):
        if "=" in part:
            key, val = part.split("=", 1)
            tags[key.strip()] = val.strip()
        elif ":" in part:
            key, val = part.split(":", 1)
            tags[key.strip().strip('"')] = val.strip().strip('"')
    return tags


def read_csv_files(patterns: Iterable[str]) -> List[dict]:
    rows: List[dict] = []
    for pattern in patterns:
        matches = sorted(glob.glob(pattern)) or [pattern]
        for match in matches:
            with Path(match).open(newline="", encoding="utf-8-sig") as handle:
                rows.extend(csv.DictReader(handle))
    return rows


def first(row: dict, names: Iterable[str], default: str = "") -> str:
    lower = {k.lower(): k for k in row.keys()}
    for name in names:
        key = lower.get(name.lower())
        if key is not None:
            return row.get(key, default) or default
    return default


def allocate_cost_row(row: dict, mapping: dict) -> Tuple[List[dict], List[dict]]:
    tags = parse_tags(first(row, ["Tags", "tags"], ""))
    subscription_id = first(row, ["SubscriptionId", "SubscriptionIdGuid", "subscription_id"]).lower()
    cost = money(first(row, ["CostInBillingCurrency", "Cost", "cost"], "0"))
    native_cost_center = tags.get("cost_center") or tags.get("CostCenter")
    fallback_cost_center = mapping.get("subscription_defaults", {}).get(subscription_id)
    cost_center = native_cost_center or fallback_cost_center
    application = tags.get("application") or first(row, ["ResourceGroup"], "unknown")
    environment = tags.get("environment", "unknown")
    owner = tags.get("owner", "unknown")

    base = {
        "date": first(row, ["Date", "UsageDate", "date"]),
        "subscription_id": subscription_id,
        "resource_group": first(row, ["ResourceGroup", "ResourceGroupName"], ""),
        "resource_id": first(row, ["ResourceId", "InstanceId"], ""),
        "service_name": first(row, ["ServiceName", "ConsumedService", "MeterCategory"], ""),
        "publisher_type": first(row, ["PublisherType"], "Azure"),
        "application": application,
        "environment": environment,
        "owner": owner,
        "source": "azure-export",
        "original_cost_center": native_cost_center or "",
        "allocation_rule": "direct" if native_cost_center else "subscription-default",
    }

    unallocated: List[dict] = []
    if not cost_center:
        unallocated.append({**base, "amount": str(cost), "reason": "missing cost_center tag and subscription default"})
        return [], unallocated

    shared = mapping.get("shared_services", {}).get(cost_center)
    if shared:
        allocated = []
        for target, ratio in shared.get("allocations", {}).items():
            allocated.append({
                **base,
                "cost_center": target,
                "allocated_amount": str(money(cost * Decimal(str(ratio)))),
                "source_amount": str(cost),
                "allocation_rule": f"shared:{cost_center}:{ratio}",
            })
        return allocated, []

    return [{**base, "cost_center": cost_center, "allocated_amount": str(cost), "source_amount": str(cost)}], []


def invoice_rows(rows: Iterable[dict]) -> List[dict]:
    out = []
    for row in rows:
        out.append({
            "date": first(row, ["InvoiceDate", "Date"], ""),
            "subscription_id": first(row, ["SubscriptionId"], "").lower(),
            "resource_group": "",
            "resource_id": "",
            "service_name": first(row, ["Description"], "invoice adjustment"),
            "publisher_type": "Invoice",
            "application": first(row, ["Application"], "invoice-adjustment"),
            "environment": "invoice",
            "owner": "finance",
            "source": "reseller-invoice",
            "original_cost_center": first(row, ["CostCenter"], ""),
            "cost_center": first(row, ["CostCenter"], "UNALLOCATED"),
            "allocated_amount": str(money(first(row, ["Amount"], "0"))),
            "source_amount": str(money(first(row, ["Amount"], "0"))),
            "allocation_rule": "invoice-direct",
        })
    return out


def write_csv(path: Path, rows: List[dict], fieldnames: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Azure FinOps chargeback reports.")
    parser.add_argument("--cost-export", nargs="+", required=True, help="Azure Cost Management export CSV files or glob patterns.")
    parser.add_argument("--invoice", nargs="*", default=[], help="Reseller/third-party invoice CSV files or glob patterns.")
    parser.add_argument("--mapping", required=True, help="Cost-center mapping YAML.")
    parser.add_argument("--output-dir", required=True, help="Directory for generated CSV reports.")
    args = parser.parse_args()

    mapping = parse_simple_yaml(Path(args.mapping))
    detailed: List[dict] = []
    unallocated: List[dict] = []

    for row in read_csv_files(args.cost_export):
        allocated, missing = allocate_cost_row(row, mapping)
        detailed.extend(allocated)
        unallocated.extend(missing)

    invoices = invoice_rows(read_csv_files(args.invoice)) if args.invoice else []
    detailed_with_invoices = detailed + invoices

    summary_map = defaultdict(Decimal)
    for row in detailed_with_invoices:
        key = (row["cost_center"], row["application"], row["environment"], row["source"])
        summary_map[key] += money(row["allocated_amount"])
    summary = [
        {"cost_center": k[0], "application": k[1], "environment": k[2], "source": k[3], "amount": str(v)}
        for k, v in sorted(summary_map.items())
    ]

    azure_by_subscription = defaultdict(Decimal)
    invoice_by_subscription = defaultdict(Decimal)
    for row in detailed:
        azure_by_subscription[row["subscription_id"]] += money(row["allocated_amount"])
    for row in invoices:
        invoice_by_subscription[row["subscription_id"]] += money(row["allocated_amount"])
    subscriptions = sorted(set(azure_by_subscription) | set(invoice_by_subscription))
    variance = []
    for subscription in subscriptions:
        azure_amount = money(azure_by_subscription[subscription])
        invoice_amount = money(invoice_by_subscription[subscription])
        variance.append({
            "subscription_id": subscription,
            "azure_export_amount": str(azure_amount),
            "invoice_amount": str(invoice_amount),
            "variance": str(money(invoice_amount - azure_amount)),
        })

    fields = [
        "date", "subscription_id", "cost_center", "application", "environment", "owner",
        "resource_group", "resource_id", "service_name", "publisher_type", "source",
        "source_amount", "allocated_amount", "original_cost_center", "allocation_rule",
    ]
    output = Path(args.output_dir)
    write_csv(output / "chargeback-detailed.csv", detailed_with_invoices, fields)
    write_csv(output / "chargeback-summary.csv", summary, ["cost_center", "application", "environment", "source", "amount"])
    write_csv(output / "variance-report.csv", variance, ["subscription_id", "azure_export_amount", "invoice_amount", "variance"])
    write_csv(output / "unallocated-costs.csv", unallocated, [
        "date", "subscription_id", "resource_group", "resource_id", "service_name", "application", "environment", "owner", "amount", "reason"
    ])

    print(f"Wrote {len(detailed_with_invoices)} detailed rows to {output}")
    print(f"Unallocated Azure rows: {len(unallocated)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
