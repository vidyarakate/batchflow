import uuid

from django.db import models


class Batch(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("partially_failed", "Partially Failed"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    tenant_id = models.CharField(max_length=255)

    idempotency_key = models.CharField(max_length=255)

    payload_hash = models.CharField(max_length=64)

    status = models.CharField(max_length=32,choices=STATUS_CHOICES,default="pending")

    total_count = models.IntegerField(default=0)

    done_count = models.IntegerField(default=0)

    failed_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("tenant_id", "idempotency_key")

    def __str__(self):
        return f"{self.id} - {self.status}"


class BatchItem(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)

    batch = models.ForeignKey(Batch,related_name="items",on_delete=models.CASCADE )

    item_key = models.CharField(max_length=255)

    text = models.TextField()

    status = models.CharField(max_length=32,choices=STATUS_CHOICES,default="pending")

    result = models.JSONField(null=True,blank=True)

    last_error = models.TextField(null=True,blank=True)

    attempt_count = models.IntegerField(default=0)

    processed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("batch", "item_key")

    def __str__(self):
        return f"{self.item_key} - {self.status}"