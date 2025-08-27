import requests

def get_weather(city: str) -> str:
    """
    Get current weather for a city using Open-Meteo (no API key).
    Returns a short human-friendly sentence.
    """
    city = city.strip()
    if not city:
        return "City name is empty."

    # 1) Geocoding: city -> lat/lon
    g = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1, "language": "en", "format": "json"},
        timeout=15,
    ).json()

    if not g.get("results"):
        return f"Couldn't find '{city}'. Try a different spelling."

    hit = g["results"][0]
    lat, lon = hit["latitude"], hit["longitude"]
    display = f"{hit.get('name', city)}, {hit.get('country_code','')}"

    # 2) Current weather
    w = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,wind_speed_10m,weather_code",
        },
        timeout=15,
    ).json()

    cur = w.get("current", {})
    t = cur.get("temperature_2m")
    wind = cur.get("wind_speed_10m")
    code = cur.get("weather_code")

    # Minimal description
    code_map = {
        0: "Clear",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Light rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Light snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Rain showers",
        95: "Thunderstorm",
    }
    desc = code_map.get(code, "Weather")

    return f"Current weather in {display}: {desc}, {t}°C, wind {wind} km/h."
