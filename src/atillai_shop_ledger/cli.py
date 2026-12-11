"""Command-line interface: ``atillai-shop``."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .fa import fa_digits, fa_money, jalali_str, money_in_words, parse_int
from .storage import Store
from .web import serve


def _default_db() -> str:
    return os.environ.get("ATILLAI_SHOP_DB", "shop-ledger.db")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atillai-shop",
        description="دفتر حساب فروشگاه — Persian-first shop ledger (تومان, SQLite).",
    )
    parser.add_argument("--db", default=_default_db(), help="مسیر فایل SQLite")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("serve", help="اجرای رابط وب فارسی")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)

    sub.add_parser("demo", help="پر کردن دیتابیس خالی با داده نمونه فروشگاه")

    p = sub.add_parser("add-product", help="افزودن کالا")
    p.add_argument("name")
    p.add_argument("--buy", default="0", help="قیمت خرید (تومان)")
    p.add_argument("--sell", default="0", help="قیمت فروش (تومان)")
    p.add_argument("--stock", default="0")
    p.add_argument("--min-stock", default="5")
    p.add_argument("--unit", default="عدد")
    p.add_argument("--sku")

    sub.add_parser("list-products", help="فهرست کالاها و موجودی")

    for name, help_text in [("sell", "ثبت فروش"), ("buy", "ثبت خرید")]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("product_id", type=int)
        p.add_argument("qty")
        p.add_argument("--price", help="قیمت واحد (تومان)؛ پیش‌فرض قیمت ثبت‌شده کالا")

    p = sub.add_parser("invoice", help="صدور فاکتور چندقلمی: شناسه:تعداد ...")
    p.add_argument("items", nargs="+", help="مثلاً 1:2 3:1")
    p.add_argument("--customer", default="مشتری")
    p.add_argument("--discount", type=float, default=0.0, help="درصد تخفیف")
    p.add_argument("--tax", type=float, default=0.0, help="درصد مالیات")

    p = sub.add_parser("report", help="گزارش فروش و سود")
    p.add_argument("--days", type=int, default=30)

    sub.add_parser("low-stock", help="هشدار کالاهای کم‌موجود")

    p = sub.add_parser("export", help="خروجی CSV برای اکسل")
    p.add_argument("kind", choices=["products", "transactions"])
    p.add_argument("--out", help="مسیر فایل خروجی (پیش‌فرض: چاپ در ترمینال)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = Store(args.db)
    try:
        if args.command == "serve":
            serve(store, args.host, args.port)
        elif args.command == "demo":
            store.seed_demo()
            print("داده نمونه ثبت شد. حالا اجرا کنید: atillai-shop serve")
        elif args.command == "add-product":
            pid = store.add_product(
                args.name,
                buy_price=parse_int(args.buy),
                sell_price=parse_int(args.sell),
                stock=parse_int(args.stock),
                min_stock=parse_int(args.min_stock),
                unit=args.unit,
                sku=args.sku,
            )
            print(f"کالای «{args.name}» با شناسه {fa_digits(pid)} ثبت شد.")
        elif args.command == "list-products":
            for p in store.list_products():
                warn = " ⚠️ کم‌موجود" if p.low_stock else ""
                print(
                    f"{fa_digits(p.id)}. {p.name} — موجودی {fa_digits(p.stock)} {p.unit} | "
                    f"خرید {fa_money(p.buy_price)} | فروش {fa_money(p.sell_price)}{warn}"
                )
        elif args.command in ("sell", "buy"):
            price = parse_int(args.price) if args.price else None
            record = store.record_sale if args.command == "sell" else store.record_purchase
            record(args.product_id, parse_int(args.qty), price)
            product = store.get_product(args.product_id)
            label = "فروش" if args.command == "sell" else "خرید"
            print(f"{label} ثبت شد؛ موجودی «{product.name}»: {fa_digits(product.stock)} {product.unit}")
        elif args.command == "invoice":
            items = []
            for raw in args.items:
                pid, _, qty = raw.partition(":")
                items.append((parse_int(pid), parse_int(qty or "1")))
            invoice = store.create_invoice(
                args.customer, items, discount_pct=args.discount, tax_pct=args.tax
            )
            print(f"🧾 فاکتور #{fa_digits(invoice.id)} — {invoice.customer} — {jalali_str(invoice.created_on)}")
            for line in invoice.items:
                print(
                    f"  {line.name} × {fa_digits(line.qty)} = {fa_money(line.total)}"
                )
            t = invoice.totals
            print(f"جمع: {fa_money(t.subtotal)} | تخفیف: {fa_money(t.discount)} | مالیات: {fa_money(t.tax)}")
            print(f"قابل پرداخت: {fa_money(t.grand_total)} ({money_in_words(t.grand_total)})")
        elif args.command == "report":
            r = store.report(days=args.days)
            print(f"📊 گزارش {fa_digits(r.days)} روز گذشته")
            print(f"فروش: {fa_money(r.sales_total)} ({fa_digits(r.sales_count)} تراکنش)")
            print(f"خرید: {fa_money(r.purchases_total)}")
            print(f"سود ناخالص: {fa_money(r.gross_profit)}")
            print(f"ارزش موجودی انبار: {fa_money(r.inventory_value)}")
            print(f"کالاهای کم‌موجود: {fa_digits(r.low_stock_count)} از {fa_digits(r.products_count)}")
        elif args.command == "low-stock":
            low = store.low_stock_products()
            if not low:
                print("✅ هیچ کالایی کم‌موجود نیست.")
            for p in low:
                print(
                    f"⚠️ {p.name}: موجودی {fa_digits(p.stock)} {p.unit} "
                    f"(حد هشدار {fa_digits(p.min_stock)})"
                )
        elif args.command == "export":
            csv_text = store.export_csv(args.kind)
            if args.out:
                Path(args.out).write_text("﻿" + csv_text, encoding="utf-8")
                print(f"خروجی در {args.out} ذخیره شد.")
            else:
                print(csv_text, end="")
    except ValueError as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        return 2
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
