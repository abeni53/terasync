"""
TeraSync Soil Analyzer
======================
Intelligent soil data analysis module:
  - Soil health scoring (0-100 scale)
  - Data validation and quality checks
  - Anomaly detection (flag bad sensor readings)
  - Nutrient classification (Deficient / Low / Adequate / High / Excess)
  - Ethiopian soil type estimation
  - Trend analysis over historical readings

This module sits between raw sensor data and the recommendation engine,
ensuring only quality data reaches the AI decision layer.
"""

import logging
from typing import Optional, List, Dict
from datetime import datetime

logger = logging.getLogger("terasync.soil")

# =====================================================================
#           VALID SENSOR RANGES (Physical Limits)
# =====================================================================
# If a reading falls outside these absolute limits, the sensor
# is malfunctioning or the data is corrupted.

SENSOR_LIMITS = {
    "temp":     (-10.0, 60.0),    # °C — Ethiopian range
    "ph":       (0.0, 14.0),      # pH scale
    "n":        (0.0, 500.0),     # mg/kg Nitrogen
    "p":        (0.0, 300.0),     # mg/kg Phosphorus
    "k":        (0.0, 500.0),     # mg/kg Potassium
    "moisture": (0.0, 100.0),     # % volumetric water content
}

# Optimal ranges for Ethiopian agriculture
OPTIMAL_RANGES = {
    "temp":     (15.0, 30.0),
    "ph":       (5.5, 7.0),
    "n":        (40.0, 120.0),
    "p":        (20.0, 60.0),
    "k":        (40.0, 80.0),
    "moisture": (25.0, 65.0),
}


# =====================================================================
#               DATA VALIDATION & QUALITY SCORING
# =====================================================================

def validate_reading(temp: float, ph: float, n: float, p: float, k: float,
                     moisture: float = None) -> dict:
    """
    Validate a sensor reading against physical limits.
    
    Returns:
        dict with:
          - is_valid (bool): Whether the reading passes basic checks
          - quality_score (float): 0.0 to 1.0 data quality rating
          - errors (list): Critical errors (out-of-range)
          - warnings (list): Non-critical warnings (unusual but possible)
    """
    errors = []
    warnings = []
    quality_points = 0
    total_checks = 0
    
    readings = {"temp": temp, "ph": ph, "n": n, "p": p, "k": k}
    if moisture is not None:
        readings["moisture"] = moisture
    
    for param, value in readings.items():
        total_checks += 1
        lo, hi = SENSOR_LIMITS[param]
        opt_lo, opt_hi = OPTIMAL_RANGES[param]
        
        if value is None:
            errors.append(f"{param}: Missing value")
            continue
        
        # Hard limit check — sensor malfunction
        if value < lo or value > hi:
            errors.append(
                f"{param}: Value {value} is outside physical limits [{lo}, {hi}]. "
                f"Possible sensor malfunction."
            )
            continue
        
        # Within optimal range = full quality
        if opt_lo <= value <= opt_hi:
            quality_points += 1.0
        # Within limits but outside optimal = partial quality
        else:
            quality_points += 0.6
            if value < opt_lo * 0.5 or value > opt_hi * 1.5:
                warnings.append(
                    f"{param}: Value {value} is unusual (expected {opt_lo}-{opt_hi}). "
                    f"Verify sensor calibration."
                )
    
    # Chemical consistency checks
    if n > 0 and p > 0 and n / p > 10:
        warnings.append("N:P ratio > 10:1 — unusual, verify nitrogen sensor")
    
    if ph < 4.0 and moisture and moisture > 70:
        warnings.append("Very acidic + waterlogged — possible sensor contamination")
    
    quality_score = quality_points / total_checks if total_checks > 0 else 0
    
    return {
        "is_valid": len(errors) == 0,
        "quality_score": round(quality_score, 2),
        "errors": errors,
        "warnings": warnings,
        "readings_checked": total_checks,
    }


# =====================================================================
#               SOIL HEALTH SCORING (0-100)
# =====================================================================

def calculate_soil_health(ph: float, n: float, p: float, k: float,
                          moisture: float = None, temp: float = None) -> dict:
    """
    Calculate comprehensive soil health score (0-100).
    
    Scoring components:
      - pH balance:     25 points (ideal: 5.5-7.0)
      - Nitrogen:       20 points (ideal: 40-120 mg/kg)
      - Phosphorus:     20 points (ideal: 20-60 mg/kg)
      - Potassium:      15 points (ideal: 40-80 mg/kg)
      - Moisture:       10 points (ideal: 25-65%)
      - Temperature:    10 points (ideal: 15-30°C)
    
    Returns:
        dict with: score (0-100), grade, components, interpretation
    """
    
    def score_parameter(value, optimal_lo, optimal_hi, max_points, name):
        """Score a single parameter. Full points if in range, scaled down outside."""
        if value is None:
            return {"score": max_points * 0.5, "status": "unknown", "name": name}
        
        if optimal_lo <= value <= optimal_hi:
            status = "optimal"
            score = max_points
        else:
            # Calculate how far outside the range
            if value < optimal_lo:
                deviation = (optimal_lo - value) / optimal_lo
            else:
                deviation = (value - optimal_hi) / optimal_hi
            
            score = max(0, max_points * (1 - min(deviation, 1)))
            
            if score > max_points * 0.7:
                status = "good"
            elif score > max_points * 0.4:
                status = "fair"
            else:
                status = "poor"
        
        return {"score": round(score, 1), "status": status, "name": name, "value": value}
    
    components = [
        score_parameter(ph, 5.5, 7.0, 25, "pH Balance"),
        score_parameter(n, 40, 120, 20, "Nitrogen"),
        score_parameter(p, 20, 60, 20, "Phosphorus"),
        score_parameter(k, 40, 80, 15, "Potassium"),
        score_parameter(moisture, 25, 65, 10, "Moisture"),
        score_parameter(temp, 15, 30, 10, "Temperature"),
    ]
    
    total_score = sum(c["score"] for c in components)
    
    # Grade classification
    if total_score >= 85:
        grade = "Excellent"
        interpretation = "Soil is in excellent condition. Ideal for most Ethiopian crops."
    elif total_score >= 70:
        grade = "Good"
        interpretation = "Soil is healthy with minor deficiencies. Good crop potential."
    elif total_score >= 50:
        grade = "Fair"
        interpretation = "Soil needs improvement. Apply recommended fertilizers."
    elif total_score >= 30:
        grade = "Poor"
        interpretation = "Significant soil issues detected. Treatment required before planting."
    else:
        grade = "Critical"
        interpretation = "Soil is severely degraded. Major intervention needed."
    
    return {
        "score": round(total_score, 1),
        "grade": grade,
        "interpretation": interpretation,
        "components": components,
    }


# =====================================================================
#             NUTRIENT CLASSIFICATION
# =====================================================================

NUTRIENT_CLASSES = {
    "n": [
        (0, 20, "Deficient", "Severely low nitrogen. Crop growth will be stunted."),
        (20, 40, "Low", "Below optimal. Apply urea or compost."),
        (40, 80, "Adequate", "Good nitrogen level for most crops."),
        (80, 120, "High", "Sufficient nitrogen. Reduce nitrogen fertilizer."),
        (120, 500, "Excess", "Too much nitrogen. Risk of leaf burn and water pollution."),
    ],
    "p": [
        (0, 10, "Deficient", "Very low phosphorus. Root development will suffer."),
        (10, 20, "Low", "Below optimal. Apply DAP or NPS."),
        (20, 45, "Adequate", "Good phosphorus level."),
        (45, 80, "High", "Sufficient phosphorus. Reduce P fertilizer."),
        (80, 300, "Excess", "Excess phosphorus. Risk of nutrient lockout."),
    ],
    "k": [
        (0, 20, "Deficient", "Very low potassium. Plants will be weak."),
        (20, 40, "Low", "Below optimal. Apply KCl."),
        (40, 60, "Adequate", "Good potassium level."),
        (60, 100, "High", "Sufficient potassium."),
        (100, 500, "Excess", "Excess potassium. May block magnesium uptake."),
    ],
}


def classify_nutrients(n: float, p: float, k: float) -> dict:
    """
    Classify each nutrient into Deficient/Low/Adequate/High/Excess.
    
    Returns:
        dict with classification for each nutrient
    """
    result = {}
    for nutrient, value in [("n", n), ("p", p), ("k", k)]:
        for lo, hi, label, desc in NUTRIENT_CLASSES[nutrient]:
            if lo <= value < hi:
                result[nutrient] = {
                    "value": value,
                    "class": label,
                    "description": desc,
                }
                break
        else:
            result[nutrient] = {
                "value": value,
                "class": "Unknown",
                "description": "Value outside expected range",
            }
    return result


# =====================================================================
#            ANOMALY DETECTION
# =====================================================================

def detect_anomalies(current_reading: dict, recent_readings: list = None) -> dict:
    """
    Detect anomalies in sensor data by comparing:
    1. Against physical limits
    2. Against recent readings from the same device (sudden jumps)
    
    Args:
        current_reading: dict with temp, ph, n, p, k, moisture
        recent_readings: list of previous reading dicts (newest first)
    
    Returns:
        dict with: has_anomaly, anomalies list, severity
    """
    anomalies = []
    
    # Check for physically impossible values
    for param in ["temp", "ph", "n", "p", "k", "moisture"]:
        val = current_reading.get(param)
        if val is None:
            continue
        lo, hi = SENSOR_LIMITS[param]
        if val < lo or val > hi:
            anomalies.append({
                "parameter": param,
                "type": "out_of_range",
                "value": val,
                "expected_range": [lo, hi],
                "severity": "critical",
                "message": f"{param} = {val} is outside physical limits [{lo}, {hi}]"
            })
    
    # Check for sudden jumps vs recent readings
    if recent_readings and len(recent_readings) >= 2:
        # Calculate recent averages
        for param in ["temp", "ph", "n", "p", "k", "moisture"]:
            current_val = current_reading.get(param)
            if current_val is None:
                continue
            
            recent_vals = [r.get(param) or getattr(r, param, None)
                          for r in recent_readings[:5] if r]
            recent_vals = [v for v in recent_vals if v is not None]
            
            if len(recent_vals) < 2:
                continue
            
            avg = sum(recent_vals) / len(recent_vals)
            std_dev = (sum((v - avg) ** 2 for v in recent_vals) / len(recent_vals)) ** 0.5
            
            if std_dev > 0:
                z_score = abs(current_val - avg) / std_dev
                if z_score > 3:
                    anomalies.append({
                        "parameter": param,
                        "type": "sudden_change",
                        "value": current_val,
                        "recent_avg": round(avg, 1),
                        "z_score": round(z_score, 1),
                        "severity": "warning",
                        "message": (
                            f"{param} = {current_val} is {z_score:.1f} std devs from "
                            f"recent average ({avg:.1f}). Possible sensor drift."
                        )
                    })
    
    # Determine overall severity
    if any(a["severity"] == "critical" for a in anomalies):
        severity = "critical"
    elif anomalies:
        severity = "warning"
    else:
        severity = "normal"
    
    return {
        "has_anomaly": len(anomalies) > 0,
        "anomaly_count": len(anomalies),
        "severity": severity,
        "anomalies": anomalies,
    }


# =====================================================================
#             ETHIOPIAN SOIL TYPE ESTIMATION
# =====================================================================

ETHIOPIAN_SOIL_TYPES = {
    "Vertisol": {
        "description": "Heavy clay soil, common in Ethiopian highlands. Cracks when dry.",
        "typical_ph": (6.0, 8.0),
        "typical_moisture": (30, 70),
        "regions": ["Central Highlands", "Amhara", "Tigray"],
        "best_crops": ["Teff", "Wheat", "Chickpea"],
    },
    "Nitisol": {
        "description": "Deep red tropical soil, fertile. Found in western Ethiopia.",
        "typical_ph": (5.0, 6.5),
        "typical_moisture": (35, 75),
        "regions": ["Western Ethiopia", "Wollega", "Jimma"],
        "best_crops": ["Coffee", "Maize", "Enset"],
    },
    "Andosol": {
        "description": "Volcanic ash soil. Light, good drainage. Near Rift Valley.",
        "typical_ph": (5.5, 7.0),
        "typical_moisture": (20, 55),
        "regions": ["Rift Valley", "Arsi", "Bale"],
        "best_crops": ["Wheat", "Barley", "Potato"],
    },
    "Leptosol": {
        "description": "Thin, rocky soil. Common in dry lowlands.",
        "typical_ph": (6.5, 8.5),
        "typical_moisture": (5, 30),
        "regions": ["Afar", "Somali", "Lowlands"],
        "best_crops": ["Sorghum", "Millet", "Pastoral"],
    },
    "Cambisol": {
        "description": "Moderately developed soil. Common across mid-altitudes.",
        "typical_ph": (5.5, 7.5),
        "typical_moisture": (25, 60),
        "regions": ["Widespread", "Mid-altitude areas"],
        "best_crops": ["Maize", "Beans", "Teff"],
    },
}


def estimate_soil_type(ph: float, moisture: float = None, temp: float = None) -> dict:
    """
    Estimate Ethiopian soil type based on sensor readings.
    This is an approximation — real soil typing requires lab analysis.
    
    Returns:
        dict with: estimated_type, confidence, description, best_crops
    """
    best_match = None
    best_score = 0
    
    for soil_name, profile in ETHIOPIAN_SOIL_TYPES.items():
        score = 0
        
        # pH match
        ph_lo, ph_hi = profile["typical_ph"]
        if ph_lo <= ph <= ph_hi:
            score += 50
        else:
            dist = min(abs(ph - ph_lo), abs(ph - ph_hi))
            score += max(0, 50 - dist * 20)
        
        # Moisture match
        if moisture is not None:
            m_lo, m_hi = profile["typical_moisture"]
            if m_lo <= moisture <= m_hi:
                score += 30
            else:
                dist = min(abs(moisture - m_lo), abs(moisture - m_hi))
                score += max(0, 30 - dist * 1.5)
        
        # Temperature helps distinguish highland vs lowland
        if temp is not None:
            if soil_name == "Vertisol" and temp < 22:
                score += 20
            elif soil_name == "Leptosol" and temp > 28:
                score += 20
            elif soil_name in ("Nitisol", "Cambisol") and 18 < temp < 30:
                score += 15
            else:
                score += 5
        
        if score > best_score:
            best_score = score
            best_match = soil_name
    
    if best_match:
        profile = ETHIOPIAN_SOIL_TYPES[best_match]
        confidence = min(round(best_score), 100)
        return {
            "estimated_type": best_match,
            "confidence_pct": confidence,
            "description": profile["description"],
            "best_crops": profile["best_crops"],
            "regions": profile["regions"],
        }
    
    return {
        "estimated_type": "Unknown",
        "confidence_pct": 0,
        "description": "Could not estimate soil type from sensor data.",
        "best_crops": [],
        "regions": [],
    }


# =====================================================================
#                FULL SOIL ANALYSIS REPORT
# =====================================================================

def analyze_soil(temp: float, ph: float, n: float, p: float, k: float,
                 moisture: float = None, recent_readings: list = None) -> dict:
    """
    Run complete soil analysis pipeline.
    This is the MAIN entry point for soil analysis.
    
    Combines:
      1. Data validation
      2. Soil health scoring
      3. Nutrient classification
      4. Anomaly detection
      5. Soil type estimation
    
    Args:
        temp, ph, n, p, k, moisture: Current sensor values
        recent_readings: Previous readings for anomaly detection
        
    Returns:
        Comprehensive soil analysis report dict
    """
    # 1. Validate
    validation = validate_reading(temp, ph, n, p, k, moisture)
    
    # 2. Health score
    health = calculate_soil_health(ph, n, p, k, moisture, temp)
    
    # 3. Nutrient classification
    nutrients = classify_nutrients(n, p, k)
    
    # 4. Anomaly detection
    current = {"temp": temp, "ph": ph, "n": n, "p": p, "k": k, "moisture": moisture}
    anomalies = detect_anomalies(current, recent_readings)
    
    # 5. Soil type estimation
    soil_type = estimate_soil_type(ph, moisture, temp)
    
    logger.info(
        f"Soil analysis: health={health['score']}/100 ({health['grade']}), "
        f"quality={validation['quality_score']}, anomalies={anomalies['anomaly_count']}"
    )
    
    return {
        "validation": validation,
        "health": health,
        "nutrients": nutrients,
        "anomalies": anomalies,
        "soil_type": soil_type,
        "analyzed_at": datetime.utcnow().isoformat(),
    }
