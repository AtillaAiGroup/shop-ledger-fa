# 🧾 دفتر حساب فروشگاه — AtillAI Shop Ledger

![محیط اپ](docs/screenshot.png)

![Demo shop: stock vs reorder threshold and gross margins](docs/assets/results.svg)

![Architecture](docs/assets/architecture.svg)

*Charts are computed from the built-in demo seed (`atillai-shop demo`), not a
real shop's books. Regenerate with `python3 scripts/make_visuals.py`.*

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-orange.svg)](pyproject.toml)
[![Persian RTL](https://img.shields.io/badge/UI-Persian%20RTL-f97316.svg)](#فارسی)

A practical, **Persian-first shop ledger** that actually runs: products and
stock, sales & purchases, invoices in **تومان** with Persian digits and the
amount written out in Persian words («یک میلیون و دویست و پنجاه هزار تومان»),
profit reports, low-stock alerts and Excel-ready CSV export — in a beautiful
white/orange RTL web UI and a friendly CLI. Pure Python standard library,
SQLite storage, **zero dependencies**. All money is integer تومان; no floats
ever touch your accounts.

> **Honest labelling:** this is a transparent bookkeeping tool — arithmetic
> you can audit, not an "AI accountant". Reports are computed directly from
> your recorded transactions.

## Quickstart

```bash
pip install atillai-shop-ledger   # or: pip install .  from a clone
atillai-shop demo                 # seed a sample grocery shop
atillai-shop serve                # open http://127.0.0.1:8000
```

From source:

```bash
git clone https://github.com/AtillaAiGroup/shop-ledger-fa.git
cd shop-ledger-fa
pip install -e ".[dev]"
pytest -q
```

Docker:

```bash
docker build -t atillai-shop .
docker run -p 8000:8000 -v shop-data:/data atillai-shop
```

## Features

- **Products & inventory** — buy/sell prices, stock, unit, SKU, per-product
  gross margin, inventory value.
- **Sales & purchases** — stock updates automatically; selling more than
  you have is rejected; a purchase refreshes the current buy price.
- **Invoices in تومان** — multi-item, percentage discount then tax, total
  shown with Persian digits **and in Persian words** for the printed invoice.
- **Profit reports** — sales, purchases and gross profit
  (`Σ (sell − cost) × qty`) over any period, from real transactions.
- **Low-stock alerts** — dashboard banner + `atillai-shop low-stock`.
- **CSV export** — products/transactions, UTF-8 with BOM so Excel opens
  Persian text correctly.
- **Persian everywhere** — RTL UI, Jalali dates, inputs accept Persian /
  Arabic / ASCII digits (`۲۴۰٬۰۰۰` works).
- **SQLite storage** — one file (`shop-ledger.db`, or `$ATILLAI_SHOP_DB`).

## CLI

```bash
atillai-shop add-product "چای ایرانی ۵۰۰ گرمی" --buy ۱۸۰۰۰۰ --sell ۲۴۰۰۰۰ --stock 40 --sku TEA-500
atillai-shop sell 1 3
atillai-shop buy 1 10 --price 185000
atillai-shop invoice 1:2 3:1 --customer "خانم رضایی" --discount 5
atillai-shop report --days 30
atillai-shop low-stock
atillai-shop export transactions --out sales.csv
atillai-shop serve --port 8000
```

## Roadmap

- [ ] Printable invoice page (A5) with shop logo
- [ ] Customer ledger (بدهی/طلب مشتریان) and supplier accounts
- [ ] Daily/monthly sales charts
- [ ] Multi-shop, multi-user hosted version (production)

## Production version

Running a real shop and need the hosted version — multi-user access,
customer credit ledger, printed invoices, backups and support? The
production service is built and maintained by **AtillAI**:
<https://atillai.ir> (info@atillai.ir).

## License

MIT — see [LICENSE](LICENSE).

---

## فارسی

**دفتر حساب فروشگاه** یک اپ حسابداری کاربردی فارسی‌محور است: کالاها و
موجودی انبار، ثبت فروش و خرید، صدور **فاکتور به تومان** با ارقام فارسی و
مبلغ به حروف، گزارش سود ناخالص، **هشدار کمبود موجودی** و خروجی CSV برای
اکسل. رابط وب راست‌چین سفید/نارنجی و خط فرمان فارسی دارد، با پایتون خالص و
SQLite کار می‌کند و **هیچ وابستگی خارجی ندارد**. همه مبالغ عدد صحیح تومان
هستند تا حساب‌ها دقیق بمانند.

```bash
pip install atillai-shop-ledger
atillai-shop demo    # فروشگاه نمونه
atillai-shop serve   # http://127.0.0.1:8000
```

نسخه تولیدی و سازمانی (چندکاربره، دفتر بدهی مشتریان، فاکتور چاپی، پشتیبان‌گیری
و پشتیبانی) توسط **AtillAI** ارائه می‌شود: <https://atillai.ir>
