from rest_framework import serializers
from django.contrib.auth.models import User
from .models import RouteResult, Trip


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user info."""

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]
        read_only_fields = fields


class RouteResultSerializer(serializers.ModelSerializer):
    """Serializer for analyzed route results and checkpoint weather data."""

    class Meta:
        model = RouteResult
        fields = [
            "id",
            "route_name",
            "distance_miles",
            "duration_minutes",
            "severe_miles",
            "high_miles",
            "average_risk",
            "recommendation_rank",
            "checkpoints",
            "geometry",
            "is_recommended",
        ]


class TripSerializer(serializers.ModelSerializer):
    """Serializer for validating trip input and summarizing stored trips."""

    routes_count = serializers.SerializerMethodField()
    recommended_route = serializers.SerializerMethodField()
    recommended_summary = serializers.SerializerMethodField()

    class Meta:
        model = Trip

        fields = [
            "id",
            "origin",
            "destination",
            "departure_time",
            "load_weight",
            "checkpoint_interval",
            "created_at",
            "routes_count",
            "recommended_route",
            "recommended_summary",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "routes_count",
            "recommended_route",
            "recommended_summary",
            "user",
        ]

    def get_routes_count(self, obj):
        return len(obj.routes.all())

    def get_recommended_route(self, obj):
        routes = sorted(
            obj.routes.all(),
            key=lambda route: (not route.is_recommended, route.recommendation_rank),
        )
        return routes[0].route_name if routes else None

    def get_recommended_summary(self, obj):
        routes = sorted(
            obj.routes.all(),
            key=lambda route: (not route.is_recommended, route.recommendation_rank),
        )
        if not routes:
            return None
        best = routes[0]
        return {
            "route_name": best.route_name,
            "distance_miles": best.distance_miles,
            "duration_minutes": best.duration_minutes,
            "severe_miles": best.severe_miles,
            "high_miles": best.high_miles,
            "average_risk": best.average_risk,
        }

    def validate_load_weight(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Load weight must be greater than zero."
            )
        return value

    def validate_checkpoint_interval(self, value):
        if value not in [10, 25, 50]:
            raise serializers.ValidationError(
                "Choose 10, 25 or 50 miles."
            )
        return value

    def validate_origin(self, value):
        if not value.strip():
            raise serializers.ValidationError("Origin is required.")
        return value.strip()

    def validate_destination(self, value):
        if not value.strip():
            raise serializers.ValidationError("Destination is required.")
        return value.strip()

    def create(self, validated_data):
        # Automatically assign the current user to the trip
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)
