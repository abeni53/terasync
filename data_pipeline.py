"""
TeraSync Data Pipeline v3.0
============================
Production-grade data processing pipeline that orchestrates the full flow:

    Field Agent → API → Validate → Store → Weather → Soil Analysis → AI → Recommendation → Notify

Pipeline Architecture:
┌──────────────┐    ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌────────────┐
│ Field Agent  │───▶│ Validate │───▶│  Store   │───▶│   Enrich     │───▶│ AI Engine  │
│ (Sensor Kit) │    │  Data    │    │ Reading  │    │ +Weather     │    │ Recommend  │
└──────────────┘    └──────────┘    └──────────┘    │ +Soil Health │    └────────────┘
                                                     └──────────────┘           │
                         ┌────────────────────────────────────────────────────────┘
                         ▼
                 ┌──────────────┐    ┌──────────────┐
                 │    Store     │───▶│   Notify     │
                 │ Recommendation│   │  (Future SMS)│
                 └──────────────┘    └──────────────┘

Workflow:
  1. Field Agent visits farmer's field with portable sensor kit
  2. Agent records soil readings (temp, pH, NPK, moisture)
  3. Agent posts data via POST /collect/ when they have internet
  4. Pipeline processes: Validate → Store → Weather → Soil → AI → Recommend
  5. Modern farmer sees results on dashboard, traditional via call center
"""

import time
import logging
from datetime import datetime
from typing import Optional, Dict
from sqlalchemy.orm import Session

import models
from weather_service import get_weather, analyze_weather_for_farming, get_weather_summary_text
from soil_analyzer import analyze_soil, validate_reading
from recommendation_engine import generate_recommendation

logger = logging.getLogger("terasync.pipeline")

# =====================================================================
#                  PIPELINE CONFIGURATION
# =====================================================================

PIPELINE_CONFIG = {
    "enable_weather": True,          # Fetch real weather data
    "enable_soil_analysis": True,    # Run soil health scoring
    "enable_anomaly_check": True,    # Check for anomalous readings
    "enable_auto_recommend": True,   # Auto-generate recommendations
    "reject_invalid_data": False,    # If True, reject readings that fail validation
    "max_recent_readings": 10,       # How many past readings to use for anomaly detection
    "log_pipeline_steps": True,      # Detailed logging of each step
}

# Pipeline statistics (in-memory, resets on restart)
_pipeline_stats = {
    "total_processed": 0,
    "successful": 0,
    "failed": 0,
    "rejected": 0,
    "avg_processing_ms": 0,
    "last_processed_at": None,
    "errors": [],
}


def get_pipeline_stats() -> dict:
    """Return current pipeline statistics."""
    return {**_pipeline_stats}


def reset_pipeline_stats():
    """Reset pipeline statistics."""
    _pipeline_stats.update({
        "total_processed": 0,
        "successful": 0,
        "failed": 0,
        "rejected": 0,
        "avg_processing_ms": 0,
        "last_processed_at": None,
        "errors": [],
    })


# =====================================================================
#                  MAIN PIPELINE FUNCTION
# =====================================================================

def process_sensor_data(
    device_id: str,
    temp: float,
    ph: float,
    n: float,
    p: float,
    k: float,
    moisture: float,
    db: Session,
    collected_by: Optional[int] = None,
    data_source: str = "manual",
) -> dict:
    """
    MAIN PIPELINE — Process incoming sensor data end-to-end.
    
    This is the production data flow:
    
    Step 1: DEVICE LOOKUP — Find registered field + farmer
    Step 2: DATA VALIDATION — Check sensor readings are physically possible
    Step 3: STORE READING — Save raw data to database (with agent attribution)
    Step 4: WEATHER ENRICHMENT — Fetch real-time meteorological data
    Step 5: SOIL ANALYSIS — Score soil health, classify nutrients, detect anomalies
    Step 6: AI RECOMMENDATION — Generate crop + fertilizer recommendation
    Step 7: STORE RESULTS — Save recommendation to database
    
    Workflow:
      - Field agents collect data with portable sensor kits
      - Agent posts data via /collect/ when internet is available
      - This pipeline processes it identically from any source
      - Weather data is ALWAYS real (from Open-Meteo API)
    
    Args:
        device_id: Registered field device ID (e.g. TD-A1B2C3)
        temp, ph, n, p, k, moisture: Sensor readings
        db: Database session
        collected_by: SystemUser.id of the field agent who collected the data
        
    Returns:
        dict with full pipeline result including:
          - reading_id, field_id
          - validation report
          - weather data
          - soil analysis
          - recommendation
          - pipeline metadata (processing time, steps completed)
    """
    start_time = time.time()
    pipeline_log = []
    result = {
        "status": "processing",
        "device_id": device_id,
        "steps_completed": [],
        "errors": [],
    }
    
    def log_step(step_name: str, detail: str = ""):
        """Log a pipeline step."""
        elapsed = round((time.time() - start_time) * 1000, 1)
        pipeline_log.append({
            "step": step_name,
            "elapsed_ms": elapsed,
            "detail": detail,
        })
        if PIPELINE_CONFIG["log_pipeline_steps"]:
            logger.info(f"Pipeline [{device_id}] Step: {step_name} ({elapsed}ms) {detail}")
        result["steps_completed"].append(step_name)
    
    try:
        # ─── Step 1: DEVICE LOOKUP ───────────────────────────────
        field = db.query(models.Field).filter(
            models.Field.device_id == device_id.upper()
        ).first()
        
        if not field:
            _pipeline_stats["failed"] += 1
            return {
                "status": "error",
                "error": f"Field {device_id} not registered. Register via /fields/register first.",
                "pipeline_step": "device_lookup",
            }
        
        farmer = db.query(models.Farmer).filter(
            models.Farmer.id == field.farmer_id
        ).first()
        
        log_step("device_lookup", f"Device {device_id} → Field '{field.field_name}' → Farmer '{farmer.full_name}'")
        
        # ─── Step 2: DATA VALIDATION ────────────────────────────
        validation = validate_reading(temp, ph, n, p, k, moisture)
        log_step("data_validation", f"Quality: {validation['quality_score']}, Valid: {validation['is_valid']}")
        
        if not validation["is_valid"] and PIPELINE_CONFIG["reject_invalid_data"]:
            _pipeline_stats["rejected"] += 1
            return {
                "status": "rejected",
                "error": "Sensor data failed validation",
                "validation": validation,
                "pipeline_step": "data_validation",
            }
        
        result["validation"] = validation
        
        # ─── Step 3: STORE RAW READING ──────────────────────────
        reading = models.SensorReading(
            field_id=field.id,
            temp=temp,
            ph=ph,
            n=n,
            p=p,
            k=k,
            moisture=moisture,
            collected_by=collected_by,
            data_source=data_source,
        )
        db.add(reading)
        
        # Update device last-seen timestamp
        field.last_data_at = datetime.utcnow()
        db.flush()  # Get reading.id without full commit
        
        log_step("store_reading", f"Reading ID: {reading.id}")
        result["reading_id"] = reading.id
        result["field_id"] = field.id
        
        # ─── Step 4: WEATHER ENRICHMENT ─────────────────────────
        weather = None
        weather_analysis = None
        
        if PIPELINE_CONFIG["enable_weather"] and field.lat and field.lon:
            weather = get_weather(field.lat, field.lon)
            if weather:
                weather_analysis = analyze_weather_for_farming(weather)
                log_step("weather_enrichment", 
                        f"Temp: {weather.get('temperature')}°C, "
                        f"Rain 7d: {weather_analysis.get('rain_forecast_mm')}mm")
                result["weather"] = {
                    "current_temp": weather.get("temperature"),
                    "humidity": weather.get("humidity"),
                    "rain_forecast_mm": weather_analysis.get("rain_forecast_mm"),
                    "alerts": weather_analysis.get("alerts", []),
                    "planting_window": weather_analysis.get("planting_window"),
                }
            else:
                log_step("weather_enrichment", "Weather API unavailable — proceeding without")
        else:
            log_step("weather_enrichment", "Skipped — no GPS coordinates on device")
        
        # ─── Step 5: SOIL ANALYSIS ──────────────────────────────
        soil_report = None
        
        if PIPELINE_CONFIG["enable_soil_analysis"]:
            # Get recent readings for anomaly detection
            recent_readings = []
            if PIPELINE_CONFIG["enable_anomaly_check"]:
                recent = (
                    db.query(models.SensorReading)
                    .filter(models.SensorReading.field_id == field.id)
                    .order_by(models.SensorReading.timestamp.desc())
                    .limit(PIPELINE_CONFIG["max_recent_readings"])
                    .all()
                )
                recent_readings = [
                    {"temp": r.temp, "ph": r.ph, "n": r.n, "p": r.p, "k": r.k, "moisture": r.moisture}
                    for r in recent
                ]
            
            soil_report = analyze_soil(temp, ph, n, p, k, moisture, recent_readings)
            log_step("soil_analysis",
                    f"Health: {soil_report['health']['score']}/100 ({soil_report['health']['grade']}), "
                    f"Soil type: {soil_report['soil_type']['estimated_type']}")
            
            result["soil_analysis"] = {
                "health_score": soil_report["health"]["score"],
                "health_grade": soil_report["health"]["grade"],
                "interpretation": soil_report["health"]["interpretation"],
                "soil_type": soil_report["soil_type"]["estimated_type"],
                "nutrients": soil_report["nutrients"],
                "anomalies": soil_report["anomalies"],
            }
        
        # ─── Step 6: AI RECOMMENDATION ──────────────────────────
        recommendation_data = None
        
        if PIPELINE_CONFIG["enable_auto_recommend"]:
            # Build weather dict in format recommendation engine expects
            weather_for_rec = None
            if weather:
                daily = weather.get("daily", {})
                weather_for_rec = {
                    "temperature": weather.get("temperature"),
                    "windspeed": weather.get("windspeed"),
                    "weathercode": weather.get("weathercode"),
                    "daily": {
                        "precipitation_sum": daily.get("precipitation", []),
                    },
                }
            
            recommendation_data = generate_recommendation(
                ph=ph, temp=temp, n=n, p=p, k=k,
                moisture=moisture, weather=weather_for_rec,
            )
            
            # Enrich with soil analysis data
            if soil_report:
                recommendation_data["soil_health_score"] = soil_report["health"]["score"]
                recommendation_data["soil_health_grade"] = soil_report["health"]["grade"]
                recommendation_data["soil_type"] = soil_report["soil_type"]["estimated_type"]
            
            # Enrich with weather analysis
            if weather_analysis:
                recommendation_data["weather_summary"] = get_weather_summary_text(weather)
                recommendation_data["weather_alerts"] = weather_analysis.get("alerts", [])
                recommendation_data["planting_window"] = weather_analysis.get("planting_window")
            
            log_step("ai_recommendation",
                    f"Crop: {recommendation_data['crop']}, "
                    f"Urea: {recommendation_data['urea_kg']}kg/ha")
            
            result["recommendation"] = recommendation_data
        
        # ─── Step 7: STORE RECOMMENDATION ───────────────────────
        if recommendation_data:
            rec_model = models.Recommendation(
                reading_id=reading.id,
                crop=recommendation_data["crop"],
                urea_kg=recommendation_data["urea_kg"],
                dap_kg=recommendation_data["dap_kg"],
                nps_kg=recommendation_data.get("nps_kg"),
                lime_ton=recommendation_data.get("lime_ton"),
                planting_advice=recommendation_data.get("planting_advice"),
                irrigation_advice=recommendation_data.get("irrigation_advice"),
                message=recommendation_data.get("message"),
                weather_summary=recommendation_data.get("weather_summary"),
            )
            db.add(rec_model)
        
        # Commit all changes
        db.commit()
        
        if recommendation_data:
            db.refresh(rec_model)
            result["recommendation_id"] = rec_model.id
        
        log_step("store_results", "All data committed to database")
        
        # ─── Pipeline Complete ───────────────────────────────────
        processing_time = round((time.time() - start_time) * 1000, 1)
        
        result["status"] = "success"
        result["message"] = "Data processed through full pipeline"
        result["pipeline"] = {
            "processing_time_ms": processing_time,
            "steps": pipeline_log,
            "data_quality": validation["quality_score"],
        }
        
        # Update stats
        _pipeline_stats["total_processed"] += 1
        _pipeline_stats["successful"] += 1
        _pipeline_stats["last_processed_at"] = datetime.utcnow().isoformat()
        
        # Running average of processing time
        n_processed = _pipeline_stats["successful"]
        prev_avg = _pipeline_stats["avg_processing_ms"]
        _pipeline_stats["avg_processing_ms"] = round(
            prev_avg + (processing_time - prev_avg) / n_processed, 1
        )
        
        logger.info(
            f"Pipeline complete [{device_id}]: {processing_time}ms, "
            f"Health={soil_report['health']['score'] if soil_report else 'N/A'}/100, "
            f"Crop={recommendation_data['crop'] if recommendation_data else 'N/A'}"
        )
        
        return result
        
    except Exception as e:
        db.rollback()
        processing_time = round((time.time() - start_time) * 1000, 1)
        
        _pipeline_stats["total_processed"] += 1
        _pipeline_stats["failed"] += 1
        _pipeline_stats["errors"].append({
            "device_id": device_id,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        })
        # Keep only last 50 errors
        _pipeline_stats["errors"] = _pipeline_stats["errors"][-50:]
        
        logger.error(f"Pipeline FAILED [{device_id}]: {e}")
        
        return {
            "status": "error",
            "error": str(e),
            "device_id": device_id,
            "processing_time_ms": processing_time,
            "steps_completed": result.get("steps_completed", []),
        }


# =====================================================================
#              BATCH PROCESSING (for simulator/bulk upload)
# =====================================================================

def process_batch(device_id: str, readings: list, db: Session) -> dict:
    """
    Process multiple sensor readings in sequence for a single device.
    Used by the simulator or for bulk data uploads.
    
    Args:
        device_id: Device ID to process for
        readings: List of dicts with temp, ph, n, p, k, moisture
        db: Database session
        
    Returns:
        Batch processing summary
    """
    results = []
    success_count = 0
    fail_count = 0
    
    for i, reading in enumerate(readings):
        result = process_sensor_data(
            device_id=device_id,
            temp=reading["temp"],
            ph=reading["ph"],
            n=reading["n"],
            p=reading["p"],
            k=reading["k"],
            moisture=reading.get("moisture", 0),
            db=db,
        )
        
        if result.get("status") == "success":
            success_count += 1
        else:
            fail_count += 1
        
        results.append({
            "index": i,
            "status": result.get("status"),
            "reading_id": result.get("reading_id"),
        })
    
    return {
        "device_id": device_id,
        "total": len(readings),
        "successful": success_count,
        "failed": fail_count,
        "results": results,
    }


# =====================================================================
#             PIPELINE HEALTH CHECK
# =====================================================================

def check_pipeline_health() -> dict:
    """
    Check if the pipeline is operational.
    Tests each component independently.
    """
    health = {
        "status": "healthy",
        "components": {},
        "checked_at": datetime.utcnow().isoformat(),
    }
    
    # Check weather service
    try:
        from weather_service import get_weather
        # Use Addis Ababa coordinates for test
        weather = get_weather(9.0222, 38.7468)
        health["components"]["weather_service"] = {
            "status": "healthy" if weather else "degraded",
            "detail": "API responding" if weather else "API not responding (will use cache)",
        }
    except Exception as e:
        health["components"]["weather_service"] = {
            "status": "unhealthy",
            "detail": str(e),
        }
        health["status"] = "degraded"
    
    # Check soil analyzer
    try:
        from soil_analyzer import analyze_soil
        test = analyze_soil(20, 6.0, 50, 30, 40, 45)
        health["components"]["soil_analyzer"] = {
            "status": "healthy",
            "detail": f"Test score: {test['health']['score']}/100",
        }
    except Exception as e:
        health["components"]["soil_analyzer"] = {
            "status": "unhealthy",
            "detail": str(e),
        }
        health["status"] = "degraded"
    
    # Check recommendation engine
    try:
        from recommendation_engine import generate_recommendation
        rec = generate_recommendation(6.0, 20, 50, 30, 40, 45)
        health["components"]["recommendation_engine"] = {
            "status": "healthy",
            "detail": f"Test recommendation: {rec['crop']}",
        }
    except Exception as e:
        health["components"]["recommendation_engine"] = {
            "status": "unhealthy",
            "detail": str(e),
        }
        health["status"] = "degraded"
    
    # Pipeline stats
    health["statistics"] = get_pipeline_stats()
    
    return health
