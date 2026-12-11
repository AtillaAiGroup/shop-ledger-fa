from datetime import date

import pytest

from atillai_shop_ledger.fa import (
    fa_money,
    fa_number,
    gregorian_to_jalali,
    jalali_str,
    money_in_words,
    number_to_words_fa,
    parse_int,
)


def test_fa_money_and_number():
    assert fa_money(1_250_000) == "۱٬۲۵۰٬۰۰۰ تومان"
    assert fa_number(85000) == "۸۵٬۰۰۰"


@pytest.mark.parametrize(
    "raw,expected",
    [("240000", 240000), ("۲۴۰٬۰۰۰", 240000), ("٤٢", 42), (7, 7)],
)
def test_parse_int(raw, expected):
    assert parse_int(raw) == expected


def test_parse_int_rejects_garbage():
    with pytest.raises(ValueError):
        parse_int("ارزان")


@pytest.mark.parametrize(
    "n,words",
    [
        (0, "صفر"),
        (5, "پنج"),
        (17, "هفده"),
        (42, "چهل و دو"),
        (315, "سیصد و پانزده"),
        (85_000, "هشتاد و پنج هزار"),
        (1_250_000, "یک میلیون و دویست و پنجاه هزار"),
        (2_000_000_000, "دو میلیارد"),
    ],
)
def test_number_to_words_fa(n, words):
    assert number_to_words_fa(n) == words


def test_money_in_words():
    assert money_in_words(85_000) == "هشتاد و پنج هزار تومان"


def test_jalali_conversion():
    assert gregorian_to_jalali(date(2026, 12, 11)) == (1405, 9, 20)
    assert jalali_str(date(2025, 3, 21)) == "۱ فروردین ۱۴۰۴"
