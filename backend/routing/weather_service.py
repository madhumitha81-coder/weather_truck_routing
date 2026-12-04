import requests
from datetime import timezone

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather(latitude, longitude, arrival_time):

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "wind_speed_10m,precipitation,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "snowfall_unit": "inch",
        "timezone": "UTC",
        "forecast_days": 16,
    }

    response = requests.get(
        WEATHER_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    hourly = data["hourly"]

    arrival_time = arrival_time.astimezone(timezone.utc)

    target_time = arrival_time.strftime("%Y-%m-%dT%H:00")

    times = hourly["time"]

    if target_time not in times:
        raise ValueError(
            f"Forecast unavailable for {target_time}"
        )

    index = times.index(target_time)

    return {
        "wind_mph": hourly["wind_speed_10m"][index] or 0,
        "rain_in_hr": hourly["precipitation"][index] or 0,
        "snow_in_hr": hourly["snowfall"][index] or 0,
    }