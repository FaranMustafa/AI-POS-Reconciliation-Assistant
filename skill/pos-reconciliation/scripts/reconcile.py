#!/usr/bin/env python3
"""Reconcile retail POS closes against deposits, online orders, fuel, lottery and bills.

Standard library only. Usage:

    python3 reconcile.py --auto pos.csv bank.csv fuel.csv --out-dir ./recon-out
    python3 reconcile.py --pos pos.csv --bank bank.csv --format json

Each input is a CSV (or TSV) whose headers match the schema in
references/schemas.md. Exit codes: 0 = no issues, 1 = issues found,
2 = bad input (missing file, missing columns, unparseable value).
"""

import argparse
import csv
import io
import json
import os
import sys
from decimal import InvalidOperation

_HERE = os.path.dirname(os.path.abspath(__file__))
# Bundled copy (built by skill/build.sh) wins; otherwise use the repo's package.
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..", "..", "..")))
sys.path.insert(0, _HERE)

from reconciliation.engine import run_reconciliation  # noqa: E402
from reconciliation.exports import (  # noqa: E402
    issues_to_accounting_adjustment_csv,
    issues_to_csv,
)
from reconciliation.importers import (  # noqa: E402
    parse_card_bank_report,
    parse_expense_report,
    parse_fuel_invoice_report,
    parse_lottery_settlement_report,
    parse_pos_daily_report,
    parse_woocommerce_orders,
)

# source key -> (parser, required headers, optional headers)
SOURCES = {
    "pos": (
        parse_pos_daily_report,
        ["Business Date", "Close ID"],
        ["Cash Sales", "Card Sales", "Fuel Sales", "Lottery Net", "Online Sales", "Suspended Sales"],
    ),
    "bank": (parse_card_bank_report, ["Posted Date", "Deposit Ref", "Description", "Amount"], []),
    "woocommerce": (parse_woocommerce_orders, ["Order ID", "Date", "Status", "Total", "Payment Method"], []),
    "fuel": (
        parse_fuel_invoice_report,
        ["Invoice Date", "Invoice Number", "Vendor", "Gallons", "Amount"],
        ["Received Gallons", "Expected Amount"],
    ),
    "lottery": (
        parse_lottery_settlement_report,
        ["Settlement Date", "Settlement ID", "Net Due", "Retailer Commission"],
        [],
    ),
    "expenses": (parse_expense_report, ["Amount"], ["Bill ID", "Vendor", "Bill Date", "Payment Method", "External Ref"]),
}

# Headers that uniquely identify a source when using --auto.
SIGNATURES = {
    "pos": {"Business Date", "Close ID"},
    "bank": {"Posted Date", "Deposit Ref"},
    "woocommerce": {"Order ID", "Status", "Total"},
    "fuel": {"Invoice Number", "Gallons"},
    "lottery": {"Settlement ID", "Net Due"},
    "expenses": {"Bill Date"},
}


class InputError(Exception):
    pass


def read_headers(content):
    sample = content[:2048]
    dialect = csv.excel_tab if "\t" in sample and "," not in sample else csv.excel
    reader = csv.reader(io.StringIO(content), dialect=dialect)
    return {h.strip() for h in next(reader, [])}


def detect_source(path, headers):
    matches = [key for key, sig in SIGNATURES.items() if sig <= headers]
    if len(matches) != 1:
        raise InputError(
            f"{path}: could not identify source type from headers {sorted(headers)}. "
            f"Pass it explicitly, e.g. --pos {path}. See references/schemas.md."
        )
    return matches[0]


def load(source, path, index):
    if not os.path.isfile(path):
        raise InputError(f"{path}: file not found")
    with open(path, encoding="utf-8-sig") as handle:
        content = handle.read()
    parser, required, _ = SOURCES[source]
    headers = read_headers(content)
    missing = [h for h in required if h not in headers]
    if source == "expenses" and not headers & {"Vendor", "Payee", "Bill ID", "Reference", "ID"}:
        missing.append("Vendor (or Payee / Bill ID)")
    if missing:
        raise InputError(
            f"{path} ({source}): missing required column(s) {missing}. Found {sorted(headers)}."
        )
    try:
        return parser(content, source_import_id=f"{source}{index}")
    except InvalidOperation:
        raise InputError(f"{path} ({source}): a money or quantity column holds a non-numeric value.")
    except ValueError as exc:
        raise InputError(f"{path} ({source}): unparseable value ({exc}).")
    except KeyError as exc:
        raise InputError(f"{path} ({source}): a row is missing column {exc}.")


def render_markdown(issues, file_summary):
    lines = ["# Reconciliation report", "", "## Inputs", ""]
    lines += [f"- `{path}` as **{source}**: {count} transactions" for path, source, count in file_summary]
    lines += ["", f"## Issues ({len(issues)})", ""]
    if not issues:
        lines.append("No exceptions found. Every checked source agrees.")
    for issue in issues:
        lines.append(f"### [{issue.severity.upper()}] {issue.title}")
        lines.append(f"- Category: `{issue.category}`")
        lines += [f"- Evidence: {item}" for item in issue.evidence]
        lines.append(f"- Recommended action: {issue.recommended_action}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for key in SOURCES:
        ap.add_argument(f"--{key}", action="append", default=[], metavar="CSV", help=f"{key} export")
    ap.add_argument("--auto", nargs="+", default=[], metavar="CSV", help="detect source type from headers")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--out-dir", help="also write issues.csv and adjustments.csv here")
    args = ap.parse_args(argv)

    jobs = [(key, path) for key in SOURCES for path in getattr(args, key)]
    try:
        for path in args.auto:
            with open(path, encoding="utf-8-sig") as handle:
                jobs.append((detect_source(path, read_headers(handle.read())), path))
    except FileNotFoundError as exc:
        print(f"error: {exc.filename}: file not found", file=sys.stderr)
        return 2
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not jobs:
        ap.error("no input files given")

    transactions, file_summary = [], []
    try:
        for index, (source, path) in enumerate(jobs):
            parsed = load(source, path, index)
            transactions += parsed
            file_summary.append((path, source, len(parsed)))
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    issues = run_reconciliation("run", transactions)

    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        with open(os.path.join(args.out_dir, "issues.csv"), "w", newline="") as handle:
            handle.write(issues_to_csv(issues))
        with open(os.path.join(args.out_dir, "adjustments.csv"), "w", newline="") as handle:
            handle.write(issues_to_accounting_adjustment_csv(issues))

    if args.format == "json":
        print(json.dumps({
            "inputs": [{"path": p, "source": s, "transactions": c} for p, s, c in file_summary],
            "issues": [issue.__dict__ for issue in issues],
        }, indent=2))
    else:
        print(render_markdown(issues, file_summary))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
