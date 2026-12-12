
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from django.http import HttpResponse

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
    KeepTogether,
)


# =====================================================
# MAIN PDF GENERATION FUNCTION
# =====================================================

def generate_quotation_pdf(quotation):

    buffer = BytesIO()

    # -------------------------------------------------
    # ASSET PATHS
    # -------------------------------------------------

    assets_dir = (
        Path(settings.BASE_DIR)
        / "frontend"
        / "assets"
    )

    header_path = assets_dir / "quotation_letterhead_header.png"

    stamp_path = assets_dir / "quotation_stamp_signature.png"

    if not header_path.exists():
        raise FileNotFoundError(
            f"Quotation header not found: {header_path}"
        )

    if not stamp_path.exists():
        raise FileNotFoundError(
            f"Company stamp/signature not found: {stamp_path}"
        )

    # -------------------------------------------------
    # PAGE SETTINGS
    # Original reference: US Letter (612 x 792 pt)
    # -------------------------------------------------

    PAGE_WIDTH, PAGE_HEIGHT = letter

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=48,
        rightMargin=48,
        topMargin=112,
        bottomMargin=150,
        title=f"Quotation - {quotation.quotation_number}",
        author="MR. IT INFRA TECHNOLOGIES",
    )

    # -------------------------------------------------
    # FONT CONFIGURATION
    # -------------------------------------------------

    regular_font = "Helvetica"
    bold_font = "Helvetica-Bold"

    font_candidates = [
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ),
        (
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
        ),
    ]

    for regular_path, bold_path in font_candidates:

        if Path(regular_path).exists() and Path(bold_path).exists():

            try:
                registered = pdfmetrics.getRegisteredFontNames()

                if "MRITRegular" not in registered:
                    pdfmetrics.registerFont(
                        TTFont("MRITRegular", regular_path)
                    )

                if "MRITBold" not in registered:
                    pdfmetrics.registerFont(
                        TTFont("MRITBold", bold_path)
                    )

                regular_font = "MRITRegular"
                bold_font = "MRITBold"

                break

            except Exception:
                continue

    # -------------------------------------------------
    # STYLES
    # -------------------------------------------------

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="QuoteBody",
        fontName=regular_font,
        fontSize=10,
        leading=14,
        textColor=colors.black,
        alignment=TA_LEFT,
        spaceAfter=0,
        splitLongWords=True,
    ))

    styles.add(ParagraphStyle(
        name="QuoteBodyBold",
        fontName=bold_font,
        fontSize=10,
        leading=14,
        textColor=colors.black,
    ))

    styles.add(ParagraphStyle(
        name="QuoteSmall",
        fontName=regular_font,
        fontSize=9,
        leading=12,
        textColor=colors.black,
    ))

    styles.add(ParagraphStyle(
        name="QuoteSmallBold",
        fontName=bold_font,
        fontSize=9,
        leading=12,
        textColor=colors.black,
    ))

    styles.add(ParagraphStyle(
        name="QuoteCenter",
        fontName=regular_font,
        fontSize=9,
        leading=11,
        alignment=TA_CENTER,
    ))

    styles.add(ParagraphStyle(
        name="QuoteRight",
        fontName=regular_font,
        fontSize=9,
        leading=11,
        alignment=TA_RIGHT,
    ))

    styles.add(ParagraphStyle(
        name="TableHeader",
        fontName=bold_font,
        fontSize=9,
        leading=11,
        alignment=TA_CENTER,
    ))

    styles.add(ParagraphStyle(
        name="TableText",
        fontName=regular_font,
        fontSize=9,
        leading=11,
        alignment=TA_LEFT,
        wordWrap="CJK",
    ))

    styles.add(ParagraphStyle(
        name="TableCenter",
        parent=styles["TableText"],
        alignment=TA_CENTER,
    ))

    styles.add(ParagraphStyle(
        name="TableRight",
        parent=styles["TableText"],
        alignment=TA_RIGHT,
    ))

    styles.add(ParagraphStyle(
        name="TableTotal",
        fontName=bold_font,
        fontSize=9,
        leading=11,
        alignment=TA_RIGHT,
    ))

    # -------------------------------------------------
    # PAGE HEADER AND FOOTER
    # -------------------------------------------------

    def draw_page(canvas, document):

        canvas.saveState()

        # ORIGINAL COMPANY LETTERHEAD
        header = RLImage(
            str(header_path),
            width=PAGE_WIDTH,
            height=PAGE_WIDTH * 145 / 941,
        )

        header.drawOn(
            canvas,
            0,
            PAGE_HEIGHT - header.drawHeight,
        )

        # FOOTER BLUE LINE
        canvas.setStrokeColor(
            colors.HexColor("#102C78")
        )

        canvas.setLineWidth(3)

        footer_line_y = 144

        canvas.line(
            0,
            footer_line_y,
            PAGE_WIDTH,
            footer_line_y,
        )

        # FOOTER COMPANY ADDRESS
        canvas.setFillColor(colors.black)
        canvas.setFont(bold_font, 10)

        canvas.drawCentredString(
            PAGE_WIDTH / 2,
            119,
            "Rajanna Sircilla, Sircilla, H.No:- 5-12, "
            "24 Ward, 505301, Telangana State",
        )

        canvas.drawCentredString(
            PAGE_WIDTH / 2,
            101,
            "mritinfratechnologies@gmail.com , "
            "www.mritinfratechnologies.com",
        )

        canvas.restoreState()

    # -------------------------------------------------
    # STORY CONTENT
    # -------------------------------------------------

    story = []

    # -------------------------------------------------
    # REFERENCE NUMBER AND DATE
    # -------------------------------------------------

    quotation_number = escape(
        str(quotation.quotation_number or "")
    )

    quotation_date = (
        quotation.quotation_date.strftime("%d-%m-%Y")
        if quotation.quotation_date
        else ""
    )

    story.append(Paragraph(
        f"<b>Ref:</b> {quotation_number}",
        styles["QuoteBody"],
    ))

    story.append(Paragraph(
        f"<b>Date:</b> {quotation_date}",
        styles["QuoteBody"],
    ))

    story.append(Spacer(1, 12))

    # -------------------------------------------------
    # CUSTOMER DETAILS
    # -------------------------------------------------

    customer_name = escape(
        str(quotation.customer.name or "")
    )

    customer_address = escape(
        str(quotation.customer.billing_address or "")
    ).replace("\n", "<br/>")

    story.append(Paragraph(
        f"<b>To,</b><br/>"
        f"<b>{customer_name}</b><br/>"
        f"{customer_address}",
        styles["QuoteBody"],
    ))

    story.append(Spacer(1, 20))

    story.append(Paragraph(
        "<b>Sir,</b>",
        styles["QuoteBody"],
    ))

    story.append(Spacer(1, 20))

    # -------------------------------------------------
    # SUBJECT
    # -------------------------------------------------

    story.append(Paragraph(
        "<b>Sub:</b> Mr.IT - Submission of Quotation "
        "for CCTV Accessories - Reg",
        styles["QuoteBody"],
    ))

    story.append(Spacer(1, 20))

    # -------------------------------------------------
    # INTRODUCTION
    # -------------------------------------------------

    introduction = (
        "Being given to understand that you require CCTV Accessories "
        "on urgent basis. On the request, we are herewith submitting "
        "our quotation for CCTV accessories for kind consideration "
        "and release Purchase Order to enable us to supply the same "
        "on top priority."
    )

    story.append(Paragraph(
        introduction,
        styles["QuoteBody"],
    ))

    story.append(Spacer(1, 18))

    # -------------------------------------------------
    # DYNAMIC PRODUCT TABLE
    # -------------------------------------------------

    table_data = [[
        Paragraph("S.NO", styles["TableHeader"]),
        Paragraph("Products", styles["TableHeader"]),
        Paragraph("Qty", styles["TableHeader"]),
        Paragraph("Price", styles["TableHeader"]),
        Paragraph("Total Price", styles["TableHeader"]),
    ]]

    quotation_items = quotation.items.all()

    for index, item in enumerate(quotation_items, start=1):

        quantity = format(item.quantity, "f").rstrip("0").rstrip(".")

        if not quantity:
            quantity = "0"

        product_name = escape(
            str(item.material_name or "")
        )

        selling_price = float(item.selling_price or 0)

        total_price = float(item.taxable_amount or 0)

        table_data.append([
            Paragraph(str(index), styles["TableCenter"]),

            Paragraph(
                product_name,
                styles["TableText"],
            ),

            Paragraph(
                quantity,
                styles["TableCenter"],
            ),

            Paragraph(
                f"₹ {selling_price:,.2f}",
                styles["TableRight"],
            ),

            Paragraph(
                f"₹ {total_price:,.2f}",
                styles["TableRight"],
            ),
        ])

    # -------------------------------------------------
    # GRAND TOTAL ROW
    # -------------------------------------------------

    table_data.append([
        Paragraph(
            "<b>Grand Total Price</b>",
            styles["TableTotal"],
        ),
        "",
        "",
        "",
        Paragraph(
            f"<b>₹ {float(quotation.grand_total or 0):,.2f}</b>",
            styles["TableRight"],
        ),
    ])

    # Original-style column proportions
    column_widths = [
        42,
        258,
        36,
        82,
        98,
    ]

    product_table = Table(
        table_data,
        colWidths=column_widths,
        repeatRows=1,
        hAlign="LEFT",
    )

    table_style = [
        ("GRID", (0, 0), (-1, -1), 0.6, colors.black),

        ("BACKGROUND", (0, 0), (-1, 0), colors.white),

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (2, -1), "CENTER"),

        ("SPAN", (0, -1), (3, -1)),
        ("ALIGN", (0, -1), (3, -1), "RIGHT"),

        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),

        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),

        ("TOPPADDING", (0, -1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
    ]

    product_table.setStyle(
        TableStyle(table_style)
    )

    story.append(product_table)

    story.append(Spacer(1, 3))

    # -------------------------------------------------
    # TERMS AND CONDITIONS
    # -------------------------------------------------

    story.append(Paragraph(
        "<b>Terms &amp; Conditions</b>",
        styles["QuoteBody"],
    ))

    story.append(Spacer(1, 15))

    terms = [
        quotation.payment_terms or
        "Firstly Paid 60% after paid Remaining 40 %",

        quotation.warranty or
        "1 Year Warranty (physical damage and short-circuit "
        "and rat bite under out of not covering warranty)",

        quotation.installation_notes or
        "Delivery period 7 working days from the date of receipt "
        "of Purchase order.",
    ]

    for term in terms:

        story.append(Paragraph(
            f"&bull;&nbsp;&nbsp;&nbsp;{escape(str(term))}",
            styles["QuoteSmall"],
        ))

    story.append(Spacer(1, 24))

    # -------------------------------------------------
    # PURCHASE DETAILS
    # -------------------------------------------------

    purchase_details = Paragraph(
        "<b>Purchase to be placed at</b><br/><br/>"
        "<b>M/s Mr.IT Infra Technologies.</b><br/>"
        "<b>Rajanna Sircilla, Sircilla 505301</b><br/>"
        "<b>H.No:- 5-12, 24 Ward, Sircilla</b><br/>"
        "<b>Madhukar Vavilala (Managing Director)</b><br/>"
        "<b>Mo: - 8106682503</b><br/>"
        "<b>Mail: - Madhukar.vavilala@gmail.com</b><br/>"
        "<b>Web Site: - mritinfratechnologies.com</b>",
        styles["QuoteSmall"],
    )

    # -------------------------------------------------
    # COMPANY STAMP AND SIGNATURE
    # -------------------------------------------------

    stamp = RLImage(
        str(stamp_path),
        width=90,
        height=67,
    )

    signatory_heading = Paragraph(
        "<b>For Mr.IT Infra Technologies.</b>",
        styles["QuoteCenter"],
    )

    signatory_label = Paragraph(
        "<b>Authorized Signatory</b>",
        styles["QuoteCenter"],
    )

    signatory_content = [
        signatory_heading,
        Spacer(1, 2),
        stamp,
        Spacer(1, 2),
        signatory_label,
    ]

    signatory_table = Table(
        [[
            purchase_details,
            signatory_content,
        ]],
        colWidths=[258, 258],
        hAlign="LEFT",
    )

    signatory_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, 0), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story.append(
        KeepTogether([signatory_table])
    )

    # -------------------------------------------------
    # GENERATE PDF
    # -------------------------------------------------

    doc.build(
        story,
        onFirstPage=draw_page,
        onLaterPages=draw_page,
    )

    buffer.seek(0)

    # -------------------------------------------------
    # HTTP RESPONSE
    # -------------------------------------------------

    filename = (
        str(quotation.quotation_number)
        .replace("/", "-")
        .replace("\\", "-")
    )

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf",
    )

    response["Content-Disposition"] = (
        f'inline; filename="{filename}.pdf"'
    )

    return response
