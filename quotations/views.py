from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404,render
from django.utils import timezone
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Material, Customer, Quotation, QuotationItem, money
from .serializers import MaterialSerializer, CustomerSerializer, QuotationSerializer

CENT = Decimal("0.01")
def dec(value, default="0"):
    try:
        result = Decimal(str(value if value not in (None, "") else default))
    except Exception:
        raise ValueError(f"Invalid numeric value: {value}")
    if not result.is_finite():
        raise ValueError("Numeric values must be finite.")
    return result

class DashboardAPIView(APIView):
    def get(self, request):
        qs = Quotation.objects.all()
        return Response({
            "active_materials": Material.objects.filter(is_active=True).count(),
            "total_customers": Customer.objects.count(),
            "total_quotations": qs.count(),
            "total_quoted_value": str(sum((q.grand_total for q in qs), Decimal("0.00"))),
            "recent_quotations": QuotationSerializer(qs[:6], many=True).data,
        })

class MaterialListCreateAPIView(APIView):
    def get(self, request):
        queryset = Material.objects.all()
        search = request.query_params.get("search", "").strip()
        if search:
            from django.db.models import Q
            queryset = queryset.filter(Q(name__icontains=search) | Q(sku__icontains=search) | Q(brand__icontains=search) | Q(category__icontains=search))
        active = request.query_params.get("is_active")
        if active in ("true", "false"):
            queryset = queryset.filter(is_active=(active == "true"))
        return Response(MaterialSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = MaterialSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class MaterialDetailAPIView(APIView):
    def get_object(self, pk):
        return get_object_or_404(Material, pk=pk)

    def get(self, request, pk):
        return Response(MaterialSerializer(self.get_object(pk)).data)

    def put(self, request, pk):
        obj = self.get_object(pk)
        serializer = MaterialSerializer(obj, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request, pk):
        obj = self.get_object(pk)
        serializer = MaterialSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

class CustomerListCreateAPIView(APIView):
    def get(self, request):
        queryset = Customer.objects.all()
        search = request.query_params.get("search", "").strip()
        if search:
            from django.db.models import Q
            queryset = queryset.filter(Q(name__icontains=search) | Q(mobile__icontains=search) | Q(email__icontains=search) | Q(gstin__icontains=search))
        return Response(CustomerSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = CustomerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class CustomerDetailAPIView(APIView):
    def get_object(self, pk):
        return get_object_or_404(Customer, pk=pk)

    def get(self, request, pk):
        return Response(CustomerSerializer(self.get_object(pk)).data)

    def put(self, request, pk):
        serializer = CustomerSerializer(self.get_object(pk), data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request, pk):
        serializer = CustomerSerializer(self.get_object(pk), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

class QuotationListCreateAPIView(APIView):
    def get(self, request):
        queryset = Quotation.objects.select_related("customer").prefetch_related("items")
        search = request.query_params.get("search", "").strip()
        if search:
            from django.db.models import Q
            queryset = queryset.filter(Q(quotation_number__icontains=search) | Q(customer__name__icontains=search))
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status__iexact=status_filter)
        return Response(QuotationSerializer(queryset, many=True).data)

    @transaction.atomic
    def post(self, request):
        data = request.data
        try:
            customer = Customer.objects.get(pk=data.get("customer"))
        except (Customer.DoesNotExist, TypeError, ValueError):
            return Response({"customer": ["Select a valid customer."]}, status=400)

        raw_items = data.get("items", [])
        if not isinstance(raw_items, list) or not raw_items:
            return Response({"items": ["Add at least one material."]}, status=400)

        try:
            discount = dec(data.get("discount_amount", 0))
            gst_rate = dec(data.get("gst_percentage", 18))
            if discount < 0:
                return Response({"discount_amount": ["Discount cannot be negative."]}, status=400)
            if gst_rate < 0 or gst_rate > 100:
                return Response({"gst_percentage": ["GST must be between 0 and 100."]}, status=400)

            prepared = []
            subtotal = Decimal("0.00")
            for index, row in enumerate(raw_items, start=1):
                try:
                    material = Material.objects.get(pk=row.get("material"), is_active=True)
                except (Material.DoesNotExist, TypeError, ValueError):
                    return Response({"items": [f"Row {index}: select an active material."]}, status=400)
                quantity = dec(row.get("quantity", 1))
                margin = dec(row.get("margin_percentage", material.margin_percentage))
                if quantity <= 0:
                    return Response({"items": [f"Row {index}: quantity must be greater than zero."]}, status=400)
                if margin < 0 or margin > 10000:
                    return Response({"items": [f"Row {index}: margin must be between 0 and 10000."]}, status=400)
                cp = material.cost_price
                sp = money(cp * (Decimal("1") + margin / Decimal("100")))
                taxable = money(sp * quantity)
                subtotal += taxable
                prepared.append({
                    "material": material, "quantity": quantity, "cp": cp, "margin": margin,
                    "sp": sp, "taxable": taxable, "name": material.name, "sku": material.sku,
                })

            subtotal = money(subtotal)
            if discount > subtotal:
                return Response({"discount_amount": ["Discount cannot exceed the subtotal."]}, status=400)
            discount = money(discount)
            taxable_after_discount = money(subtotal - discount)
            gst_amount = money(taxable_after_discount * gst_rate / Decimal("100"))
            grand_total = money(taxable_after_discount + gst_amount)

            quotation = Quotation.objects.create(
                customer=customer,
                quotation_date=data.get("quotation_date") or timezone.localdate(),
                valid_until=data.get("valid_until") or None,
                subtotal=subtotal,
                discount_amount=discount,
                taxable_amount=taxable_after_discount,
                gst_percentage=gst_rate,
                gst_amount=gst_amount,
                grand_total=grand_total,
                warranty=data.get("warranty", "1 year warranty"),
                free_service=data.get("free_service", "3 months free service"),
                payment_terms=data.get("payment_terms", ""),
                installation_notes=data.get("installation_notes", ""),
                status=data.get("status", "Draft") if data.get("status") in dict(Quotation.STATUS_CHOICES) else "Draft",
            )
            # GST is calculated once at quotation level. Store proportional line snapshots for audit only.
            for item in prepared:
                allocated_discount = money(discount * item["taxable"] / subtotal) if subtotal else Decimal("0.00")
                line_taxable = money(max(Decimal("0.00"), item["taxable"] - allocated_discount))
                line_gst = money(line_taxable * gst_rate / Decimal("100"))
                QuotationItem.objects.create(
                    quotation=quotation, material=item["material"], material_name=item["name"], sku=item["sku"],
                    quantity=item["quantity"], cost_price=item["cp"], margin_percentage=item["margin"],
                    selling_price=item["sp"], taxable_amount=item["taxable"], gst_percentage=gst_rate,
                    gst_amount=line_gst, line_total=money(item["taxable"] + line_gst),
                )
            # Adjust a rounding cent, if necessary, so item GST snapshots sum to the quotation GST.
            total_item_gst = sum((x.gst_amount for x in quotation.items.all()), Decimal("0.00"))
            difference = gst_amount - total_item_gst
            if difference and quotation.items.exists():
                last = quotation.items.order_by("-id").first()
                last.gst_amount += difference
                last.line_total += difference
                last.save(update_fields=["gst_amount", "line_total"])
            return Response(QuotationSerializer(quotation).data, status=status.HTTP_201_CREATED)
        except (ValueError, ArithmeticError) as exc:
            return Response({"detail": str(exc)}, status=400)

class QuotationDetailAPIView(APIView):
    def get(self, request, pk):
        quotation = get_object_or_404(Quotation.objects.select_related("customer").prefetch_related("items"), pk=pk)
        return Response(QuotationSerializer(quotation).data)

    def patch(self, request, pk):
        quotation = get_object_or_404(Quotation, pk=pk)
        if "status" in request.data:
            valid = dict(Quotation.STATUS_CHOICES)
            if request.data["status"] not in valid:
                return Response({"status": ["Invalid status."]}, status=400)
            quotation.status = request.data["status"]
            quotation.save(update_fields=["status", "updated_at"])
        return Response(QuotationSerializer(quotation).data)

class QuotationPDFAPIView_old(APIView):
    def get(self, request, pk):
        quotation = get_object_or_404(
            Quotation.objects.select_related("customer").prefetch_related("items"), pk=pk
        )
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm,
            topMargin=12 * mm, bottomMargin=14 * mm
        )

        # Use a Unicode font where available so the rupee symbol is rendered correctly.
        regular_font, bold_font = "Helvetica", "Helvetica-Bold"
        font_candidates = [
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            ("/usr/share/fonts/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
            (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
            (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        ]
        for regular_path, bold_path in font_candidates:
            if Path(regular_path).exists() and Path(bold_path).exists():
                try:
                    if "MRITUnicode" not in pdfmetrics.getRegisteredFontNames():
                        pdfmetrics.registerFont(TTFont("MRITUnicode", regular_path))
                        pdfmetrics.registerFont(TTFont("MRITUnicode-Bold", bold_path))
                    regular_font, bold_font = "MRITUnicode", "MRITUnicode-Bold"
                    break
                except Exception:
                    continue

        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name="QuoteBody", parent=styles["BodyText"], fontName=regular_font,
            fontSize=9, leading=12, textColor=colors.HexColor("#17233a"),
            spaceAfter=5, splitLongWords=True, wordWrap="CJK"
        ))
        styles.add(ParagraphStyle(
            name="QuoteBold", parent=styles["QuoteBody"], fontName=bold_font
        ))
        styles.add(ParagraphStyle(
            name="QuoteSmall", parent=styles["QuoteBody"], fontSize=8, leading=10
        ))
        styles.add(ParagraphStyle(
            name="QuoteCenter", parent=styles["QuoteSmall"], alignment=TA_CENTER
        ))
        styles.add(ParagraphStyle(
            name="QuoteRight", parent=styles["QuoteSmall"], alignment=TA_RIGHT
        ))
        styles.add(ParagraphStyle(
            name="QuoteCell", parent=styles["QuoteSmall"], fontSize=7.8,
            leading=9.5, splitLongWords=True, wordWrap="CJK"
        ))
        styles.add(ParagraphStyle(
            name="QuoteCellCenter", parent=styles["QuoteCell"], alignment=TA_CENTER
        ))
        styles.add(ParagraphStyle(
            name="QuoteCellRight", parent=styles["QuoteCell"], alignment=TA_RIGHT
        ))

        story = []
        logo_path = Path(settings.BASE_DIR) / "frontend" / "assets" / "mr-it-infra-logo.png"
        # Keep a letterhead structure consistent with the on-screen quotation preview.
        if logo_path.exists():
            logo = RLImage(str(logo_path), width=49 * mm, height=20 * mm, kind="proportional")
            company = Paragraph(
                f"<font name='{bold_font}' color='#155e9f' size='13'>MR. IT INFRA TECHNOLOGIES</font>"
                f"<br/><font name='{regular_font}' size='8'>SMART SOLUTIONS FOR A BETTER TOMORROW</font>",
                styles["QuoteRight"]
            )
            header = Table([[logo, company]], colWidths=[75 * mm, 101 * mm], rowHeights=[23 * mm])
            header.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, 0), "LEFT"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 2.4, colors.HexColor("#102c78")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(header)
        else:
            story.append(Paragraph(
                f"<font name='{bold_font}' size='15' color='#155e9f'>MR. IT INFRA TECHNOLOGIES</font>",
                styles["QuoteBody"]
            ))

        customer_name = xml_escape(str(quotation.customer.name or ""))
        customer_address = xml_escape(str(quotation.customer.billing_address or "")).replace("\n", "<br/>")
        story += [
            Spacer(1, 4 * mm),
            Paragraph(f"<b>Ref:</b> {xml_escape(str(quotation.quotation_number))}", styles["QuoteBody"]),
            Paragraph(f"<b>Date:</b> {quotation.quotation_date.strftime('%d-%m-%Y')}", styles["QuoteBody"]),
            Spacer(1, 2 * mm),
            Paragraph(f"<b>To,</b><br/><b>{customer_name}</b>" + (f"<br/>{customer_address}" if customer_address else ""), styles["QuoteBody"]),
            Spacer(1, 2 * mm),
            Paragraph("Sir,", styles["QuoteBody"]),
            Paragraph("<b>Sub:</b> MR.IT - Submission of Quotation for CCTV Accessories - Reg", styles["QuoteBody"]),
            Paragraph(
                "Being given to understand that you require CCTV accessories on urgent basis. "
                "On the request, we are herewith submitting our quotation for your kind consideration "
                "and release of Purchase Order to enable us to supply the same on top priority.",
                styles["QuoteBody"]),
            Spacer(1, 2 * mm),
        ]

        # Paragraph cells wrap long product descriptions instead of allowing text to overlap prices.
        data = [[
            Paragraph("<b>S.NO</b>", styles["QuoteCellCenter"]),
            Paragraph("<b>Products</b>", styles["QuoteCellCenter"]),
            Paragraph("<b>Qty</b>", styles["QuoteCellCenter"]),
            Paragraph("<b>Price</b>", styles["QuoteCellCenter"]),
            Paragraph("<b>Total Price</b>", styles["QuoteCellCenter"]),
        ]]
        for index, item in enumerate(quotation.items.all(), start=1):
            qty = item.quantity.normalize()
            data.append([
                Paragraph(str(index), styles["QuoteCellCenter"]),
                Paragraph(xml_escape(str(item.material_name or "")), styles["QuoteCell"]),
                Paragraph(xml_escape(str(qty)), styles["QuoteCellCenter"]),
                Paragraph(f"₹ {item.selling_price:,.2f}", styles["QuoteCellRight"]),
                Paragraph(f"₹ {item.taxable_amount:,.2f}", styles["QuoteCellRight"]),
            ])

        # Summary rows span the first four columns, like the preview.
        summary_rows = [
            ("Subtotal", f"₹ {quotation.subtotal:,.2f}"),
            ("Discount", f"− ₹ {quotation.discount_amount:,.2f}"),
            (f"GST ({quotation.gst_percentage}%) on final amount", f"₹ {quotation.gst_amount:,.2f}"),
            ("Grand Total Price", f"₹ {quotation.grand_total:,.2f}"),
        ]
        for label, amount in summary_rows:
            data.append([
                Paragraph(f"<b>{xml_escape(label)}</b>" if label == "Grand Total Price" else xml_escape(label), styles["QuoteCellRight"]),
                "", "", "",
                Paragraph(f"<b>{amount}</b>" if label == "Grand Total Price" else amount, styles["QuoteCellRight"]),
            ])

        col_widths = [14 * mm, 82 * mm, 17 * mm, 29 * mm, 34 * mm]
        table = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
        table_commands = [
            ("GRID", (0, 0), (-1, -1), 0.55, colors.HexColor("#222222")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8fafc")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("SPAN", (0, -4), (3, -4)),
            ("SPAN", (0, -3), (3, -3)),
            ("SPAN", (0, -2), (3, -2)),
            ("SPAN", (0, -1), (3, -1)),
            ("ALIGN", (0, 1), (0, -1), "CENTER"),
            ("ALIGN", (2, 1), (2, -1), "CENTER"),
            ("ALIGN", (0, -4), (3, -1), "RIGHT"),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#edf2fb")),
        ]
        table.setStyle(TableStyle(table_commands))
        story += [table, Spacer(1, 4 * mm), Paragraph("<b>Terms &amp; Conditions</b>", styles["QuoteBody"])]

        terms = [
            quotation.payment_terms or "Firstly Paid 60% after paid Remaining 40 %",
            quotation.warranty or "1 year warranty",
            quotation.free_service or "6 months free service",
            quotation.installation_notes or "Delivery period to be confirmed after Purchase Order.",
        ]
        for term in terms:
            story.append(Paragraph(f"• {xml_escape(str(term))}", styles["QuoteSmall"]))

        story += [
            Spacer(1, 10 * mm),
            Paragraph("<b>Authorized Signatory</b>", styles["QuoteRight"]),
            Spacer(1, 5 * mm),
        ]
        footer = Table([[
            Paragraph(
                "<b>Rajanna Sircilla, Sircilla, H.No: 5-11, 24th Ward, 505301, Telangana State</b>"
                "<br/><b>mritinfratechnologies@gmail.com · www.mritinfratechnologies.com</b>",
                styles["QuoteCenter"]
            )
        ]], colWidths=[176 * mm])
        footer.setStyle(TableStyle([
            ("LINEABOVE", (0, 0), (-1, -1), 2.4, colors.HexColor("#102c78")),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(footer)
        doc.build(story)

        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{quotation.quotation_number.replace("/", "-")}.pdf"'
        )
        return response












from django.shortcuts import get_object_or_404
from rest_framework.views import APIView

from .models import Quotation
from .utils.quotation_pdf import generate_quotation_pdf


class QuotationPDFAPIView(APIView):

    def get(self, request, pk):

        quotation = get_object_or_404(
            Quotation.objects
            .select_related("customer")
            .prefetch_related("items"),
            pk=pk,
        )

        return generate_quotation_pdf(quotation)


def index(request):
    return render(request,'index.html')
