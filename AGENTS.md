# odoo-dedup Agent Instructions

These instructions extend `/Users/bfi/Scripts/AGENTS.md` for this repository.

## Purpose

Clean up Odoo `product.product` records after PFW→Odoo sync, in two phases:

1. **Archive** (`dedup_products.py`) — archive active products not referenced by
   any `sale.order.line` (`active=False`; never deletes, recoverable in Odoo).
2. **Group variants** (`group_variants.py`) — consolidate products named
   `"CATEGORY, VARIANT"` into `product.template` records with Flavor / Pack
   Size / Brand attributes.

See `README.md` for full CLI docs, parsing rules, and the `ProductDeduplicator`
API.

## Dependencies

- Uses `OdooClient` from `../pfw-odoo-connector` (side-by-side checkout) and its
  `config.json` for credentials. Fix connection issues there, not here.
- `BATCHMASTER_SCHEMA.md` here is reference material for the BatchMaster
  connector work; the CSV/XLSX files are data snapshots — do not edit.

## Commands

```bash
python dedup_products.py                    # Analyze only (read-only)
python dedup_products.py --archive --dry-run
python dedup_products.py --archive          # Prompts y/N before writing

python group_variants.py                    # Analyze groupings (read-only)
python group_variants.py --apply --dry-run
python group_variants.py --apply            # Prompts y/N before writing

python -m pytest tests -v                   # 13 dedup + 33 grouping tests
```

## Safety rules for agents (do not skip)

- **Always run the read-only analyze step first**, then `--dry-run`, and only
  then the real write. Never jump straight to `--archive` / `--apply`.
- **Never bypass the interactive y/N confirmation** on live data without the
  user explicitly approving that specific run in this conversation.
- Before a large archive/grouping run against live Odoo, ensure a fresh
  database backup exists under the standard backup root
  `/Users/bfi/Odoo-Backups` (see `Odoo-BFI-Addon/AGENTS.md`).
- Archiving is reversible (Products → Filters → Archived); template remapping
  is harder to undo — treat `group_variants.py --apply` as the riskier phase.

## Related Repos

- `pfw-odoo-connector` — OdooClient + config (required dependency)
- `Odoo-BFI-Addon` — live Odoo instance scripts, backup conventions
