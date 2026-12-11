"""SQLite storage: products, sales/purchases, invoices, reports, CSV export."""
from __future__ import annotations

import csv
import io
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from .core import InvoiceLine, InvoiceTotals, invoice_totals, is_low_stock

_SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    sku TEXT UNIQUE,
    unit TEXT NOT NULL DEFAULT 'عدد',
    buy_price INTEGER NOT NULL DEFAULT 0 CHECK (buy_price >= 0),
    sell_price INTEGER NOT NULL DEFAULT 0 CHECK (sell_price >= 0),
    stock INTEGER NOT NULL DEFAULT 0,
    min_stock INTEGER NOT NULL DEFAULT 5 CHECK (min_stock >= 0),
    created_at TEXT NOT NULL DEFAULT (date('now'))
);
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('sale', 'purchase')),
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    qty INTEGER NOT NULL CHECK (qty > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    unit_cost INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_on TEXT NOT NULL DEFAULT (date('now'))
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT NOT NULL DEFAULT 'مشتری',
    subtotal INTEGER NOT NULL,
    discount INTEGER NOT NULL DEFAULT 0,
    tax INTEGER NOT NULL DEFAULT 0,
    grand_total INTEGER NOT NULL,
    created_on TEXT NOT NULL DEFAULT (date('now'))
);
CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    qty INTEGER NOT NULL CHECK (qty > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0)
);
"""


@dataclass(frozen=True)
class Product:
    id: int
    name: str
    sku: str | None
    unit: str
    buy_price: int
    sell_price: int
    stock: int
    min_stock: int

    @property
    def low_stock(self) -> bool:
        return is_low_stock(self.stock, self.min_stock)

    @property
    def stock_value(self) -> int:
        return self.stock * self.buy_price


@dataclass(frozen=True)
class Transaction:
    id: int
    kind: str  # 'sale' | 'purchase'
    product_id: int
    product_name: str
    qty: int
    unit_price: int
    total: int
    note: str
    created_on: date


@dataclass(frozen=True)
class Invoice:
    id: int
    customer: str
    totals: InvoiceTotals
    items: list[InvoiceLine]
    created_on: date


@dataclass(frozen=True)
class Report:
    days: int
    sales_total: int
    purchases_total: int
    gross_profit: int  # sum over sales of (unit_price - unit_cost) * qty
    sales_count: int
    products_count: int
    low_stock_count: int
    inventory_value: int


class Store:
    """Thin, typed wrapper around a SQLite database file (or ``:memory:``)."""

    def __init__(self, db_path: str | Path = "shop-ledger.db") -> None:
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- products -----------------------------------------------------------
    def add_product(
        self,
        name: str,
        buy_price: int = 0,
        sell_price: int = 0,
        stock: int = 0,
        min_stock: int = 5,
        unit: str = "عدد",
        sku: str | None = None,
    ) -> int:
        if not name.strip():
            raise ValueError("نام کالا نمی‌تواند خالی باشد")
        if min(buy_price, sell_price, stock, min_stock) < 0:
            raise ValueError("قیمت و موجودی نمی‌توانند منفی باشند")
        try:
            cur = self._conn.execute(
                "INSERT INTO products(name, sku, unit, buy_price, sell_price, stock, min_stock) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (name.strip(), sku or None, unit, buy_price, sell_price, stock, min_stock),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("کد کالا (SKU) تکراری است") from exc
        self._conn.commit()
        return int(cur.lastrowid)

    def get_product(self, product_id: int) -> Product:
        row = self._conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if row is None:
            raise ValueError("کالا وجود ندارد")
        return self._product(row)

    def list_products(self) -> list[Product]:
        rows = self._conn.execute("SELECT * FROM products ORDER BY name, id").fetchall()
        return [self._product(r) for r in rows]

    def low_stock_products(self) -> list[Product]:
        return [p for p in self.list_products() if p.low_stock]

    @staticmethod
    def _product(row: sqlite3.Row) -> Product:
        return Product(
            id=row["id"], name=row["name"], sku=row["sku"], unit=row["unit"],
            buy_price=row["buy_price"], sell_price=row["sell_price"],
            stock=row["stock"], min_stock=row["min_stock"],
        )

    # -- sales & purchases ----------------------------------------------------
    def record_sale(
        self, product_id: int, qty: int, unit_price: int | None = None,
        note: str = "", on: date | None = None,
    ) -> int:
        product = self.get_product(product_id)
        if qty <= 0:
            raise ValueError("تعداد باید مثبت باشد")
        if qty > product.stock:
            raise ValueError(
                f"موجودی کافی نیست: موجودی {product.stock} {product.unit} است"
            )
        price = product.sell_price if unit_price is None else unit_price
        return self._record("sale", product, qty, price, -qty, note, on)

    def record_purchase(
        self, product_id: int, qty: int, unit_price: int | None = None,
        note: str = "", on: date | None = None,
    ) -> int:
        product = self.get_product(product_id)
        if qty <= 0:
            raise ValueError("تعداد باید مثبت باشد")
        price = product.buy_price if unit_price is None else unit_price
        # A purchase also refreshes the product's current buy price.
        self._conn.execute(
            "UPDATE products SET buy_price = ? WHERE id = ?", (price, product_id)
        )
        return self._record("purchase", product, qty, price, qty, note, on)

    def _record(
        self, kind: str, product: Product, qty: int, unit_price: int,
        stock_delta: int, note: str, on: date | None,
    ) -> int:
        if unit_price < 0:
            raise ValueError("قیمت نمی‌تواند منفی باشد")
        cur = self._conn.execute(
            "INSERT INTO transactions(kind, product_id, qty, unit_price, unit_cost, total, note, created_on) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                kind, product.id, qty, unit_price, product.buy_price,
                qty * unit_price, note, (on or date.today()).isoformat(),
            ),
        )
        self._conn.execute(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (stock_delta, product.id),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def list_transactions(self, limit: int = 50) -> list[Transaction]:
        rows = self._conn.execute(
            "SELECT t.*, p.name AS product_name FROM transactions t "
            "JOIN products p ON p.id = t.product_id ORDER BY t.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            Transaction(
                id=r["id"], kind=r["kind"], product_id=r["product_id"],
                product_name=r["product_name"], qty=r["qty"],
                unit_price=r["unit_price"], total=r["total"], note=r["note"],
                created_on=date.fromisoformat(r["created_on"]),
            )
            for r in rows
        ]

    # -- invoices -------------------------------------------------------------
    def create_invoice(
        self,
        customer: str,
        items: list[tuple[int, int]],
        discount_pct: float = 0.0,
        tax_pct: float = 0.0,
        on: date | None = None,
    ) -> Invoice:
        """Create an invoice from ``(product_id, qty)`` items and deduct stock."""
        if not items:
            raise ValueError("فاکتور باید دست‌کم یک قلم داشته باشد")
        lines: list[InvoiceLine] = []
        products: list[Product] = []
        for product_id, qty in items:
            product = self.get_product(product_id)
            if qty <= 0:
                raise ValueError("تعداد باید مثبت باشد")
            if qty > product.stock:
                raise ValueError(f"موجودی «{product.name}» کافی نیست")
            products.append(product)
            lines.append(InvoiceLine(product.name, qty, product.sell_price))
        totals = invoice_totals(lines, discount_pct, tax_pct)
        created = (on or date.today()).isoformat()
        cur = self._conn.execute(
            "INSERT INTO invoices(customer, subtotal, discount, tax, grand_total, created_on) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (customer.strip() or "مشتری", totals.subtotal, totals.discount,
             totals.tax, totals.grand_total, created),
        )
        invoice_id = int(cur.lastrowid)
        for product, line in zip(products, lines):
            self._conn.execute(
                "INSERT INTO invoice_items(invoice_id, product_id, name, qty, unit_price) "
                "VALUES (?, ?, ?, ?, ?)",
                (invoice_id, product.id, line.name, line.qty, line.unit_price),
            )
            self._conn.execute(
                "INSERT INTO transactions(kind, product_id, qty, unit_price, unit_cost, total, note, created_on) "
                "VALUES ('sale', ?, ?, ?, ?, ?, ?, ?)",
                (product.id, line.qty, line.unit_price, product.buy_price,
                 line.total, f"فاکتور #{invoice_id}", created),
            )
            self._conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (line.qty, product.id),
            )
        self._conn.commit()
        return self.get_invoice(invoice_id)

    def get_invoice(self, invoice_id: int) -> Invoice:
        row = self._conn.execute(
            "SELECT * FROM invoices WHERE id = ?", (invoice_id,)
        ).fetchone()
        if row is None:
            raise ValueError("فاکتور وجود ندارد")
        items = [
            InvoiceLine(r["name"], r["qty"], r["unit_price"])
            for r in self._conn.execute(
                "SELECT * FROM invoice_items WHERE invoice_id = ? ORDER BY id",
                (invoice_id,),
            )
        ]
        return Invoice(
            id=row["id"], customer=row["customer"],
            totals=InvoiceTotals(row["subtotal"], row["discount"], row["tax"], row["grand_total"]),
            items=items, created_on=date.fromisoformat(row["created_on"]),
        )

    def list_invoices(self, limit: int = 20) -> list[Invoice]:
        ids = [
            r[0]
            for r in self._conn.execute(
                "SELECT id FROM invoices ORDER BY id DESC LIMIT ?", (limit,)
            )
        ]
        return [self.get_invoice(i) for i in ids]

    # -- reports & export -------------------------------------------------------
    def report(self, days: int = 30, today: date | None = None) -> Report:
        today = today or date.today()
        since = (today - timedelta(days=days - 1)).isoformat()
        one = lambda sql, p=(): self._conn.execute(sql, p).fetchone()[0]  # noqa: E731
        products = self.list_products()
        return Report(
            days=days,
            sales_total=int(one(
                "SELECT COALESCE(SUM(total),0) FROM transactions "
                "WHERE kind='sale' AND created_on >= ?", (since,))),
            purchases_total=int(one(
                "SELECT COALESCE(SUM(total),0) FROM transactions "
                "WHERE kind='purchase' AND created_on >= ?", (since,))),
            gross_profit=int(one(
                "SELECT COALESCE(SUM((unit_price - unit_cost) * qty),0) "
                "FROM transactions WHERE kind='sale' AND created_on >= ?", (since,))),
            sales_count=int(one(
                "SELECT COUNT(*) FROM transactions WHERE kind='sale' AND created_on >= ?",
                (since,))),
            products_count=len(products),
            low_stock_count=sum(1 for p in products if p.low_stock),
            inventory_value=sum(p.stock_value for p in products),
        )

    def export_csv(self, kind: str = "transactions") -> str:
        """Return CSV text (UTF-8; prepend BOM when writing for Excel)."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        if kind == "products":
            writer.writerow(["id", "name", "sku", "unit", "buy_price_toman",
                             "sell_price_toman", "stock", "min_stock"])
            for p in self.list_products():
                writer.writerow([p.id, p.name, p.sku or "", p.unit,
                                 p.buy_price, p.sell_price, p.stock, p.min_stock])
        elif kind == "transactions":
            writer.writerow(["id", "date", "kind", "product", "qty",
                             "unit_price_toman", "total_toman", "note"])
            for t in reversed(self.list_transactions(limit=100_000)):
                writer.writerow([t.id, t.created_on.isoformat(), t.kind,
                                 t.product_name, t.qty, t.unit_price, t.total, t.note])
        else:
            raise ValueError("نوع خروجی باید products یا transactions باشد")
        return buffer.getvalue()

    def seed_demo(self, today: date | None = None) -> None:
        """Insert sample shop data (only into an empty database)."""
        today = today or date.today()
        if self.list_products():
            return
        tea = self.add_product("چای ایرانی ۵۰۰ گرمی", 180_000, 240_000, 40, 10, "بسته", "TEA-500")
        rice = self.add_product("برنج هاشمی ۱۰ کیلویی", 950_000, 1_150_000, 18, 5, "کیسه", "RICE-10")
        sugar = self.add_product("قند شکسته ۵ کیلویی", 210_000, 265_000, 6, 8, "کیسه", "SUG-5")
        oil = self.add_product("روغن مایع ۱.۵ لیتری", 145_000, 185_000, 32, 10, "بطری", "OIL-15")
        self.record_sale(tea, 3, on=today)
        self.record_sale(oil, 2, on=today - timedelta(days=1))
        self.record_purchase(rice, 5, on=today - timedelta(days=2))
        self.create_invoice("خانم رضایی", [(tea, 1), (sugar, 1)], discount_pct=5, on=today)
