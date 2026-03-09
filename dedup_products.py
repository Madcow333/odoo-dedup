#!/usr/bin/env python3
"""
Phase 1: Analyze and archive unreferenced Odoo products.

Usage:
    python dedup_products.py                          # Analyze only (read-only)
    python dedup_products.py --archive --dry-run      # Preview archival
    python dedup_products.py --archive                # Execute (with y/N prompt)
    python dedup_products.py --config path/config.json
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set

# Add pfw-odoo-connector to path so we can import OdooClient
_SCRIPT_DIR = Path(__file__).resolve().parent
_CONNECTOR_DIR = _SCRIPT_DIR.parent / 'pfw-odoo-connector'
if _CONNECTOR_DIR.is_dir():
    sys.path.insert(0, str(_CONNECTOR_DIR))

from odoo_client import OdooClient, create_odoo_client

logger = logging.getLogger(__name__)

ARCHIVE_BATCH_SIZE = 50


class ProductDeduplicator:
    """Analyzes and archives unreferenced products in Odoo."""

    def __init__(self, client: OdooClient):
        self.client = client
        self.all_products: List[Dict] = []
        self.referenced_ids: Set[int] = set()
        self._analyzed = False

    def analyze(self) -> Dict:
        """Read-only analysis: fetch products and order lines, compute stats.

        Returns a dict with analysis results.
        """
        logger.info("Fetching all products (including archived)...")
        self.all_products = self.client._execute(
            'product.product', 'search_read',
            [['active', 'in', [True, False]]],
            fields=['id', 'default_code', 'name', 'active'],
        )
        logger.info(f"Found {len(self.all_products)} total products")

        logger.info("Fetching sale order lines...")
        order_lines = self.client._execute(
            'sale.order.line', 'search_read', [],
            fields=['product_id'],
        )

        # product_id comes as [id, name] tuple from XML-RPC, plain int from JSON-2
        self.referenced_ids = set()
        for line in order_lines:
            pid = line.get('product_id')
            if isinstance(pid, (list, tuple)):
                self.referenced_ids.add(pid[0])
            elif isinstance(pid, int):
                self.referenced_ids.add(pid)

        self._analyzed = True

        active = [p for p in self.all_products if p.get('active', True)]
        already_archived = [p for p in self.all_products if not p.get('active', True)]
        active_referenced = [p for p in active if p['id'] in self.referenced_ids]
        active_unreferenced = [p for p in active if p['id'] not in self.referenced_ids]

        report = {
            'total': len(self.all_products),
            'active': len(active),
            'already_archived': len(already_archived),
            'referenced_by_orders': len(active_referenced),
            'archival_candidates': len(active_unreferenced),
            'order_lines': len(order_lines),
            'unique_products_in_orders': len(self.referenced_ids),
        }

        print("\n=== Product Analysis Report ===")
        print(f"  Total products (incl. archived): {report['total']}")
        print(f"  Active products:                 {report['active']}")
        print(f"  Already archived:                {report['already_archived']}")
        print(f"  Referenced by sale orders:        {report['referenced_by_orders']}")
        print(f"  Archival candidates:              {report['archival_candidates']}")
        print(f"  Sale order lines scanned:         {report['order_lines']}")
        print(f"  Unique products in orders:        {report['unique_products_in_orders']}")
        print()

        return report

    def get_archival_candidates(self) -> List[Dict]:
        """Return active products not referenced by any sale order."""
        if not self._analyzed:
            raise RuntimeError("Call analyze() first")
        return [
            p for p in self.all_products
            if p.get('active', True) and p['id'] not in self.referenced_ids
        ]

    def archive_unreferenced(self, dry_run: bool = False) -> int:
        """Archive active products not referenced by any sale order.

        Args:
            dry_run: If True, only log what would be archived.

        Returns:
            Number of products archived (or that would be archived).
        """
        if not self._analyzed:
            self.analyze()

        candidates = self.get_archival_candidates()
        if not candidates:
            print("No products to archive.")
            return 0

        print(f"\n{'[DRY RUN] ' if dry_run else ''}Archival plan: {len(candidates)} products")

        if dry_run:
            for p in candidates[:20]:
                code = p.get('default_code', '')
                name = p.get('name', '')
                print(f"  Would archive: [{code}] {name}")
            if len(candidates) > 20:
                print(f"  ... and {len(candidates) - 20} more")
            return len(candidates)

        # Interactive confirmation
        answer = input(f"Archive {len(candidates)} unreferenced products? [y/N] ")
        if answer.strip().lower() != 'y':
            print("Aborted.")
            return 0

        archived = 0
        ids = [p['id'] for p in candidates]

        # Batch writes
        for i in range(0, len(ids), ARCHIVE_BATCH_SIZE):
            batch = ids[i:i + ARCHIVE_BATCH_SIZE]
            try:
                self.client._execute(
                    'product.product', 'write', batch, {'active': False}
                )
                archived += len(batch)
                logger.info(f"Archived batch {i // ARCHIVE_BATCH_SIZE + 1}: "
                            f"{len(batch)} products (total: {archived})")
            except Exception as e:
                logger.warning(f"Batch write failed, falling back to individual: {e}")
                for pid in batch:
                    try:
                        self.client._execute(
                            'product.product', 'write', [pid], {'active': False}
                        )
                        archived += 1
                    except Exception as e2:
                        logger.error(f"Failed to archive product {pid}: {e2}")

        print(f"\nArchived {archived} / {len(candidates)} products.")
        logger.info(f"Archival complete: {archived} / {len(candidates)}")
        return archived


def setup_logging(log_file: str = 'dedup_products.log'):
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
    parser = argparse.ArgumentParser(description='Analyze and archive unreferenced Odoo products')
    parser.add_argument('--archive', action='store_true', help='Archive unreferenced products')
    parser.add_argument('--dry-run', action='store_true', help='Preview without making changes')
    parser.add_argument('--config', default=str(_CONNECTOR_DIR / 'config.json'),
                        help='Path to config.json')
    args = parser.parse_args()

    setup_logging()

    config = load_config(args.config)
    client = create_odoo_client(config)
    if not client:
        print("Failed to connect to Odoo. Check config and credentials.")
        sys.exit(1)

    dedup = ProductDeduplicator(client)
    dedup.analyze()

    if args.archive:
        dedup.archive_unreferenced(dry_run=args.dry_run)


if __name__ == '__main__':
    main()
