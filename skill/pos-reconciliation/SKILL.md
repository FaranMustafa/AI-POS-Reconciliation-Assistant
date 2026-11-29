---
name: pos-reconciliation
description: Reconcile a retail store's or gas station's POS daily closes against card/bank deposits, WooCommerce orders, fuel invoices, lottery settlements and bookkeeping bills, then explain every mismatch with suggested journal adjustments. Use when the user asks to reconcile POS or register reports, find out why card deposits don't match sales, check fuel invoices against gallons received, match lottery settlements, find duplicate bills, or prepare month-end exception lists for an accountant. Works offline on CSV exports; no API keys needed.
---

# POS Reconciliation

This skill runs a deterministic rule engine (Python standard library only) over CSV exports and turns its findings into a plain-English exception report. The engine does the arithmetic. Your job is to get the user's files into the right shape, run it, and explain the results.

## Workflow

1. **Collect the files.** Ask which of these the user has. Any subset works, but cross-source checks only fire when both sides are present:
   - POS daily close/Z-report (required for most checks)
   - Card processor or bank deposit export
   - WooCommerce order export
   - Fuel supplier invoices
   - Lottery settlement statements
   - Bookkeeping bills/expenses (QuickBooks, Xero and similar)

2. **Check the headers.** Read the first line of each file and compare it with [references/schemas.md](references/schemas.md). Real exports rarely match exactly.
   - If the columns differ only in name (for example `Date` vs `Business Date`, or `Batch #` vs `Deposit Ref`), write a renamed copy into a working folder. Never modify the user's originals.
   - If a POS export lists one row per tender rather than one row per day, pivot it into one row per business date with the tender columns.
   - Strip currency symbols, thousands separators and trailing summary/total rows. Use `YYYY-MM-DD` dates.
   - Tell the user which mappings you made, so they can catch a wrong guess.

3. **Run the engine:**
   ```bash
   python3 scripts/reconcile.py --auto <file1.csv> <file2.csv> ... --out-dir <work-dir>/recon-out
   ```
   If `--auto` can't identify a file, pass its source explicitly: `--pos`, `--bank`, `--woocommerce`, `--fuel`, `--lottery` or `--expenses`. Each flag can be repeated. Use `--format json` if you want to post-process the output.
   Exit codes: `0` no issues, `1` issues found (a normal result), `2` input problem. On exit code `2`, read stderr: it names the file and the missing column. Fix the mapping and run it again.

4. **Report the results.** Group the findings by severity (critical, then high, medium, low). For each one, say:
   - what doesn't match, with the dollar or gallon amounts from the evidence
   - the most likely everyday cause (see the guide below)
   - the next step the user should take

   Then point to `issues.csv` (the exception list) and `adjustments.csv` (suggested journal entries for the accountant). Present the adjustments as suggestions only: an accountant must approve them before anything is posted.

## Interpreting findings

| Category | Usually means |
| --- | --- |
| `settlement_gap` | Processor fees deducted before deposit, a batch split across two days, a chargeback or refund, or a terminal not included in the POS close |
| `missing_entry` (no deposit) | The batch wasn't closed, the bank file isn't current yet, or the deposit landed on a weekend or holiday date |
| `missing_entry` (orphan deposit) | Weekend/holiday batches posted on a later date, or a POS close that wasn't exported |
| `missing_entry` (WooCommerce) | Online orders not rung through the POS, or the POS export has no `Online Sales` column |
| `duplicate_entry` | The same bill entered twice, or the same bill imported from two systems |
| `unresolved_suspended_sale` | Transactions suspended at the register and never completed or voided |
| `total_mismatch` (lottery) | A timing difference in the settlement week, or a missed instant-ticket activation or return |
| `total_mismatch` / `suspicious_total` (fuel) | A short delivery, a temperature-corrected volume difference, or a price that differs from the contract |

Matching is by exact date and exact cents. If many card gaps match a steady fee rate (for example 2.5–3% of card sales), say so: the processor is likely depositing net of fees, and the user should import fees separately or reconcile against gross.

## Limits to tell the user about

- Matching is by date only. Batches that cross midnight show up as a gap on one day and an overage on the next. Check adjacent days before calling something a loss.
- It reads only the columns listed in the schemas. Tips, cash-back and gift cards are ignored unless the user folds them into the listed columns.
- Nothing is sent anywhere: the engine runs locally on the files given.

## Try it

`examples/` holds a six-file sample set covering two business days. Running `python3 scripts/reconcile.py --auto examples/*.csv` should report 9 issues. Use it to show the user what the output looks like before they export their own data.
