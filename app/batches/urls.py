from django.urls import path

from .views import (
    BatchCreateAPIView,
    BatchStatusAPIView,
    BatchResultsAPIView,
    BatchFailuresAPIView,
)

urlpatterns = [

    path(
        "batches",
        BatchCreateAPIView.as_view(),
        name="create-batch"
    ),

    path(
        "batches/<uuid:batch_id>",
        BatchStatusAPIView.as_view(),
        name="batch-status"
    ),

    path(
        "batches/<uuid:batch_id>/results",
        BatchResultsAPIView.as_view(),
        name="batch-results"
    ),

    path(
        "batches/<uuid:batch_id>/failures",
        BatchFailuresAPIView.as_view(),
        name="batch-failures"
    ),
]