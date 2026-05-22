from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import Batch, BatchItem
from .utils import generate_payload_hash


def create_batch(
    tenant_id,
    idempotency_key,
    items
):

    payload = {
        "items": items
    }

    payload_hash = generate_payload_hash(payload)

    existing_batch = Batch.objects.filter(
        tenant_id=tenant_id,
        idempotency_key=idempotency_key
    ).first()

    # SAME KEY EXISTS
    if existing_batch:

        # SAME PAYLOAD → RETURN OLD BATCH
        if existing_batch.payload_hash == payload_hash:
            return existing_batch, False

        # DIFFERENT PAYLOAD → CONFLICT
        raise ValidationError(
            "Idempotency-Key already used with different payload"
        )

    with transaction.atomic():

        batch = Batch.objects.create(
            tenant_id=tenant_id,
            idempotency_key=idempotency_key,
            payload_hash=payload_hash,
            total_count=len(items),
            status="pending"
        )

        batch_items = []

        for item in items:

            batch_items.append(
                BatchItem(
                    batch=batch,
                    item_key=item["item_key"],
                    text=item["text"]
                )
            )

        BatchItem.objects.bulk_create(batch_items)

    return batch, True