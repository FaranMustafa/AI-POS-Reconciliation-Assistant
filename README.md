# AI POS Reconciliation Assistant

Django-first MVP for reconciling POS daily reports, card and bank deposits, WooCommerce orders, fuel invoices, lottery settlements, expenses, and accounting handoff files.

## Current Build

- Pure Python CSV importers for POS, card/bank, WooCommerce, fuel invoice, lottery settlement, and bookkeeping expense files
- Payee normalization and duplicate keys
- Deterministic reconciliation rules: card settlement gaps, missing/orphan card deposits, duplicate entries (incl. cross-source), unresolved suspended sales, lottery mismatches, WooCommerce vs POS online sales, and fuel invoice gallons/amount variances
- Multi-file upload: ingest several source files into one reconciliation run so cross-source rules can fire
- Django dashboard with run history, severity/category/status filters, and resolve/dismiss/reopen actions (with audit events)
- Exports: issues CSV, accounting-adjustment CSV (journal-entry oriented), and a print/PDF-ready run summary page

## Agent Skill

The reconciliation engine also ships as an agent skill for Claude Code, Codex, Cursor and other agents that load `SKILL.md` folders: [`skill/pos-reconciliation`](skill/pos-reconciliation/SKILL.md). The agent maps whatever columns the user's POS, bank or supplier exports use onto the engine's schema, runs the deterministic rules locally (Python standard library only, no API keys, no data leaves the machine), and explains each exception with suggested journal adjustments.

```bash
python3 skill/pos-reconciliation/scripts/reconcile.py --auto sample-data/*.csv --out-dir recon-out
./skill/build.sh   # bundles the engine + examples into skill/dist/pos-reconciliation.zip
```

## Local Commands

```bash
python3 -m unittest discover -s reconciliation/tests   # 23 standalone tests
python3 -m pip install -r requirements-dev.txt
python3 manage.py migrate
python3 manage.py test                                 # 44 Django tests
python3 manage.py runserver
```


## License

MIT. See [LICENSE](LICENSE).
