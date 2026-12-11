"""Built-in web UI (stdlib ``http.server`` only): Persian RTL, white/orange."""
from __future__ import annotations

import html
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .core import profit_margin_pct
from .fa import fa_digits, fa_money, jalali_str, money_in_words, parse_int
from .storage import Store

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:Tahoma,'Segoe UI',system-ui,sans-serif;
background:#fff7ed;color:#1f2937;direction:rtl}
header{background:linear-gradient(135deg,#f97316,#ea580c);color:#fff;padding:28px 20px}
header h1{margin:0;font-size:28px}header p{margin:6px 0 0;opacity:.92}
main{max-width:1080px;margin:0 auto;padding:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
.card{background:#fff;border:1px solid #fed7aa;border-radius:16px;padding:16px;
box-shadow:0 2px 10px rgba(249,115,22,.08)}
.stat b{font-size:24px;color:#ea580c;display:block}
h2{color:#9a3412;margin:26px 0 12px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}
th,td{padding:10px 12px;border-bottom:1px solid #ffedd5;text-align:right}
th{background:#fff7ed;color:#9a3412}
form.inline{display:flex;flex-wrap:wrap;gap:8px;align-items:end}
label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#7c2d12}
input,select{padding:9px 11px;border:1px solid #fdba74;border-radius:10px;
font-family:inherit;background:#fff}
button{background:#f97316;color:#fff;border:0;border-radius:10px;padding:10px 18px;
font-family:inherit;cursor:pointer;font-weight:bold}button:hover{background:#ea580c}
.alert{background:#fef2f2;border:1px solid #fecaca;color:#991b1b;border-radius:12px;
padding:12px 16px;margin:14px 0}
.badge{display:inline-block;background:#ffedd5;color:#9a3412;border-radius:999px;
padding:2px 10px;font-size:12px}
.low{color:#b91c1c;font-weight:bold}
footer{text-align:center;color:#9a3412;padding:24px;font-size:13px}
a{color:#ea580c}
"""


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def render_dashboard(store: Store) -> str:
    today = date.today()
    report = store.report(days=30, today=today)
    products = store.list_products()
    low = store.low_stock_products()
    transactions = store.list_transactions(limit=15)
    invoices = store.list_invoices(limit=5)
    options = "".join(
        f'<option value="{p.id}">{_esc(p.name)} (موجودی {fa_digits(p.stock)})</option>'
        for p in products
    )
    alert = ""
    if low:
        names = "، ".join(
            f"{_esc(p.name)} ({fa_digits(p.stock)} {p.unit})" for p in low
        )
        alert = f'<div class="alert">⚠️ هشدار کمبود موجودی: {names}</div>'
    product_rows = "".join(
        "<tr>"
        f"<td>{_esc(p.name)}</td><td>{_esc(p.sku or '—')}</td>"
        f"<td>{fa_money(p.buy_price)}</td><td>{fa_money(p.sell_price)}</td>"
        f"<td class=\"{'low' if p.low_stock else ''}\">{fa_digits(p.stock)} {_esc(p.unit)}"
        f"{' ⚠️' if p.low_stock else ''}</td>"
        f"<td>{fa_digits(profit_margin_pct(p.buy_price, p.sell_price)) + '٪' if profit_margin_pct(p.buy_price, p.sell_price) is not None else '—'}</td>"
        "</tr>"
        for p in products
    ) or '<tr><td colspan="6">هنوز کالایی ثبت نشده است.</td></tr>'
    tx_rows = "".join(
        f"<tr><td>{jalali_str(t.created_on)}</td>"
        f"<td>{'فروش' if t.kind == 'sale' else 'خرید'}</td>"
        f"<td>{_esc(t.product_name)}</td><td>{fa_digits(t.qty)}</td>"
        f"<td>{fa_money(t.unit_price)}</td><td>{fa_money(t.total)}</td></tr>"
        for t in transactions
    ) or '<tr><td colspan="6">هنوز تراکنشی ثبت نشده است.</td></tr>'
    invoice_rows = "".join(
        f"<tr><td>#{fa_digits(inv.id)}</td><td>{_esc(inv.customer)}</td>"
        f"<td>{jalali_str(inv.created_on)}</td>"
        f"<td>{fa_money(inv.totals.grand_total)}</td>"
        f"<td>{_esc(money_in_words(inv.totals.grand_total))}</td></tr>"
        for inv in invoices
    ) or '<tr><td colspan="5">هنوز فاکتوری صادر نشده است.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>دفتر حساب فروشگاه | AtillAI</title><style>{CSS}</style></head>
<body>
<header><h1>🧾 دفتر حساب فروشگاه</h1>
<p>امروز: {jalali_str(today)} — فروش، خرید، فاکتور و سود؛ همه به تومان</p></header>
<main>
{alert}
<section class="grid">
<div class="card stat"><b>{fa_money(report.sales_total)}</b>فروش ۳۰ روز گذشته</div>
<div class="card stat"><b>{fa_money(report.gross_profit)}</b>سود ناخالص ۳۰ روز گذشته</div>
<div class="card stat"><b>{fa_money(report.purchases_total)}</b>خرید ۳۰ روز گذشته</div>
<div class="card stat"><b>{fa_money(report.inventory_value)}</b>ارزش موجودی انبار</div>
<div class="card stat"><b>{fa_digits(report.products_count)}</b>کالا</div>
<div class="card stat"><b>{fa_digits(report.low_stock_count)}</b>کالای کم‌موجود</div>
</section>
<p>خروجی اکسل (CSV): <a href="/export.csv?kind=transactions">تراکنش‌ها</a> ·
<a href="/export.csv?kind=products">کالاها</a></p>

<h2>📦 کالاها و موجودی</h2>
<table><tr><th>کالا</th><th>کد</th><th>قیمت خرید</th><th>قیمت فروش</th><th>موجودی</th><th>حاشیه سود</th></tr>
{product_rows}</table>

<h2>💱 آخرین تراکنش‌ها</h2>
<table><tr><th>تاریخ</th><th>نوع</th><th>کالا</th><th>تعداد</th><th>قیمت واحد</th><th>جمع</th></tr>
{tx_rows}</table>

<h2>🧾 فاکتورهای اخیر</h2>
<table><tr><th>شماره</th><th>مشتری</th><th>تاریخ</th><th>مبلغ قابل پرداخت</th><th>مبلغ به حروف</th></tr>
{invoice_rows}</table>

<div class="grid" style="margin-top:20px">
<section class="card"><h2>افزودن کالا</h2>
<form method="post" action="/products" class="inline">
<label>نام کالا<input name="name" required></label>
<label>کد کالا<input name="sku"></label>
<label>واحد<input name="unit" value="عدد"></label>
<label>قیمت خرید (تومان)<input name="buy_price" inputmode="numeric" placeholder="۱۸۰٬۰۰۰"></label>
<label>قیمت فروش (تومان)<input name="sell_price" inputmode="numeric"></label>
<label>موجودی اولیه<input name="stock" inputmode="numeric" value="۰"></label>
<label>حد هشدار موجودی<input name="min_stock" inputmode="numeric" value="۵"></label>
<button type="submit">افزودن کالا</button></form></section>

<section class="card"><h2>ثبت فروش / خرید</h2>
<form method="post" action="/transactions" class="inline">
<label>نوع<select name="kind"><option value="sale">فروش</option>
<option value="purchase">خرید</option></select></label>
<label>کالا<select name="product_id">{options}</select></label>
<label>تعداد<input name="qty" required inputmode="numeric"></label>
<label>قیمت واحد (تومان، اختیاری)<input name="unit_price" inputmode="numeric"></label>
<button type="submit">ثبت تراکنش</button></form></section>

<section class="card"><h2>صدور فاکتور تک‌قلمی</h2>
<form method="post" action="/invoices" class="inline">
<label>نام مشتری<input name="customer"></label>
<label>کالا<select name="product_id">{options}</select></label>
<label>تعداد<input name="qty" required inputmode="numeric"></label>
<label>تخفیف (٪)<input name="discount_pct" inputmode="numeric" value="۰"></label>
<button type="submit">صدور فاکتور</button></form>
<p class="badge">فاکتور چندقلمی از خط فرمان: atillai-shop invoice</p></section>
</div>
</main>
<footer>ساخته‌شده با ❤️ توسط <a href="https://atillai.ir">AtillAI</a> — نسخه متن‌باز دفتر حساب فروشگاه</footer>
</body></html>"""


def make_handler(store: Store) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def _send(self, body: bytes, content_type: str, status: int = 200,
                  extra: dict[str, str] | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                self._send(
                    render_dashboard(store).encode("utf-8"),
                    "text/html; charset=utf-8",
                )
            elif parsed.path == "/export.csv":
                kind = parse_qs(parsed.query).get("kind", ["transactions"])[0]
                try:
                    csv_text = store.export_csv(kind)
                except ValueError as exc:
                    self._send(str(exc).encode(), "text/plain; charset=utf-8", 400)
                    return
                # BOM so Excel opens Persian text correctly.
                self._send(
                    ("﻿" + csv_text).encode("utf-8"),
                    "text/csv; charset=utf-8",
                    extra={
                        "Content-Disposition": f'attachment; filename="{kind}.csv"'
                    },
                )
            else:
                self.send_error(404)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            form = {
                k: v[0]
                for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()
            }
            try:
                if self.path == "/products":
                    store.add_product(
                        form["name"],
                        buy_price=parse_int(form.get("buy_price") or 0),
                        sell_price=parse_int(form.get("sell_price") or 0),
                        stock=parse_int(form.get("stock") or 0),
                        min_stock=parse_int(form.get("min_stock") or 5),
                        unit=form.get("unit") or "عدد",
                        sku=form.get("sku") or None,
                    )
                elif self.path == "/transactions":
                    price = form.get("unit_price")
                    unit_price = parse_int(price) if price else None
                    if form.get("kind") == "purchase":
                        store.record_purchase(
                            parse_int(form["product_id"]),
                            parse_int(form["qty"]), unit_price,
                        )
                    else:
                        store.record_sale(
                            parse_int(form["product_id"]),
                            parse_int(form["qty"]), unit_price,
                        )
                elif self.path == "/invoices":
                    store.create_invoice(
                        form.get("customer") or "مشتری",
                        [(parse_int(form["product_id"]), parse_int(form["qty"]))],
                        discount_pct=float(parse_int(form.get("discount_pct") or 0)),
                    )
                else:
                    self.send_error(404)
                    return
            except (KeyError, ValueError) as exc:
                self._send(
                    f"خطا: {html.escape(str(exc))}".encode("utf-8"),
                    "text/plain; charset=utf-8", 400,
                )
                return
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

    return Handler


def serve(store: Store, host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(store))
    print(f"دفتر حساب فروشگاه در http://{host}:{port} در حال اجراست (Ctrl+C برای توقف)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
