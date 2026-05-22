import time

from django.core.cache import cache


def acquire_token(tenant_id, capacity, refill_rate):
    """
    Token bucket rate limiter.

    Uses Django's cache backend so it works locally without extra setup and can
    be made distributed by configuring a shared cache backend.
    """
    key = f"rate-limit:{tenant_id}"
    now = time.monotonic()

    bucket = cache.get(key)
    if bucket is None:
        bucket = {
            "tokens": float(capacity),
            "updated_at": now,
        }

    elapsed = max(0, now - bucket["updated_at"])
    tokens = min(
        float(capacity),
        bucket["tokens"] + elapsed * float(refill_rate),
    )

    if tokens < 1:
        cache.set(
            key,
            {
                "tokens": tokens,
                "updated_at": now,
            },
            timeout=3600,
        )
        return False

    cache.set(
        key,
        {
            "tokens": tokens - 1,
            "updated_at": now,
        },
        timeout=3600,
    )
    return True
