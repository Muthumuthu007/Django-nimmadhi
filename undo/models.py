from django.db import models
import uuid

class StockTransaction(models.Model):
    transaction_id = models.CharField(max_length=255, primary_key=True, default=uuid.uuid4)
    operation_type = models.CharField(max_length=100)
    details = models.JSONField(default=dict)
    date = models.DateField()
    timestamp = models.DateTimeField(auto_now_add=True)

class UndoAction(models.Model):
    undo_id = models.CharField(max_length=255, primary_key=True, default=uuid.uuid4)
    operation = models.CharField(max_length=100)
    undo_details = models.JSONField(default=dict)
    username = models.CharField(max_length=255)
    status = models.CharField(max_length=50, default='ACTIVE')
    timestamp = models.DateTimeField(auto_now_add=True)