import re
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "order_id", "date", "product", "category", "quantity", "unit_price"
]

_CURRENCY_TOKENS = ("$", "€", "£", "Ft", "HUF", "USD", "EUR", "GBP")


def _parse_date(value, date_format="auto"):
    if pd.isna(value):
        return pd.NaT, "missing"
    if isinstance(value, pd.Timestamp):
        return value, None
    text = str(value).strip()
    if not text:
        return pd.NaT, "missing"

    formats = {
        "EU": ["%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y"],
        "US": ["%m-%d-%Y", "%m/%d/%Y", "%m.%d/%Y"],
    }
    if date_format not in ("auto", "EU", "US"):
        raise ValueError("A date_format értéke csak 'auto', 'EU' vagy 'US' lehet.")

    iso = pd.to_datetime(text, format="ISO8601", errors="coerce")
    if not pd.isna(iso):
        return iso, None
    if any(ch.isalpha() for ch in text):
        parsed = pd.to_datetime(text, errors="coerce")
        return (parsed, None) if not pd.isna(parsed) else (pd.NaT, "invalid")

    if date_format in formats:
        for fmt in formats[date_format]:
            parsed = pd.to_datetime(text, format=fmt, errors="coerce")
            if not pd.isna(parsed):
                return parsed, None
        parsed = pd.to_datetime(text, errors="coerce")
        return (parsed, None) if not pd.isna(parsed) else (pd.NaT, "invalid")

    match = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", text)
    if match:
        first, second, _year = map(int, match.groups())
        if first <= 12 and second <= 12 and first != second:
            return pd.NaT, "ambiguous"
        parsed = pd.to_datetime(
            text, dayfirst=(first >= 13 or first == second), errors="coerce"
        )
        return (parsed, None) if not pd.isna(parsed) else (pd.NaT, "invalid")

    parsed = pd.to_datetime(text, errors="coerce", yearfirst=True)
    return (parsed, None) if not pd.isna(parsed) else (pd.NaT, "invalid")


def _parse_numeric(value):
    """Parse plain numbers and clearly marked currency values; never parse words."""
    if pd.isna(value):
        return np.nan, "missing"
    if isinstance(value, (int, float, np.integer, np.floating)):
        number = float(value)
        return (number, None) if np.isfinite(number) else (np.nan, "non_finite")

    text = str(value).strip()
    if not text:
        return np.nan, "missing"

    # Remove only recognized currency markers; preserve the raw value elsewhere.
    for token in _CURRENCY_TOKENS:
        text = re.sub(re.escape(token), "", text, flags=re.IGNORECASE)
    text = text.replace("\u00a0", " ").strip()
    text = re.sub(r"\s+", "", text)

    # Accept digits with an optional sign and decimal point. Do not guess
    # whether comma/dot is a decimal or thousands separator.
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", text):
        return np.nan, "invalid"

    try:
        number = float(text)
    except ValueError:
        return np.nan, "invalid"
    if not np.isfinite(number):
        return np.nan, "non_finite"
    return number, None


def prepare_sales_data(df: pd.DataFrame, date_format="auto"):
    original_rows = len(df)
    issue_columns = ["Sor", "Oszlop", "Probléma", "Eredeti érték"]

    if df.empty:
        report = {
            "original_rows": 0, "processed_rows": 0, "skipped_rows": 0,
            "missing_values": 0, "invalid_dates": 0, "ambiguous_dates": 0,
            "duplicate_rows": 0, "negative_quantities": 0, "negative_prices": 0,
            "invalid_numeric_values": 0, "excluded_negative_records": 0,
            "excluded_duplicate_records": 0, "excluded_from_analysis": 0,
            "issues": pd.DataFrame(columns=issue_columns),
        }
        return pd.DataFrame(), report

    missing_columns = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_columns:
        raise ValueError("Hiányzó kötelező oszlopok: " + ", ".join(missing_columns))

    data = df.copy().reset_index(drop=True)
    source_rows = pd.Series(range(2, len(data) + 2))
    issues = []

    def add_issue(index, column, problem, value):
        try:
            is_missing = pd.isna(value)
        except (TypeError, ValueError):
            is_missing = False
        issues.append({
            "Sor": int(source_rows.iloc[index]),
            "Oszlop": column,
            "Probléma": problem,
            "Eredeti érték": "" if is_missing else str(value),
        })

    for column in REQUIRED_COLUMNS:
        data[column] = data[column].map(
            lambda value: pd.NA if (
                pd.isna(value) or (isinstance(value, str) and not value.strip())
            ) else value
        )

    data["date_original"] = data["date"].copy()
    data["category_original"] = data["category"].copy()
    data["quantity_original"] = data["quantity"].copy()
    data["unit_price_original"] = data["unit_price"].copy()

    missing_mask = data[REQUIRED_COLUMNS].isna()
    missing_values = int(missing_mask.sum().sum())
    for column in REQUIRED_COLUMNS:
        for index in data.index[missing_mask[column]]:
            add_issue(index, column, "Hiányzó érték", data.loc[index, column])

    parsed_dates, date_status = [], []
    for value in data["date"]:
        parsed, status = _parse_date(value, date_format=date_format)
        parsed_dates.append(parsed)
        date_status.append(status)
    data["date"] = pd.to_datetime(parsed_dates)
    ambiguous_mask = pd.Series([status == "ambiguous" for status in date_status])
    invalid_date_mask = pd.Series([status == "invalid" for status in date_status])
    ambiguous_dates = int(ambiguous_mask.sum())
    invalid_dates = int(invalid_date_mask.sum())

    for index in data.index[ambiguous_mask]:
        add_issue(index, "date", "Kétértelmű dátum – állíts be EU vagy US formátumot",
                  data.loc[index, "date_original"])
    for index in data.index[invalid_date_mask]:
        add_issue(index, "date", "Nem értelmezhető dátum", data.loc[index, "date_original"])

    numeric_status = {}
    invalid_numeric_values = 0
    for column in ("quantity", "unit_price"):
        parsed_values, statuses = [], []
        for value in data[column]:
            parsed, status = _parse_numeric(value)
            parsed_values.append(parsed)
            statuses.append(status)
        data[column] = pd.Series(parsed_values, dtype="float64")
        numeric_status[column] = statuses
        for index, status in enumerate(statuses):
            if status == "invalid":
                invalid_numeric_values += 1
                label = "Nem numerikus mennyiség" if column == "quantity" else "Nem numerikus egységár"
                add_issue(index, column, label, data.loc[index, f"{column}_original"])
            elif status == "non_finite":
                invalid_numeric_values += 1
                add_issue(index, column, "Nem véges numerikus érték",
                          data.loc[index, f"{column}_original"])

    data["category"] = (
        data["category"].astype("string").str.strip()
        .str.replace(r"\s+", " ", regex=True).str.casefold().str.title()
    )

    invalid_mask = data[REQUIRED_COLUMNS].isna().any(axis=1)
    skipped_rows = int(invalid_mask.sum())
    cleaned = data.loc[~invalid_mask].copy().reset_index(drop=True)

    duplicate_mask = cleaned.duplicated(subset=REQUIRED_COLUMNS, keep="first")
    duplicate_rows = int(duplicate_mask.sum())
    for index in cleaned.index[duplicate_mask]:
        add_issue(index, "teljes sor",
                  "Duplikált rekord – megmarad az exportban, de kimarad az elemzésből",
                  "Az előző rekorddal teljesen azonos")

    negative_quantity_mask = cleaned["quantity"] < 0
    negative_price_mask = cleaned["unit_price"] < 0
    negative_mask = negative_quantity_mask | negative_price_mask
    negative_quantities = int(negative_quantity_mask.sum())
    negative_prices = int(negative_price_mask.sum())

    for index in cleaned.index[negative_quantity_mask]:
        add_issue(index, "quantity", "Negatív mennyiség – ellenőrizendő",
                  cleaned.loc[index, "quantity"])
    for index in cleaned.index[negative_price_mask]:
        add_issue(index, "unit_price", "Negatív egységár – ellenőrizendő",
                  cleaned.loc[index, "unit_price"])

    included = ~(duplicate_mask | negative_mask)
    cleaned["analysis_included"] = included
    cleaned["exclusion_reason"] = ""
    cleaned.loc[duplicate_mask, "exclusion_reason"] = "Duplikált rekord"
    cleaned.loc[negative_mask & ~duplicate_mask, "exclusion_reason"] = (
        "Negatív mennyiség vagy egységár"
    )
    cleaned.loc[negative_mask & duplicate_mask, "exclusion_reason"] = (
        "Duplikált és negatív értékű rekord"
    )

    cleaned["revenue"] = cleaned["quantity"] * cleaned["unit_price"]
    cleaned["analysis_revenue"] = cleaned["revenue"].where(included, 0)
    cleaned["analysis_quantity"] = cleaned["quantity"].where(included, 0)
    cleaned["month"] = cleaned["date"].dt.to_period("M").astype(str)

    report = {
        "original_rows": original_rows,
        "processed_rows": len(cleaned),
        "skipped_rows": skipped_rows,
        "missing_values": missing_values,
        "invalid_dates": invalid_dates,
        "ambiguous_dates": ambiguous_dates,
        "duplicate_rows": duplicate_rows,
        "negative_quantities": negative_quantities,
        "negative_prices": negative_prices,
        "invalid_numeric_values": invalid_numeric_values,
        "excluded_negative_records": int((negative_mask & ~duplicate_mask).sum()),
        "excluded_duplicate_records": int(duplicate_mask.sum()),
        "excluded_from_analysis": int((~included).sum()),
        "issues": pd.DataFrame(issues, columns=issue_columns),
    }
    return cleaned, report
