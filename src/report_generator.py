from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)


def register_hungarian_font():
    regular_candidates = [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibri.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    bold_candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    regular = next((p for p in regular_candidates if p.exists()), None)
    bold = next((p for p in bold_candidates if p.exists()), regular)
    if regular is None:
        raise FileNotFoundError("Nem található Unicode betűtípus a PDF-generáláshoz.")
    if "SmartReportFont" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("SmartReportFont", str(regular)))
    if "SmartReportFont-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("SmartReportFont-Bold", str(bold)))
    return "SmartReportFont", "SmartReportFont-Bold"


def fmt(value):
    try:
        return f"{float(value):,.0f}".replace(",", " ")
    except (TypeError, ValueError):
        return str(value)


def make_table(rows, widths, font, bold):
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243B53")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), bold),
        ("FONTNAME", (0, 1), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F3F6F9")]),
    ]))
    return table


def create_pdf_report(kpis, monthly, products, quality_report=None):
    buffer = BytesIO()
    font, bold = register_hungarian_font()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=34, leftMargin=34,
        topMargin=34, bottomMargin=34
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "SRTitle", parent=styles["Title"], fontName=bold,
        fontSize=19, leading=24, alignment=TA_CENTER,
        textColor=colors.HexColor("#243B53"), spaceAfter=14
    )
    heading = ParagraphStyle(
        "SRHeading", parent=styles["Heading2"], fontName=bold,
        fontSize=12, leading=15, textColor=colors.HexColor("#243B53"),
        spaceBefore=10, spaceAfter=6
    )
    small = ParagraphStyle(
        "SRSmall", parent=styles["BodyText"], fontName=font,
        fontSize=7, leading=9
    )

    story = [
        Paragraph("SmartReport – Üzleti riport", title),
        Paragraph("Üzleti összefoglaló", heading),
        make_table([
            ["Mutató", "Érték"],
            ["Teljes bevétel", f'{fmt(kpis.get("total_revenue", 0))} Ft'],
            ["Eladott mennyiség", fmt(kpis.get("units_sold", 0))],
            ["Rendelések száma", str(kpis.get("orders", 0))],
            ["Átlagos rendelési érték",
             f'{fmt(kpis.get("average_order_value", 0))} Ft'],
        ], [270, 220], font, bold),
        Spacer(1, 8),
    ]

    if quality_report:
        q = quality_report
        story += [
            Paragraph("Adatminőségi összefoglaló", heading),
            make_table([
                ["Mutató", "Darab"],
                ["Eredeti sorok", str(q.get("original_rows", 0))],
                ["Feldolgozható sorok", str(q.get("processed_rows", 0))],
                ["Kihagyott sorok", str(q.get("skipped_rows", 0))],
                ["Hiányzó értékek", str(q.get("missing_values", 0))],
                ["Hibás dátumok", str(q.get("invalid_dates", 0))],
                ["Kétértelmű dátumok", str(q.get("ambiguous_dates", 0))],
                ["Duplikált sorok", str(q.get("duplicate_rows", 0))],
                ["Negatív mennyiségek", str(q.get("negative_quantities", 0))],
                ["Negatív egységárak", str(q.get("negative_prices", 0))],
                ["Hibás numerikus értékek", str(q.get("invalid_numeric_values", 0))],
                ["Duplikáció miatt kizárt rekordok",
                 str(q.get("excluded_duplicate_records", 0))],
                ["Negatív érték miatt kizárt rekordok",
                 str(q.get("excluded_negative_records", 0))],
                ["Összes kizárt rekord az elemzésből",
                 str(q.get("excluded_from_analysis", 0))],
            ], [330, 160], font, bold),
            Spacer(1, 8),
        ]

        issues = q.get("issues")
        if isinstance(issues, pd.DataFrame) and not issues.empty:
            issue_rows = [["Sor", "Oszlop", "Probléma", "Eredeti érték"]]
            for _, row in issues.iterrows():
                issue_rows.append([
                    str(row.get("Sor", "")),
                    Paragraph(escape(str(row.get("Oszlop", ""))), small),
                    Paragraph(escape(str(row.get("Probléma", ""))), small),
                    Paragraph(escape(str(row.get("Eredeti érték", ""))), small),
                ])
            issue_table = Table(
                issue_rows, colWidths=[35, 75, 205, 175], repeatRows=1
            )
            issue_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8A3B12")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), bold),
                ("FONTNAME", (0, 1), (-1, -1), font),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#FFF7ED")]),
            ]))
            story += [
                Paragraph("Részletes hibák és figyelmeztetések", heading),
                issue_table, Spacer(1, 8),
            ]

    monthly_rows = [["Hónap", "Bevétel (Ft)"]]
    for _, row in monthly.iterrows():
        monthly_rows.append([str(row["month"]), fmt(row["revenue"])])
    story += [
        Paragraph("Havi bevétel", heading),
        make_table(monthly_rows, [250, 240], font, bold),
        Paragraph("Legjobb termékek", heading),
    ]

    product_rows = [["Termék", "Mennyiség", "Bevétel (Ft)"]]
    for _, row in products.iterrows():
        product_rows.append([
            Paragraph(escape(str(row["product"])), small),
            fmt(row["quantity"]), fmt(row["revenue"]),
        ])
    story += [
        make_table(product_rows, [250, 100, 140], font, bold),
        Spacer(1, 10),
        Paragraph(
            "Automatikusan generált riport. Az adatokat üzleti döntés előtt "
            "ellenőrizni kell. A negatív értékű és duplikált rekordok "
            "megmaradnak a tisztított adatokban, de az alapértelmezett "
            "értékesítési mutatók nem tartalmazzák őket.",
            small,
        ),
    ]
    doc.build(story)
    return buffer.getvalue()
