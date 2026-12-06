import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

from app.core.config import settings


class ReportGenerator:
    """Generate professional PDF compliance reports."""

    NAVY = colors.HexColor("#0B1F3A")
    BLUE = colors.HexColor("#1565C0")
    TEAL = colors.HexColor("#00A6A6")
    GREEN = colors.HexColor("#16A34A")
    YELLOW = colors.HexColor("#F59E0B")
    RED = colors.HexColor("#DC2626")
    GRAY = colors.HexColor("#6B7280")
    LIGHT = colors.HexColor("#F3F4F6")

    STATUS_COLOR = {
        "PASS": GREEN,
        "REVIEW": YELLOW,
        "VIOLATION": RED,
        "NOT_APPLICABLE": GRAY,
    }

    def __init__(self):
        self.report_dir = Path(settings.REPORT_DIR)
        self.report_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    def generate(self, inspection: Dict[str, Any]) -> str:
        """Generate PDF for one inspection. Returns the file path."""

        report_id = uuid.uuid4().hex[:10]
        filename = f"legallens_report_{report_id}.pdf"
        filepath = self.report_dir / filename

        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title="LegalLens Compliance Report",
            author="LegalLens",
        )

        styles = self._styles()
        story: List[Any] = []

        # ---------- Header ----------
        story.append(self._header(styles))
        story.append(Spacer(1, 6 * mm))

        # ---------- Inspection metadata ----------
        story.append(self._section_title("Inspection Details", styles))
        story.append(self._inspection_meta_table(inspection, styles))
        story.append(Spacer(1, 6 * mm))

        # ---------- Overall status banner ----------
        story.append(self._overall_banner(inspection, styles))
        story.append(Spacer(1, 6 * mm))

        # ---------- Annotated evidence ----------
        annotated_url = inspection.get("annotated_image_url") or ""
        image_path = self._resolve_annotated_path(annotated_url, inspection)
        if image_path and Path(image_path).exists():
            story.append(self._section_title("Evidence — Annotated Image", styles))
            story.append(self._embedded_image(image_path))
            story.append(Spacer(1, 6 * mm))

        # ---------- Compliance findings ----------
        story.append(self._section_title("Compliance Findings", styles))
        story.append(self._findings_table(inspection, styles))
        story.append(Spacer(1, 6 * mm))

        # ---------- Detected declarations ----------
        story.append(self._section_title("Detected Declarations", styles))
        story.append(self._declarations_table(inspection, styles))
        story.append(Spacer(1, 6 * mm))

        # ---------- Violations narrative ----------
        violations = self._violation_list(inspection)
        if violations:
            story.append(self._section_title("Violation Details", styles))
            for i, v in enumerate(violations, 1):
                story.append(self._violation_paragraph(i, v, styles))
            story.append(Spacer(1, 4 * mm))

        # ---------- Officer remarks ----------
        story.append(self._section_title("Inspector / Officer Remarks", styles))
        story.append(self._remarks_box(styles))
        story.append(Spacer(1, 6 * mm))

        # ---------- Footer ----------
        story.append(self._footer_block(styles))

        doc.build(story, onFirstPage=self._page_footer,
                  onLaterPages=self._page_footer)
        return str(filepath)

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------
    def _styles(self):
        s = getSampleStyleSheet()
        s.add(ParagraphStyle(
            name="LLTitle", parent=s["Title"],
            fontName="Helvetica-Bold", fontSize=22, textColor=self.NAVY,
            alignment=TA_LEFT, spaceAfter=2,
        ))
        s.add(ParagraphStyle(
            name="LLSubtitle", parent=s["Normal"],
            fontName="Helvetica", fontSize=10, textColor=self.GRAY,
            alignment=TA_LEFT, spaceAfter=0,
        ))
        s.add(ParagraphStyle(
            name="LLSectionTitle", parent=s["Heading2"],
            fontName="Helvetica-Bold", fontSize=13, textColor=self.NAVY,
            spaceBefore=4, spaceAfter=4,
        ))
        s.add(ParagraphStyle(
            name="LLBody", parent=s["Normal"],
            fontName="Helvetica", fontSize=10, textColor=colors.black,
            leading=14,
        ))
        s.add(ParagraphStyle(
            name="LLSmall", parent=s["Normal"],
            fontName="Helvetica", fontSize=9, textColor=self.GRAY,
        ))
        s.add(ParagraphStyle(
            name="LLMono", parent=s["Normal"],
            fontName="Courier", fontSize=9, textColor=colors.black,
        ))
        return s

    # ------------------------------------------------------------------
    # Header / footer
    # ------------------------------------------------------------------
    def _header(self, styles):
        data = [[
            Paragraph(
                '<font color="#1565C0"><b>LegalLens</b></font>'
                '  <font color="#00A6A6" size="9">AI COMPLIANCE</font>',
                styles["LLTitle"],
            ),
            Paragraph(
                '<font color="#6B7280" size="8">AI-Based Legal Metrology<br/>'
                'Compliance Checking System</font>',
                ParagraphStyle("Right", parent=styles["LLSubtitle"], alignment=TA_RIGHT),
            ),
        ]]
        t = Table(data, colWidths=[110 * mm, 60 * mm])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("LINEBELOW", (0, 0), (-1, -1), 1, self.NAVY),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        return t

    def _page_footer(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(self.GRAY)
        canvas.drawString(
            18 * mm, 12 * mm,
            "LegalLens — Prototype · Not a substitute for legal advice",
        )
        canvas.drawRightString(
            A4[0] - 18 * mm, 12 * mm,
            f"Page {doc.page}",
        )
        canvas.setStrokeColor(self.LIGHT)
        canvas.line(18 * mm, 15 * mm, A4[0] - 18 * mm, 15 * mm)
        canvas.restoreState()

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------
    def _section_title(self, text, styles):
        return Paragraph(text, styles["LLSectionTitle"])

    def _inspection_meta_table(self, inspection, styles):
        created = inspection.get("created_at", "")
        try:
            created = datetime.fromisoformat(created).strftime("%d %b %Y, %H:%M")
        except Exception:
            pass

        rows = [
            ["Inspection ID", inspection.get("id", "—")[:18] + "…",
             "Date", created or "—"],
            ["Product", inspection.get("product_name", "—"),
             "Category", inspection.get("product_category", "—")],
            ["Inspector", inspection.get("inspector_name", "Not signed"),
             "Rule Version", inspection.get("rule_version", "1.0")],
        ]
        data = [[
            Paragraph(f'<b>{c}</b>', styles["LLSmall"]) if i % 2 == 0
            else Paragraph(str(c), styles["LLBody"])
            for i, c in enumerate(row)
        ] for row in rows]

        t = Table(data, colWidths=[30 * mm, 55 * mm, 30 * mm, 55 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.LIGHT),
            ("BACKGROUND", (2, 0), (2, -1), self.LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        return t

    def _overall_banner(self, inspection, styles):
        status = (inspection.get("overall_status") or "REVIEW").upper()
        score = inspection.get("compliance_score", 0)
        color = self.STATUS_COLOR.get(status, self.GRAY)

        label = {
            "PASS": "COMPLIANT",
            "VIOLATION": "NON-COMPLIANT",
            "REVIEW": "REVIEW REQUIRED",
            "NOT_APPLICABLE": "NOT APPLICABLE",
        }.get(status, status)

        text = f'<font color="white" size="14"><b>OVERALL STATUS: {label}</b></font>' \
               f'<br/><font color="white" size="10">Compliance score: {score}%</font>'

        data = [[Paragraph(text, styles["LLBody"])]]
        t = Table(data, colWidths=[170 * mm], rowHeights=[18 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), color),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ]))
        return t

    def _embedded_image(self, path):
        # Fit into 170mm width, cap height
        from PIL import Image as PILImage
        try:
            with PILImage.open(path) as im:
                w, h = im.size
            max_w = 170 * mm
            ratio = h / w if w else 0.6
            target_w = max_w
            target_h = target_w * ratio
            max_h = 120 * mm
            if target_h > max_h:
                target_h = max_h
                target_w = target_h / ratio
            return RLImage(path, width=target_w, height=target_h)
        except Exception:
            return RLImage(path, width=170 * mm, height=100 * mm)

    def _findings_table(self, inspection, styles):
        findings = inspection.get("compliance", {}).get("findings") \
            if isinstance(inspection.get("compliance"), dict) \
            else inspection.get("findings", [])

        if not findings:
            return Paragraph("No findings recorded.", styles["LLBody"])

        header = ["#", "Rule", "Legal Ref.", "Status", "Reason"]
        data = [[Paragraph(f'<b>{h}</b>', styles["LLSmall"]) for h in header]]

        for i, f in enumerate(findings, 1):
            status = f.get("status", "REVIEW")
            color = self.STATUS_COLOR.get(status, self.GRAY)
            status_cell = Paragraph(
                f'<font color="{self._hex(color)}"><b>{status}</b></font>',
                styles["LLSmall"],
            )
            data.append([
                Paragraph(str(i), styles["LLSmall"]),
                Paragraph(f.get("rule_name", "—"), styles["LLBody"]),
                Paragraph(f.get("legal_reference", "—"), styles["LLSmall"]),
                status_cell,
                Paragraph(f.get("reason", "—") or "—", styles["LLSmall"]),
            ])

        t = Table(data, colWidths=[8 * mm, 48 * mm, 28 * mm, 22 * mm, 64 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), self.LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    def _declarations_table(self, inspection, styles):
        d = inspection.get("declarations") or {}
        if not d:
            # fall back to old key
            d = inspection.get("declarations") or {}

        def fmt_mrp(m):
            if not m or m.get("value") is None:
                return "—"
            s = f"₹{m['value']}"
            if m.get("inclusive_of_taxes"):
                s += " (incl. taxes)"
            return s

        def fmt_qty(q):
            if not q or q.get("value") is None:
                return "—"
            return f"{q['value']} {q.get('unit') or ''}".strip()

        def val(*path):
            cur = d
            for p in path:
                if not isinstance(cur, dict):
                    return None
                cur = cur.get(p)
            return cur

        rows = [
            ("MRP", fmt_mrp(val("mrp"))),
            ("Net Quantity", fmt_qty(val("net_quantity"))),
            ("Manufacturer", val("manufacturer", "value") or "—"),
            ("Packer", val("packer", "value") or "—"),
            ("Importer", val("importer", "value") or "—"),
            ("Generic Name", val("generic_name", "value") or "—"),
            ("Packing Date", val("packing_date", "value") or "—"),
            ("Country of Origin", val("country_of_origin", "value") or "—"),
            ("Consumer Email", val("consumer_care", "email") or "—"),
            ("Consumer Phone", val("consumer_care", "phone") or "—"),
            ("Unit Sale Price", fmt_mrp(val("unit_sale_price"))),
            ("Address", val("address", "value") or "—"),
        ]

        data = [[
            Paragraph(f'<b>{k}</b>', styles["LLSmall"]),
            Paragraph(str(v), styles["LLBody"]),
        ] for k, v in rows]

        t = Table(data, colWidths=[55 * mm, 115 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def _violation_list(self, inspection):
        violations = inspection.get("violations")
        if isinstance(violations, list) and violations:
            return violations

        # fall back: derive from compliance findings
        comp = inspection.get("compliance")
        if isinstance(comp, dict):
            return [f for f in comp.get("findings", []) if f.get("status") == "VIOLATION"]
        return []

    def _violation_paragraph(self, index, v, styles):
        name = v.get("rule_name", "Unknown")
        ref = v.get("legal_reference", "—")
        reason = v.get("reason", "—")
        sev = v.get("severity", "—")

        text = (
            f'<b>{index}. {name}</b><br/>'
            f'<font color="#6B7280">Legal reference:</font> {ref}<br/>'
            f'<font color="#6B7280">Severity:</font> '
            f'<font color="#DC2626"><b>{sev}</b></font><br/>'
            f'<font color="#6B7280">Reason:</font> {reason}'
        )
        box = Table([[Paragraph(text, styles["LLBody"])]],
                    colWidths=[170 * mm])
        box.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#FCA5A5")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF2F2")),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        return KeepTogether([box, Spacer(1, 3 * mm)])

    def _remarks_box(self, styles):
        text = (
            '<font color="#6B7280">Inspector remarks:</font><br/><br/>'
            '<br/><br/><br/><br/>'
            '<font color="#6B7280">Signature: ______________________'
            '   Date: ______________</font>'
        )
        box = Table([[Paragraph(text, styles["LLBody"])]],
                    colWidths=[170 * mm])
        box.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        return box

    def _footer_block(self, styles):
        text = (
            '<font color="#6B7280" size="8">'
            'This report is generated by LegalLens, an AI-based decision-support system. '
            'It does not constitute a legal notice. Final enforcement decisions rest with '
            'authorised officers under the Legal Metrology Act, 2009.<br/><br/>'
            f'Generated on {datetime.now().strftime("%d %b %Y, %H:%M")} · '
            'Rule version 1.0 · LegalLens Prototype'
            '</font>'
        )
        return Paragraph(text, styles["LLSmall"])

    # ------------------------------------------------------------------
    def _resolve_annotated_path(self, url, inspection):
        # URL like "http://localhost:8000/uploads/annotated_xxx.jpg"
        if url and "/uploads/" in url:
            fname = url.rsplit("/uploads/", 1)[-1]
            return os.path.join(settings.UPLOAD_DIR, fname)

        # Fallback: use image_path if the annotated one isn't saved
        path = inspection.get("image_path")
        if path and Path(path).exists():
            return path
        return None

    def _hex(self, color):
        return "#%02X%02X%02X" % (
            int(color.red * 255),
            int(color.green * 255),
            int(color.blue * 255),
        )