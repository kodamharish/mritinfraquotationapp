from decimal import Decimal
from rest_framework import serializers
from .models import Material, Customer, Quotation, QuotationItem

class MaterialSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category", read_only=True)

    class Meta:
        model = Material
        fields = [
            "id", "sku", "name", "category", "category_name", "brand", "description",
            "cost_price", "margin_percentage", "selling_price", "gst_percentage",
            "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "selling_price", "created_at", "updated_at"]

    def validate_cost_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Cost price cannot be negative.")
        return value

    def validate_margin_percentage(self, value):
        if value < 0 or value > 10000:
            raise serializers.ValidationError("Margin must be between 0 and 10000 percent.")
        return value

    def validate_gst_percentage(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError("GST must be between 0 and 100 percent.")
        return value

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "mobile", "email", "billing_address", "gstin", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

class QuotationItemSerializer(serializers.ModelSerializer):
    material_id = serializers.IntegerField(source="material.id", read_only=True)
    class Meta:
        model = QuotationItem
        fields = [
            "id", "material", "material_id", "material_name", "sku", "quantity",
            "cost_price", "margin_percentage", "selling_price", "taxable_amount",
            "gst_percentage", "gst_amount", "line_total",
        ]
        read_only_fields = fields

class QuotationSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_mobile = serializers.CharField(source="customer.mobile", read_only=True)
    customer_address = serializers.CharField(source="customer.billing_address", read_only=True)
    customer_gstin = serializers.CharField(source="customer.gstin", read_only=True)
    items = QuotationItemSerializer(many=True, read_only=True)

    class Meta:
        model = Quotation
        fields = [
            "id", "quotation_number", "customer", "customer_name", "customer_mobile",
            "customer_address", "customer_gstin", "quotation_date", "valid_until",
            "subtotal", "discount_amount", "taxable_amount", "gst_percentage", "gst_amount",
            "grand_total", "warranty", "free_service", "payment_terms", "installation_notes",
            "status", "items", "created_at", "updated_at",
        ]
        read_only_fields = fields
