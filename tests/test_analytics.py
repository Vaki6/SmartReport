import pandas as pd
from src.analytics import calculate_kpis, monthly_revenue

def test_kpis():
    df = pd.DataFrame({
        "order_id": [1, 1, 2], "quantity": [2, 1, 3],
        "revenue": [20, 10, 30], "month": ["2026-01", "2026-01", "2026-02"]
    })
    kpis = calculate_kpis(df)
    assert kpis["total_revenue"] == 60
    assert kpis["units_sold"] == 6
    assert kpis["orders"] == 2
    assert kpis["average_order_value"] == 30
    assert len(monthly_revenue(df)) == 2
