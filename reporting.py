"""PDF report generation shared by desktop workflow.

The module deliberately has no dependency on Streamlit or the GUI.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _table(rows, widths=None):
    result = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173B4D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C7D2D8")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return result


def build_pdf_report(saved: dict) -> bytes:
    """Return a portable PDF audit record for a completed charge calculation."""
    result = saved["result"]
    elements = saved["elements"]
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=14 * mm, leftMargin=14 * mm,
        topMargin=14 * mm, bottomMargin=14 * mm,
        title="M-Alloy-CAL Charge Calculation Report", author="M-Alloy-CAL",
    )
    styles = getSampleStyleSheet()
    note = ParagraphStyle(
        "ReportNote", parent=styles["BodyText"], fontSize=8, leading=10,
        textColor=colors.HexColor("#555555"),
    )
    story = [
        Paragraph("M-Alloy-CAL", styles["Title"]),
        Paragraph("Aluminium Foundry Charge Calculation Report", styles["Heading2"]),
        Paragraph("Engineering calculation record — not a production instruction.", note),
        Paragraph(f"Calculation timestamp: {escape(str(saved.get('timestamp', 'Not recorded')))}", note),
        Spacer(1, 4 * mm),
        Paragraph("1. Selected setup", styles["Heading2"]),
    ]
    setup = [
        ["Alloy", f"{saved.get('alloy_designation', '')} — {saved.get('alloy_family', '')}"],
        ["Casting / supply route", saved.get("casting_route", "Not specified")],
        ["Composition route", saved.get("composition_route", "")],
        ["Calculation basis", saved.get("calculation_basis", "")],
        ["Required final batch", f"{saved['batch_g']:.3f} g"],
    ]
    if saved.get("metal_yield_pct") is not None:
        setup.append(["Measured overall metal yield", f"{saved['metal_yield_pct']:.4f} %"])
    story.append(_table(setup, [55 * mm, 115 * mm]))
    story += [Spacer(1, 3 * mm), Paragraph("2. Target and base-metal chemistry", styles["Heading2"])]
    chemistry = [["Element", "Target (wt.%)", "Base assay (wt.%)", "Recovery (%)"]]
    for element in elements:
        recovery = saved.get("element_recovery_pct", {}).get(element)
        chemistry.append([
            element, f"{saved['target'][element]:.3f}",
            f"{saved['base'].get(element, 0):.3f}",
            f"{recovery:.4f}" if recovery is not None else "—",
        ])
    story.append(_table(chemistry, [30 * mm, 48 * mm, 48 * mm, 44 * mm]))
    story += [Spacer(1, 3 * mm), Paragraph("3. Master-alloy assays entered (wt.%)", styles["Heading2"])]
    assay = [["Material", "Element", "Assay (wt.%)"]]
    for material in saved["master_alloys"]:
        for element in elements:
            assay.append([escape(material["name"]), element, f"{material['composition'].get(element, 0):.3f}"])
    story.append(_table(assay))
    story += [Spacer(1, 3 * mm), Paragraph("4. Calculated charge sheet", styles["Heading2"])]
    gross = result.get("total_charge_g", result["batch_g"])
    charges = [["Material", "Charge (g)"], ["Base metal / returns", f"{result['base_metal_g']:.3f}"]]
    charges.extend([[escape(item["name"]), f"{item['g']:.3f}"] for item in result["master_alloys"]])
    charges.append(["Total gross charge", f"{gross:.3f}"])
    if "final_metal_g" in result:
        charges.append(["Required recovered metal", f"{result['final_metal_g']:.3f}"])
    story.append(_table(charges, [100 * mm, 70 * mm]))
    story += [Spacer(1, 3 * mm), Paragraph("5. Calculated final chemistry", styles["Heading2"])]
    final_rows = [["Element", "Target (wt.%)", "Calculated (wt.%)", "Difference (wt.%)"]]
    for element in elements:
        actual = result["achieved_wt_pct"][element]
        target = saved["target"][element]
        final_rows.append([element, f"{target:.4f}", f"{actual:.4f}", f"{actual-target:+.4f}"])
    story.append(_table(final_rows))

    database_path = Path(__file__).resolve().parent / "data" / "aluminium_cast_alloys.json"
    try:
        database = json.loads(database_path.read_text(encoding="utf-8"))
        sources = database.get("data_sources", [])
    except (OSError, json.JSONDecodeError):
        sources = []
    if sources:
        story += [Spacer(1, 4 * mm), Paragraph("6. Source documents and standards links", styles["Heading2"])]
        for source in sources:
            url = source.get("url", "")
            if not url:
                continue
            publisher = escape(str(source.get("publisher", "Reference")))
            document = escape(str(source.get("document", source.get("source_id", "Source"))))
            safe_url = escape(str(url))
            story.append(Paragraph(
                f'<link href="{safe_url}" color="#075B9A">{publisher} — {document}</link><br/>{safe_url}',
                note,
            ))

    story += [
        Spacer(1, 4 * mm), Paragraph("Important limitations", styles["Heading2"]),
        Paragraph(
            "This report records user-entered data and software outputs. It does not validate laboratory "
            "assays, supplier certificates, standards compliance, process yield, element recovery or "
            "metallurgical suitability. Actual mode uses user-provided measured factors and does not "
            "separately model oxide, dross or slag streams. Confirm all data and obtain qualified "
            "metallurgical and plant approval before production use.", note,
        ),
    ]
    doc.build(story)
    return buffer.getvalue()
