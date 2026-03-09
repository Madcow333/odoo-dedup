"""Tests for group_variants.py — Phase 2: variant consolidation."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from group_variants import (
    parse_variant_text,
    parse_product_name,
    build_groups,
)


# ===========================================================================
# TestNameParser: parse_variant_text()
# ===========================================================================

class TestNameParser:
    """Test variant text parsing into brand, flavor, size."""

    def test_gel_chocolate_cc_6pk(self):
        result = parse_variant_text('CHOCOLATE CC 6PK')
        assert result['brand'] == 'Calorie Control'
        assert result['flavor'] == 'CHOCOLATE'
        assert result['size'] == '6PK'

    def test_gel_ac_blueberry(self):
        result = parse_variant_text('A&C  BLUEBERRY')
        assert result['brand'] == 'A&C'
        assert result['flavor'] == 'BLUEBERRY'
        assert result['size'] == ''

    def test_gel_ac_raspberry_25lb(self):
        result = parse_variant_text('A&C  RASPBERRY       25#')
        assert result['brand'] == 'A&C'
        assert result['flavor'] == 'RASPBERRY'
        assert result['size'] == '25#'

    def test_ac_assortment_6_packs(self):
        result = parse_variant_text('A&C ASSORTMENT      6/4.25 LBS')
        assert result['brand'] == 'A&C'
        assert result['size'] == '6/4.25 LBS'
        assert 'ASSORTMENT' in result['flavor']

    def test_vega_jel_brand(self):
        result = parse_variant_text('VEGA-JEL RASPBERRY')
        assert result['brand'] == 'Vega-Jel'
        assert result['flavor'] == 'RASPBERRY'

    def test_walden_brand(self):
        result = parse_variant_text('WALDEN, 12 OZ')
        assert result['brand'] == 'Walden'
        assert result['size'] == '12 OZ'

    def test_pudding_thrifty(self):
        result = parse_variant_text('THRIFTY INSTANT BANANA  36 LB')
        assert result['brand'] == 'Thrifty'
        assert 'BANANA' in result['flavor']
        assert result['size'] == '36 LB'

    def test_hash_10_size(self):
        result = parse_variant_text('CHOCOLATE  #10')
        assert result['flavor'] == 'CHOCOLATE'
        assert result['size'] == '#10'
        assert result['brand'] == ''

    def test_kwik_dish_brand(self):
        result = parse_variant_text('KWIK DISH  #10')
        assert result['brand'] == 'Kwik Dish'
        assert result['size'] == '#10'

    def test_plain_flavor_only(self):
        result = parse_variant_text('BANANA CREME')
        assert result['flavor'] == 'BANANA CREME'
        assert result['brand'] == ''
        assert result['size'] == ''

    def test_sans_sucre_brand(self):
        result = parse_variant_text('SANS SUCRE CHOCOLATE')
        assert result['brand'] == 'Sans Sucre'
        assert result['flavor'] == 'CHOCOLATE'

    def test_cc_assorted_12pk(self):
        result = parse_variant_text('CC ASSORT 12/8 OZ')
        assert result['brand'] == 'Calorie Control'
        assert result['size'] == '12/8 OZ'

    def test_better_gourmet(self):
        result = parse_variant_text('BETTER GOURMET')
        assert result['brand'] == 'Better Gourmet'

    def test_fsp_brand_code(self):
        result = parse_variant_text('FSP')
        assert result['brand'] == 'FSP'

    def test_empty_string(self):
        result = parse_variant_text('')
        assert result['brand'] == ''
        assert result['flavor'] == ''
        assert result['size'] == ''

    def test_appleways_brand(self):
        result = parse_variant_text('CHOC-CHIP OATMEAL, APPLEWAYS')
        assert result['brand'] == 'Appleways'
        assert 'CHOC-CHIP OATMEAL' in result['flavor']

    def test_25_lb_box_size(self):
        result = parse_variant_text('WHOLE WHEAT  25.5 LB BOX')
        # Should capture a size component
        assert result['flavor'] != ''  # should have "WHOLE WHEAT" at minimum


# ===========================================================================
# TestParseProductName: full name parsing
# ===========================================================================

class TestParseProductName:
    def test_comma_split(self):
        result = parse_product_name('GEL, CHOCOLATE CC 6PK')
        assert result is not None
        assert result['template'] == 'GEL'
        assert result['brand'] == 'Calorie Control'
        assert result['flavor'] == 'CHOCOLATE'
        assert result['size'] == '6PK'

    def test_no_comma_returns_none(self):
        assert parse_product_name('STRETCH WRAP') is None

    def test_empty_returns_none(self):
        assert parse_product_name('') is None
        assert parse_product_name(None) is None

    def test_bavarian_creme(self):
        result = parse_product_name('BAVARIAN CREME, CHOCOLATE  #10')
        assert result is not None
        assert result['template'] == 'BAVARIAN CREME'
        assert result['flavor'] == 'CHOCOLATE'
        assert result['size'] == '#10'

    def test_pudding_complex(self):
        result = parse_product_name('PUDDING, THRIFTY INSTANT BANANA  36 LB')
        assert result is not None
        assert result['template'] == 'PUDDING'
        assert result['brand'] == 'Thrifty'
        assert result['size'] == '36 LB'

    def test_only_comma_no_category(self):
        """Edge case: leading comma."""
        result = parse_product_name(', JUST VARIANT')
        assert result is None  # empty template

    def test_trailing_comma(self):
        result = parse_product_name('CATEGORY,')
        assert result is None  # empty variant


# ===========================================================================
# TestGroupingLogic: build_groups()
# ===========================================================================

class TestGroupingLogic:
    def _make_products(self, names):
        return [
            {'id': i + 1, 'name': name, 'default_code': f'P{i+1}'}
            for i, name in enumerate(names)
        ]

    def test_basic_grouping(self):
        products = self._make_products([
            'GEL, CHOCOLATE',
            'GEL, VANILLA',
            'GEL, STRAWBERRY',
            'PUDDING, BANANA',
            'PUDDING, LEMON',
            'STANDALONE ITEM',
        ])
        groups, singletons = build_groups(products)

        assert 'GEL' in groups
        assert len(groups['GEL']) == 3
        assert 'PUDDING' in groups
        assert len(groups['PUDDING']) == 2
        # STANDALONE has no comma -> singleton
        assert len(singletons) == 1

    def test_singleton_comma_products(self):
        """A group with only 1 member becomes a singleton."""
        products = self._make_products([
            'GEL, CHOCOLATE',
            'GEL, VANILLA',
            'SAUCE, ALFREDO',  # only 1 SAUCE -> singleton
        ])
        groups, singletons = build_groups(products)

        assert 'GEL' in groups
        assert 'SAUCE' not in groups
        assert len(singletons) == 1
        assert singletons[0]['name'] == 'SAUCE, ALFREDO'

    def test_no_comma_all_singletons(self):
        products = self._make_products([
            'STRETCH WRAP',
            'COPY PAPER',
            'DRUM KIT',
        ])
        groups, singletons = build_groups(products)

        assert len(groups) == 0
        assert len(singletons) == 3

    def test_empty_input(self):
        groups, singletons = build_groups([])
        assert len(groups) == 0
        assert len(singletons) == 0

    def test_group_members_have_parsed_fields(self):
        products = self._make_products([
            'GEL, CHOCOLATE CC 6PK',
            'GEL, VANILLA CC #10',
        ])
        groups, singletons = build_groups(products)

        gel_members = groups['GEL']
        choc = next(m for m in gel_members if 'CHOCOLATE' in m['flavor'])
        assert choc['brand'] == 'Calorie Control'
        assert choc['size'] == '6PK'

    def test_preserves_product_ids(self):
        products = self._make_products([
            'GEL, CHOCOLATE',
            'GEL, VANILLA',
        ])
        groups, singletons = build_groups(products)

        ids = {m['id'] for m in groups['GEL']}
        assert ids == {1, 2}

    def test_large_family(self):
        """Simulate a large family like BEV BASE with many variants."""
        names = [f'BEV BASE, FLAVOR{i} CC {i}PK' for i in range(50)]
        products = self._make_products(names)
        groups, singletons = build_groups(products)

        assert 'BEV BASE' in groups
        assert len(groups['BEV BASE']) == 50
        assert len(singletons) == 0


# ===========================================================================
# TestVariantGrouper: mock Odoo calls
# ===========================================================================

class TestVariantGrouperAnalyze:
    def test_analyze_report(self):
        from group_variants import VariantGrouper

        client = MagicMock()
        client._execute.return_value = [
            {'id': 1, 'default_code': 'G1', 'name': 'GEL, CHOCOLATE', 'list_price': 5.0},
            {'id': 2, 'default_code': 'G2', 'name': 'GEL, VANILLA', 'list_price': 5.0},
            {'id': 3, 'default_code': 'S1', 'name': 'STANDALONE', 'list_price': 10.0},
        ]

        grouper = VariantGrouper(client)
        report = grouper.analyze()

        assert report['total_active'] == 3
        assert report['families'] == 1  # GEL
        assert report['grouped_products'] == 2
        assert report['singletons'] == 1

    def test_analyze_no_products(self):
        from group_variants import VariantGrouper

        client = MagicMock()
        client._execute.return_value = []

        grouper = VariantGrouper(client)
        report = grouper.analyze()

        assert report['total_active'] == 0
        assert report['families'] == 0
