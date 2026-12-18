import pandas as pd

REQUIRED_COLUMNS = ["order_id", "date", "product", "category", "quantity", "unit_price"]

def validate_sales_data(df: pd.DataFrame) -> dict:
    errors, warnings = [], []
    if df is None or df.empty:
        errors.append("A feltöltött fájl üres.")
        return {"errors": errors, "warnings": warnings}

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        errors.append("Hiányzó kötelező oszlopok: " + ", ".join(missing))
    extra = [c for c in df.columns if c not in REQUIRED_COLUMNS]
    if extra:
        warnings.append("A program az extra oszlopokat nem használja: " + ", ".join(map(str, extra)))
    return {"errors": errors, "warnings": warnings}
