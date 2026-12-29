"""ReportLab PDF generator for SEYONEX AI Approval Packages and Audit Reports."""

from io import BytesIO
from typing import Any, Dict
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def render_approval_package_pdf(package_json: Dict[str, Any]) -> bytes:
    """Render an enterprise-grade PDF report from a validated approval package JSON."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        rightMargin=44,
        leftMargin=44,
        topMargin=44,
        bottomMargin=44,
        title=f"SEYONEX AI Approval Report - {package_json.get('incident_id', '')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SeyonexTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0c1838"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "SeyonexSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#ea580c"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "SeyonexH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#0c1838"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "SeyonexBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4,
    )

    story = []
    pkg_id = escape(str(package_json.get("package_id", "N/A")))
    inc_id = escape(str(package_json.get("incident_id", "N/A")))

    story.append(Paragraph(f"SEYONEX AI — Remediation Approval Package ({pkg_id})", title_style))
    story.append(
        Paragraph(
            "AUTONOMOUS INCIDENT INTELLIGENCE &amp; REMEDIATION ADVISORY SYSTEM · STRICTLY READ-ONLY (execution_permitted = false)",
            subtitle_style,
        )
    )

    overview_rows = [
        ["Incident ID", inc_id, "Package Status", str(package_json.get("status", "PENDING_HUMAN_APPROVAL"))],
        ["Severity", str(package_json.get("severity", "HIGH")), "Failure Domain", str(package_json.get("failure_domain", "UNKNOWN"))],
        [
            "Confidence",
            f"{package_json.get('confidence_assessment', {}).get('overall_score', 0.0)} ({package_json.get('confidence_assessment', {}).get('classification', 'N/A')})",
            "Execution Permitted",
            str(package_json.get("execution_permitted", False)),
        ],
    ]
    tbl = Table(overview_rows, colWidths=[95, 165, 110, 150])
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(tbl)
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Root Cause Diagnosis", h2_style))
    story.append(Paragraph(escape(str(package_json.get("probable_root_cause", ""))), body_style))
    story.append(Paragraph(escape(str(package_json.get("causal_explanation", ""))), body_style))

    causal_chain = (package_json.get("root_cause") or {}).get("causal_chain") or []
    if causal_chain:
        story.append(Paragraph("2. Causal Chain", h2_style))
        for step in causal_chain:
            story.append(
                Paragraph(
                    f"• Step {escape(str(step.get('step', '')))} ({escape(str(step.get('stage', '')))}): "
                    f"{escape(str(step.get('detail', '')))} [{escape(str(step.get('evidence_id', '')))}]",
                    body_style,
                )
            )

    story.append(Paragraph("3. Recommended Action (Advisory Only — Never Executed)", h2_style))
    rec = package_json.get("recommended_action") or {}
    story.append(Paragraph(f"<b>Action:</b> {escape(str(rec.get('description', package_json.get('remediation_recommendation', ''))))}", body_style))
    if rec.get("technical_explanation"):
        story.append(Paragraph(f"<b>Explanation:</b> {escape(str(rec.get('technical_explanation')))}", body_style))
    story.append(Paragraph(f"<b>Risk Severity:</b> {escape(str(package_json.get('risk_severity', 'MEDIUM')))}", body_style))

    for title, key in [
        ("4. Potential Risks", "risks"),
        ("5. Expected Impact", "expected_impact"),
        ("6. Validation Plan", "validation_plan"),
        ("7. Rollback Plan", "rollback_plan"),
    ]:
        items = package_json.get(key) or []
        if items:
            story.append(Paragraph(title, h2_style))
            for item in items:
                story.append(Paragraph(f"• {escape(str(item))}", body_style))

    ev_refs = package_json.get("evidence_references") or []
    story.append(Paragraph(f"8. Evidence Provenance ({len(ev_refs)} Verified Records)", h2_style))
    for ref in ev_refs[:10]:
        story.append(
            Paragraph(
                f"• <b>{escape(str(ref.get('evidence_id')))}</b> ({escape(str(ref.get('source_type')))}) "
                f"[ref: {escape(str(ref.get('reference_id')))}]: {escape(str(ref.get('summary')))}",
                body_style,
            )
        )

    approval = package_json.get("approval") or {}
    story.append(Paragraph("9. Human Approval Gate", h2_style))
    story.append(
        Paragraph(
            f"Status: {escape(str(approval.get('status', package_json.get('status'))))} | "
            f"Reviewer: {escape(str(approval.get('reviewer') or 'Pending'))} | "
            f"Decision: {escape(str(approval.get('decision') or 'None'))} | "
            f"execution_permitted=False",
            body_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
