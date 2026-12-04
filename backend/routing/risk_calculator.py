RISK_SCORES = {
    "LOW": 1,
    "MODERATE": 2,
    "HIGH": 3,
    "SEVERE": 4,
    "NO_TRAVEL": 5,
}


def classify_weather(wind, rain, snow, load_weight):

    # Wind rules
    if wind >= 55:
        return "NO_TRAVEL"

    if wind >= 45 and load_weight > 30000:
        return "NO_TRAVEL"

    if 35 <= wind <= 44 and load_weight > 40000:
        wind_risk = "SEVERE"

    elif wind >= 45:
        wind_risk = "SEVERE"

    elif wind >= 35:
        wind_risk = "HIGH"

    elif wind >= 25:
        wind_risk = "MODERATE"

    else:
        wind_risk = "LOW"

    # Rain rules
    if rain > 1.00:
        return "NO_TRAVEL"

    elif rain >= 0.50:
        rain_risk = "SEVERE"

    elif rain >= 0.25:
        rain_risk = "HIGH"

    elif rain >= 0.10:
        rain_risk = "MODERATE"

    else:
        rain_risk = "LOW"

    # Snow rules
    if snow > 3.00:
        return "NO_TRAVEL"

    elif snow >= 2.00:
        snow_risk = "SEVERE"

    elif snow >= 1.00:
        snow_risk = "HIGH"

    elif snow >= 0.50:
        snow_risk = "MODERATE"

    else:
        snow_risk = "LOW"

    risks = [wind_risk, rain_risk, snow_risk]

    return max(risks, key=lambda risk: RISK_SCORES[risk])


def calculate_route_score(checkpoints):

    severe_miles = 0
    high_miles = 0
    total_risk = 0
    total_miles = 0

    for checkpoint in checkpoints:

        miles = checkpoint["segment_miles"]

        risk = checkpoint["risk_level"]

        total_miles += miles

        total_risk += RISK_SCORES[risk] * miles

        if risk in ["SEVERE", "NO_TRAVEL"]:
            severe_miles += miles

        elif risk == "HIGH":
            high_miles += miles

    average_risk = (
        total_risk / total_miles
        if total_miles > 0 else 0
    )

    return {
        "severe_miles": round(severe_miles, 2),
        "high_miles": round(high_miles, 2),
        "average_risk": round(average_risk, 2),
    }