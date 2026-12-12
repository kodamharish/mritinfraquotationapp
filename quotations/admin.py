from django.contrib import admin
from .models import Material, Customer, Quotation, QuotationItem

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "brand", "cost_price", "margin_percentage", "selling_price", "gst_percentage", "is_active")
    list_filter = ("category", "brand", "is_active")
    search_fields = ("name", "sku", "brand", "category")
    readonly_fields = ("selling_price", "created_at", "updated_at")

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "mobile", "email", "gstin", "created_at")
    search_fields = ("name", "mobile", "email", "gstin")

class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0
    can_delete = False
    readonly_fields = ("material", "material_name", "sku", "quantity", "cost_price", "margin_percentage", "selling_price", "taxable_amount", "gst_percentage", "gst_amount", "line_total")

@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ("quotation_number", "customer", "quotation_date", "grand_total", "status")
    list_filter = ("status", "quotation_date")
    search_fields = ("quotation_number", "customer__name")
    readonly_fields = ("quotation_number", "subtotal", "discount_amount", "taxable_amount", "gst_percentage", "gst_amount", "grand_total", "created_at", "updated_at")
    inlines = [QuotationItemInline]
