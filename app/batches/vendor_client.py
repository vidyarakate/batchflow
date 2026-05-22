class VendorRateLimitError(Exception):

    def __init__(self, retry_after=5):
        self.retry_after = retry_after


class VendorTemporaryError(Exception):
    pass


class VendorPermanentError(Exception):
    pass


async def analyze_text(text):

    return {
        "summary": text,
        "sentiment": "neutral",
    }


# import httpx

# from django.conf import settings


# class VendorRateLimitError(Exception):

#     def __init__(self, retry_after=5):
#         self.retry_after = retry_after


# class VendorTemporaryError(Exception):
#     pass


# class VendorPermanentError(Exception):
#     pass


# async def analyze_text(text):

#     url = f"{settings.THIRD_PARTY_API_URL}/v1/analyze"

#     timeout = httpx.Timeout(30.0)

#     async with httpx.AsyncClient(timeout=timeout) as client:

#         try:

#             response = await client.post(
#                 url,
#                 json={
#                     "text": text
#                 }
#             )

#         except httpx.TimeoutException:
#             raise VendorTemporaryError("Vendor timeout")

#         except httpx.RequestError as exc:
#             raise VendorTemporaryError(str(exc))

#     # RATE LIMITED
#     if response.status_code == 429:

#         retry_after = int(
#             response.headers.get("Retry-After", 5)
#         )

#         raise VendorRateLimitError(
#             retry_after=retry_after
#         )

#     # TEMPORARY FAILURE
#     if response.status_code >= 500:
#         raise VendorTemporaryError(
#             f"Vendor 5xx: {response.status_code}"
#         )

#     # PERMANENT FAILURE
#     if response.status_code >= 400:
#         raise VendorPermanentError(
#             response.text
#         )

#     return response.json()