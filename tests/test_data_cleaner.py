import pandas as pd
import pytest
from src.data_cleaner import prepare_sales_data


def sample():
    return pd.DataFrame({
        "order_id": [1, 2, 3, 4, 4],
        "date": ["2026-01-01", "rossz dátum", "2026-01-03", "2026-01-04", "2026-01-04"],
        "product": ["A", "B", "C", "D", "D"],
        "category": ["X", "X", "Y", "Y", "Y"],
        "quantity": [2, 1, None, -1, -1],
        "unit_price": [100, 200, 300, 50, 50],
    })


def test_quality_report_and_month_revenue():
    cleaned, report = prepare_sales_data(sample())
    assert report["original_rows"] == 5
    assert report["processed_rows"] == 3
    assert report["skipped_rows"] == 2
    assert report["invalid_dates"] == 1
    assert report["missing_values"] == 1
    assert report["duplicate_rows"] == 1
    assert report["negative_quantities"] == 2
    assert "month" in cleaned.columns
    assert "revenue" in cleaned.columns
    assert len(report["issues"]) >= 5


def test_blank_strings_are_missing():
    df = pd.DataFrame({
        "order_id": [1], "date": ["2026-01-01"], "product": [" "],
        "category": ["X"], "quantity": [1], "unit_price": [10]
    })
    cleaned, report = prepare_sales_data(df)
    assert cleaned.empty
    assert report["skipped_rows"] == 1
    assert report["missing_values"] == 1


def test_iso_and_text_month_dates_are_parsed():
    df = pd.DataFrame({
        "order_id": [1, 2], "date": ["2025-01-05", "Jan 5 2023"],
        "product": ["A", "B"], "category": ["X", "X"],
        "quantity": [1, 1], "unit_price": [10, 20]
    })
    cleaned, report = prepare_sales_data(df)
    assert len(cleaned) == 2
    assert report["invalid_dates"] == 0
    assert cleaned["date"].notna().all()


def test_ambiguous_date_is_not_guessed_in_auto_mode():
    df = pd.DataFrame({
        "order_id": [1], "date": ["07-05-2025"], "product": ["A"],
        "category": ["X"], "quantity": [1], "unit_price": [10]
    })
    cleaned, report = prepare_sales_data(df)
    assert cleaned.empty
    assert report["ambiguous_dates"] == 1
    assert report["invalid_dates"] == 0


def test_explicit_eu_and_us_date_formats():
    df = pd.DataFrame({
        "order_id": [1], "date": ["07-05-2025"], "product": ["A"],
        "category": ["X"], "quantity": [1], "unit_price": [10]
    })
    eu, _ = prepare_sales_data(df, date_format="EU")
    us, _ = prepare_sales_data(df, date_format="US")
    assert eu.iloc[0]["date"] == pd.Timestamp("2025-05-07")
    assert us.iloc[0]["date"] == pd.Timestamp("2025-07-05")


def test_category_whitespace_and_case_are_normalized():
    df = pd.DataFrame({
        "order_id": [1, 2], "date": ["2025-01-01", "2025-01-02"],
        "product": ["A", "B"], "category": ["  ELECTRONICS ", "electronics"],
        "quantity": [1, 1], "unit_price": [10, 20]
    })
    cleaned, _ = prepare_sales_data(df)
    assert cleaned["category"].tolist() == ["Electronics", "Electronics"]
    assert cleaned["category_original"].tolist() == ["  ELECTRONICS ", "electronics"]


def test_invalid_date_format_setting_raises():
    with pytest.raises(ValueError):
        prepare_sales_data(sample(), date_format="random")
