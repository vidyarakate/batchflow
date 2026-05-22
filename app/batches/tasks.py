
import asyncio
import random

from asgiref.sync import sync_to_async
from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .constants import (
    CHUNK_SIZE,
    MAX_CONCURRENT_REQUESTS,
    MAX_RETRIES,
)

from .models import Batch, BatchItem
from .rate_limiter import acquire_token

from .vendor_client import (
    analyze_text,
    VendorRateLimitError,
    VendorTemporaryError,
    VendorPermanentError,
)


@shared_task
def process_batch(batch_id):

    batch = Batch.objects.get(id=batch_id)

    batch.status = "processing"
    batch.save(update_fields=["status"])

    item_ids = list(
        batch.items.values_list(
            "id",
            flat=True
        )
    )

    chunks = [
        item_ids[i:i + CHUNK_SIZE]
        for i in range(0, len(item_ids), CHUNK_SIZE)
    ]

    for chunk in chunks:
        process_chunk.delay(chunk)


@shared_task
def process_chunk(item_ids):

    asyncio.run(
        process_chunk_async(item_ids)
    )


async def process_chunk_async(item_ids):

    semaphore = asyncio.Semaphore(
        MAX_CONCURRENT_REQUESTS
    )

    tasks = [
        process_single_item(item_id, semaphore)
        for item_id in item_ids
    ]

    await asyncio.gather(*tasks)


async def process_single_item(item_id, semaphore):

    async with semaphore:

        item = await sync_to_async(claim_item_for_processing)(item_id)

        if item is None:
            return

        retry_count = item["attempt_count"]
        last_error = item["last_error"]

        tenant_id = item["tenant_id"]

        while retry_count < MAX_RETRIES:

            allowed = await sync_to_async(acquire_token)(
                tenant_id=tenant_id,
                capacity=10,
                refill_rate=5
            )

            if not allowed:

                await asyncio.sleep(1)

                continue

            try:

                result = await analyze_text(
                    item["text"]
                )

                await sync_to_async(mark_item_completed)(
                    item_id,
                    result
                )

                await sync_to_async(update_batch_progress)(
                    item["batch_id"]
                )

                return

            except VendorRateLimitError as exc:

                await asyncio.sleep(
                    exc.retry_after
                )

            except VendorTemporaryError as exc:

                retry_count += 1
                last_error = str(exc)

                await sync_to_async(record_temporary_failure)(
                    item_id,
                    retry_count,
                    last_error
                )

                delay = min(
                    60,
                    (2 ** retry_count)
                ) + random.uniform(0, 1)

                await asyncio.sleep(delay)

            except VendorPermanentError as exc:

                await sync_to_async(mark_item_failed)(
                    item_id,
                    str(exc),
                    retry_count + 1
                )

                await sync_to_async(update_batch_progress)(
                    item["batch_id"]
                )

                return

        await sync_to_async(mark_item_failed)(
            item_id,
            f"Retries exhausted: {last_error}" if last_error else "Retries exhausted",
            retry_count
        )

        await sync_to_async(update_batch_progress)(
            item["batch_id"]
        )


def claim_item_for_processing(item_id):

    with transaction.atomic():

        item = BatchItem.objects.select_related("batch").select_for_update().get(
            id=item_id
        )

        if item.status in {"completed", "processing"}:
            return None

        item.status = "processing"
        item.save(update_fields=["status"])

        return {
            "batch_id": item.batch_id,
            "tenant_id": item.batch.tenant_id,
            "text": item.text,
            "attempt_count": item.attempt_count,
            "last_error": item.last_error,
        }


def mark_item_completed(item_id, result):

    BatchItem.objects.filter(id=item_id).update(
        status="completed",
        result=result,
        processed_at=timezone.now(),
    )


def record_temporary_failure(item_id, retry_count, error):

    BatchItem.objects.filter(id=item_id).update(
        attempt_count=retry_count,
        last_error=error,
    )


def mark_item_failed(item_id, error, attempt_count):

    BatchItem.objects.filter(id=item_id).update(
        status="failed",
        last_error=error,
        attempt_count=attempt_count,
    )


def update_batch_progress(batch_id):

    batch = Batch.objects.get(id=batch_id)

    done_count = batch.items.filter(
        status="completed"
    ).count()

    failed_count = batch.items.filter(
        status="failed"
    ).count()

    total = batch.total_count

    batch.done_count = done_count

    batch.failed_count = failed_count

    # ALL ITEMS FINISHED
    if done_count + failed_count == total:

        if failed_count > 0:
            batch.status = "partially_failed"

        else:
            batch.status = "completed"

    batch.save(
        update_fields=[
            "done_count",
            "failed_count",
            "status",
        ]
    )
