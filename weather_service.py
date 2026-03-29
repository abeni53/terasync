"""
TeraSync Weather Service
========================
Production-grade weather data module with:
  - Real-time weather from Open-Meteo API (free, no API key)
  - In-memory caching to avoid hammering the API
  - Ethiopian-specific weather alerts (drought, flood, frost)
  - Forecast aggregation for agricultural decisions

Designed for production: when physical sensors are deployed,
this module handles all meteorological data independently.
"""

import requests
import time
import logging
from typing import Optional, Dict, List
from datetime import datetime

logger = logging.getLogger("terasync.weather")

# =====================================================================
#                     WEATHER DATA CACHE
# =====================================================================
# Cache weather per (lat, lon) rounded to 2 decimals.
# TTL = 30 minutes — weather doesn't change every second.
_cache: Dict[str, dict] = {}
CACHE_TTL_SECONDS = 1800  # 30 minutes


def _cache_key(lat: float, lon: float) -> str:
    return f"{round(lat, 2)}:{round(lon, 2)}"


def _is_cache_valid(key: str) -> bool:
    if key not in _cache:
        return False
    return (time.time() - _cache[key]["_fetched_at"]) < CACHE_TTL_SECONDS


def clear_cache():
    """Clear weather cache (for testing or manual refresh)."""
    _cache.clear()


# =====================================================================
#              OPEN-METEO API — REAL WEATHER DATA
# =====================================================================

def fetch_weather_raw(lat: float, lon: float) -> Optional[dict]:
    """
    Fetch comprehensive weather data from Open-Meteo API.
    Includes: current conditions, 7-day forecast, hourly humidity.
    
    This is the LOW-LEVEL call. Use get_weather() for cached version.
    """
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&current_weather=true"
            f"&daily=temperature_2m_max,temperature_2m_min,"
            f"precipitation_sum,windspeed_10m_max,"
            f"weathercode"
            f"&hourly=relativehumidity_2m,soil_temperature_0cm,"
            f"soil_moisture_0_1cm"
            f"&timezone=Africa%2FAddis_Ababa"
            f"&forecast_days=7"
        )
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        current = data.get("current_weather", {})
        daily = data.get("daily", {})
        hourly = data.get("hourly", {})

        # Extract humidity average from hourly data
        humidity_values = hourly.get("relativehumidity_2m", [])
        avg_humidity = (
            round(sum(humidity_values) / len(humidity_values), 1)
            if humidity_values else None
        )

        # Extract soil temperature if available
        soil_temps = hourly.get("soil_temperature_0cm", [])
        avg_soil_temp = (
            round(sum(soil_temps) / len(soil_temps), 1)
            if soil_temps else None
        )

        result = {
            # Current conditions
            "temperature": current.get("temperature"),
            "windspeed": current.get("windspeed"),
            "weathercode": current.get("weathercode"),
            "wind_direction": current.get("winddirection"),
            "humidity": avg_humidity,
            "soil_temperature": avg_soil_temp,
            
            # 7-day forecast
            "daily": {
                "dates": daily.get("time", []),
                "temp_max": daily.get("temperature_2m_max", []),
                "temp_min": daily.get("temperature_2m_min", []),
                "precipitation": daily.get("precipitation_sum", []),
                "wind_max": daily.get("windspeed_10m_max", []),
                "weathercodes": daily.get("weathercode", []),
            },
            
            # Metadata
            "fetched_at": datetime.utcnow().isoformat(),
            "source": "Open-Meteo API",
            "_fetched_at": time.time(),  # for cache TTL
        }
        
        logger.info(f"Weather fetched for ({lat}, {lon}): {current.get('temperature')}°C")
        return result

    except requests.exceptions.Timeout:
        logger.warning(f"Weather API timeout for ({lat}, {lon})")
    except requests.exceptions.ConnectionError:
        logger.warning(f"Weather API connection failed for ({lat}, {lon})")
    except Exception as e:
        logger.error(f"Weather API error for ({lat}, {lon}): {e}")
    
    return None


# =====================================================================
#               CACHED WEATHER ACCESS (USE THIS)
# =====================================================================

def get_weather(lat: float, lon: float, force_refresh: bool = False) -> Optional[dict]:
    """
    Get weather data with caching. This is the MAIN entry point.
    
    - Returns cached data if < 30 min old
    - Makes API call only when needed
    - Returns None if API fails and no cache exists
    
    Args:
        lat: Latitude of the field
        lon: Longitude of the field  
        force_refresh: Skip cache and fetch fresh data
        
    Returns:
        Weather dict or None if unavailable
    """
    key = _cache_key(lat, lon)
    
    if not force_refresh and _is_cache_valid(key):
        logger.debug(f"Weather cache hit for ({lat}, {lon})")
        return _cache[key]
    
    weather = fetch_weather_raw(lat, lon)
    if weather:
        _cache[key] = weather
        return weather
    
    # API failed — return stale cache if available
    if key in _cache:
        logger.warning(f"Using stale weather cache for ({lat}, {lon})")
        return _cache[key]
    
    return None


# =====================================================================
#           WEATHER ANALYSIS — AGRICULTURAL INTELLIGENCE
# =====================================================================

# WMO Weather interpretation codes used by Open-Meteo
WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
}


def get_weather_description(code: int) -> str:
    """Convert WMO weather code to human-readable description."""
    return WMO_CODES.get(code, f"Unknown (code {code})")


def analyze_weather_for_farming(weather: dict) -> dict:
    """
    Analyze weather conditions for agricultural decision-making.
    
    Returns:
        dict with: summary, alerts, rain_forecast, frost_risk,
        drought_risk, planting_window, irrigation_needed
    """
    if not weather:
        return {
            "summary": "Weather data unavailable",
            "alerts": ["Cannot assess weather — check internet connection"],
            "rain_forecast_mm": 0,
            "frost_risk": False,
            "drought_risk": False,
            "planting_window": "Unknown",
            "irrigation_needed": True,
        }
    
    alerts = []
    daily = weather.get("daily", {})
    precipitation = daily.get("precipitation", [])
    temp_min = daily.get("temp_min", [])
    temp_max = daily.get("temp_max", [])
    
    # Total 7-day rainfall
    total_rain = sum(p for p in precipitation if p) if precipitation else 0
    
    # Frost risk — temperature below 2°C
    frost_risk = any(t < 2 for t in temp_min if t is not None) if temp_min else False
    if frost_risk:
        alerts.append("⚠️ FROST RISK: Temperature may drop below 2°C. Protect seedlings!")
    
    # Drought risk — less than 5mm rain in 7 days + high temps
    drought_risk = total_rain < 5 and any(t > 30 for t in temp_max if t is not None)
    if drought_risk:
        alerts.append("🔥 DROUGHT WARNING: Very little rain expected. Increase irrigation!")
    
    # Heavy rain / flood risk — more than 50mm in 7 days
    flood_risk = total_rain > 50
    if flood_risk:
        alerts.append("🌊 FLOOD RISK: Heavy rainfall expected. Ensure proper drainage!")
    
    # Extreme heat
    if temp_max and any(t > 38 for t in temp_max if t is not None):
        alerts.append("☀️ HEAT ALERT: Extreme temperatures expected. Mulch and shade crops.")
    
    # Planting window assessment
    if 10 < total_rain < 50 and not frost_risk:
        planting_window = "GOOD — Adequate rain expected, no frost risk"
    elif frost_risk:
        planting_window = "POOR — Frost risk, delay planting"
    elif drought_risk:
        planting_window = "FAIR — Low rain, ensure irrigation available"
    elif flood_risk:
        planting_window = "POOR — Too much rain expected, wait for drier period"
    else:
        planting_window = "MODERATE — Monitor conditions before planting"
    
    # Irrigation need
    irrigation_needed = total_rain < 20
    
    # Build summary
    current_desc = get_weather_description(weather.get("weathercode", 0))
    summary = (
        f"{current_desc}, {weather.get('temperature', 'N/A')}°C, "
        f"Wind: {weather.get('windspeed', 'N/A')} km/h. "
        f"7-day rain: {total_rain:.1f}mm. "
        f"Humidity: {weather.get('humidity', 'N/A')}%."
    )
    
    return {
        "summary": summary,
        "alerts": alerts,
        "rain_forecast_mm": round(total_rain, 1),
        "frost_risk": frost_risk,
        "drought_risk": drought_risk,
        "flood_risk": flood_risk,
        "planting_window": planting_window,
        "irrigation_needed": irrigation_needed,
        "current_temp": weather.get("temperature"),
        "humidity": weather.get("humidity"),
        "soil_temperature": weather.get("soil_temperature"),
    }


def get_weather_summary_text(weather: dict) -> str:
    """Generate a short weather summary string for storing in recommendations."""
    if not weather:
        return "Weather data unavailable"
    
    daily = weather.get("daily", {})
    precipitation = daily.get("precipitation", [])
    total_rain = sum(p for p in precipitation if p) if precipitation else 0
    current_desc = get_weather_description(weather.get("weathercode", 0))
    
    return (
        f"Current: {weather.get('temperature', 'N/A')}°C, {current_desc}. "
        f"Wind: {weather.get('windspeed', 'N/A')} km/h. "
        f"7-day rainfall: {total_rain:.1f}mm."
    )
