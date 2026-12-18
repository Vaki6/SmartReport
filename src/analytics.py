import pandas as pd


def get_analysis_data(df: pd.DataFrame) -> pd.DataFrame:
    if "analysis_included" in df.columns:
        return df.loc[df["analysis_included"].fillna(False)].copy()

    # Kompatibilitás régebbi, még nem címkézett adatokkal.
    if {"quantity", "unit_price"}.issubset(df.columns):
        data = df.loc[
            (df["quantity"] >= 0) & (df["unit_price"] >= 0)
        ].copy()
        return data.drop_duplicates(
            subset=[
                c for c in [
                    "order_id", "date", "product", "category",
                    "quantity", "unit_price"
                ] if c in data.columns
            ],
            keep="first",
        )
    return df.copy()


def calculate_kpis(df: pd.DataFrame) -> dict:
    data = get_analysis_data(df)
    if data.empty:
        return {
            "total_revenue": 0.0, "units_sold": 0,
            "orders": 0, "average_order_value": 0.0,
        }

    revenue_col = "analysis_revenue" if "analysis_revenue" in data.columns else "revenue"
    quantity_col = "analysis_quantity" if "analysis_quantity" in data.columns else "quantity"
    order_totals = data.groupby("order_id")[revenue_col].sum()

    return {
        "total_revenue": float(data[revenue_col].sum()),
        "units_sold": float(data[quantity_col].sum()),
        "orders": int(data["order_id"].nunique()),
        "average_order_value": float(order_totals.mean()) if len(order_totals) else 0.0,
    }


def monthly_revenue(df: pd.DataFrame) -> pd.DataFrame:
    data = get_analysis_data(df)
    if data.empty:
        return pd.DataFrame(columns=["month", "revenue"])
    col = "analysis_revenue" if "analysis_revenue" in data.columns else "revenue"
    return (
        data.groupby("month", as_index=False)[col]
        .sum().rename(columns={col: "revenue"}).sort_values("month")
    )


def product_performance(df: pd.DataFrame) -> pd.DataFrame:
    data = get_analysis_data(df)
    if data.empty:
        return pd.DataFrame(columns=["product", "revenue", "quantity"])
    rev = "analysis_revenue" if "analysis_revenue" in data.columns else "revenue"
    qty = "analysis_quantity" if "analysis_quantity" in data.columns else "quantity"
    return (
        data.groupby("product", as_index=False)
        .agg(revenue=(rev, "sum"), quantity=(qty, "sum"))
        .sort_values("revenue", ascending=False).head(10)
    )


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    data = get_analysis_data(df)
    if data.empty:
        return pd.DataFrame(columns=["category", "revenue"])
    rev = "analysis_revenue" if "analysis_revenue" in data.columns else "revenue"
    return (
        data.groupby("category", as_index=False)[rev]
        .sum().rename(columns={rev: "revenue"})
        .sort_values("revenue", ascending=False)
    )
