#!/usr/bin/env python3
"""Regenerate docs/assets/{results,architecture}.svg (stdlib only).

The results chart is computed live from the package's own demo seed
(``Store.seed_demo``) in an in-memory database at a fixed reference date,
so every number shown is exactly what ``atillai-shop demo`` creates
(including the demo sales/purchase/invoice that move the stock).
Run:  python3 scripts/make_visuals.py
"""
from __future__ import annotations

import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atillai_shop_ledger.core import profit_margin_pct  # noqa: E402
from atillai_shop_ledger.storage import Store  # noqa: E402

REF = date(2026, 12, 14)  # fixed so the 30-day report is reproducible
OUT = ROOT / "docs" / "assets"
FONT = "'Segoe UI', Tahoma, 'Noto Sans Arabic', sans-serif"
INK, GREEN, RED = "#1c2b21", "#15803d", "#dc2626"


def results_svg() -> str:
    store = Store(":memory:")
    store.seed_demo(REF)
    products = sorted(store.list_products(), key=lambda p: p.id)  # seed order
    rep = store.report(days=30, today=REF)
    max_stock = max(p.stock for p in products)
    margins = [profit_margin_pct(p.buy_price, p.sell_price) or 0.0 for p in products]
    max_margin = max(margins)

    ruled = "".join(
        f'<line x1="0" y1="{y}" x2="1200" y2="{y}" stroke="#bbf7d0" stroke-width="1"/>'
        for y in range(150, 560, 41)
    )
    left, right = [], []
    for i, (p, margin) in enumerate(zip(products, margins)):
        y = 216 + i * 84
        low = p.low_stock
        left.append(
            f'<text x="56" y="{y}" font-size="19" font-weight="600" fill="{INK}">{escape(p.name)}</text>'
            f'<text x="620" y="{y}" text-anchor="end" font-size="16" fill="{"#dc2626" if low else "#57534e"}">'
            f'{p.stock} {escape(p.unit)}{" · کم‌موجودی low stock" if low else ""}</text>'
            f'<rect x="56" y="{y + 12}" width="564" height="18" rx="9" fill="#e7e5e4"/>'
            f'<rect x="56" y="{y + 12}" width="{564 * p.stock / max_stock:.0f}" height="18" rx="9" '
            f'fill="{RED if low else GREEN}"/>'
            # reorder-threshold tick at min_stock on the same scale
            f'<line x1="{56 + 564 * p.min_stock / max_stock:.0f}" y1="{y + 6}" '
            f'x2="{56 + 564 * p.min_stock / max_stock:.0f}" y2="{y + 36}" stroke="{INK}" stroke-width="3"/>'
            f'<text x="{56 + 564 * p.min_stock / max_stock:.0f}" y="{y + 54}" text-anchor="middle" '
            f'font-size="13" fill="#78716c">min {p.min_stock}</text>'
        )
        right.append(
            f'<text x="676" y="{y}" font-size="17" fill="{INK}">{escape(p.sku)}</text>'
            f'<text x="1144" y="{y}" text-anchor="end" font-size="17" font-weight="600" fill="{GREEN}">{margin:g}%</text>'
            f'<rect x="676" y="{y + 12}" width="468" height="18" rx="9" fill="#e7e5e4"/>'
            f'<rect x="676" y="{y + 12}" width="{468 * margin / max_margin:.0f}" height="18" rx="9" fill="#65a30d"/>'
            f'<text x="676" y="{y + 54}" font-size="13" fill="#78716c">'
            f'buy {p.buy_price:,} → sell {p.sell_price:,} تومان</text>'
        )

    kpis = [("Sales (30d) فروش", rep.sales_total), ("Purchases خرید", rep.purchases_total),
            ("Gross profit سود ناخالص", rep.gross_profit),
            ("Inventory value ارزش موجودی", rep.inventory_value)]
    kpi_svg = "".join(
        f'<rect x="{56 + i * 277}" y="556" width="261" height="82" rx="12" fill="#14532d"/>'
        f'<text x="{186 + i * 277}" y="586" text-anchor="middle" font-size="14" fill="#bbf7d0">{label}</text>'
        f'<text x="{186 + i * 277}" y="618" text-anchor="middle" font-size="22" font-weight="700" fill="#f0fdf4">{v:,} تومان</text>'
        for i, (label, v) in enumerate(kpis)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" font-family="{FONT}">
<rect width="1200" height="675" fill="#f7fbf3"/>
<rect x="0" y="0" width="14" height="675" fill="{GREEN}"/>
{ruled}
<text x="56" y="62" font-size="34" font-weight="700" fill="{INK}">Demo shop — stock &amp; margins</text>
<text x="56" y="96" font-size="17" fill="#78716c">Demo seed data — Store.seed_demo() · {rep.products_count} sample products after the demo sales/purchase/invoice · reference date {REF.isoformat()}</text>
<text x="56" y="176" font-size="19" font-weight="700" fill="{GREEN}">Stock on hand (tick = reorder threshold)</text>
<text x="676" y="176" font-size="19" font-weight="700" fill="{GREEN}">Gross margin % of sell price</text>
{''.join(left)}
{''.join(right)}
{kpi_svg}
</svg>
'''


def architecture_svg() -> str:
    # Vertical ledger flow: interfaces -> storage -> domain core -> outputs.
    def box(x, y, w, h, title, sub, stroke=GREEN, fill="#ffffff"):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
                f'<text x="{x + w / 2}" y="{y + 34}" text-anchor="middle" font-size="19" font-weight="700" fill="{INK}">{title}</text>'
                f'<text x="{x + w / 2}" y="{y + 58}" text-anchor="middle" font-size="13.5" fill="#57534e">{sub}</text>')

    ruled = "".join(
        f'<line x1="0" y1="{y}" x2="1200" y2="{y}" stroke="#bbf7d0" stroke-width="1"/>'
        for y in range(140, 675, 41)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" font-family="{FONT}">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{GREEN}"/></marker></defs>
<rect width="1200" height="675" fill="#f7fbf3"/>
<rect x="0" y="0" width="14" height="675" fill="{GREEN}"/>
{ruled}
<text x="56" y="62" font-size="34" font-weight="700" fill="{INK}">Architecture</text>
<text x="56" y="96" font-size="17" fill="#78716c">Zero runtime dependencies — integer تومان everywhere, no floats near money</text>
{box(120, 140, 420, 76, "CLI · cli.py", "atillai-shop (argparse)")}
{box(660, 140, 420, 76, "Web UI · web.py", "http.server · Persian RTL", "#65a30d")}
<line x1="330" y1="216" x2="520" y2="262" stroke="{GREEN}" stroke-width="2.5" marker-end="url(#a)"/>
<line x1="870" y1="216" x2="680" y2="262" stroke="{GREEN}" stroke-width="2.5" marker-end="url(#a)"/>
{box(330, 266, 540, 84, "Store · storage.py", "products · sales/purchases · invoices · report · CSV export", GREEN, "#f0fdf4")}
<line x1="470" y1="350" x2="330" y2="404" stroke="{GREEN}" stroke-width="2.5" marker-end="url(#a)"/>
<line x1="730" y1="350" x2="870" y2="404" stroke="{GREEN}" stroke-width="2.5" marker-end="url(#a)"/>
{box(120, 408, 420, 76, "core.py", "invoice totals (discount → tax) · margin · low-stock", "#65a30d")}
{box(660, 408, 420, 76, "fa.py", "Persian digits · amount in words · Jalali dates", "#a16207")}
{box(330, 540, 540, 76, "SQLite database", "shop-ledger.db — one portable file", INK, "#ecfccb")}
<line x1="600" y1="484" x2="600" y2="536" stroke="{GREEN}" stroke-width="2.5" stroke-dasharray="6 5" marker-end="url(#a)"/>
<text x="1144" y="650" text-anchor="end" font-size="13" fill="#a8a29e">atillai_shop_ledger</text>
</svg>
'''


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.svg").write_text(results_svg(), encoding="utf-8")
    (OUT / "architecture.svg").write_text(architecture_svg(), encoding="utf-8")
    print("wrote", OUT / "results.svg", "and", OUT / "architecture.svg")
