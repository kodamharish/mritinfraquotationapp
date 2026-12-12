from decimal import Decimal
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone

class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Customer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(db_index=True, max_length=220)),
                ("mobile", models.CharField(db_index=True, max_length=25)),
                ("email", models.EmailField(blank=True, default="", max_length=254)),
                ("billing_address", models.TextField(blank=True, default="")),
                ("gstin", models.CharField(blank=True, default="", max_length=30)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Material",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sku", models.CharField(blank=True, db_index=True, default="", max_length=80)),
                ("name", models.CharField(db_index=True, max_length=220)),
                ("category", models.CharField(blank=True, default="", max_length=120)),
                ("brand", models.CharField(blank=True, default="", max_length=120)),
                ("description", models.TextField(blank=True, default="")),
                ("cost_price", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=12)),
                ("margin_percentage", models.DecimalField(decimal_places=2, default=Decimal("20.00"), max_digits=7)),
                ("selling_price", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=12)),
                ("gst_percentage", models.DecimalField(decimal_places=2, default=Decimal("18.00"), max_digits=5)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Quotation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("quotation_number", models.CharField(blank=True, db_index=True, max_length=40, unique=True)),
                ("quotation_date", models.DateField(default=django.utils.timezone.localdate)),
                ("valid_until", models.DateField(blank=True, null=True)),
                ("subtotal", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=14)),
                ("discount_amount", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=14)),
                ("taxable_amount", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=14)),
                ("gst_percentage", models.DecimalField(decimal_places=2, default=Decimal("18.00"), max_digits=5)),
                ("gst_amount", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=14)),
                ("grand_total", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=14)),
                ("warranty", models.CharField(blank=True, default="1 year warranty", max_length=250)),
                ("free_service", models.CharField(blank=True, default="3 months free service", max_length=250)),
                ("payment_terms", models.TextField(blank=True, default="")),
                ("installation_notes", models.TextField(blank=True, default="")),
                ("status", models.CharField(choices=[("Draft", "Draft"), ("Sent", "Sent"), ("Accepted", "Accepted"), ("Rejected", "Rejected")], default="Draft", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("customer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="quotations", to="quotations.customer")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="QuotationItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("material_name", models.CharField(max_length=220)),
                ("sku", models.CharField(blank=True, default="", max_length=80)),
                ("quantity", models.DecimalField(decimal_places=2, default=Decimal("1.00"), max_digits=10)),
                ("cost_price", models.DecimalField(decimal_places=2, max_digits=12)),
                ("margin_percentage", models.DecimalField(decimal_places=2, max_digits=7)),
                ("selling_price", models.DecimalField(decimal_places=2, max_digits=12)),
                ("taxable_amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("gst_percentage", models.DecimalField(decimal_places=2, max_digits=5)),
                ("gst_amount", models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=14)),
                ("line_total", models.DecimalField(decimal_places=2, max_digits=14)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("material", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="quotation_items", to="quotations.material")),
                ("quotation", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="quotations.quotation")),
            ],
            options={"ordering": ["id"]},
        ),
    ]
