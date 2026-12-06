from django.urls import path

from .views import (
    HomeView,
    UserDetailView,
    AnalyzeTripView,
    TripHistoryView,
    TripDetailView
)

urlpatterns = [

    path("", HomeView.as_view()),

    path("user/", UserDetailView.as_view(), name="user-detail"),

    path("analyze/", AnalyzeTripView.as_view()),

    path("trips/", TripHistoryView.as_view()),

    path(
        "trips/<int:trip_id>/",
        TripDetailView.as_view()
    ),

]