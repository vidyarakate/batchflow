from unittest.mock import patch

from rest_framework import status
from rest_framework.test import APITestCase

from batches.models import Batch


class BatchCreateAPITests(APITestCase):
    def setUp(self):
        self.url = "/api/batches"
        self.headers = {
            "HTTP_X_TENANT_ID": "tenant-1",
            "HTTP_IDEMPOTENCY_KEY": "request-1",
        }
        self.payload = {
            "items": [
                {
                    "item_key": "item-1",
                    "text": "Hello world",
                }
            ]
        }

    def test_create_batch_requires_tenant_header(self):
        response = self.client.post(
            self.url,
            self.payload,
            format="json",
            HTTP_IDEMPOTENCY_KEY="request-1",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"], "X-Tenant-ID required")

    def test_create_batch_requires_idempotency_header(self):
        response = self.client.post(
            self.url,
            self.payload,
            format="json",
            HTTP_X_TENANT_ID="tenant-1",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"], "Idempotency-Key required")

    @patch("batches.views.process_batch.delay")
    def test_create_batch_returns_accepted_and_enqueues_work(self, delay):
        response = self.client.post(
            self.url,
            self.payload,
            format="json",
            **self.headers,
        )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertTrue(response.data["created"])
        self.assertEqual(Batch.objects.count(), 1)
        delay.assert_called_once_with(response.data["batch_id"])

    @patch("batches.views.process_batch.delay")
    def test_same_idempotency_key_and_payload_returns_existing_batch(self, delay):
        first_response = self.client.post(
            self.url,
            self.payload,
            format="json",
            **self.headers,
        )
        second_response = self.client.post(
            self.url,
            self.payload,
            format="json",
            **self.headers,
        )

        self.assertEqual(first_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(second_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertFalse(second_response.data["created"])
        self.assertEqual(
            first_response.data["batch_id"],
            second_response.data["batch_id"],
        )
        delay.assert_called_once()

    @patch("batches.views.process_batch.delay")
    def test_same_idempotency_key_with_different_payload_returns_bad_request(self, delay):
        self.client.post(
            self.url,
            self.payload,
            format="json",
            **self.headers,
        )
        response = self.client.post(
            self.url,
            {
                "items": [
                    {
                        "item_key": "item-2",
                        "text": "Different text",
                    }
                ]
            },
            format="json",
            **self.headers,
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Batch.objects.count(), 1)
        delay.assert_called_once()
