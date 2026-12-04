from django.contrib import admin

from .models import Trip, RouteResult


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "origin",
        "destination",
        "load_weight",
        "departure_time"
    )


@admin.register(RouteResult)
class RouteResultAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "route_name",
        "distance_miles",
        "duration_minutes",
        "recommendation_rank",
        "is_recommended"
    )