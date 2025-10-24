from django.db import models
from decimal import Decimal
import uuid

class Product(models.Model):
    product_id = models.CharField(max_length=255, primary_key=True, default=uuid.uuid4)
    product_name = models.CharField(max_length=255)
    stock_needed = models.JSONField(default=dict)  # {item_id: quantity}
    max_produce = models.IntegerField(default=0)
    original_max_produce = models.IntegerField(default=0)
    username = models.CharField(max_length=255)
    production_cost_breakdown = models.JSONField(default=dict)
    production_cost_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    wastage_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    wastage_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    transport_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    labour_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    other_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    inventory = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class PushToProduction(models.Model):
    push_id = models.CharField(max_length=255, primary_key=True, default=uuid.uuid4)
    product_id = models.CharField(max_length=255)
    product_name = models.CharField(max_length=255)
    quantity_produced = models.IntegerField()
    stock_deductions = models.JSONField(default=dict)  # {item_id: quantity}
    status = models.CharField(max_length=50, default='ACTIVE')
    username = models.CharField(max_length=255)
    production_cost_per_unit = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_production_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    timestamp = models.DateTimeField(auto_now_add=True)