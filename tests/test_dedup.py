"""Tests for dedup_products.py — Phase 1: archive unreferenced products."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dedup_products import ProductDeduplicator


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

PRODUCTS = [
    {'id': 1, 'default_code': 'GEL-001', 'name': 'GEL, CHOCOLATE', 'active': True},
    {'id': 2, 'default_code': 'GEL-002', 'name': 'GEL, VANILLA', 'active': True},
    {'id': 3, 'default_code': 'PUD-001', 'name': 'PUDDING, BANANA', 'active': True},
    {'id': 4, 'default_code': 'OLD-001', 'name': 'OLD PRODUCT', 'active': False},
    {'id': 5, 'default_code': 'MIX-001', 'name': 'CAKE MIX, ANGEL FOOD', 'active': True},
]

ORDER_LINES = [
    # XML-RPC style: product_id is [id, name] tuple
    {'id': 10, 'product_id': [1, 'GEL, CHOCOLATE']},
    {'id': 11, 'product_id': [1, 'GEL, CHOCOLATE']},
    {'id': 12, 'product_id': [3, 'PUDDING, BANANA']},
]

ORDER_LINES_JSON2 = [
    # JSON-2 style: product_id is plain int
    {'id': 10, 'product_id': 1},
    {'id': 11, 'product_id': 1},
    {'id': 12, 'product_id': 3},
]


def _make_client(products=PRODUCTS, order_lines=ORDER_LINES):
    """Create a mock OdooClient with canned _execute responses."""
    client = MagicMock()

    def execute_side_effect(model, method, *args, **kwargs):
        if method == 'search_read':
            if model == 'product.product':
                return list(products)
            if model == 'sale.order.line':
                return list(order_lines)
        return []

    client._execute.side_effect = execute_side_effect
    return client


# ---------------------------------------------------------------------------
# Tests: analyze()
# ---------------------------------------------------------------------------

class TestAnalyze:
    def test_basic_counts(self):
        client = _make_client()
        dedup = ProductDeduplicator(client)
        report = dedup.analyze()

        assert report['total'] == 5
        assert report['active'] == 4
        assert report['already_archived'] == 1
        assert report['referenced_by_orders'] == 2  # products 1 and 3
        assert report['archival_candidates'] == 2   # products 2 and 5

    def test_referenced_ids_xmlrpc(self):
        """XML-RPC returns product_id as [id, name] tuple."""
        client = _make_client(order_lines=ORDER_LINES)
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        assert 1 in dedup.referenced_ids
        assert 3 in dedup.referenced_ids
        assert 2 not in dedup.referenced_ids

    def test_referenced_ids_json2(self):
        """JSON-2 returns product_id as plain int."""
        client = _make_client(order_lines=ORDER_LINES_JSON2)
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        assert 1 in dedup.referenced_ids
        assert 3 in dedup.referenced_ids

    def test_no_products(self):
        client = _make_client(products=[], order_lines=[])
        dedup = ProductDeduplicator(client)
        report = dedup.analyze()

        assert report['total'] == 0
        assert report['archival_candidates'] == 0

    def test_all_referenced(self):
        """When every active product is in an order, no archival candidates."""
        all_ref_lines = [
            {'id': 10, 'product_id': [1, '']},
            {'id': 11, 'product_id': [2, '']},
            {'id': 12, 'product_id': [3, '']},
            {'id': 13, 'product_id': [5, '']},
        ]
        client = _make_client(order_lines=all_ref_lines)
        dedup = ProductDeduplicator(client)
        report = dedup.analyze()

        assert report['archival_candidates'] == 0


# ---------------------------------------------------------------------------
# Tests: get_archival_candidates()
# ---------------------------------------------------------------------------

class TestArchivalCandidates:
    def test_returns_correct_products(self):
        client = _make_client()
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        candidates = dedup.get_archival_candidates()
        candidate_ids = {p['id'] for p in candidates}

        # Products 2 and 5 are active but not referenced
        assert candidate_ids == {2, 5}
        # Product 1 is referenced, product 4 is already archived
        assert 1 not in candidate_ids
        assert 4 not in candidate_ids

    def test_raises_without_analyze(self):
        client = _make_client()
        dedup = ProductDeduplicator(client)
        with pytest.raises(RuntimeError, match="Call analyze"):
            dedup.get_archival_candidates()


# ---------------------------------------------------------------------------
# Tests: archive_unreferenced()
# ---------------------------------------------------------------------------

class TestArchiveUnreferenced:
    def test_dry_run_no_writes(self):
        client = _make_client()
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        # Reset call tracking after analyze() so we only check archive phase
        client._execute.reset_mock()

        count = dedup.archive_unreferenced(dry_run=True)

        assert count == 2
        client._execute.assert_not_called()

    def test_archive_with_confirmation(self):
        client = _make_client()
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        with patch('builtins.input', return_value='y'):
            count = dedup.archive_unreferenced(dry_run=False)

        assert count == 2
        # Should have called write to archive
        client._execute.assert_called()
        write_calls = [
            c for c in client._execute.call_args_list
            if c[0][0] == 'product.product' and c[0][1] == 'write'
        ]
        assert len(write_calls) >= 1
        # All archived IDs should be 2 and 5
        archived_ids = set()
        for c in write_calls:
            archived_ids.update(c[0][2])
        assert archived_ids == {2, 5}

    def test_archive_abort_on_no(self):
        client = _make_client()
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        client._execute.reset_mock()

        with patch('builtins.input', return_value='n'):
            count = dedup.archive_unreferenced(dry_run=False)

        assert count == 0
        client._execute.assert_not_called()

    def test_referenced_never_archived(self):
        """Critical: products with order lines must never be archived."""
        client = _make_client()
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        with patch('builtins.input', return_value='y'):
            dedup.archive_unreferenced(dry_run=False)

        # Check no write call includes referenced product IDs (1 or 3)
        for c in client._execute.call_args_list:
            if c[0][0] == 'product.product' and c[0][1] == 'write':
                ids_written = c[0][2]
                assert 1 not in ids_written, "Referenced product 1 was archived!"
                assert 3 not in ids_written, "Referenced product 3 was archived!"

    def test_no_candidates_skips(self):
        """When nothing to archive, skip gracefully."""
        all_ref_lines = [
            {'id': i, 'product_id': [pid, '']}
            for i, pid in enumerate([1, 2, 3, 5])
        ]
        client = _make_client(order_lines=all_ref_lines)
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        count = dedup.archive_unreferenced(dry_run=False)
        assert count == 0

    def test_batch_fallback_on_error(self):
        """If batch write fails, falls back to individual writes."""
        client = _make_client()
        dedup = ProductDeduplicator(client)
        dedup.analyze()

        # Now replace _execute with one that fails on first batch write
        call_count = [0]

        def mock_execute(model, method, *args, **kwargs):
            if model == 'product.product' and method == 'write':
                call_count[0] += 1
                if call_count[0] == 1:
                    raise Exception("Batch constraint error")
                return True
            return []

        client._execute.side_effect = mock_execute

        with patch('builtins.input', return_value='y'):
            count = dedup.archive_unreferenced(dry_run=False)

        # Should have fallen back to individual writes
        assert count == 2
        # First call = batch (failed), then 2 individual calls
        assert call_count[0] == 3
