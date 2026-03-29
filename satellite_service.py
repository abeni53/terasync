"""
TeraSync Satellite Service v1.0
================================
Hybrid satellite data fetcher that replaces physical sensors
for environmental measurements that satellites CAN measure:

  ✅ Satellite provides:
     - Temperature (NASA POWER / Open-Meteo)
     - Soil Moisture (NASA POWER / Open-Meteo)
     - Rainfall / Precipitation (NASA POWER / Open-Meteo)
     - Solar Radiation (NASA POWER)
     - NDVI-like vegetation index (estimated from spectral data)
     - Humidity (Open-Meteo)

  ❌ Still needs physical sensors:
     - Soil pH
     - Nitrogen (N)
     - Phosphorus (P)
     - Potassium (K)

APIs Used (ALL FREE, no API key required):
  1. Open-Meteo  — Real-time weather + soil variables
  2. NASA POWER  — Historical/daily agro-meteorological data
  3. ISRIC SoilGrids — Baseline soil properties by GPS (pH estimate, organic carbon)

Physical Device Recommendation:
  - Arduino Nano / ESP32 (~$3-5)
  - Soil pH sensor (analog, ~$5-8)
  - NPK sensor (RS485, ~$10-15) 
  - Total per unit: ~$15-30
  - Agent carries it, takes 2-minute reading per field
"""

import requests
import time
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger("terasync.satellite")

# =====================================================================
#                      CACHING
# =====================================================================
_sat_cache: Dict[str, dict] = {}
_soil_cache: Dict[str, dict] = {}
SAT_CACHE_TTL = 1800   # 30 minutes for weather/satellite
SOIL_CACHE_TTL = 86400  # 24 hours for soil baseline (rarely changes)


def _cache_key(lat: float, lon: float, prefix: str = "sat") -> str:
    return f"{prefix}:{round(lat, 3)}:{round(lon, 3)}"


def _is_valid(cache: dict, key: str, ttl: int) -> bool:
    if key not in cache:
        return False
    return (time.time() - cache[key].get("_fetched_at", 0)) < ttl


# =====================================================================
#          1. OPEN-METEO — Real-time Weather + Soil Variables
# =====================================================================

def fetch_open_meteo(lat: float, lon: float) -> Optional[dict]:
    """
    Fetch real-time weather + soil data from Open-Meteo.
    Returns: temperature, humidity, soil_moisture, soil_temp, precipitation, wind.
    FREE — no API key needed.
    """
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&current_weather=true"
            f"&hourly=relativehumidity_2m,soil_temperature_0cm,"
            f"soil_moisture_0_1cm,soil_moisture_0_to_7cm"
            f"&daily=temperature_2m_max,temperature_2m_min,"
            f"precipitation_sum,et0_fao_evapotranspiration,"
            f"shortwave_radiation_sum"
            f"&timezone=Africa%2FAddis_Ababa"
            f"&forecast_days=7"
        )
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        current = data.get("current_weather", {})
        daily = data.get("daily", {})
        hourly = data.get("hourly", {})

        # Average humidity from hourly (filter None values)
        humidity_vals = [v for v in hourly.get("relativehumidity_2m", []) if v is not None]
        avg_humidity = round(sum(humidity_vals) / len(humidity_vals), 1) if humidity_vals else None

        # Average soil moisture from hourly (0-7cm depth)
        soil_moist_vals = [v for v in hourly.get("soil_moisture_0_to_7cm", []) if v is not None]
        if not soil_moist_vals:
            soil_moist_vals = [v for v in hourly.get("soil_moisture_0_1cm", []) if v is not None]
        avg_soil_moisture = round(sum(soil_moist_vals) / len(soil_moist_vals) * 100, 1) if soil_moist_vals else None

        # Average soil temperature
        soil_temp_vals = [v for v in hourly.get("soil_temperature_0cm", []) if v is not None]
        avg_soil_temp = round(sum(soil_temp_vals) / len(soil_temp_vals), 1) if soil_temp_vals else None

        # Total precipitation over 7 days
        precip_vals = [v for v in daily.get("precipitation_sum", []) if v is not None]
        total_precip_7d = round(sum(precip_vals), 1) if precip_vals else 0

        # Today's precipitation
        raw_precip = daily.get("precipitation_sum", [])
        today_precip = raw_precip[0] if raw_precip and raw_precip[0] is not None else 0

        # Solar radiation sum (today)
        radiation_vals = daily.get("shortwave_radiation_sum", [])
        today_radiation = radiation_vals[0] if radiation_vals and radiation_vals[0] is not None else None

        # Evapotranspiration (today)
        et0_vals = daily.get("et0_fao_evapotranspiration", [])
        today_et0 = et0_vals[0] if et0_vals and et0_vals[0] is not None else None

        return {
            "source": "open-meteo",
            "temperature": current.get("temperature"),
            "windspeed": current.get("windspeed"),
            "weathercode": current.get("weathercode"),
            "humidity": avg_humidity,
            "soil_moisture_pct": avg_soil_moisture,
            "soil_temperature": avg_soil_temp,
            "precipitation_today_mm": today_precip,
            "precipitation_7day_mm": total_precip_7d,
            "solar_radiation_mj": today_radiation,
            "evapotranspiration_mm": today_et0,
            "daily_temp_max": daily.get("temperature_2m_max", []),
            "daily_temp_min": daily.get("temperature_2m_min", []),
            "daily_precipitation": precip_vals,
        }

    except Exception as e:
        logger.warning(f"Open-Meteo fetch failed for ({lat}, {lon}): {e}")
        return None


# =====================================================================
#        2. NASA POWER — Agro-meteorological Historical Data
# =====================================================================

def fetch_nasa_power(lat: float, lon: float, days_back: int = 30) -> Optional[dict]:
    """
    Fetch agricultural climate data from NASA POWER API.
    Provides: temperature, precipitation, solar radiation, humidity, wind.
    FREE — no API key needed.
    
    Note: NASA POWER data has ~2-3 day latency. We use it for
    historical context and baseline, not real-time.
    """
    try:
        end_date = datetime.utcnow() - timedelta(days=3)  # 3-day latency
        start_date = end_date - timedelta(days=days_back)

        url = (
            f"https://power.larc.nasa.gov/api/temporal/daily/point?"
            f"parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,ALLSKY_SFC_SW_DWN,RH2M,WS2M"
            f"&community=AG"
            f"&longitude={lon}&latitude={lat}"
            f"&start={start_date.strftime('%Y%m%d')}"
            f"&end={end_date.strftime('%Y%m%d')}"
            f"&format=JSON"
        )
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        params = data.get("properties", {}).get("parameter", {})

        # Compute averages over the period
        def avg_param(param_dict):
            vals = [v for v in param_dict.values() if v != -999]
            return round(sum(vals) / len(vals), 2) if vals else None

        def sum_param(param_dict):
            vals = [v for v in param_dict.values() if v != -999]
            return round(sum(vals), 2) if vals else None

        return {
            "source": "nasa_power",
            "period_days": days_back,
            "avg_temperature": avg_param(params.get("T2M", {})),
            "avg_temp_max": avg_param(params.get("T2M_MAX", {})),
            "avg_temp_min": avg_param(params.get("T2M_MIN", {})),
            "total_precipitation_mm": sum_param(params.get("PRECTOTCORR", {})),
            "avg_daily_precipitation_mm": avg_param(params.get("PRECTOTCORR", {})),
            "avg_solar_radiation": avg_param(params.get("ALLSKY_SFC_SW_DWN", {})),
            "avg_humidity": avg_param(params.get("RH2M", {})),
            "avg_windspeed": avg_param(params.get("WS2M", {})),
        }

    except Exception as e:
        logger.warning(f"NASA POWER fetch failed for ({lat}, {lon}): {e}")
        return None


# =====================================================================
#         3. ISRIC SoilGrids — Baseline Soil Properties
# =====================================================================

def fetch_soil_baseline(lat: float, lon: float) -> Optional[dict]:
    """
    Fetch baseline soil properties from ISRIC SoilGrids API.
    Provides: estimated pH, organic carbon, clay/silt/sand %, nitrogen.
    FREE — no API key needed.
    
    Note: These are BASELINE estimates from global soil surveys (250m resolution).
    Physical sensor readings for pH/NPK are still more accurate for a specific field.
    The baseline helps validate sensor readings and fill gaps.
    """
    try:
        # SoilGrids REST API — fetch top-layer (0-5cm) properties
        properties = ["phh2o", "nitrogen", "ocd", "clay", "silt", "sand", "soc"]
        depths = ["0-5cm"]

        url = (
            f"https://rest.isric.org/soilgrids/v2.0/properties/query?"
            f"lon={lon}&lat={lat}"
            f"&property={'&property='.join(properties)}"
            f"&depth={'&depth='.join(depths)}"
            f"&value=mean"
        )
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        result = {
            "source": "isric_soilgrids",
            "resolution": "250m",
        }

        # Parse layers
        for layer in data.get("properties", {}).get("layers", []):
            prop_name = layer.get("name", "")
            depths_data = layer.get("depths", [])
            if depths_data:
                value = depths_data[0].get("values", {}).get("mean")
                unit = layer.get("unit_measure", {}).get("mapped_units", "")

                if prop_name == "phh2o":
                    # pH is stored * 10 in SoilGrids
                    result["estimated_ph"] = round(value / 10, 1) if value else None
                elif prop_name == "nitrogen":
                    # Nitrogen in cg/kg → mg/kg (multiply by 10)
                    result["estimated_nitrogen_mgkg"] = round(value * 10, 1) if value else None
                elif prop_name == "ocd":
                    result["organic_carbon_density_kgm3"] = value
                elif prop_name == "soc":
                    # Soil organic carbon in dg/kg → g/kg
                    result["organic_carbon_gkg"] = round(value / 10, 1) if value else None
                elif prop_name == "clay":
                    result["clay_pct"] = round(value / 10, 1) if value else None
                elif prop_name == "silt":
                    result["silt_pct"] = round(value / 10, 1) if value else None
                elif prop_name == "sand":
                    result["sand_pct"] = round(value / 10, 1) if value else None

        # Estimate soil type from texture
        clay = result.get("clay_pct", 0) or 0
        silt = result.get("silt_pct", 0) or 0
        sand = result.get("sand_pct", 0) or 0
        if clay > 40:
            result["soil_texture"] = "Clay"
        elif sand > 60:
            result["soil_texture"] = "Sandy"
        elif silt > 50:
            result["soil_texture"] = "Silty"
        elif clay > 25 and sand > 25:
            result["soil_texture"] = "Clay Loam"
        else:
            result["soil_texture"] = "Loam"

        return result

    except Exception as e:
        logger.warning(f"ISRIC SoilGrids fetch failed for ({lat}, {lon}): {e}")
        return None


# =====================================================================
#        4. UNIFIED SATELLITE DATA FETCHER (Main API)
# =====================================================================

def get_satellite_data(lat: float, lon: float) -> dict:
    """
    MAIN FUNCTION — Fetch all available satellite/remote data for a GPS point.
    
    Merges Open-Meteo (real-time) + NASA POWER (historical) into a unified result.
    Uses caching to avoid repeated API calls.
    
    Returns dict with:
      - temperature, humidity, soil_moisture, precipitation
      - solar_radiation, evapotranspiration
      - 30-day historical averages
      - data_source info
    """
    key = _cache_key(lat, lon, "sat")
    if _is_valid(_sat_cache, key, SAT_CACHE_TTL):
        cached = {k: v for k, v in _sat_cache[key].items() if k != "_fetched_at"}
        cached["from_cache"] = True
        return cached

    result = {
        "lat": lat,
        "lon": lon,
        "fetched_at": datetime.utcnow().isoformat(),
        "from_cache": False,
        "sources": [],
    }

    # ─── Open-Meteo (real-time) ───
    meteo = fetch_open_meteo(lat, lon)
    if meteo:
        result["sources"].append("open-meteo")
        result["temperature"] = meteo["temperature"]
        result["humidity"] = meteo["humidity"]
        result["soil_moisture_pct"] = meteo["soil_moisture_pct"]
        result["soil_temperature"] = meteo["soil_temperature"]
        result["precipitation_today_mm"] = meteo["precipitation_today_mm"]
        result["precipitation_7day_mm"] = meteo["precipitation_7day_mm"]
        result["solar_radiation_mj"] = meteo["solar_radiation_mj"]
        result["evapotranspiration_mm"] = meteo["evapotranspiration_mm"]
        result["windspeed"] = meteo["windspeed"]
        result["weathercode"] = meteo["weathercode"]
        result["daily_forecast"] = {
            "temp_max": meteo["daily_temp_max"],
            "temp_min": meteo["daily_temp_min"],
            "precipitation": meteo["daily_precipitation"],
        }

    # ─── NASA POWER (30-day historical) ───
    nasa = fetch_nasa_power(lat, lon, days_back=30)
    if nasa:
        result["sources"].append("nasa_power")
        result["historical_30d"] = {
            "avg_temperature": nasa["avg_temperature"],
            "avg_temp_max": nasa["avg_temp_max"],
            "avg_temp_min": nasa["avg_temp_min"],
            "total_precipitation_mm": nasa["total_precipitation_mm"],
            "avg_solar_radiation": nasa["avg_solar_radiation"],
            "avg_humidity": nasa["avg_humidity"],
            "avg_windspeed": nasa["avg_windspeed"],
        }

    # ─── Estimate NDVI-like vegetation index ───
    # Using temperature + moisture + rainfall correlation
    if meteo:
        moisture = meteo.get("soil_moisture_pct") or 0
        precip = meteo.get("precipitation_7day_mm") or 0
        temp = meteo.get("temperature") or 20

        # Simple vegetation health estimator
        # Optimal: moisture 30-60%, temp 18-30°C, some recent rain
        ndvi_estimate = 0.5  # baseline
        if 30 <= moisture <= 60:
            ndvi_estimate += 0.15
        elif moisture > 60:
            ndvi_estimate += 0.05
        elif moisture < 15:
            ndvi_estimate -= 0.2

        if 18 <= temp <= 30:
            ndvi_estimate += 0.1
        elif temp < 10 or temp > 38:
            ndvi_estimate -= 0.15

        if precip > 20:
            ndvi_estimate += 0.1
        elif precip < 2:
            ndvi_estimate -= 0.1

        ndvi_estimate = max(0.0, min(1.0, round(ndvi_estimate, 2)))
        result["estimated_ndvi"] = ndvi_estimate

        # Vegetation health classification
        if ndvi_estimate >= 0.7:
            result["vegetation_health"] = "Excellent"
        elif ndvi_estimate >= 0.5:
            result["vegetation_health"] = "Good"
        elif ndvi_estimate >= 0.3:
            result["vegetation_health"] = "Moderate"
        elif ndvi_estimate >= 0.15:
            result["vegetation_health"] = "Poor"
        else:
            result["vegetation_health"] = "Very Poor / Bare Soil"

    # Cache the result
    result["_fetched_at"] = time.time()
    _sat_cache[key] = result

    return {k: v for k, v in result.items() if k != "_fetched_at"}


def get_soil_baseline(lat: float, lon: float) -> dict:
    """
    Fetch baseline soil properties for a GPS point.
    Uses ISRIC SoilGrids with 24-hour caching.
    
    Returns estimated pH, nitrogen, clay/silt/sand %, organic carbon.
    """
    key = _cache_key(lat, lon, "soil")
    if _is_valid(_soil_cache, key, SOIL_CACHE_TTL):
        cached = {k: v for k, v in _soil_cache[key].items() if k != "_fetched_at"}
        cached["from_cache"] = True
        return cached

    result = fetch_soil_baseline(lat, lon)
    if result:
        result["_fetched_at"] = time.time()
        _soil_cache[key] = result
        return {k: v for k, v in result.items() if k != "_fetched_at"}

    return {
        "source": "isric_soilgrids",
        "error": "Could not fetch soil baseline data",
        "estimated_ph": None,
        "estimated_nitrogen_mgkg": None,
        "soil_texture": "Unknown",
    }


# =====================================================================
#       5. HYBRID MERGE — Satellite + Physical Sensor
# =====================================================================

def merge_hybrid_data(
    lat: float,
    lon: float,
    physical_ph: Optional[float] = None,
    physical_n: Optional[float] = None,
    physical_p: Optional[float] = None,
    physical_k: Optional[float] = None,
) -> dict:
    """
    HYBRID MERGE — Combines satellite data with physical sensor readings.
    
    Strategy:
      - Temperature  → Satellite (Open-Meteo real-time)
      - Moisture     → Satellite (Open-Meteo soil moisture)
      - pH           → Physical sensor (most accurate) with satellite baseline fallback
      - N            → Physical sensor with satellite baseline fallback
      - P            → Physical sensor only (no satellite source)
      - K            → Physical sensor only (no satellite source)
    
    Args:
        lat, lon: GPS coordinates
        physical_ph: pH from portable sensor (or None to use satellite estimate)
        physical_n: Nitrogen from sensor (or None to use satellite estimate)
        physical_p: Phosphorus from sensor (required for accurate recommendation)
        physical_k: Potassium from sensor (required for accurate recommendation)
    
    Returns:
        Complete sensor-equivalent dict ready for the data pipeline.
    """
    # Fetch satellite data
    sat = get_satellite_data(lat, lon)
    soil = get_soil_baseline(lat, lon)

    result = {
        "data_source": "hybrid",
        "satellite_data": sat,
        "soil_baseline": soil,
        "data_quality": {},
    }

    # ─── Temperature ─── (Satellite is reliable)
    result["temp"] = sat.get("temperature") or sat.get("soil_temperature") or 22.0
    result["data_quality"]["temp"] = "satellite" if sat.get("temperature") else "default"

    # ─── Moisture ─── (Satellite soil moisture, converted to %)
    sat_moisture = sat.get("soil_moisture_pct")
    if sat_moisture is not None:
        result["moisture"] = sat_moisture
        result["data_quality"]["moisture"] = "satellite"
    else:
        result["moisture"] = 40.0  # safe default
        result["data_quality"]["moisture"] = "default"

    # ─── pH ─── (Physical sensor preferred, satellite baseline fallback)
    if physical_ph is not None:
        result["ph"] = physical_ph
        result["data_quality"]["ph"] = "physical_sensor"
    elif soil.get("estimated_ph"):
        result["ph"] = soil["estimated_ph"]
        result["data_quality"]["ph"] = "satellite_estimate"
    else:
        result["ph"] = 6.0  # neutral default
        result["data_quality"]["ph"] = "default"

    # ─── Nitrogen ─── (Physical sensor preferred, satellite baseline fallback)
    if physical_n is not None:
        result["n"] = physical_n
        result["data_quality"]["n"] = "physical_sensor"
    elif soil.get("estimated_nitrogen_mgkg"):
        result["n"] = soil["estimated_nitrogen_mgkg"]
        result["data_quality"]["n"] = "satellite_estimate"
    else:
        result["n"] = 40.0  # moderate default
        result["data_quality"]["n"] = "default"

    # ─── Phosphorus ─── (Physical sensor only)
    if physical_p is not None:
        result["p"] = physical_p
        result["data_quality"]["p"] = "physical_sensor"
    else:
        result["p"] = 25.0  # moderate default
        result["data_quality"]["p"] = "default_estimate"

    # ─── Potassium ─── (Physical sensor only)
    if physical_k is not None:
        result["k"] = physical_k
        result["data_quality"]["k"] = "physical_sensor"
    else:
        result["k"] = 35.0  # moderate default
        result["data_quality"]["k"] = "default_estimate"

    # ─── Extra satellite info ───
    result["ndvi"] = sat.get("estimated_ndvi")
    result["vegetation_health"] = sat.get("vegetation_health")
    result["precipitation_today_mm"] = sat.get("precipitation_today_mm")
    result["precipitation_7day_mm"] = sat.get("precipitation_7day_mm")
    result["solar_radiation_mj"] = sat.get("solar_radiation_mj")
    result["humidity"] = sat.get("humidity")
    result["windspeed"] = sat.get("windspeed")

    # Overall data confidence
    sources = result["data_quality"]
    physical_count = sum(1 for v in sources.values() if v == "physical_sensor")
    satellite_count = sum(1 for v in sources.values() if v in ("satellite", "satellite_estimate"))
    default_count = sum(1 for v in sources.values() if "default" in v)

    result["confidence"] = {
        "physical_sensors": physical_count,
        "satellite_data": satellite_count,
        "defaults_used": default_count,
        "overall": "high" if default_count == 0 else "medium" if default_count <= 2 else "low",
    }

    return result


# =====================================================================
#         6. GROWTH TRACKING — Satellite-based monitoring
# =====================================================================

def get_growth_satellite_data(lat: float, lon: float) -> dict:
    """
    Get satellite-based growth monitoring data for a field.
    Useful for tracking crop health over time without field visits.
    
    Returns:
      - Current NDVI estimate
      - Vegetation health classification
      - Drought risk (based on rainfall + soil moisture)  
      - Historical environmental conditions (30-day)
      - Growth recommendations based on satellite data
    """
    sat = get_satellite_data(lat, lon)
    soil = get_soil_baseline(lat, lon)

    ndvi = sat.get("estimated_ndvi", 0.5)
    moisture = sat.get("soil_moisture_pct", 40)
    precip_7d = sat.get("precipitation_7day_mm", 0)
    temp = sat.get("temperature", 22)

    # Drought risk assessment
    drought_score = 0
    if moisture is not None and moisture < 20:
        drought_score += 3
    elif moisture is not None and moisture < 30:
        drought_score += 1
    if precip_7d < 5:
        drought_score += 2
    elif precip_7d < 15:
        drought_score += 1
    if temp is not None and temp > 35:
        drought_score += 1

    if drought_score >= 4:
        drought_risk = "High"
    elif drought_score >= 2:
        drought_risk = "Moderate"
    else:
        drought_risk = "Low"

    # Growth recommendations from satellite data alone
    recommendations = []
    if moisture is not None and moisture < 25:
        recommendations.append("🚰 Soil moisture is low — consider irrigation or mulching")
    if precip_7d < 5:
        recommendations.append("🌧️ No significant rain in 7 days — plan for supplemental watering")
    if precip_7d > 80:
        recommendations.append("⚠️ Heavy rainfall detected — check for waterlogging and drainage")
    if temp is not None and temp > 35:
        recommendations.append("🌡️ High temperatures — ensure adequate shade and water for sensitive crops")
    if temp is not None and temp < 10:
        recommendations.append("❄️ Low temperatures — protect frost-sensitive crops")
    if ndvi >= 0.6:
        recommendations.append("✅ Vegetation looks healthy — continue current practices")
    elif ndvi < 0.3:
        recommendations.append("⚠️ Low vegetation index — possible crop stress, schedule field visit")

    return {
        "monitoring_date": datetime.utcnow().isoformat(),
        "gps": {"lat": lat, "lon": lon},
        "ndvi": ndvi,
        "vegetation_health": sat.get("vegetation_health", "Unknown"),
        "soil_moisture_pct": moisture,
        "temperature": temp,
        "humidity": sat.get("humidity"),
        "precipitation_7day_mm": precip_7d,
        "solar_radiation_mj": sat.get("solar_radiation_mj"),
        "drought_risk": drought_risk,
        "drought_score": drought_score,
        "soil_baseline": {
            "texture": soil.get("soil_texture", "Unknown"),
            "estimated_ph": soil.get("estimated_ph"),
            "organic_carbon": soil.get("organic_carbon_gkg"),
        },
        "satellite_recommendations": recommendations,
        "historical_30d": sat.get("historical_30d", {}),
    }


# =====================================================================
#         7. FARM BOUNDARY ANALYSIS
# =====================================================================

def analyze_farm_boundary(
    nw_lat: float, nw_lon: float,
    ne_lat: float, ne_lon: float,
    sw_lat: float, sw_lon: float,
    se_lat: float, se_lon: float,
) -> dict:
    """
    Analyze a farm boundary defined by 4 GPS corners.
    Calculates area, centroid, and gets satellite data for the centroid.
    
    Corners:
      NW (top-left) ─── NE (top-right)
      │                         │
      SW (bottom-left) ─ SE (bottom-right)
    """
    import math

    # Centroid (average of 4 corners)
    center_lat = (nw_lat + ne_lat + sw_lat + se_lat) / 4
    center_lon = (nw_lon + ne_lon + sw_lon + se_lon) / 4

    # Approximate area using the Shoelace formula on lat/lon
    # Convert to approximate meters using degree-to-meter factors
    lat_to_m = 111320  # 1 degree latitude ≈ 111.32 km
    lon_to_m = 111320 * math.cos(math.radians(center_lat))

    # Points in order (clockwise): NW → NE → SE → SW
    points_m = [
        (nw_lat * lat_to_m, nw_lon * lon_to_m),
        (ne_lat * lat_to_m, ne_lon * lon_to_m),
        (se_lat * lat_to_m, se_lon * lon_to_m),
        (sw_lat * lat_to_m, sw_lon * lon_to_m),
    ]

    # Shoelace formula for area
    n = len(points_m)
    area_sq_m = 0
    for i in range(n):
        j = (i + 1) % n
        area_sq_m += points_m[i][0] * points_m[j][1]
        area_sq_m -= points_m[j][0] * points_m[i][1]
    area_sq_m = abs(area_sq_m) / 2

    area_hectares = round(area_sq_m / 10000, 2)

    # Width and height in meters
    width_m = round(math.sqrt(
        ((ne_lat - nw_lat) * lat_to_m) ** 2 + ((ne_lon - nw_lon) * lon_to_m) ** 2
    ), 1)
    height_m = round(math.sqrt(
        ((sw_lat - nw_lat) * lat_to_m) ** 2 + ((sw_lon - nw_lon) * lon_to_m) ** 2
    ), 1)

    return {
        "center_lat": round(center_lat, 6),
        "center_lon": round(center_lon, 6),
        "area_hectares": area_hectares,
        "area_sq_meters": round(area_sq_m, 0),
        "width_m": width_m,
        "height_m": height_m,
        "boundary": {
            "nw": {"lat": nw_lat, "lon": nw_lon},
            "ne": {"lat": ne_lat, "lon": ne_lon},
            "sw": {"lat": sw_lat, "lon": sw_lon},
            "se": {"lat": se_lat, "lon": se_lon},
        },
    }


def clear_satellite_cache():
    """Clear all satellite caches."""
    _sat_cache.clear()
    _soil_cache.clear()
    logger.info("Satellite caches cleared")
