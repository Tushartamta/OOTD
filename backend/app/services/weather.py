import httpx

from app.config import get_settings
from app.schemas import WeatherSummary

WMO_DESCRIPTIONS: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    61: "Rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Snow",
    80: "Rain showers",
    95: "Thunderstorm",
}


def warmth_needed_for_temp(temp_c: float) -> int:
    if temp_c >= 28:
        return 1
    if temp_c >= 22:
        return 2
    if temp_c >= 15:
        return 3
    if temp_c >= 8:
        return 4
    return 5


async def fetch_weather(lat: float | None = None, lon: float | None = None) -> WeatherSummary:
    settings = get_settings()
    lat = lat if lat is not None else settings.default_lat
    lon = lon if lon is not None else settings.default_lon

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,weather_code",
        "timezone": settings.default_timezone,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    current = data["current"]
    temp_c = float(current["temperature_2m"])
    code = int(current["weather_code"])
    description = WMO_DESCRIPTIONS.get(code, "Weather")

    return WeatherSummary(
        temp_c=temp_c,
        description=description,
        needed_warmth=warmth_needed_for_temp(temp_c),
    )