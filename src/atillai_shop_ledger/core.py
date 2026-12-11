"""Core money logic: invoice totals, profit margins, stock alerts.

All amounts are integer تومان — no floats anywhere near money.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InvoiceLine:
    name: str
    qty: int
    unit_price: int  # تومان

    @property
    def total(self) -> int:
        return self.qty * self.unit_price


@dataclass(frozen=True)
class InvoiceTotals:
    subtotal: int
    discount: int
    tax: int
    grand_total: int


def invoice_totals(
    lines: list[InvoiceLine], discount_pct: float = 0.0, tax_pct: float = 0.0
) -> InvoiceTotals:
    """Totals with percentage discount applied before percentage tax."""
    if not lines:
        raise ValueError("فاکتور باید دست‌کم یک قلم داشته باشد")
    if any(line.qty <= 0 or line.unit_price < 0 for line in lines):
        raise ValueError("تعداد باید مثبت و قیمت نامنفی باشد")
    if not 0 <= discount_pct <= 100 or tax_pct < 0:
        raise ValueError("درصد تخفیف یا مالیات معتبر نیست")
    subtotal = sum(line.total for line in lines)
    discount = round(subtotal * discount_pct / 100)
    tax = round((subtotal - discount) * tax_pct / 100)
    return InvoiceTotals(
        subtotal=subtotal,
        discount=discount,
        tax=tax,
        grand_total=subtotal - discount + tax,
    )


def profit_margin_pct(buy_price: int, sell_price: int) -> float | None:
    """Gross margin as % of sell price; ``None`` when sell price is zero."""
    if sell_price <= 0:
        return None
    return round(100.0 * (sell_price - buy_price) / sell_price, 1)


def is_low_stock(stock: int, min_stock: int) -> bool:
    return stock <= min_stock
