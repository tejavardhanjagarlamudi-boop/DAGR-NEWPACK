"""Server-side PDF report generator using ReportLab (matching dashboard KPIs, charts, and recommendations)."""

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.analytics.reporting import DISCLAIMER


def build_pdf_report_bytes(
    *,
    dataset_name: str,
    run_id: str,
    planner_used: str,
    spec: Dict[str, Any],
    profile: Dict[str, Any],
    results: Dict[str, Any],
    narrative: str | None = None,
) -> bytes:
    """Render a complete corporate analytics PDF document as bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=46,
        leftMargin=46,
        topMargin=46,
        bottomMargin=46,
    )
    styles = getSampleStyleSheet()
    primary = colors.HexColor("#0F172A")
    accent = colors.HexColor("#2563EB")
    soft_bg = colors.HexColor("#F8FAFC")
    border = colors.HexColor("#CBD5E1")

    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=primary,
        spaceAfter=8,
    )
    sub_style = ParagraphStyle(
        "SubCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "H2Custom",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=accent,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "BodyCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )
    cell_hdr = ParagraphStyle("CellHdr", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.5, textColor=colors.white)
    cell_body = ParagraphStyle("CellBody", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, textColor=primary)

    story: List[Any] = []
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph("AI-Powered Business Analytics & Predictive Report", title_style))
    story.append(Paragraph(f"Dataset: <b>{dataset_name}</b> | Run ID: {run_id} | Planner: {planner_used} | Generated: {ts}", sub_style))
    story.append(Table([[""]], colWidths=[520], rowHeights=[2], style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), accent)])))
    story.append(Spacer(1, 10))

    # 1. Dataset & Workflow Summary
    story.append(Paragraph("1. Dataset & Workflow Overview", h2_style))
    nodes = spec.get("nodes", [])
    story.append(
        Paragraph(
            f"Records scanned: <b>{profile.get('rows', 0)}</b> | Columns: <b>{profile.get('column_count', 0)}</b> | "
            f"Quality score: <b>{profile.get('quality_score', 0):.1f}/100</b> | "
            f"Date range: <b>{profile.get('date_range', {}).get('start') or 'N/A'}</b> to <b>{profile.get('date_range', {}).get('end') or 'N/A'}</b><br/>"
            f"Executed LangGraph nodes ({len(nodes)}): {', '.join(nodes)}",
            body_style,
        )
    )
    if narrative:
        story.append(Spacer(1, 6))
        story.append(Paragraph(narrative, body_style))

    # 2. Key Statistics (Observed Actuals)
    kpis = results.get("kpis", {})
    if kpis:
        story.append(Paragraph("2. Observed Business Statistics (Actual Data)", h2_style))
        rows_data = [[Paragraph("Metric", cell_hdr), Paragraph("Observed Value", cell_hdr)]]
        for k, v in kpis.items():
            label = k.replace("_", " ").title()
            val_str = f"{v:,.2f}" if isinstance(v, float) else str(v)
            rows_data.append([Paragraph(label, cell_body), Paragraph(val_str, cell_body)])
        tbl = Table(rows_data, colWidths=[260, 260])
        tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), primary),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft_bg]),
                ("BOX", (0, 0), (-1, -1), 0.75, border),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, border),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(tbl)

    # 3. Embedded Rendered Charts
    charts = results.get("charts_config", [])
    if charts:
        story.append(Paragraph("3. Visual Analytics & Forecast Charts", h2_style))
        for ch in charts:
            p = Path(ch.get("path", ""))
            if p.exists():
                story.append(Paragraph(f"<b>{ch.get('title', ch.get('id', 'Chart'))}</b>", body_style))
                story.append(Spacer(1, 4))
                story.append(Image(str(p), width=500, height=220, kind="proportional"))
                story.append(Spacer(1, 8))

    # 4. Model Comparison & Forecast Table
    forecast = results.get("forecast", {})
    if forecast:
        story.append(Paragraph("4. Predictive Model Comparison & Forecast (Separated from Actuals)", h2_style))
        story.append(
            Paragraph(
                f"Validation method: <b>{forecast.get('validation_method', 'rolling_origin')}</b> | "
                f"Selected model (lowest MAE): <b>{forecast.get('best_model')}</b> | "
                f"Empirical 95% interval coverage: <b>{forecast.get('empirical_coverage_pct', 'N/A')}%</b>",
                body_style,
            )
        )
        story.append(Spacer(1, 6))

        comp = forecast.get("model_comparison", {})
        if comp:
            comp_rows = [[Paragraph("Model", cell_hdr), Paragraph("MAE", cell_hdr), Paragraph("RMSE", cell_hdr), Paragraph("MAPE (%)", cell_hdr)]]
            for name, m in comp.items():
                comp_rows.append([
                    Paragraph(name, cell_body),
                    Paragraph(f"{m.get('MAE', 0):,.2f}", cell_body),
                    Paragraph(f"{m.get('RMSE', 0):,.2f}", cell_body),
                    Paragraph(f"{m.get('MAPE', 0):.2f}%", cell_body),
                ])
            ctbl = Table(comp_rows, colWidths=[190, 110, 110, 110])
            ctbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), accent),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft_bg]),
                    ("BOX", (0, 0), (-1, -1), 0.75, border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, border),
                ])
            )
            story.append(ctbl)
            story.append(Spacer(1, 8))

        pts = forecast.get("forecast_points", [])
        if pts:
            fc_rows = [[Paragraph("Month", cell_hdr), Paragraph("Forecast", cell_hdr), Paragraph("Lower 95%", cell_hdr), Paragraph("Upper 95%", cell_hdr)]]
            for pt in pts:
                fc_rows.append([
                    Paragraph(str(pt["month"]), cell_body),
                    Paragraph(f"{pt['forecast']:,.2f}", cell_body),
                    Paragraph(f"{pt['lower_95']:,.2f}", cell_body),
                    Paragraph(f"{pt['upper_95']:,.2f}", cell_body),
                ])
            ftbl = Table(fc_rows, colWidths=[130, 130, 130, 130])
            ftbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), primary),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft_bg]),
                    ("BOX", (0, 0), (-1, -1), 0.75, border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, border),
                ])
            )
            story.append(ftbl)

    # 5. Risk Flags & Recommendations
    risk = results.get("risk", {})
    if risk:
        story.append(Paragraph("5. Risk & Anomaly Screening", h2_style))
        anoms = risk.get("anomalies", [])
        if anoms:
            for a in anoms:
                story.append(Paragraph(f"- [{a['severity'].upper()}] {a['explanation']}", body_style))
        else:
            story.append(Paragraph("No anomalous months flagged (|z| > 2.0).", body_style))

    recs = results.get("recommendations", [])
    if recs:
        story.append(Paragraph("6. Prescriptive Recommendations", h2_style))
        for r in recs:
            story.append(Paragraph(f"- <b>{r['title']}</b> ({r['metric_cited']}): {r['detail']}", body_style))

    story.append(Paragraph("7. Methodology & Limitations", h2_style))
    story.append(
        Paragraph(
            "Workflow planning uses metadata-only schemas validated against an approved operation registry and executed by LangGraph. "
            "Prediction intervals approximate future error spread from expanding rolling-origin validation residuals (forecast +/- 1.96 * RMSE). "
            f"{results.get('disclaimer', DISCLAIMER)}",
            body_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
