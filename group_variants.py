#!/usr/bin/env python3
"""
Phase 2: Group Odoo products into templates with variant attributes.

Parses product names with "CATEGORY, VARIANT" pattern and groups them
into Odoo product templates with Flavor, Pack Size, and Brand attributes.

Usage:
    python group_variants.py                          # Analyze groupings (read-only)
    python group_variants.py --apply --dry-run        # Preview template creation
    python group_variants.py --apply                  # Execute (with confirmation)
    python group_variants.py --config path/config.json
"""

import argparse
import json
import logging
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add pfw-odoo-connector to path
_SCRIPT_DIR = Path(__file__).resolve().parent
_CONNECTOR_DIR = _SCRIPT_DIR.parent / 'pfw-odoo-connector'
if _CONNECTOR_DIR.is_dir():
    sys.path.insert(0, str(_CONNECTOR_DIR))

from odoo_client import OdooClient, create_odoo_client

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Known brands found in PFW product names
# ---------------------------------------------------------------------------
KNOWN_BRANDS = [
    'VEGA-JEL', 'APPLEWAYS', 'WALDEN', 'BETTER GOURMET',
    'SANS SUCRE', 'SWEET N LOW', "SWEET'N LOW", 'BERNARD',
    'KWIK DISH', 'THRIFTY',
]

# Two-letter brand codes (must match as whole words)
BRAND_CODES = {'CC': 'Calorie Control', 'A&C': 'A&C', 'FSP': 'FSP'}

# ---------------------------------------------------------------------------
# Pack-size patterns (order matters: longer patterns first)
# ---------------------------------------------------------------------------
SIZE_PATTERNS = [
    # "6/4.25 LBS", "12/8 OZ", "72/5oz"
    re.compile(r'\b(\d+/[\d.]+ ?\w+)\b', re.IGNORECASE),
    # "#10 CAN", "#10"
    re.compile(r'(#\d+(?:\s+CAN)?)\b', re.IGNORECASE),
    # "25 LB", "25#", "65 LB", "36 LB", "50#"
    re.compile(r'\b(\d+\s*(?:LB|LBS))\b|\b(\d+#)', re.IGNORECASE),
    # "12 OZ", "19oz", "16oz"
    re.compile(r'\b(\d+\s*OZ)\b', re.IGNORECASE),
    # "6PK", "12PK", "12PAK", "6-16"
    re.compile(r'\b(\d+\s*(?:PK|PAK))\b', re.IGNORECASE),
    # Standalone count like "6" at end — only if it's a bare number at end of string
    re.compile(r'\b(\d+)\s*$'),
]

# Flavors: extracted as whatever remains after removing brand + size
# We don't enumerate flavors — they're the residual text


def parse_variant_text(text: str) -> Dict[str, str]:
    """Parse variant text into brand, flavor, and size components.

    Args:
        text: The part after the comma in "CATEGORY, VARIANT TEXT"

    Returns:
        Dict with keys 'brand', 'flavor', 'size' (any may be empty string).
    """
    text = text.strip()
    brand = ''
    size = ''

    # Extract known multi-word brands first
    text_upper = text.upper()
    for b in KNOWN_BRANDS:
        if b in text_upper:
            brand = b.title()
            # Remove brand from text (case-insensitive)
            idx = text_upper.index(b)
            text = text[:idx] + text[idx + len(b):]
            text_upper = text.upper()
            break

    # Extract brand codes (whole-word match)
    if not brand:
        for code, full_name in BRAND_CODES.items():
            pattern = re.compile(r'\b' + re.escape(code) + r'\b')
            if pattern.search(text):
                brand = full_name
                text = pattern.sub('', text, count=1)
                break

    # Extract size (try each pattern, take first match)
    for pat in SIZE_PATTERNS:
        m = pat.search(text)
        if m:
            # Some patterns use alternation, so pick the first non-None group
            size = next((g for g in m.groups() if g is not None), m.group()).strip()
            text = text[:m.start()] + text[m.end():]
            break

    # Remaining text is the flavor — clean up
    flavor = re.sub(r'[,\s]+', ' ', text).strip()
    # Remove trailing/leading punctuation artifacts
    flavor = flavor.strip('-/,. ')

    return {'brand': brand, 'flavor': flavor, 'size': size}


def parse_product_name(name: str) -> Optional[Dict[str, str]]:
    """Parse a product name into template and variant components.

    Returns None for names without comma pattern (singletons).
    Returns dict with 'template', 'brand', 'flavor', 'size'.
    """
    if not name or ',' not in name:
        return None

    # Split on first comma only
    parts = name.split(',', 1)
    template = parts[0].strip()
    variant_text = parts[1].strip() if len(parts) > 1 else ''

    if not template or not variant_text:
        return None

    parsed = parse_variant_text(variant_text)
    parsed['template'] = template
    return parsed


def build_groups(products: List[Dict]) -> Tuple[Dict[str, List[Dict]], List[Dict]]:
    """Group products by parsed template name.

    Args:
        products: List of product dicts with 'id', 'name', 'default_code'.

    Returns:
        (groups, singletons) where groups maps template_name to list of
        product info dicts, and singletons are products without grouping.
    """
    groups: Dict[str, List[Dict]] = {}
    singletons: List[Dict] = []

    for p in products:
        parsed = parse_product_name(p.get('name', ''))
        if parsed is None:
            singletons.append(p)
            continue

        template_name = parsed['template']
        entry = {
            'id': p['id'],
            'name': p.get('name', ''),
            'default_code': p.get('default_code', ''),
            'brand': parsed['brand'],
            'flavor': parsed['flavor'],
            'size': parsed['size'],
        }
        groups.setdefault(template_name, []).append(entry)

    # Move groups with only 1 member to singletons
    final_groups = {}
    for template_name, members in groups.items():
        if len(members) < 2:
            singletons.extend(
                next(p for p in products if p['id'] == m['id'])
                for m in members
            )
        else:
            final_groups[template_name] = members

    return final_groups, singletons


class VariantGrouper:
    """Consolidates Odoo products into templates with variant attributes."""

    def __init__(self, client: OdooClient):
        self.client = client
        self.products: List[Dict] = []
        self.groups: Dict[str, List[Dict]] = {}
        self.singletons: List[Dict] = []
        self._analyzed = False

    def analyze(self) -> Dict:
        """Read-only analysis: fetch active products, parse and group.

        Returns dict with analysis stats.
        """
        logger.info("Fetching active products...")
        self.products = self.client._execute(
            'product.product', 'search_read',
            [['active', '=', True]],
            fields=['id', 'default_code', 'name', 'list_price'],
        )
        logger.info(f"Found {len(self.products)} active products")

        self.groups, self.singletons = build_groups(self.products)
        self._analyzed = True

        grouped_count = sum(len(members) for members in self.groups.values())

        report = {
            'total_active': len(self.products),
            'families': len(self.groups),
            'grouped_products': grouped_count,
            'singletons': len(self.singletons),
        }

        print("\n=== Variant Grouping Report ===")
        print(f"  Active products:    {report['total_active']}")
        print(f"  Product families:   {report['families']}")
        print(f"  Grouped products:   {report['grouped_products']}")
        print(f"  Singletons:         {report['singletons']}")

        # Show top families
        sorted_groups = sorted(self.groups.items(), key=lambda x: -len(x[1]))
        print(f"\n  Top families:")
        for name, members in sorted_groups[:15]:
            print(f"    {len(members):4d}  {name}")

        # Show sample parsed variants
        if sorted_groups:
            sample_name, sample_members = sorted_groups[0]
            print(f"\n  Sample variants for '{sample_name}':")
            for m in sample_members[:10]:
                parts = []
                if m['brand']:
                    parts.append(f"brand={m['brand']}")
                if m['flavor']:
                    parts.append(f"flavor={m['flavor']}")
                if m['size']:
                    parts.append(f"size={m['size']}")
                print(f"    [{m['default_code']}] {' | '.join(parts)}")

        print()
        return report

    def _get_or_create_attribute(self, name: str) -> int:
        """Find or create a product.attribute by name."""
        existing = self.client._execute(
            'product.attribute', 'search_read',
            [['name', '=', name]],
            fields=['id'],
            limit=1,
        )
        if existing:
            return existing[0]['id']
        attr_id = self.client._execute(
            'product.attribute', 'create', {'name': name}
        )
        logger.info(f"Created attribute: {name} (ID: {attr_id})")
        return attr_id

    def _get_or_create_attribute_value(self, attr_id: int, value: str) -> int:
        """Find or create a product.attribute.value."""
        existing = self.client._execute(
            'product.attribute.value', 'search_read',
            [['attribute_id', '=', attr_id], ['name', '=', value]],
            fields=['id'],
            limit=1,
        )
        if existing:
            return existing[0]['id']
        val_id = self.client._execute(
            'product.attribute.value', 'create',
            {'attribute_id': attr_id, 'name': value},
        )
        logger.info(f"Created attribute value: {value} for attr {attr_id} (ID: {val_id})")
        return val_id

    def apply(self, dry_run: bool = False) -> Dict:
        """Create Odoo templates with variant attributes for grouped products.

        Args:
            dry_run: If True, only log what would happen.

        Returns:
            Dict with counts of created/updated records.
        """
        if not self._analyzed:
            self.analyze()

        if not self.groups:
            print("No product groups to consolidate.")
            return {'templates_created': 0}

        total_products = sum(len(m) for m in self.groups.values())
        print(f"\n{'[DRY RUN] ' if dry_run else ''}Consolidation plan:")
        print(f"  {len(self.groups)} templates from {total_products} products")

        if dry_run:
            self._print_dry_run_plan()
            return {
                'templates_planned': len(self.groups),
                'products_planned': total_products,
            }

        # Interactive confirmation
        answer = input(f"\nCreate {len(self.groups)} templates and remap "
                       f"{total_products} products? [y/N] ")
        if answer.strip().lower() != 'y':
            print("Aborted.")
            return {'templates_created': 0}

        return self._execute_consolidation()

    def _print_dry_run_plan(self):
        """Print detailed plan for dry run."""
        sorted_groups = sorted(self.groups.items(), key=lambda x: -len(x[1]))
        for name, members in sorted_groups[:20]:
            # Collect unique attribute values
            brands = {m['brand'] for m in members if m['brand']}
            flavors = {m['flavor'] for m in members if m['flavor']}
            sizes = {m['size'] for m in members if m['size']}

            print(f"\n  Template: {name} ({len(members)} variants)")
            if brands:
                print(f"    Brands:  {', '.join(sorted(brands))}")
            if flavors:
                shown = sorted(flavors)[:8]
                extra = f" (+{len(flavors) - 8} more)" if len(flavors) > 8 else ""
                print(f"    Flavors: {', '.join(shown)}{extra}")
            if sizes:
                print(f"    Sizes:   {', '.join(sorted(sizes))}")

        if len(self.groups) > 20:
            print(f"\n  ... and {len(self.groups) - 20} more templates")

    def _execute_consolidation(self) -> Dict:
        """Create templates, attributes, remap order lines, archive old products."""
        stats = {
            'templates_created': 0,
            'attributes_created': 0,
            'order_lines_remapped': 0,
            'products_archived': 0,
            'errors': 0,
        }

        # Step 1: Create/find attributes
        logger.info("Setting up product attributes...")
        attr_ids = {}
        for attr_name in ('Flavor', 'Pack Size', 'Brand'):
            attr_ids[attr_name] = self._get_or_create_attribute(attr_name)

        # Step 2: Process each group
        sorted_groups = sorted(self.groups.items(), key=lambda x: -len(x[1]))
        for idx, (template_name, members) in enumerate(sorted_groups, 1):
            try:
                result = self._create_template_group(
                    template_name, members, attr_ids
                )
                stats['templates_created'] += 1
                stats['order_lines_remapped'] += result.get('lines_remapped', 0)
                stats['products_archived'] += result.get('archived', 0)

                if idx % 10 == 0:
                    logger.info(f"Processed {idx}/{len(self.groups)} templates")

            except Exception as e:
                logger.error(f"Failed to create template '{template_name}': {e}")
                stats['errors'] += 1

        print(f"\n=== Consolidation Results ===")
        print(f"  Templates created:     {stats['templates_created']}")
        print(f"  Order lines remapped:  {stats['order_lines_remapped']}")
        print(f"  Products archived:     {stats['products_archived']}")
        print(f"  Errors:                {stats['errors']}")

        return stats

    def _create_template_group(self, template_name: str,
                               members: List[Dict],
                               attr_ids: Dict[str, int]) -> Dict:
        """Create one product template with variants from a group.

        Returns dict with operation counts.
        """
        result = {'lines_remapped': 0, 'archived': 0}

        # Collect unique attribute values for this group
        brands = sorted({m['brand'] for m in members if m['brand']})
        flavors = sorted({m['flavor'] for m in members if m['flavor']})
        sizes = sorted({m['size'] for m in members if m['size']})

        # Build attribute lines for the template
        attribute_lines = []
        value_id_map = {}  # (attr_name, value_text) -> value_id

        for attr_name, values in [('Brand', brands), ('Flavor', flavors),
                                   ('Pack Size', sizes)]:
            if not values:
                continue
            value_ids = []
            for v in values:
                vid = self._get_or_create_attribute_value(attr_ids[attr_name], v)
                value_ids.append(vid)
                value_id_map[(attr_name, v)] = vid

            attribute_lines.append((0, 0, {
                'attribute_id': attr_ids[attr_name],
                'value_ids': [(6, 0, value_ids)],
            }))

        # Create the product template
        template_vals = {
            'name': template_name,
            'type': 'product',
            'attribute_line_ids': attribute_lines,
        }
        template_id = self.client._execute(
            'product.template', 'create', template_vals,
        )
        logger.info(f"Created template '{template_name}' (ID: {template_id})")

        # Fetch the auto-created product.product variants
        new_variants = self.client._execute(
            'product.product', 'search_read',
            [['product_tmpl_id', '=', template_id]],
            fields=['id', 'product_template_attribute_value_ids'],
        )

        # Map old product IDs -> new variant IDs via attribute matching
        # For each old member, find the new variant whose attributes match
        old_ids = [m['id'] for m in members]

        # Get attribute value details for new variants
        variant_attr_map = {}  # new_variant_id -> set of value_ids
        for v in new_variants:
            ptav_ids = v.get('product_template_attribute_value_ids', [])
            if ptav_ids:
                ptav_records = self.client._execute(
                    'product.template.attribute.value', 'read',
                    ptav_ids,
                    fields=['product_attribute_value_id'],
                )
                val_ids = set()
                for r in ptav_records:
                    pav = r.get('product_attribute_value_id')
                    if isinstance(pav, (list, tuple)):
                        val_ids.add(pav[0])
                    elif isinstance(pav, int):
                        val_ids.add(pav)
                variant_attr_map[v['id']] = val_ids
            else:
                variant_attr_map[v['id']] = set()

        # Build mapping: old product -> new variant
        id_mapping = {}  # old_id -> new_id
        for member in members:
            # Determine which attribute values this member should have
            expected_vals = set()
            if member['brand']:
                vid = value_id_map.get(('Brand', member['brand']))
                if vid:
                    expected_vals.add(vid)
            if member['flavor']:
                vid = value_id_map.get(('Flavor', member['flavor']))
                if vid:
                    expected_vals.add(vid)
            if member['size']:
                vid = value_id_map.get(('Pack Size', member['size']))
                if vid:
                    expected_vals.add(vid)

            # Find matching new variant
            best_match = None
            best_score = -1
            for nv_id, nv_vals in variant_attr_map.items():
                if nv_id in id_mapping.values():
                    continue  # already assigned
                score = len(expected_vals & nv_vals)
                if score > best_score:
                    best_score = score
                    best_match = nv_id

            if best_match:
                id_mapping[member['id']] = best_match

        # Copy default_code from old products to new variants so that
        # PFW/BatchMaster sync connectors can still find them by SKU.
        for member in members:
            new_id = id_mapping.get(member['id'])
            code = member.get('default_code')
            if new_id and code:
                self.client._execute(
                    'product.product', 'write', [new_id],
                    {'default_code': code},
                )
                logger.info(f"Copied default_code '{code}' to new variant {new_id}")

        # Remap sale.order.line references
        for old_id, new_id in id_mapping.items():
            lines = self.client._execute(
                'sale.order.line', 'search',
                [['product_id', '=', old_id]],
            )
            if lines:
                self.client._execute(
                    'sale.order.line', 'write', lines, {'product_id': new_id},
                )
                result['lines_remapped'] += len(lines)
                logger.info(f"Remapped {len(lines)} order lines: "
                            f"product {old_id} -> {new_id}")

        # Remap mrp.bom.line references (BOM ingredients)
        for old_id, new_id in id_mapping.items():
            bom_lines = self.client._execute(
                'mrp.bom.line', 'search',
                [['product_id', '=', old_id]],
            )
            if bom_lines:
                self.client._execute(
                    'mrp.bom.line', 'write', bom_lines, {'product_id': new_id},
                )
                result['lines_remapped'] += len(bom_lines)
                logger.info(f"Remapped {len(bom_lines)} BOM lines: "
                            f"product {old_id} -> {new_id}")

        # Remap mrp.production references (manufacturing orders)
        for old_id, new_id in id_mapping.items():
            mos = self.client._execute(
                'mrp.production', 'search',
                [['product_id', '=', old_id]],
            )
            if mos:
                # Get the new variant's template ID for the bom lookup
                new_variant = self.client._execute(
                    'product.product', 'read', [new_id],
                    fields=['product_tmpl_id'],
                )
                tmpl_id = new_variant[0]['product_tmpl_id']
                if isinstance(tmpl_id, (list, tuple)):
                    tmpl_id = tmpl_id[0]
                self.client._execute(
                    'mrp.production', 'write', mos, {'product_id': new_id},
                )
                result['lines_remapped'] += len(mos)
                logger.info(f"Remapped {len(mos)} manufacturing orders: "
                            f"product {old_id} -> {new_id}")

        # Clear default_code on old products (now on new variants) then archive
        if old_ids:
            self.client._execute(
                'product.product', 'write', old_ids,
                {'default_code': False, 'active': False},
            )
            result['archived'] = len(old_ids)
            logger.info(f"Archived {len(old_ids)} old products for '{template_name}'")

        return result


def setup_logging(log_file: str = 'group_variants.log'):
    """Configure logging to file and console."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(),
        ],
    )


def load_config(path: str) -> Dict:
    """Load JSON config file."""
    with open(path, 'r') as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(
        description='Group Odoo products into templates with variant attributes'
    )
    parser.add_argument('--apply', action='store_true',
                        help='Create templates and remap products')
    parser.add_argument('--dry-run', action='store_true',
                        help='Preview without making changes')
    parser.add_argument('--config', default=str(_CONNECTOR_DIR / 'config.json'),
                        help='Path to config.json')
    args = parser.parse_args()

    setup_logging()

    config = load_config(args.config)
    client = create_odoo_client(config)
    if not client:
        print("Failed to connect to Odoo. Check config and credentials.")
        sys.exit(1)

    grouper = VariantGrouper(client)
    grouper.analyze()

    if args.apply:
        grouper.apply(dry_run=args.dry_run)


if __name__ == '__main__':
    main()
