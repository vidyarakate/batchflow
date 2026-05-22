from rest_framework import serializers

from .models import BatchItem


class BatchItemInputSerializer(serializers.Serializer):

    item_key = serializers.CharField(max_length=255)

    text = serializers.CharField()


class BatchCreateSerializer(serializers.Serializer):

    items = BatchItemInputSerializer(many=True)

    def validate_items(self, value):

        if not value:
            raise serializers.ValidationError(
                "Items cannot be empty"
            )

        item_keys = [i["item_key"] for i in value]

        if len(item_keys) != len(set(item_keys)):
            raise serializers.ValidationError(
                "Duplicate item_key values"
            )

        return value


class BatchResultSerializer(serializers.ModelSerializer):

    class Meta:
        model = BatchItem

        fields = [
            "item_key",
            "result",
            "status",
        ]


class BatchFailureSerializer(serializers.ModelSerializer):

    class Meta:
        model = BatchItem

        fields = [
            "item_key",
            "attempt_count",
            "last_error",
        ]