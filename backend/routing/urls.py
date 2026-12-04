from django.urls import path

from .views import (
    HomeView,
    AnalyzeTripView,
    TripHistoryView,
    TripDetailView
)

urlpatterns = [

    path("", HomeView.as_view()),

    path("analyze/", AnalyzeTripView.as_view()),

    path("trips/", TripHistoryView.as_view()),

    path(
        "trips/<int:trip_id>/",
        TripDetailView.as_view()
    ),

]