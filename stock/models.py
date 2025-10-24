from django.db import models
from decimal import Decimal

class Group(models.Model):
    """Groups for organizing stock items - converted from DynamoDB Groups table"""
    group_id = models.CharField(max_length=255, primary_key=True)
    name = models.CharField(max_length=255)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'groups'

class Stock(models.Model):
    """Stock items - converted from DynamoDB stock table"""
    item_id = models.CharField(max_length=255, primary_key=True)
    name = models.CharField(max_length=255)
    quantity = models.IntegerField(default=0)
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    stock_limit = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    defective = models.IntegerField(default=0)
    total_quantity = models.IntegerField(default=0)
    unit = models.CharField(max_length=50, default='pcs')
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True)
    username = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'stock'

class StockTransaction(models.Model):
    """Stock transactions - converted from DynamoDB stock_transactions table"""
    transaction_id = models.CharField(max_length=255, primary_key=True)
    operation_type = models.CharField(max_length=100)
    details = models.JSONField()
    date = models.DateField()
    timestamp = models.DateTimeField()
    
    class Meta:
        db_table = 'stock_transactions'

class Product(models.Model):
    """Production products - converted from DynamoDB production table"""
    product_id = models.CharField(max_length=255, primary_key=True)
    product_name = models.CharField(max_length=255)
    stock_needed = models.JSONField()  # {item_id: quantity_needed}
    max_produce = models.IntegerField(default=0)
    original_max_produce = models.IntegerField(default=0)
    username = models.CharField(max_length=255)
    production_cost_breakdown = models.JSONField(default=dict)
    production_cost_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    wastage_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    wastage_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    transport_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    labour_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    other_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    inventory = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'production'

class PushToProduction(models.Model):
    """Push to production records - converted from DynamoDB push_to_production table"""
    push_id = models.CharField(max_length=255, primary_key=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    product_name = models.CharField(max_length=255)
    quantity_produced = models.DecimalField(max_digits=10, decimal_places=2)
    stock_deductions = models.JSONField()  # {item_id: quantity_deducted}
    status = models.CharField(max_length=50, default='ACTIVE')
    username = models.CharField(max_length=255)
    production_cost_per_unit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_production_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    timestamp = models.DateTimeField()
    
    class Meta:
        db_table = 'push_to_production'

class UndoAction(models.Model):
    """Undo actions - converted from DynamoDB undo_actions table"""
    undo_id = models.CharField(max_length=255, primary_key=True)
    operation = models.CharField(max_length=100)
    undo_details = models.JSONField()
    username = models.CharField(max_length=255)
    status = models.CharField(max_length=50, default='ACTIVE')
    timestamp = models.DateTimeField()
    
    class Meta:
        db_table = 'undo_actions'

class StockRemarks(models.Model):
    """Stock remarks/descriptions - converted from DynamoDB stock_remarks table"""
    stock = models.CharField(max_length=255, primary_key=True)
    description = models.TextField()
    username = models.CharField(max_length=255)
    created_at = models.DateTimeField()
    
    class Meta:
        db_table = 'stock_remarks'