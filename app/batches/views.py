from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Batch

from .serializers import (
    BatchCreateSerializer,
    BatchResultSerializer,
    BatchFailureSerializer,
)

from .services import create_batch

from .tasks import process_batch


class BatchCreateAPIView(APIView):

    def post(self, request):
        tenant_id = request.headers.get("X-Tenant-ID")

        if not tenant_id:
            return Response(
                {"error": "X-Tenant-ID required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        idempotency_key = request.headers.get(
            "Idempotency-Key"
        )

        if not idempotency_key:
            return Response(
                {"error": "Idempotency-Key required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = BatchCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        batch, created = create_batch(
            tenant_id=tenant_id,
            idempotency_key=idempotency_key,
            items=serializer.validated_data["items"]
        )

        if created:
            process_batch.delay(str(batch.id))

        return Response(
            {
                "batch_id": str(batch.id),
                "status": batch.status,
                "created": created,
            },
            status=status.HTTP_202_ACCEPTED
        )


class BatchStatusAPIView(APIView):

    def get(self, request, batch_id):

        tenant_id = request.headers.get(
            "X-Tenant-ID"
        )

        batch = Batch.objects.filter(
            id=batch_id,
            tenant_id=tenant_id
        ).first()

        if not batch:
            return Response(
                {
                    "error": "Batch not found"
                },
                status=404
            )

        return Response(
            {
                "batch_id": str(batch.id),
                "status": batch.status,
                "total": batch.total_count,
                "done": batch.done_count,
                "failed": batch.failed_count,
            }
        )


class BatchResultsAPIView(APIView):

    def get(self, request, batch_id):

        tenant_id = request.headers.get(
            "X-Tenant-ID"
        )

        batch = Batch.objects.filter(
            id=batch_id,
            tenant_id=tenant_id
        ).first()

        if not batch:
            return Response(
                {
                    "error": "Batch not found"
                },
                status=404
            )

        results = batch.items.filter(
            status="completed"
        )

        serializer = BatchResultSerializer(
            results,
            many=True
        )

        return Response(
            {
                "results": serializer.data
            }
        )


class BatchFailuresAPIView(APIView):

    def get(self, request, batch_id):

        tenant_id = request.headers.get("X-Tenant-ID")

        batch = Batch.objects.filter(
            id=batch_id,
            tenant_id=tenant_id
        ).first()

        if not batch:
            return Response(
                {
                    "error": "Batch not found"
                },
                status=404
            )

        failures = batch.items.filter(
            status="failed"
        )

        serializer = BatchFailureSerializer(
            failures,
            many=True
        )

        return Response(
            {
                "failures": serializer.data
            }
        )
