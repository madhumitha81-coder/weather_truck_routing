
from django.db import models
from django.contrib.auth.models import User


class Trip(models.Model):

    # Each trip belongs to one registered user
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="trips",
        null=True,
        blank=True
    )

    origin = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    departure_time = models.DateTimeField()
    load_weight = models.FloatField()
    checkpoint_interval = models.IntegerField(default=25)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.origin} to {self.destination}"


class RouteResult(models.Model):

    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name="routes"
    )

    route_name = models.CharField(max_length=100)
    distance_miles = models.FloatField()
    duration_minutes = models.FloatField()
    severe_miles = models.FloatField(default=0)
    high_miles = models.FloatField(default=0)
    average_risk = models.FloatField(default=0)
    recommendation_rank = models.IntegerField(default=0)
    checkpoints = models.JSONField(default=list)
    geometry = models.JSONField(default=list)
    is_recommended = models.BooleanField(default=False)

    def __str__(self):
        return self.route_name
