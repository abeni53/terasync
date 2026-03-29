"""
TeraSync Recommendation Engine
===============================
AI-powered crop selection and fertilizer calculation.
Uses rule-based expert system calibrated for Ethiopian farming conditions.

Input:  Soil sensor data (pH, temp, NPK, moisture) + weather data
Output: Crop recommendation, fertilizer prescription, planting/irrigation advice

Integrated with:
  - weather_service.py  → Real-time meteorological data
  - soil_analyzer.py    → Soil health scoring & nutrient classification
  - data_pipeline.py    → Called automatically when sensor data arrives
"""

from typing import Optional


# =====================================================================
#     BACKWARD COMPATIBILITY — fetch_weather wrapper
# =====================================================================

def fetch_weather(lat: float, lon: float) -> Optional[dict]:
    """
    Fetch weather data. Delegates to weather_service.py (with caching).
    Kept for backward compatibility with dashboard.py imports.
    """
    from weather_service import get_weather
    weather = get_weather(lat, lon)
    if weather:
        daily = weather.get("daily", {})
        return {
            "temperature": weather.get("temperature"),
            "windspeed": weather.get("windspeed"),
            "weathercode": weather.get("weathercode"),
            "daily": {
                "precipitation_sum": daily.get("precipitation", []),
            },
        }
    return None


# =====================================================================
#           CROP DATABASE — Ethiopian Crops Knowledge Base
# =====================================================================

CROP_PROFILES = {
    "Teff": {
        "ph_range": (5.2, 6.8),
        "temp_range": (10, 22),
        "altitude": "Highland (2000-3000m)",
        "season": "Meher (June-September planting)",
        "n_target": 105,    # kg/ha equivalent target
        "p_target": 45,
        "nps_target": 50,
        "planting": "Broadcast teff seeds thinly on prepared bed. Sow 1-2cm deep. Plant after first rains.",
        "irrigation": "Teff is primarily rain-fed. Avoid waterlogging — it causes root rot.",
    },
    "Maize": {
        "ph_range": (5.5, 7.5),
        "temp_range": (18, 35),
        "altitude": "Midland (1500-2200m)",
        "season": "Meher or Belg season",
        "n_target": 120,
        "p_target": 60,
        "nps_target": 50,
        "planting": "Plant 5cm deep, 75cm row spacing, 30cm between plants. Apply DAP at planting.",
        "irrigation": "Needs regular watering during tasseling stage (60-90 days). Critical water period.",
    },
    "Haricot Beans": {
        "ph_range": (5.0, 6.5),
        "temp_range": (15, 28),
        "altitude": "Various (1200-2200m)",
        "season": "Meher or Belg",
        "n_target": 85,
        "p_target": 55,
        "nps_target": 40,
        "planting": "Sow 5-8cm deep, 40cm row spacing, 10cm between plants. Inoculate with rhizobium.",
        "irrigation": "Moderate watering. Avoid waterlogging — beans are sensitive to excess moisture.",
    },
    "Wheat": {
        "ph_range": (5.5, 7.0),
        "temp_range": (12, 24),
        "altitude": "Highland (1800-2800m)",
        "season": "Meher (June-August planting)",
        "n_target": 110,
        "p_target": 50,
        "nps_target": 45,
        "planting": "Drill seed 3-5cm deep, 20cm row spacing. Use certified seed.",
        "irrigation": "Rain-fed in highlands. Supplemental irrigation during dry spells.",
    },
    "Sorghum": {
        "ph_range": (5.5, 8.0),
        "temp_range": (25, 40),
        "altitude": "Lowland to Midland (500-1800m)",
        "season": "Meher season",
        "n_target": 80,
        "p_target": 40,
        "nps_target": 35,
        "planting": "Plant 3-5cm deep, 75cm rows. Tolerates poor soil better than maize.",
        "irrigation": "Drought-tolerant. Minimal irrigation needed once established.",
    },
}


# =====================================================================
#            RECOMMENDATION ENGINE (Rule-Based AI)
# =====================================================================

def generate_recommendation(
    ph: float,
    temp: float,
    n: float,
    p: float,
    k: float,
    moisture: float = None,
    weather: dict = None,
) -> dict:
    """
    Generate crop recommendation based on soil sensor data + weather.
    
    Decision Logic:
      1. Evaluate pH + temperature to select best-fit crop
      2. Calculate fertilizer deficit (target - current nutrient level)
      3. Check moisture and weather for irrigation advice
      4. Generate planting calendar based on Ethiopian seasons
      5. Add warnings for extreme conditions
    
    Args:
        ph:       Soil pH level (0-14)
        temp:     Soil / air temperature (°C)
        n:        Nitrogen (mg/kg)
        p:        Phosphorus (mg/kg)
        k:        Potassium (mg/kg)
        moisture: Soil moisture (%), optional
        weather:  Weather dict from weather_service, optional

    Returns:
        dict with: crop, fertilizer amounts, planting/irrigation advice,
                   message, weather_summary, confidence_score
    """
    # ── Weather Processing ──────────────────────────────────
    weather_summary = None
    rain_expected = False
    frost_risk = False
    drought_risk = False
    
    if weather:
        temp_w = weather.get("temperature", "N/A")
        wind = weather.get("windspeed", "N/A")
        daily = weather.get("daily", {})
        precip_list = daily.get("precipitation_sum", daily.get("precipitation", []))
        precip_7d = sum(p_val for p_val in (precip_list or [0]) if p_val)
        rain_expected = precip_7d > 5
        drought_risk = precip_7d < 3 and (temp > 30 if temp else False)
        
        temp_min_list = daily.get("temp_min", daily.get("temperature_2m_min", []))
        frost_risk = any(t < 2 for t in (temp_min_list or []) if t is not None)
        
        weather_summary = (
            f"Current: {temp_w}°C, Wind: {wind} km/h. "
            f"7-day rainfall: {precip_7d:.1f}mm."
        )

    # ── Crop Selection (Expert Rules) ───────────────────────
    # Score each crop based on how well conditions match
    crop_scores = {}
    for crop_name, profile in CROP_PROFILES.items():
        score = 0
        ph_lo, ph_hi = profile["ph_range"]
        temp_lo, temp_hi = profile["temp_range"]
        
        # pH suitability (0-40 points)
        if ph_lo <= ph <= ph_hi:
            ph_center = (ph_lo + ph_hi) / 2
            score += 40 - abs(ph - ph_center) * 5
        else:
            distance = min(abs(ph - ph_lo), abs(ph - ph_hi))
            score += max(0, 20 - distance * 10)
        
        # Temperature suitability (0-30 points)
        if temp_lo <= temp <= temp_hi:
            score += 30
        else:
            distance = min(abs(temp - temp_lo), abs(temp - temp_hi))
            score += max(0, 15 - distance * 2)
        
        # Moisture bonus (0-15 points)
        if moisture is not None:
            if crop_name == "Teff" and 30 <= moisture <= 60:
                score += 15
            elif crop_name == "Sorghum" and moisture < 35:
                score += 15  # drought tolerant
            elif crop_name in ("Maize", "Wheat") and 35 <= moisture <= 65:
                score += 15
            elif crop_name == "Haricot Beans" and 25 <= moisture <= 55:
                score += 15
            else:
                score += 5
        
        # Weather bonus (0-15 points)
        if weather:
            if rain_expected and crop_name in ("Teff", "Wheat"):
                score += 15  # Rain-fed crops benefit
            elif not rain_expected and crop_name == "Sorghum":
                score += 15  # Drought-tolerant
            elif rain_expected:
                score += 10
            else:
                score += 5
        
        crop_scores[crop_name] = max(0, round(score, 1))
    
    # Select crop with highest score
    best_crop = max(crop_scores, key=crop_scores.get)
    confidence = min(round(crop_scores[best_crop]), 100)
    profile = CROP_PROFILES[best_crop]
    
    # ── Fertilizer Calculation ──────────────────────────────
    urea = max(0, round(profile["n_target"] - n, 1))
    dap = max(0, round(profile["p_target"] - p, 1))
    nps = max(0, round(profile["nps_target"] - p, 1))
    
    # Lime calculation — only if pH < 5.5
    lime = round(max(0, (5.8 - ph) * 1.5), 1) if ph < 5.5 else 0
    
    # ── Build Advisory Messages ─────────────────────────────
    messages = []
    
    # pH-based message
    if ph < 5.0:
        messages.append(f"Soil is very acidic (pH {ph}). Apply {lime} ton/ha lime, wait 2-3 weeks before planting.")
    elif ph < 5.5:
        messages.append(f"Soil is acidic (pH {ph}). Lime application recommended before planting.")
    elif ph > 7.5:
        messages.append(f"Soil is alkaline (pH {ph}). Consider adding organic matter (compost/manure).")
    else:
        messages.append(f"Soil pH ({ph}) is good for {best_crop}.")
    
    # Nutrient messages
    if n < 30:
        messages.append("Nitrogen is critically low. Apply urea in split doses.")
    if p < 15:
        messages.append("Phosphorus is very low. Apply DAP at planting time.")
    if k < 30:
        messages.append("Low potassium — add KCl (Muriate of Potash) 25 kg/ha.")
    
    # Weather alerts
    if frost_risk:
        messages.append("⚠️ Frost risk in forecast. Delay planting of sensitive crops.")
    if drought_risk:
        messages.append("⚠️ Drought conditions expected. Ensure irrigation is available.")
    
    # Moisture assessment
    if moisture is not None:
        if moisture < 15:
            messages.append("Soil is very dry. Irrigate before planting.")
        elif moisture > 75:
            messages.append("Soil is waterlogged. Wait for drainage before planting.")
    
    message = " ".join(messages)
    
    # ── Irrigation Advice ───────────────────────────────────
    if rain_expected:
        irrigation_advice = f"Rain expected ({weather_summary or 'forecast available'}). Reduce irrigation."
    elif drought_risk:
        irrigation_advice = "Drought risk — increase irrigation frequency. Mulch to retain soil moisture."
    elif moisture is not None and moisture < 25:
        irrigation_advice = "Soil moisture is low. Water before planting and maintain regular irrigation."
    elif moisture is not None and moisture > 65:
        irrigation_advice = "Adequate moisture. Monitor drainage to prevent waterlogging."
    else:
        irrigation_advice = profile["irrigation"]
    
    # ── Planting Advice ─────────────────────────────────────
    planting_advice = profile["planting"]
    if lime > 0:
        planting_advice = f"Apply lime first ({lime} ton/ha), wait 2-3 weeks, then: {planting_advice}"
    if frost_risk:
        planting_advice = f"⚠️ Delay planting (frost risk). When safe: {planting_advice}"
    
    return {
        "crop": best_crop,
        "urea_kg": urea,
        "dap_kg": dap,
        "nps_kg": nps,
        "lime_ton": lime,
        "planting_advice": planting_advice,
        "irrigation_advice": irrigation_advice,
        "message": message,
        "weather_summary": weather_summary,
        "confidence_score": confidence,
        "crop_scores": crop_scores,  # Show all crop scores for transparency
        "season": profile["season"],
        "altitude_zone": profile["altitude"],
    }
