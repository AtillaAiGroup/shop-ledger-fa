import threading
import urllib.parse
import urllib.request
from datetime import date
from http.server import ThreadingHTTPServer

import pytest

from atillai_shop_ledger.cli import main
from atillai_shop_ledger.storage import Store
from atillai_shop_ledger.web import make_handler, render_dashboard

TODAY = date(2026, 12, 11)


@pytest.fixture()
def store():
    with Store(":memory:") as s:
        yield s


def test_sale_purchase_stock_and_profit(store):
    pid = store.add_product("چای", buy_price=180_000, sell_price=240_000, stock=10)
    store.record_sale(pid, 3, on=TODAY)
    assert store.get_product(pid).stock == 7
    store.record_purchase(pid, 5, unit_price=190_000, on=TODAY)
    product = store.get_product(pid)
    assert product.stock == 12
    assert product.buy_price == 190_000  # purchase refreshes buy price
    report = store.report(days=30, today=TODAY)
    assert report.sales_total == 720_000
    assert report.purchases_total == 950_000
    assert report.gross_profit == 3 * 60_000


def test_sale_beyond_stock_rejected(store):
    pid = store.add_product("قند", stock=2)
    with pytest.raises(ValueError):
        store.record_sale(pid, 3)


def test_duplicate_sku_rejected(store):
    store.add_product("الف", sku="X-1")
    with pytest.raises(ValueError):
        store.add_product("ب", sku="X-1")


def test_invoice_deducts_stock_and_totals(store):
    tea = store.add_product("چای", 180_000, 240_000, stock=10)
    sugar = store.add_product("قند", 210_000, 265_000, stock=4, min_stock=5)
    invoice = store.create_invoice(
        "خانم رضایی", [(tea, 1), (sugar, 1)], discount_pct=5, on=TODAY
    )
    assert invoice.totals.subtotal == 505_000
    assert invoice.totals.grand_total == 479_750
    assert store.get_product(tea).stock == 9
    assert store.get_product(sugar).stock == 3
    assert [p.id for p in store.low_stock_products()] == [sugar]
    with pytest.raises(ValueError):
        store.create_invoice("x", [(sugar, 99)])


def test_csv_export(store):
    store.seed_demo(TODAY)
    products_csv = store.export_csv("products")
    assert products_csv.splitlines()[0].startswith("id,name,sku")
    assert "چای ایرانی" in products_csv
    tx_csv = store.export_csv("transactions")
    assert "sale" in tx_csv and "purchase" in tx_csv
    with pytest.raises(ValueError):
        store.export_csv("nope")


def test_seed_demo_idempotent_and_report(store):
    store.seed_demo(TODAY)
    store.seed_demo(TODAY)
    report = store.report(days=30, today=TODAY)
    assert report.products_count == 4
    assert report.sales_total > 0
    assert report.low_stock_count >= 1  # sugar starts below its alert level


def test_dashboard_html_rtl_with_alert(store):
    store.seed_demo()
    page = render_dashboard(store)
    assert 'dir="rtl"' in page
    assert "دفتر حساب فروشگاه" in page
    assert "هشدار کمبود موجودی" in page
    assert "تومان" in page


def test_web_server_get_post_and_csv(store):
    store.seed_demo()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/") as response:
            assert response.status == 200
            assert "دفتر حساب فروشگاه" in response.read().decode("utf-8")
        with urllib.request.urlopen(base + "/export.csv?kind=products") as response:
            assert response.headers.get_content_type() == "text/csv"
            assert "چای" in response.read().decode("utf-8-sig")
        data = urllib.parse.urlencode(
            {"name": "خرما", "buy_price": "۹۰۰۰۰", "sell_price": "۱۲۰۰۰۰",
             "stock": "۲۰", "min_stock": "۵", "unit": "بسته", "sku": ""}
        ).encode()
        request = urllib.request.Request(base + "/products", data=data, method="POST")
        with urllib.request.urlopen(request) as response:
            assert response.status == 200
        assert any(p.name == "خرما" and p.buy_price == 90_000
                   for p in store.list_products())
    finally:
        server.shutdown()
        server.server_close()


def test_cli_demo_invoice_report_export(tmp_path, capsys):
    db = str(tmp_path / "shop.db")
    assert main(["--db", db, "demo"]) == 0
    assert main(["--db", db, "report"]) == 0
    assert main(["--db", db, "invoice", "1:1", "--customer", "آقای محمدی",
                 "--discount", "10"]) == 0
    out = capsys.readouterr().out
    assert "قابل پرداخت" in out
    assert main(["--db", db, "low-stock"]) == 0
    csv_path = tmp_path / "tx.csv"
    assert main(["--db", db, "export", "transactions", "--out", str(csv_path)]) == 0
    assert "kind" in csv_path.read_text(encoding="utf-8-sig")
