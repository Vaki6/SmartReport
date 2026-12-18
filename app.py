import streamlit as st

from src.data_loader import load_uploaded_file
from src.validator import validate_sales_data
from src.data_cleaner import prepare_sales_data
from src.analytics import (
    calculate_kpis, monthly_revenue,
    product_performance, category_performance,
)
from src.visualizations import revenue_chart, product_chart, category_chart
from src.exporter import dataframe_to_excel
from src.report_generator import create_pdf_report


def huf(value):
    return f"{value:,.0f}".replace(",", " ") + " Ft"


st.set_page_config(page_title="SmartReport", page_icon="📊", layout="wide")
st.title("📊 SmartReport")
st.caption("Excel- és CSV-alapú értékesítési elemzés kisvállalkozásoknak")

with st.sidebar:
    st.header("Adatfeltöltés")
    uploaded = st.file_uploader(
        "Tölts fel egy értékesítési fájlt", type=["csv", "xlsx"]
    )
    st.caption(
        "Elvárt oszlopok: order_id, date, product, category, "
        "quantity, unit_price"
    )
    st.caption("A feldolgozás a munkamenetben, memóriában történik.")
    date_format_label = st.selectbox(
        "Dátumformátum",
        options=[
            "Automatikus (kétértelmű dátumok kihagyása)",
            "Európai (NN-HH-ÉÉÉÉ)",
            "Amerikai (HH-NN-ÉÉÉÉ)",
        ],
        help=(
            "Automatikus módban a SmartReport nem találgatja meg a "
            "kétértelmű dátumokat. Ha biztosan tudod a fájl dátumformátumát, "
            "válaszd az európai vagy amerikai értelmezést."
        ),
    )
    date_format = {
        "Automatikus (kétértelmű dátumok kihagyása)": "auto",
        "Európai (NN-HH-ÉÉÉÉ)": "EU",
        "Amerikai (HH-NN-ÉÉÉÉ)": "US",
    }[date_format_label]

if uploaded is None:
    st.info("Töltsd fel a data/demo_sales.csv fájlt a kipróbáláshoz.")
    st.stop()

try:
    raw = load_uploaded_file(uploaded)
    validation = validate_sales_data(raw)

    if validation["errors"]:
        for error in validation["errors"]:
            st.error(error)
        st.stop()

    for warning in validation["warnings"]:
        st.warning(warning)

    df, quality = prepare_sales_data(raw, date_format=date_format)

except Exception as exc:
    st.error(f"A feldolgozás nem sikerült: {exc}")
    st.stop()

st.subheader("1. Feltöltött adatok")
st.write(f"Sorok: **{len(raw)}** | Oszlopok: **{len(raw.columns)}**")
with st.expander("Eredeti adatok megtekintése", expanded=False):
    st.dataframe(raw, use_container_width=True)

st.subheader("2. Adatminőségi jelentés")
metrics = [
    ("Eredeti sorok", quality["original_rows"]),
    ("Feldolgozható sorok", quality["processed_rows"]),
    ("Kihagyott sorok", quality["skipped_rows"]),
    ("Hiányzó értékek", quality["missing_values"]),
    ("Hibás dátumok", quality["invalid_dates"]),
    ("Kétértelmű dátumok", quality.get("ambiguous_dates", 0)),
    ("Duplikált sorok", quality["duplicate_rows"]),
    ("Negatív mennyiségek", quality["negative_quantities"]),
    ("Negatív egységárak", quality["negative_prices"]),
    ("Hibás numerikus értékek", quality["invalid_numeric_values"]),
    ("Duplikáció miatt kizárt rekordok", quality["excluded_duplicate_records"]),
    ("Negatív érték miatt kizárt rekordok", quality["excluded_negative_records"]),
    ("Összes kizárt rekord az elemzésből", quality["excluded_from_analysis"]),
]

for start in range(0, len(metrics), 3):
    cols = st.columns(3)
    for col, (label, value) in zip(cols, metrics[start:start + 3]):
        col.metric(label, value)

issues = quality["issues"]
if not issues.empty:
    st.warning(f"{len(issues)} adatminőségi észrevétel található.")
    with st.expander("Részletes hibák és figyelmeztetések", expanded=True):
        st.dataframe(issues, use_container_width=True, hide_index=True)
        st.download_button(
            "Hibalista letöltése CSV-ben",
            issues.to_csv(index=False).encode("utf-8-sig"),
            "smartreport_quality_issues.csv",
            "text/csv",
        )
else:
    st.success("Nem találtunk adatminőségi problémát a vizsgált mezőkben.")

if df.empty:
    st.error(
        "Nincs feldolgozható rekord. A részletes hibajelentés fent látható. "
        "Ellenőrizd a kötelező mezőket és a kiválasztott dátumformátumot."
    )
    st.stop()

st.subheader("3. Üzleti áttekintés")
kpis = calculate_kpis(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Teljes bevétel", huf(kpis["total_revenue"]))
c2.metric("Eladott mennyiség", f'{kpis["units_sold"]:,.0f}'.replace(",", " "))
c3.metric("Rendelések száma", f'{kpis["orders"]:,}'.replace(",", " "))
c4.metric("Átlagos rendelési érték", huf(kpis["average_order_value"]))

if quality["excluded_from_analysis"]:
    st.info(
        f'{quality["excluded_duplicate_records"]} duplikált és '
        f'{quality["excluded_negative_records"]} negatív értékű rekord '
        "megmaradt a feldolgozott adatokban, de nem számít bele az "
        "alapértelmezett értékesítési KPI-kba és diagramokba."
    )

monthly = monthly_revenue(df)
products = product_performance(df)
categories = category_performance(df)

left, right = st.columns(2)
with left:
    st.plotly_chart(revenue_chart(monthly), use_container_width=True)
with right:
    st.plotly_chart(product_chart(products), use_container_width=True)
st.plotly_chart(category_chart(categories), use_container_width=True)

st.subheader("4. Feldolgozott adatok")
st.caption(
    "A hibás kötelező mezőket tartalmazó rekordok kimaradnak. "
    "Automatikus dátumértelmezésnél a kétértelmű dátumok nem kerülnek "
    "feldolgozásra. A duplikált és negatív értékű rekordok megmaradnak "
    "az exportban, de az alapértelmezett üzleti elemzésből kizárjuk őket."
)
st.dataframe(df, use_container_width=True)

st.subheader("5. Letöltések")
a, b = st.columns(2)
with a:
    st.download_button(
        "⬇️ Tisztított Excel letöltése",
        dataframe_to_excel(df),
        "smartreport_cleaned_data.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
with b:
    pdf = create_pdf_report(kpis, monthly, products, quality)
    st.download_button(
        "⬇️ PDF-riport letöltése",
        pdf,
        "smartreport_business_report.pdf",
        "application/pdf",
        use_container_width=True,
    )

st.caption("SmartReport MVP • Az eredményeket üzleti döntés előtt ellenőrizd.")
