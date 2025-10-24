from django.db import models
from decimal import Decimal

# Reports don't typically need persistent models, but we can define some for caching

class ReportCache(models.Model):
    """Cache for expensive report calculations"""
    report_type = models.CharField(max_length=100)
    report_date = models.DateField()
    parameters = models.JSONField(default=dict)
    data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'report_cache'
        unique_together = ['report_type', 'report_date', 'parameters']