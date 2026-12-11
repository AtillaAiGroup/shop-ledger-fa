import pytest

from atillai_shop_ledger.core import (
    InvoiceLine,
    invoice_totals,
    is_low_stock,
    profit_margin_pct,
)


def test_invoice_totals_discount_then_tax():
    lines = [InvoiceLine("چای", 2, 240_000), InvoiceLine("قند", 1, 265_000)]
    totals = invoice_totals(lines, discount_pct=10, tax_pct=10)
    assert totals.subtotal == 745_000
    assert totals.discount == 74_500
    assert totals.tax == 67_050
    assert totals.grand_total == 737_550


def test_invoice_totals_validation():
    with pytest.raises(ValueError):
        invoice_totals([])
    with pytest.raises(ValueError):
        invoice_totals([InvoiceLine("x", 0, 100)])
    with pytest.raises(ValueError):
        invoice_totals([InvoiceLine("x", 1, 100)], discount_pct=101)


def test_profit_margin():
    assert profit_margin_pct(180_000, 240_000) == 25.0
    assert profit_margin_pct(100, 0) is None


def test_is_low_stock_boundary():
    assert is_low_stock(5, 5) is True
    assert is_low_stock(6, 5) is False
