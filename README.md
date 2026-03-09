# Odoo Product Cleanup — Archive + Variant Consolidation

Tools for cleaning up Odoo `product.product` records after PFW-to-Odoo sync. Two phases:

1. **Archive** products not referenced by any sale order
2. **Group** remaining products into Odoo product templates with variant attributes (Flavor, Pack Size, Brand)

All operations connect to Odoo via API using `OdooClient` from [pfw-odoo-connector](../pfw-odoo-connector/). No data exports needed.

## Prerequisites

- Python 3.10+
- [pfw-odoo-connector](../pfw-odoo-connector/) at `C:\Scripts\pfw-odoo-connector` with a valid `config.json`
- pytest (for running tests)

## Project Structure

```
odoo-dedup/
├── README.md
├── dedup_products.py       # Phase 1: Analyze + archive unreferenced products
├── group_variants.py       # Phase 2: Consolidate into Odoo templates with variants
└── tests/
    ├── test_dedup.py       # 13 tests for dedup logic
    └── test_grouping.py    # 33 tests for name parsing + grouping
```

## Phase 1: Archive Unreferenced Products (`dedup_products.py`)

Identifies active products that have no `sale.order.line` referencing them and archives them (sets `active=False`). Products are never deleted — archived products are recoverable in Odoo under Products > Filters > Archived.

### Usage

```bash
# Analyze only (read-only, no changes)
python dedup_products.py

# Preview what would be archived
python dedup_products.py --archive --dry-run

# Archive unreferenced products (prompts y/N before executing)
python dedup_products.py --archive

# Use a specific config file
python dedup_products.py --config C:\path\to\config.json
```

### How It Works

1. Fetches all `product.product` records (including already-archived) via `search_read`
2. Fetches all `sale.order.line` records and collects referenced product IDs
   - Handles both XML-RPC (`[id, name]` tuples) and JSON-2 (plain int) response formats
3. Prints a report: total, active, referenced, archival candidates
4. With `--archive`: writes `{'active': False}` in batches of 50
   - Falls back to individual writes if a batch fails on constraint error
   - Requires interactive `y/N` confirmation (unless `--dry-run`)

### Sample Output

```
=== Product Analysis Report ===
  Total products (incl. archived): 2726
  Active products:                 2726
  Already archived:                0
  Referenced by sale orders:        342
  Archival candidates:              2384
  Sale order lines scanned:         1205
  Unique products in orders:        342
```

### API Class: `ProductDeduplicator`

```python
from dedup_products import ProductDeduplicator
from odoo_client import create_odoo_client

client = create_odoo_client(config)
dedup = ProductDeduplicator(client)

report = dedup.analyze()            # Always call first (read-only)
candidates = dedup.get_archival_candidates()  # List of product dicts
count = dedup.archive_unreferenced(dry_run=True)  # Preview
count = dedup.archive_unreferenced(dry_run=False)  # Execute (prompts y/N)
```

### Logging

All operations are logged to `dedup_products.log` in the working directory.

---

## Phase 2: Consolidate Variants (`group_variants.py`)

Groups active products into Odoo product templates with variant attributes. Products following a "CATEGORY, VARIANT" naming pattern (e.g., "GEL, CHOCOLATE CC 6PK") are parsed and grouped into families.

### Usage

```bash
# Analyze groupings (read-only, no changes)
python group_variants.py

# Preview template creation
python group_variants.py --apply --dry-run

# Create templates and remap products (prompts y/N before executing)
python group_variants.py --apply

# Use a specific config file
python group_variants.py --config C:\path\to\config.json
```

### How Odoo Variants Work

| Odoo Model | Role | Example |
|---|---|---|
| `product.template` | Parent product | "GEL" |
| `product.product` | Variant | "GEL - CHOCOLATE CC 6PK" |
| `product.attribute` | Dimension | "Flavor", "Pack Size", "Brand" |
| `product.attribute.value` | Option | "Chocolate", "6PK", "Calorie Control" |

A template with attribute lines auto-creates `product.product` variant records for each combination.

### Name Parsing

Products with a comma in the name are parsed as `"CATEGORY, VARIANT_TEXT"`:

```
"GEL, CHOCOLATE CC 6PK"
  -> template: GEL
  -> brand:    Calorie Control  (CC code)
  -> flavor:   CHOCOLATE
  -> size:     6PK

"PUDDING, THRIFTY INSTANT BANANA  36 LB"
  -> template: PUDDING
  -> brand:    Thrifty
  -> flavor:   INSTANT BANANA
  -> size:     36 LB

"BAVARIAN CREME, CHOCOLATE  #10"
  -> template: BAVARIAN CREME
  -> flavor:   CHOCOLATE
  -> size:     #10
```

#### Recognized Brands

| Brand | Matched As |
|---|---|
| Calorie Control | `CC` (code) |
| A&C | `A&C` (code) |
| FSP | `FSP` (code) |
| Vega-Jel | `VEGA-JEL` |
| Appleways | `APPLEWAYS` |
| Walden | `WALDEN` |
| Better Gourmet | `BETTER GOURMET` |
| Sans Sucre | `SANS SUCRE` |
| Sweet N Low | `SWEET N LOW` |
| Bernard | `BERNARD` |
| Kwik Dish | `KWIK DISH` |
| Thrifty | `THRIFTY` |

#### Recognized Size Patterns

| Pattern | Examples |
|---|---|
| Count/weight packs | `6/4.25 LBS`, `12/8 OZ`, `72/5oz` |
| #-can sizes | `#10`, `#10 CAN` |
| Pound weights | `25 LB`, `50#`, `36 LB`, `65 LB` |
| Ounce weights | `12 OZ`, `19oz`, `16oz` |
| Pack counts | `6PK`, `12PK`, `12PAK` |

Flavor is whatever text remains after brand and size are extracted.

### Grouping Rules

- Products must have a comma in their name to be grouped
- The part before the first comma becomes the template name
- Groups with only 1 member are treated as singletons (no template created)
- Products without a comma pattern stay as standalone products

### What `--apply` Does

1. Creates `product.attribute` records ("Flavor", "Pack Size", "Brand") if they don't exist
2. Creates `product.attribute.value` records for each unique value found
3. For each product family:
   - Creates a `product.template` with name and attribute lines
   - Odoo auto-creates variant `product.product` records
   - Maps old product IDs to new variant IDs via attribute matching
   - Updates `sale.order.line` references from old to new product IDs
   - Archives the old standalone `product.product` records
4. Logs all changes to `group_variants.log`

### Sample Output

```
=== Variant Grouping Report ===
  Active products:    2726
  Product families:   110
  Grouped products:   1244
  Singletons:         1482

  Top families:
     173  BEV BASE
     173  GEL
     130  PUDDING
      92  CAKE MIX
      44  GRAVY MIX
      36  MOUSSE
      31  SOUP BASE
      28  JELLY MAKER
      25  FRUIT TREAT
      22  BAVARIAN CREME

  Sample variants for 'BEV BASE':
    [401028.] brand=A&C | flavor=CHERRY | size=38 LB
    [401048.] brand=A&C | flavor=FRUIT PUNCH | size=38 LB
    [401068.] brand=A&C | flavor=GRAPE | size=38 LB
```

### API Class: `VariantGrouper`

```python
from group_variants import VariantGrouper
from odoo_client import create_odoo_client

client = create_odoo_client(config)
grouper = VariantGrouper(client)

report = grouper.analyze()                  # Read-only analysis
result = grouper.apply(dry_run=True)        # Preview
result = grouper.apply(dry_run=False)       # Execute (prompts y/N)
```

### Standalone Functions

```python
from group_variants import parse_variant_text, parse_product_name, build_groups

# Parse variant text into components
parse_variant_text('CHOCOLATE CC 6PK')
# {'brand': 'Calorie Control', 'flavor': 'CHOCOLATE', 'size': '6PK'}

# Parse full product name
parse_product_name('GEL, CHOCOLATE CC 6PK')
# {'template': 'GEL', 'brand': 'Calorie Control', 'flavor': 'CHOCOLATE', 'size': '6PK'}

# Group a list of product dicts
groups, singletons = build_groups(products)
```

### Logging

All operations are logged to `group_variants.log` in the working directory.

---

## Recommended Execution Order

1. **Sync orders first** — Run pfw-odoo-connector to sync sale orders so Phase 1 knows which products are referenced
2. **Phase 1** — Archive unreferenced products to reduce scope
3. **Phase 2** — Consolidate remaining active products into template/variant families
4. **Verify in Odoo** — Products > list view shows templates with variant counts; Products > Filters > Archived shows recoverable archived products

Always run with `--dry-run` first to preview changes before executing.

## Safety

- **No deletions** — All removals use `active=False` (archival), never `unlink`. Archived products are fully recoverable in Odoo.
- **Dry-run mode** — Both scripts support `--dry-run` to preview without writing.
- **Confirmation prompt** — Live execution requires interactive `y/N` confirmation.
- **Order line remapping** — Phase 2 updates `sale.order.line` product references before archiving old products, so order history is preserved.
- **Logging** — All changes are logged to `*.log` files for audit trail.

## Testing

```bash
cd C:\Scripts\odoo-dedup
python -m pytest tests/ -v
```

46 tests covering:
- `test_dedup.py` (13 tests): analyze counts, XML-RPC vs JSON-2 product_id formats, archival candidate selection, dry-run safety, batch fallback on error, referenced products never archived
- `test_grouping.py` (33 tests): name parsing for all brand/size patterns, product name splitting, grouping logic, singleton handling, large families, VariantGrouper analysis

All tests use mocked Odoo calls — no live connection needed.

## Odoo 19 Compatibility

These scripts account for an Odoo 19 behavior change: `limit=0` in `search_read` now literally returns 0 results instead of meaning "no limit" as in older versions. All queries omit the `limit` parameter when fetching full datasets.
