import math
from datetime import timedelta, timezone as dt_timezone

import requests
from django.conf import settings
from django.utils import timezone

from .models import RouteResult


# --------------------------------------------------
# API CONFIGURATION
# --------------------------------------------------

ORS_BASE_URL = "https://api.heigit.org/openrouteservice/v2/directions"
GEOCODING_URL = "https://nominatim.openstreetmap.org/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# ORS limits alternative_routes to approximated distances <= 100 km.
ORS_ALT_ROUTES_MAX_KM = 90.0
OPEN_METEO_BATCH_SIZE = 40

RISK_SCORE = {
    "low": 0,
    "moderate": 1,
    "high": 2,
    "severe": 3,
    "no_travel": 4,
}


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def haversine(lat1, lon1, lat2, lon2):
    """Calculate great-circle distance in miles between two coordinates."""
    radius = 3958.8

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )

    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# --------------------------------------------------
# GEOCODING
# --------------------------------------------------

def geocode_location(place):
    """Resolve a human-readable location string to [longitude, latitude]."""
    response = requests.get(
        GEOCODING_URL,
        params={
            "q": place,
            "format": "json",
            "limit": 1,
        },
        headers={"User-Agent": "WeatherTruckRouting/1.0"},
        timeout=20,
    )
    response.raise_for_status()

    results = response.json()
    if not results:
        raise ValueError(f"Location not found: {place}")

    return [
        float(results[0]["lon"]),
        float(results[0]["lat"]),
    ]


# --------------------------------------------------
# GET ALTERNATIVE TRUCK ROUTES
# --------------------------------------------------

def _extract_ors_error(response):
    """Extract a readable error message from an OpenRouteService response."""
    try:
        payload = response.json()
        error = payload.get("error")
        if isinstance(error, dict):
            return error.get("message") or str(error)
        if error:
            return str(error)
    except ValueError:
        pass
    return response.text[:250] or f"HTTP {response.status_code}"


def _post_ors_directions(url, headers, payload):
    """Send a directions request to ORS and return GeoJSON features."""
    response = requests.post(url, json=payload, headers=headers, timeout=60)
    if response.status_code >= 400:
        detail = _extract_ors_error(response)
        if 400 <= response.status_code < 500:
            raise ValueError(f"Routing service error: {detail}")
        raise requests.HTTPError(
            f"OpenRouteService error ({response.status_code}): {detail}",
            response=response,
        )

    data = response.json()
    return data.get("features", [])


def _route_signature(feature):
    """Build a deduplication key for a GeoJSON route feature."""
    summary = feature.get("properties", {}).get("summary", {})
    coords = feature.get("geometry", {}).get("coordinates", [])
    distance = round(float(summary.get("distance", 0)), 1)
    duration = round(float(summary.get("duration", 0)), 0)
    mid = coords[len(coords) // 2] if coords else [0, 0]
    return (
        distance,
        duration,
        len(coords),
        round(mid[0], 2),
        round(mid[1], 2),
    )


def get_routes(origin, destination):
    """Fetch primary and alternative heavy-truck routes from OpenRouteService."""
    api_key = getattr(settings, "ORS_API_KEY", None)
    profile = getattr(settings, "ORS_PROFILE", "driving-hgv")

    if not api_key:
        raise ValueError(
            "ORS_API_KEY is missing. Check your backend .env file."
        )

    start = geocode_location(origin)
    end = geocode_location(destination)

    url = f"{ORS_BASE_URL}/{profile}/geojson"
    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json",
        "Accept": "application/geo+json",
    }

    base_payload = {
        "coordinates": [start, end],
        "radiuses": [5000, 5000],
        "instructions": False,
        "units": "mi",
    }

    straight_line_km = haversine(start[1], start[0], end[1], end[0]) * 1.60934

    # Try single-call alternative_routes when within ORS 100 km limit.
    if straight_line_km <= ORS_ALT_ROUTES_MAX_KM:
        alt_payload = {
            **base_payload,
            "alternative_routes": {
                "target_count": 3,
                "weight_factor": 1.4,
                "share_factor": 0.6,
            },
        }
        try:
            features = _post_ors_directions(url, headers, alt_payload)
            if features:
                return features
        except ValueError:
            # Road distance can exceed 100 km even when straight-line <= 90 km;
            # fall back to the multi-corridor strategy below.
            pass

    # Long-haul strategy (> 90 km): fetch primary recommended route and distinct
    # corridor alternatives (shortest, toll-free, highway-avoid).
    strategies = [
        {**base_payload, "preference": "recommended"},
        {**base_payload, "preference": "shortest"},
        {**base_payload, "options": {"avoid_features": ["tollways"]}},
        {**base_payload, "options": {"avoid_features": ["highways"]}},
    ]

    collected = []
    seen_signatures = set()

    for idx, payload in enumerate(strategies):
        if len(collected) >= 3:
            break
        try:
            features = _post_ors_directions(url, headers, payload)
        except (ValueError, requests.RequestException):
            if idx == 0:
                raise
            continue

        for feature in features:
            sig = _route_signature(feature)
            if sig not in seen_signatures:
                seen_signatures.add(sig)
                collected.append(feature)
                if len(collected) >= 3:
                    break

    if not collected:
        raise ValueError("The routing API did not return any routes.")

    return collected


# --------------------------------------------------
# WEATHER FORECAST
# --------------------------------------------------

def _match_forecast_hour(times, arrival_time):
    """Find the closest UTC hourly forecast timestamp index for arrival_time."""
    if timezone.is_naive(arrival_time):
        arrival_utc = timezone.make_aware(
            arrival_time,
            timezone.get_current_timezone(),
        ).astimezone(dt_timezone.utc)
    else:
        arrival_utc = arrival_time.astimezone(dt_timezone.utc)

    floored = arrival_utc.replace(minute=0, second=0, microsecond=0)
    rounded = floored + timedelta(hours=1) if arrival_utc.minute >= 30 else floored

    for candidate in (rounded, floored):
        target_string = candidate.strftime("%Y-%m-%dT%H:%M")
        if target_string in times:
            return times.index(target_string)

    raise ValueError(
        f"No hourly forecast available for {rounded.strftime('%Y-%m-%dT%H:%M')} UTC. "
        "Open-Meteo provides hourly forecasts for up to 16 days."
    )


def get_weather_batch(points_with_times):
    """Fetch hourly weather forecasts in batches for a list of (lat, lon, arrival_time)."""
    if not points_with_times:
        return []

    results = []
    for start in range(0, len(points_with_times), OPEN_METEO_BATCH_SIZE):
        chunk = points_with_times[start : start + OPEN_METEO_BATCH_SIZE]
        latitudes = ",".join(f"{lat:.5f}" for lat, _, _ in chunk)
        longitudes = ",".join(f"{lon:.5f}" for _, lon, _ in chunk)

        response = requests.get(
            WEATHER_URL,
            params={
                "latitude": latitudes,
                "longitude": longitudes,
                "hourly": "wind_speed_10m,precipitation,snowfall",
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "snowfall_unit": "inch",
                "timezone": "UTC",
                "forecast_days": 16,
            },
            timeout=30,
        )
        response.raise_for_status()

        payload = response.json()
        entries = payload if isinstance(payload, list) else [payload]

        if len(entries) != len(chunk):
            raise ValueError("Weather forecast response count mismatch.")

        for entry, (_, _, arrival_time) in zip(entries, chunk):
            hourly = entry.get("hourly", {})
            times = hourly.get("time", [])
            if not times:
                raise ValueError("Weather forecast is unavailable.")

            index = _match_forecast_hour(times, arrival_time)

            def read_value(key, _hourly=hourly, _idx=index):
                values = _hourly.get(key, [])
                value = values[_idx] if _idx < len(values) else None
                return float(value or 0)

            results.append({
                "wind_speed": read_value("wind_speed_10m"),
                "rain": read_value("precipitation"),
                "snow": read_value("snowfall"),
            })

    return results


def get_weather(lat, lon, arrival_time):
    """Fetch hourly weather forecast for a single coordinate and arrival time."""
    return get_weather_batch([(lat, lon, arrival_time)])[0]


# --------------------------------------------------
# WEATHER RISK CALCULATION
# --------------------------------------------------

def calculate_risk(weather, load_weight):
    """Classify wind, rain, snow, and overall truck safety risk."""
    wind = weather["wind_speed"]
    rain = weather["rain"]
    snow = weather["snow"]

    # Wind risk (accounts for high-profile trailer susceptibility by weight)
    if wind >= 55:
        wind_risk = "no_travel"
    elif wind >= 45:
        wind_risk = "no_travel" if load_weight > 30000 else "severe"
    elif wind >= 35:
        wind_risk = "severe" if load_weight > 40000 else "high"
    elif wind >= 25:
        wind_risk = "moderate"
    else:
        wind_risk = "low"

    # Rain risk
    if rain > 1.0:
        rain_risk = "no_travel"
    elif rain >= 0.5:
        rain_risk = "severe"
    elif rain >= 0.25:
        rain_risk = "high"
    elif rain >= 0.10:
        rain_risk = "moderate"
    else:
        rain_risk = "low"

    # Snow risk
    if snow > 3.0:
        snow_risk = "no_travel"
    elif snow >= 2.0:
        snow_risk = "severe"
    elif snow >= 1.0:
        snow_risk = "high"
    elif snow >= 0.5:
        snow_risk = "moderate"
    else:
        snow_risk = "low"

    risks = [wind_risk, rain_risk, snow_risk]
    overall_risk = max(risks, key=lambda risk: RISK_SCORE[risk])

    return {
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "overall_risk": overall_risk,
        "risk_score": RISK_SCORE[overall_risk],
    }


# --------------------------------------------------
# CREATE CHECKPOINTS ALONG ROUTE
# --------------------------------------------------

def create_checkpoints(
    coordinates,
    departure_time,
    duration_minutes,
    load_weight,
    interval,
):
    """Sample route geometry every `interval` miles and evaluate arrival weather."""
    points = []
    total_distance = 0.0

    for i in range(1, len(coordinates)):
        lon1, lat1 = coordinates[i - 1]
        lon2, lat2 = coordinates[i]
        distance = haversine(lat1, lon1, lat2, lon2)
        total_distance += distance
        points.append({
            "coordinate": coordinates[i],
            "distance": total_distance,
        })

    if total_distance <= 0:
        raise ValueError("Invalid route geometry.")

    checkpoint_distances = []
    current = interval
    while current < total_distance:
        checkpoint_distances.append(current)
        current += interval
    checkpoint_distances.append(total_distance)

    sampled = []
    previous_distance = 0.0

    for checkpoint_number, target_distance in enumerate(
        checkpoint_distances,
        start=1,
    ):
        selected_coordinate = coordinates[-1]
        for point in points:
            if point["distance"] >= target_distance:
                selected_coordinate = point["coordinate"]
                break

        lon, lat = selected_coordinate
        progress = target_distance / total_distance
        arrival_time = departure_time + timedelta(
            minutes=duration_minutes * progress
        )
        segment_miles = target_distance - previous_distance
        previous_distance = target_distance

        sampled.append({
            "checkpoint": checkpoint_number,
            "latitude": lat,
            "longitude": lon,
            "distance_miles": round(target_distance, 2),
            "segment_miles": round(segment_miles, 2),
            "arrival_time": arrival_time,
        })

    weather_list = get_weather_batch([
        (item["latitude"], item["longitude"], item["arrival_time"])
        for item in sampled
    ])

    results = []
    for item, weather in zip(sampled, weather_list):
        risk = calculate_risk(weather, load_weight)
        results.append({
            "checkpoint": item["checkpoint"],
            "latitude": item["latitude"],
            "longitude": item["longitude"],
            "distance_miles": item["distance_miles"],
            "segment_miles": item["segment_miles"],
            "arrival_time": item["arrival_time"].isoformat(),
            "weather": weather,
            **risk,
        })

    return results, total_distance


# --------------------------------------------------
# ANALYZE ROUTE
# --------------------------------------------------

def analyze_single_route(feature, route_number, trip):
    """Calculate distance, duration, checkpoints, and aggregate weather risk."""
    geometry = feature.get("geometry", {})
    coordinates = geometry.get("coordinates", [])

    if len(coordinates) < 2:
        raise ValueError("Invalid route geometry.")

    properties = feature.get("properties", {})
    summary = properties.get("summary", {})
    duration_seconds = summary.get("duration")

    if duration_seconds is None:
        raise ValueError("Route duration is missing.")

    duration_minutes = duration_seconds / 60
    departure_time = trip.departure_time

    if timezone.is_naive(departure_time):
        departure_time = timezone.make_aware(
            departure_time,
            timezone.get_current_timezone(),
        )

    checkpoints, distance_miles = create_checkpoints(
        coordinates=coordinates,
        departure_time=departure_time,
        duration_minutes=duration_minutes,
        load_weight=float(trip.load_weight),
        interval=int(trip.checkpoint_interval),
    )

    severe_miles = sum(
        point["segment_miles"]
        for point in checkpoints
        if point["overall_risk"] in ["severe", "no_travel"]
    )

    high_miles = sum(
        point["segment_miles"]
        for point in checkpoints
        if point["overall_risk"] == "high"
    )

    weighted_score = sum(
        point["segment_miles"] * point["risk_score"]
        for point in checkpoints
    )

    average_risk = (
        weighted_score / distance_miles if distance_miles > 0 else 0
    )

    return {
        "route_name": f"Route {route_number}",
        "distance_miles": round(distance_miles, 2),
        "duration_minutes": round(duration_minutes, 2),
        "severe_miles": round(severe_miles, 2),
        "high_miles": round(high_miles, 2),
        "average_risk": round(average_risk, 2),
        "checkpoints": checkpoints,
        "geometry": geometry,
    }


# --------------------------------------------------
# MAIN FUNCTION CALLED FROM VIEWS.PY
# --------------------------------------------------

def analyze_routes(trip):
    """Fetch, evaluate, rank by safety, and persist routes for a Trip."""
    features = get_routes(trip.origin, trip.destination)

    analyzed_routes = [
        analyze_single_route(feature, number, trip)
        for number, feature in enumerate(features, start=1)
    ]

    # Safest route first:
    # 1. Fewest severe/no-travel miles
    # 2. Fewest high-risk miles
    # 3. Lowest average risk
    # 4. Shortest travel time
    analyzed_routes.sort(
        key=lambda route: (
            route["severe_miles"],
            route["high_miles"],
            route["average_risk"],
            route["duration_minutes"],
        )
    )

    RouteResult.objects.filter(trip=trip).delete()

    saved_routes = []
    for rank, route in enumerate(analyzed_routes, start=1):
        saved_route = RouteResult.objects.create(
            trip=trip,
            route_name=route["route_name"],
            distance_miles=route["distance_miles"],
            duration_minutes=route["duration_minutes"],
            severe_miles=route["severe_miles"],
            high_miles=route["high_miles"],
            average_risk=route["average_risk"],
            recommendation_rank=rank,
            checkpoints=route["checkpoints"],
            geometry=route["geometry"],
            is_recommended=(rank == 1),
        )
        saved_routes.append(saved_route)

    return saved_routes
