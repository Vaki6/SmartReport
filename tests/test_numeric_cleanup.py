import pandas as pd
import pytest
from src.data_cleaner import prepare_sales_data


def frame(quantity, price):
    return pd.DataFrame({
        "order_id": [1], "date": ["2025-01-01"], "product": ["A"],
        "category": ["Electronics"], "quantity": [quantity], "unit_price": [price]
    })


def test_currency_symbols_are_safely_removed():
    df = pd.concat([frame(1, "300$"), frame(1, "$450"), frame(1, "€125"), frame(1, "300 Ft")], ignore_index=True)
    cleaned, report = prepare_sales_data(df)
    assert cleaned["unit_price"].tolist() == [300.0, 450.0, 125.0, 300.0]
    assert report["invalid_numeric_values"] == 0
    assert cleaned["unit_price_original"].tolist() == ["300$", "$450", "€125", "300 Ft"]


def test_words_and_mixed_alphanumeric_values_are_not_guessed():
    df = pd.concat([frame(1, "four hundred"), frame(1, "4a"), frame(1, "300$")], ignore_index=True)
    cleaned, report = prepare_sales_data(df)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["unit_price"] == 300
    assert report["invalid_numeric_values"] == 2
    assert report["skipped_rows"] == 2


def test_decimal_point_is_accepted_but_comma_format_is_not_guessed():
    df = pd.concat([frame(1, "12.50"), frame(1, "12,50")], ignore_index=True)
    cleaned, report = prepare_sales_data(df)
    assert cleaned["unit_price"].tolist() == [12.5]
    assert report["invalid_numeric_values"] == 1


def test_missing_numeric_values_remain_missing():
    cleaned, report = prepare_sales_data(frame(1, None))
    assert cleaned.empty
    assert report["missing_values"] == 1


def test_negative_values_are_still_excluded_from_analysis():
    cleaned, report = prepare_sales_data(frame(1, "-100"))
    assert len(cleaned) == 1
    assert not bool(cleaned.iloc[0]["analysis_included"])
    assert report["negative_prices"] == 1
