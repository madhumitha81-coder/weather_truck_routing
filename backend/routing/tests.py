from datetime import datetime, timedelta, timezone as dt_timezone
from unittest.mock import Mock, patch

from django.test import TestCase
from rest_framework.test import APIClient

from .models import RouteResult, Trip
from .route_service import _match_forecast_hour, calculate_risk, get_routes


def _fake_ors_feature(coords, distance, duration):
    return {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": coords},
        "properties": {"summary": {"distance": distance, "duration": duration}},
    }


def _fake_weather_entry(wind=10.0, rain=0.0, snow=0.0):
    now = datetime.now(dt_timezone.utc).replace(minute=0, second=0, microsecond=0)
    times = [(now + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(-2, 48)]
    return {
        "hourly": {
            "time": times,
            "wind_speed_10m": [wind] * len(times),
            "precipitation": [rain] * len(times),
            "snowfall": [snow] * len(times),
        }
    }


class RiskCalculationTests(TestCase):
    def test_wind_load_weight_thresholds(self):
        light_load = calculate_risk({"wind_speed": 46, "rain": 0, "snow": 0}, 25000)
        heavy_load = calculate_risk({"wind_speed": 46, "rain": 0, "snow": 0}, 35000)
        self.assertEqual(light_load["wind_risk"], "severe")
        self.assertEqual(heavy_load["wind_risk"], "no_travel")

        moderate_wind_light = calculate_risk({"wind_speed": 36, "rain": 0, "snow": 0}, 30000)
        moderate_wind_heavy = calculate_risk({"wind_speed": 36, "rain": 0, "snow": 0}, 45000)
        self.assertEqual(moderate_wind_light["wind_risk"], "high")
        self.assertEqual(moderate_wind_heavy["wind_risk"], "severe")

    def test_rain_and_snow_take_highest_overall_risk(self):
        risk = calculate_risk({"wind_speed": 10, "rain": 0.6, "snow": 3.5}, 20000)
        self.assertEqual(risk["rain_risk"], "severe")
        self.assertEqual(risk["snow_risk"], "no_travel")
        self.assertEqual(risk["overall_risk"], "no_travel")
        self.assertEqual(risk["risk_score"], 4)


class TimezoneForecastMatchingTests(TestCase):
    def test_converts_non_utc_offset_before_matching(self):
        ist = dt_timezone(timedelta(hours=5, minutes=30))
        arrival = datetime(2026, 12, 5, 15, 35, tzinfo=ist)  # 10:05 UTC -> 10:00 UTC
        times = ["2026-12-05T09:00", "2026-12-05T10:00", "2026-12-05T11:00"]
        self.assertEqual(_match_forecast_hour(times, arrival), 1)

    def test_rounds_to_nearest_hour(self):
        arrival = datetime(2026, 12, 5, 10, 40, tzinfo=dt_timezone.utc)
        times = ["2026-12-05T10:00", "2026-12-05T11:00"]
        self.assertEqual(_match_forecast_hour(times, arrival), 1)


class RoutingAndApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("routing.route_service.requests.post")
    @patch("routing.route_service.requests.get")
    def test_long_haul_fetches_distinct_routes_without_alternative_routes_param(self, mock_get, mock_post):
        mock_get.side_effect = [
            Mock(status_code=200, json=lambda: [{"lon": "78.474", "lat": "17.361"}], raise_for_status=lambda: None),
            Mock(status_code=200, json=lambda: [{"lon": "77.590", "lat": "12.977"}], raise_for_status=lambda: None),
        ]
        f1 = _fake_ors_feature([[78.47, 17.36], [78.0, 15.0], [77.59, 12.97]], 351.0, 28000)
        f2 = _fake_ors_feature([[78.47, 17.36], [77.9, 15.1], [77.59, 12.97]], 347.0, 31000)
        f3 = _fake_ors_feature([[78.47, 17.36], [78.4, 14.8], [77.59, 12.97]], 403.0, 32000)

        mock_post.side_effect = [
            Mock(status_code=200, json=lambda: {"features": [f1]}),
            Mock(status_code=200, json=lambda: {"features": [f2]}),
            Mock(status_code=200, json=lambda: {"features": [f3]}),
        ]

        routes = get_routes("Hyderabad", "Bengaluru")
        self.assertEqual(len(routes), 3)
        for call in mock_post.call_args_list:
            self.assertNotIn("alternative_routes", call.kwargs["json"])

    @patch("routing.route_service.requests.post")
    @patch("routing.route_service.requests.get")
    def test_analyze_trip_ranks_safest_route_and_persists_results(self, mock_get, mock_post):
        departure = (datetime.now(dt_timezone.utc) + timedelta(hours=3)).isoformat()
        # Route 1: shorter/faster but severe wind
        f1 = _fake_ors_feature([[78.47, 17.36], [78.0, 15.0], [77.59, 12.97]], 340.0, 27000)
        # Route 2: slightly longer but calm weather -> should rank #1
        f2 = _fake_ors_feature([[78.47, 17.36], [77.8, 15.2], [77.59, 12.97]], 360.0, 29000)
        # Route 3: duplicate of f1 to test deduplication
        f3 = _fake_ors_feature([[78.47, 17.36], [78.0, 15.0], [77.59, 12.97]], 340.0, 27000)

        mock_post.side_effect = [
            Mock(status_code=200, json=lambda: {"features": [f1]}),
            Mock(status_code=200, json=lambda: {"features": [f2]}),
            Mock(status_code=200, json=lambda: {"features": [f3]}),
            Mock(status_code=200, json=lambda: {"features": [f1]}),
        ]

        def fake_get(url, params=None, headers=None, timeout=20):
            if "nominatim" in url:
                q = params["q"]
                coords = {"lon": "78.474", "lat": "17.361"} if "Hyderabad" in q else {"lon": "77.590", "lat": "12.977"}
                return Mock(status_code=200, json=lambda c=coords: [c], raise_for_status=lambda: None)
            # Open-Meteo batch call: first route gets high wind (50 mph), second gets calm (8 mph)
            lat_param = params["latitude"]
            count = len(lat_param.split(","))
            wind = 50.0 if "15.00000" in lat_param else 8.0
            payload = [_fake_weather_entry(wind=wind) for _ in range(count)] if count > 1 else _fake_weather_entry(wind=wind)
            return Mock(status_code=200, json=lambda p=payload: p, raise_for_status=lambda: None)

        mock_get.side_effect = fake_get

        resp = self.client.post(
            "/api/analyze/",
            {
                "origin": "Hyderabad, Telangana, India",
                "destination": "Bengaluru, Karnataka, India",
                "departure_time": departure,
                "load_weight": 35000,
                "checkpoint_interval": 50,
            },
            format="json",
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["routes_count"], 2)
        self.assertEqual(data["recommended_route"], "Route 2")
        self.assertTrue(data["routes"][0]["is_recommended"])
        self.assertEqual(data["routes"][0]["recommendation_rank"], 1)
        self.assertEqual(Trip.objects.count(), 1)
        self.assertEqual(RouteResult.objects.count(), 2)

        detail = self.client.get(f"/api/trips/{data['trip_id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["recommended_route"], "Route 2")

        history = self.client.get("/api/trips/")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.json()), 1)
        self.assertEqual(history.json()[0]["recommended_route"], "Route 2")

    @patch("routing.route_service.requests.get")
    def test_failed_geocode_rolls_back_trip_creation(self, mock_get):
        mock_get.return_value = Mock(status_code=200, json=lambda: [], raise_for_status=lambda: None)
        resp = self.client.post(
            "/api/analyze/",
            {
                "origin": "NowherePlace12345",
                "destination": "Bengaluru",
                "departure_time": "2026-12-05T10:00:00Z",
                "load_weight": 25000,
                "checkpoint_interval": 25,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Trip.objects.count(), 0)
