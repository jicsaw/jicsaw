import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER

# Edit these to match the real business details before handing invoices to customers.
COMPANY_NAME = "Bhavani Agencies"
COMPANY_ADDRESS = "123 Anna Salai, Chennai, Tamil Nadu — 600002"
COMPANY_GSTIN = "33AAAAA0000A1Z5"

ACCENT = colors.HexColor("#b8712e")
BORDER = colors.HexColor("#e7e0d3")
TEXT_MUTED = colors.HexColor("#766f62")


def money(v):
    return f"{float(v or 0):,.2f}"


def build_invoice_pdf(invoice):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        topMargin=18 * mm, bottomMargin=18 * mm, leftMargin=18 * mm, rightMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], alignment=TA_CENTER, textColor=ACCENT, spaceAfter=4)
    small = ParagraphStyle("Small", parent=styles["Normal"], fontSize=9, textColor=TEXT_MUTED)
    normal = styles["Normal"]

    doc_title = "TAX INVOICE" if invoice.invoice_typ == "TAX_INVOICE" else "BILL OF SUPPLY"

    story = []
    story.append(Paragraph(COMPANY_NAME, title_style))
    story.append(Paragraph(COMPANY_ADDRESS, small))
    story.append(Paragraph(f"GSTIN: {COMPANY_GSTIN}", small))
    story.append(Spacer(1, 10))
    story.append(Paragraph(doc_title, ParagraphStyle("Doc", parent=styles["Heading2"], alignment=TA_CENTER)))
    story.append(Spacer(1, 10))

    meta = Table([
        ["Invoice No.", str(invoice.invoice_no or ""), "Invoice Date", invoice.invoice_date.strftime("%d-%m-%Y") if invoice.invoice_date else ""],
        ["Bill To", invoice.customer_name or "", "Phone", str(invoice.phone_no or "")],
        ["Payment Type", invoice.payment_typ or "", "Payment Status", invoice.payment_status or ""],
    ], colWidths=[85, 130, 85, 130])
    meta.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), TEXT_MUTED),
        ("TEXTCOLOR", (2, 0), (2, -1), TEXT_MUTED),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta)
    story.append(Spacer(1, 14))

    is_tax_invoice = invoice.invoice_typ == "TAX_INVOICE"
    if is_tax_invoice:
        header = ["#", "Product", "HSN", "Qty", "Rate", "Taxable Value", "CGST", "SGST", "Total"]
        col_widths = [18, 120, 45, 30, 45, 65, 45, 45, 55]
    else:
        header = ["#", "Particulars", "Qty", "Rate", "Amount"]
        col_widths = [25, 220, 40, 60, 80]

    rows = [header]
    for i, item in enumerate(invoice.items, start=1):
        name = item.product.prod_name if item.product else ""
        if is_tax_invoice:
            hsn = item.product.hsqc_code if item.product else ""
            total = float(item.taxable_value or 0) + float(item.cgst_amt or 0) + float(item.sgst_amt or 0)
            rows.append([
                str(i), name, hsn or "", str(item.inv_prod_quantity or 0), money(item.rate),
                money(item.taxable_value), money(item.cgst_amt), money(item.sgst_amt), money(total),
            ])
        else:
            rows.append([str(i), name, str(item.inv_prod_quantity or 0), money(item.rate), money(item.price)])

    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3eee5")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    table.setStyle(TableStyle(style))
    story.append(table)
    story.append(Spacer(1, 14))

    totals_rows = [["Taxable Amount", money(invoice.taxable_amt)]]
    if is_tax_invoice:
        totals_rows.append(["CGST", money(invoice.cgst_amt)])
        totals_rows.append(["SGST", money(invoice.sgst_amt)])
        if invoice.igst_amt:
            totals_rows.append(["IGST", money(invoice.igst_amt)])
    totals_rows.append(["Grand Total", money(invoice.invoice_amt)])
    totals_rows.append(["Amount Paid", money(invoice.amt_paid)])
    totals_rows.append(["Balance Due", money(invoice.amt_balance)])

    totals = Table(totals_rows, colWidths=[120, 90], hAlign="RIGHT")
    totals.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, -3), (-1, -3), 0.75, BORDER),
        ("FONTNAME", (0, -3), (-1, -3), "Helvetica-Bold"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(totals)
    story.append(Spacer(1, 24))
    story.append(Paragraph("This is a computer-generated document.", small))

    doc.build(story)
    buf.seek(0)
    return buf
