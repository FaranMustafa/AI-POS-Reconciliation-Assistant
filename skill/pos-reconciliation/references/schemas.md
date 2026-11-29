# Input schemas

CSV or TSV files with a header row. Header names are case-sensitive and must match exactly; columns not listed here are ignored. Amounts may include `$` and `,`. Dates must be `YYYY-MM-DD`.

## POS daily close (`--pos`)

One row per business day (or per register close).

| Column | Required | Notes |
| --- | --- | --- |
| Business Date | yes | |
| Close ID | yes | Z-report or close number |
| Cash Sales | no | |
| Card Sales | no | Compared against card/bank deposits for the same date |
| Fuel Sales | no | |
| Lottery Net | no | Compared against lottery settlements |
| Online Sales | no | Compared against completed WooCommerce orders |
| Suspended Sales | no | Any non-zero value is flagged |

## Card / bank deposits (`--bank`)

| Column | Required |
| --- | --- |
| Posted Date | yes |
| Deposit Ref | yes |
| Description | yes |
| Amount | yes |

Include only card settlement deposits. Filter out unrelated bank lines first.

## WooCommerce orders (`--woocommerce`)

| Column | Required | Notes |
| --- | --- | --- |
| Order ID | yes | |
| Date | yes | |
| Status | yes | Only `completed` rows are used |
| Total | yes | |
| Payment Method | yes | |

## Fuel invoices (`--fuel`)

| Column | Required | Notes |
| --- | --- | --- |
| Invoice Date | yes | |
| Invoice Number | yes | |
| Vendor | yes | |
| Gallons | yes | Billed gallons |
| Amount | yes | Billed amount |
| Received Gallons | no | From the delivery ticket or tank sticks; enables the gallons check |
| Expected Amount | no | Contract price × gallons; enables the price check |

## Lottery settlements (`--lottery`)

| Column | Required |
| --- | --- |
| Settlement Date | yes |
| Settlement ID | yes |
| Net Due | yes |
| Retailer Commission | yes |

## Bills / expenses (`--expenses`)

| Column | Required | Aliases accepted |
| --- | --- | --- |
| Amount | yes | |
| Vendor | one of Vendor / Bill ID | `Payee` |
| Bill ID | | `Reference`, `ID` |
| Bill Date | no | `Date` |
| Payment Method | no | cash, card, credit, debit, ach, bank, wire, check, online |
| External Ref | no | Shared refs across rows are flagged as duplicates |
