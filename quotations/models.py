from decimal import Decimal, ROUND_HALF_UP
from django.db import models
from django.utils import timezone

MONEY = Decimal("0.01")

def money(value):
    return Decimal(value).quantize(MONEY, rounding=ROUND_HALF_UP)

class Material(models.Model):
    sku = models.CharField(max_length=80, blank=True, default="", db_index=True)
    name = models.CharField(max_length=220, db_index=True)
    category = models.CharField(max_length=120, blank=True, default="")
    brand = models.CharField(max_length=120, blank=True, default="")
    description = models.TextField(blank=True, default="")
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    margin_percentage = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("20.00"))
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gst_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("18.00"))
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.cost_price = money(self.cost_price)
        self.margin_percentage = Decimal(self.margin_percentage)
        self.selling_price = money(self.cost_price * (Decimal("1") + self.margin_percentage / Decimal("100")))
        self.gst_percentage = Decimal(self.gst_percentage)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.sku})" if self.sku else self.name

class Customer(models.Model):
    name = models.CharField(max_length=220, db_index=True)
    mobile = models.CharField(max_length=25, db_index=True)
    email = models.EmailField(blank=True, default="")
    billing_address = models.TextField(blank=True, default="")
    gstin = models.CharField(max_length=30, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

class Quotation(models.Model):
    STATUS_CHOICES = [
        ("Draft", "Draft"), ("Sent", "Sent"),
        ("Accepted", "Accepted"), ("Rejected", "Rejected"),
    ]
    quotation_number = models.CharField(max_length=40, unique=True, blank=True, db_index=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="quotations")
    quotation_date = models.DateField(default=timezone.localdate)
    valid_until = models.DateField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    taxable_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    gst_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("18.00"))
    gst_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    warranty = models.CharField(max_length=250, blank=True, default="1 year warranty")
    free_service = models.CharField(max_length=250, blank=True, default="3 months free service")
    payment_terms = models.TextField(blank=True, default="")
    installation_notes = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Draft")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.quotation_number:
            year = timezone.localdate().year
            self.quotation_number = f"MRIT/{year}/{timezone.now().strftime('%m%d%H%M%S%f')[-10:]}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.quotation_number

class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="items")
    material = models.ForeignKey(Material, null=True, blank=True, on_delete=models.SET_NULL, related_name="quotation_items")
    # Immutable snapshots: history is not recalculated from the current material master.
    material_name = models.CharField(max_length=220)
    sku = models.CharField(max_length=80, blank=True, default="")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    cost_price = models.DecimalField(max_digits=12, decimal_places=2)
    margin_percentage = models.DecimalField(max_digits=7, decimal_places=2)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    taxable_amount = models.DecimalField(max_digits=14, decimal_places=2)
    gst_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    gst_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.quotation.quotation_number} - {self.material_name}"
