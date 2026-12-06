import requests
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Trip
from .route_service import analyze_routes
from .serializers import RouteResultSerializer, TripSerializer, UserSerializer


class HomeView(APIView):
    """Health check endpoint for the Weather-Aware Truck Routing API."""

    permission_classes = []

    def get(self, request):
        return Response({
            "message": "Weather-Aware Truck Routing API",
            "status": "running",
        })


class UserDetailView(APIView):
    """Return the authenticated user's information."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class AnalyzeTripView(APIView):
    """Validate a trip, fetch/score routes, persist results, and return ranking."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TripSerializer(data=request.data, context={"request": request})

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                trip = serializer.save()
                ranked_routes = analyze_routes(trip)

                if not ranked_routes:
                    raise ValueError("No routes found")

            serialized_routes = RouteResultSerializer(
                ranked_routes,
                many=True,
            ).data

            return Response(
                {
                    "message": "Trip analyzed successfully",
                    "trip_id": trip.id,
                    "origin": trip.origin,
                    "destination": trip.destination,
                    "departure_time": trip.departure_time,
                    "load_weight": trip.load_weight,
                    "checkpoint_interval": trip.checkpoint_interval,
                    "routes_count": len(serialized_routes),
                    "recommended_route": serialized_routes[0]["route_name"],
                    "routes": serialized_routes,
                },
                status=status.HTTP_200_OK,
            )

        except requests.RequestException as error:
            return Response(
                {"error": f"External API error: {str(error)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        except Exception as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class TripHistoryView(APIView):
    """Return previously analyzed trips for the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        trips = (
            Trip.objects.filter(user=request.user)
            .prefetch_related("routes")
            .filter(routes__isnull=False)
            .distinct()
            .order_by("-created_at")
        )
        serializer = TripSerializer(trips, many=True, context={"request": request})
        return Response(serializer.data)


class TripDetailView(APIView):
    """Return full route analysis and checkpoint data for a single stored trip."""

    permission_classes = [IsAuthenticated]

    def get(self, request, trip_id):
        try:
            trip = Trip.objects.get(id=trip_id, user=request.user)
        except Trip.DoesNotExist:
            return Response(
                {"error": "Trip not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        routes = trip.routes.all().order_by("recommendation_rank")
        serialized_routes = RouteResultSerializer(routes, many=True).data

        return Response({
            "trip_id": trip.id,
            "origin": trip.origin,
            "destination": trip.destination,
            "departure_time": trip.departure_time,
            "load_weight": trip.load_weight,
            "checkpoint_interval": trip.checkpoint_interval,
            "routes_count": len(serialized_routes),
            "recommended_route": (
                serialized_routes[0]["route_name"]
                if serialized_routes
                else None
            ),
            "routes": serialized_routes,
        })
