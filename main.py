"""
TeraSync API v3.0 — Field Agent Workflow
=========================================
Smart Soil Monitoring & Crop Recommendation System for Ethiopian Farmers.

Workflow:
  1. Admin registers Field Agents & Mini-Admins
  2. Field Agents visit farmers' fields, collect soil data with portable sensor kit
  3. Agents post collected data when they have internet (phone app)
  4. Data pipeline: Validate → Store → Weather → Soil Analysis → AI → Recommendation
  5. Modern farmers see results on dashboard; Traditional via call-center/SMS

User Roles:
  - Admin:       Full control — manage all users, view all data
  - Mini-Admin:  Regional admin — manage agents & farmers in their area
  - Field Agent: Collect soil data, post to server, view assigned farmers
  - Farmer:      View own recommendations (modern) or receive via call center (traditional)
"""

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from datetime import datetime, date
import logging
import hashlib
import base64
import models
from database import engine, get_db
from pydantic import BaseModel
from typing import Optional, List
from recommendation_engine import fetch_weather, generate_recommendation
from data_pipeline import process_sensor_data, get_pipeline_stats, check_pipeline_health
from satellite_service import get_satellite_data, get_soil_baseline, merge_hybrid_data, get_growth_satellite_data, analyze_farm_boundary
from image_analyzer import analyze_crop_image, analyze_crop_growth, CROP_STAGE_SIGNATURES

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TeraSync API",
    description=(
        "Smart Soil Monitoring & Crop Recommendation System for Ethiopian Farmers.\n\n"
        "**Workflow**: Field Agent → Collect Data → Post to Server → AI Pipeline → Recommendation\n\n"
        "**Roles**: Admin | Mini-Admin | Field Agent | Farmer\n\n"
        "**AI Engine**: Rule-based expert system for 5 Ethiopian crops\n\n"
        "**Weather**: Real-time from Open-Meteo API (free)"
    ),
    version="3.0.0",
)


# =====================================================================
#                        PYDANTIC SCHEMAS
# =====================================================================

# --- System User (Admin/Mini-Admin/Field Agent) ---
class SystemUserCreate(BaseModel):
    full_name: str
    phone: str
    email: Optional[str] = None
    role: str = "field_agent"     # admin | mini_admin | field_agent
    password: str
    kebele: Optional[str] = None
    woreda: Optional[str] = None
    region: Optional[str] = None

class SystemUserOut(BaseModel):
    id: int
    user_uid: str
    full_name: str
    phone: str
    email: Optional[str]
    role: str
    kebele: Optional[str]
    woreda: Optional[str]
    region: Optional[str]
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

class SystemUserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    kebele: Optional[str] = None
    woreda: Optional[str] = None
    region: Optional[str] = None
    is_active: Optional[bool] = None

class LoginRequest(BaseModel):
    phone: str
    password: str

# --- Farmer ---
class FarmerCreate(BaseModel):
    full_name: str
    phone: str
    kebele: str
    woreda: Optional[str] = None
    zone: Optional[str] = None
    region: Optional[str] = None
    is_modern: Optional[bool] = False
    language: Optional[str] = "Amharic"

class FarmerOut(BaseModel):
    id: int
    farmer_uid: str
    full_name: str
    phone: str
    kebele: str
    woreda: Optional[str]
    zone: Optional[str]
    region: Optional[str]
    is_modern: bool
    language: Optional[str]
    registered_at: datetime
    class Config:
        from_attributes = True

# --- Field ---
class FieldCreate(BaseModel):
    farmer_id: int
    field_name: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    altitude_m: Optional[float] = None
    # Farm boundary (4 GPS corners)
    boundary_nw_lat: Optional[float] = None
    boundary_nw_lon: Optional[float] = None
    boundary_ne_lat: Optional[float] = None
    boundary_ne_lon: Optional[float] = None
    boundary_sw_lat: Optional[float] = None
    boundary_sw_lon: Optional[float] = None
    boundary_se_lat: Optional[float] = None
    boundary_se_lon: Optional[float] = None

class FieldBoundaryUpdate(BaseModel):
    """Update farm boundary for an existing field."""
    boundary_nw_lat: float
    boundary_nw_lon: float
    boundary_ne_lat: float
    boundary_ne_lon: float
    boundary_sw_lat: float
    boundary_sw_lon: float
    boundary_se_lat: float
    boundary_se_lon: float

class FieldOut(BaseModel):
    id: int
    device_id: str
    field_name: Optional[str]
    lat: Optional[float]
    lon: Optional[float]
    altitude_m: Optional[float]
    farmer_id: int
    last_data_at: Optional[datetime]
    boundary_nw_lat: Optional[float] = None
    boundary_nw_lon: Optional[float] = None
    boundary_ne_lat: Optional[float] = None
    boundary_ne_lon: Optional[float] = None
    boundary_sw_lat: Optional[float] = None
    boundary_sw_lon: Optional[float] = None
    boundary_se_lat: Optional[float] = None
    boundary_se_lon: Optional[float] = None
    area_hectares: Optional[float] = None
    class Config:
        from_attributes = True

# --- Field Agent Data Submission ---
class AgentDataSubmit(BaseModel):
    """Schema for field agent posting soil data from a visit."""
    agent_id: int                        # who collected
    farmer_uid: str                      # farmer's TeraSync UID (e.g. TF-A1B2C3)
    field_id: int                        # which field
    temp: float
    ph: float
    n: float
    p: float
    k: float
    moisture: Optional[float] = None
    collected_at: Optional[datetime] = None  # when collected (can differ from posted_at)
    gps_lat: Optional[float] = None      # agent's GPS at collection
    gps_lon: Optional[float] = None
    notes: Optional[str] = None          # field observation notes
    collection_method: Optional[str] = "manual"  # manual | sensor_kit

class HybridDataSubmit(BaseModel):
    """Hybrid mode: agent provides only pH/NPK, satellite fills temperature & moisture."""
    agent_id: int
    farmer_uid: str
    field_id: int
    # Physical sensor readings (agent measures these)
    ph: float
    n: float
    p: float
    k: float
    # Satellite auto-fills these (but agent can override)
    temp: Optional[float] = None         # None = use satellite
    moisture: Optional[float] = None     # None = use satellite
    # Metadata
    collected_at: Optional[datetime] = None
    gps_lat: Optional[float] = None
    gps_lon: Optional[float] = None
    notes: Optional[str] = None
    collection_method: Optional[str] = "hybrid"

# --- Legacy sensor data (kept for backward compat) ---
class SensorData(BaseModel):
    device_id: str
    temp: float
    ph: float
    n: float
    p: float
    k: float
    moisture: Optional[float] = None

# --- Planting ---
class PlantingCreate(BaseModel):
    farmer_id: int
    crop: str
    planting_date: date
    field_id: Optional[int] = None
    recorded_by: Optional[int] = None   # agent/admin who entered for traditional farmer

class PlantingOut(BaseModel):
    id: int
    farmer_id: int
    crop: str
    planting_date: datetime
    field_id: Optional[int]
    is_active: bool
    class Config:
        from_attributes = True

# --- Message (call-center simulation) ---
class MessageRequest(BaseModel):
    farmer_id: int
    message: Optional[str] = None


# =====================================================================
#            1. SYSTEM USER MANAGEMENT (Admin)
# =====================================================================

@app.post("/users/", response_model=SystemUserOut, tags=["User Management"])
def create_user(user: SystemUserCreate, db: Session = Depends(get_db)):
    """
    Create a new system user (Admin, Mini-Admin, or Field Agent).
    Only admins should call this (enforce in frontend).
    """
    existing = db.query(models.SystemUser).filter(models.SystemUser.phone == user.phone).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Phone {user.phone} already registered")

    valid_roles = ["admin", "mini_admin", "field_agent"]
    if user.role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {valid_roles}")

    if user.role == "admin":
        uid = models.generate_admin_id()
    elif user.role == "field_agent":
        uid = models.generate_agent_id()
    else:
        uid = "TN-" + models.uuid.uuid4().hex[:6].upper()

    db_user = models.SystemUser(
        user_uid=uid,
        full_name=user.full_name,
        phone=user.phone,
        email=user.email,
        role=user.role,
        password_hash=hashlib.sha256(user.password.encode()).hexdigest(),
        kebele=user.kebele,
        woreda=user.woreda,
        region=user.region,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.get("/users/", response_model=List[SystemUserOut], tags=["User Management"])
def list_users(
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    """List all system users. Filter by role or active status."""
    q = db.query(models.SystemUser)
    if role:
        q = q.filter(models.SystemUser.role == role)
    if is_active is not None:
        q = q.filter(models.SystemUser.is_active == is_active)
    return q.order_by(models.SystemUser.created_at.desc()).all()


@app.get("/users/{user_id}", response_model=SystemUserOut, tags=["User Management"])
def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get a system user by ID."""
    user = db.query(models.SystemUser).filter(models.SystemUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.put("/users/{user_id}", response_model=SystemUserOut, tags=["User Management"])
def update_user(user_id: int, update: SystemUserUpdate, db: Session = Depends(get_db)):
    """Update a system user's info. Admin can deactivate users here."""
    user = db.query(models.SystemUser).filter(models.SystemUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@app.delete("/users/{user_id}", tags=["User Management"])
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Deactivate (soft-delete) a system user."""
    user = db.query(models.SystemUser).filter(models.SystemUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    return {"status": "deactivated", "user_uid": user.user_uid, "name": user.full_name}


@app.post("/users/login", tags=["User Management"])
def login_user(req: LoginRequest, db: Session = Depends(get_db)):
    """Login for system users (admin, mini-admin, field agent)."""
    pw_hash = hashlib.sha256(req.password.encode()).hexdigest()
    user = db.query(models.SystemUser).filter(
        models.SystemUser.phone == req.phone,
        models.SystemUser.password_hash == pw_hash,
        models.SystemUser.is_active == True,
    ).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid phone or password")
    return {
        "status": "success",
        "user_id": user.id,
        "user_uid": user.user_uid,
        "full_name": user.full_name,
        "role": user.role,
    }


# =====================================================================
#              2. FARMER REGISTRATION & MANAGEMENT
# =====================================================================

@app.post("/farmers/", response_model=FarmerOut, tags=["Farmers"])
def register_farmer(farmer: FarmerCreate, db: Session = Depends(get_db)):
    """Register a new farmer with unique ID and location info."""
    existing = db.query(models.Farmer).filter(models.Farmer.phone == farmer.phone).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Farmer with phone {farmer.phone} already registered (ID: {existing.farmer_uid})"
        )

    db_farmer = models.Farmer(**farmer.model_dump())
    db.add(db_farmer)
    db.commit()
    db.refresh(db_farmer)
    return db_farmer


@app.get("/farmers/", response_model=List[FarmerOut], tags=["Farmers"])
def list_farmers(
    kebele: Optional[str] = None,
    woreda: Optional[str] = None,
    region: Optional[str] = None,
    is_modern: Optional[bool] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all farmers. Filter by location or search by name/UID."""
    q = db.query(models.Farmer)
    if kebele:
        q = q.filter(models.Farmer.kebele.ilike(f"%{kebele}%"))
    if woreda:
        q = q.filter(models.Farmer.woreda.ilike(f"%{woreda}%"))
    if region:
        q = q.filter(models.Farmer.region.ilike(f"%{region}%"))
    if is_modern is not None:
        q = q.filter(models.Farmer.is_modern == is_modern)
    if search:
        q = q.filter(
            (models.Farmer.full_name.ilike(f"%{search}%")) |
            (models.Farmer.farmer_uid.ilike(f"%{search}%")) |
            (models.Farmer.phone.ilike(f"%{search}%"))
        )
    return q.offset(skip).limit(limit).all()


@app.get("/farmers/{farmer_id}", response_model=FarmerOut, tags=["Farmers"])
def get_farmer(farmer_id: int, db: Session = Depends(get_db)):
    """Get farmer by ID."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return farmer


@app.get("/farmers/uid/{farmer_uid}", response_model=FarmerOut, tags=["Farmers"])
def get_farmer_by_uid(farmer_uid: str, db: Session = Depends(get_db)):
    """Get farmer by unique TeraSync ID (e.g. TF-A1B2C3)."""
    farmer = db.query(models.Farmer).filter(models.Farmer.farmer_uid == farmer_uid).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return farmer


@app.delete("/farmers/{farmer_id}", tags=["Farmers"])
def delete_farmer(farmer_id: int, db: Session = Depends(get_db)):
    """Delete a farmer. Admin only."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    db.delete(farmer)
    db.commit()
    return {"status": "deleted", "farmer_uid": farmer.farmer_uid}


# =====================================================================
#                    3. FIELD MANAGEMENT
# =====================================================================

@app.post("/fields/register", response_model=FieldOut, tags=["Fields"])
def register_field(field: FieldCreate, db: Session = Depends(get_db)):
    """Register a new field for a farmer. Auto-generates field ID (TD-XXXXXX).
    Optionally include farm boundary (4 GPS corners) to define the exact field area."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == field.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    field_data = field.model_dump()

    # Auto-compute center lat/lon from boundary if not provided
    has_boundary = all([
        field.boundary_nw_lat, field.boundary_nw_lon,
        field.boundary_ne_lat, field.boundary_ne_lon,
        field.boundary_sw_lat, field.boundary_sw_lon,
        field.boundary_se_lat, field.boundary_se_lon,
    ])
    if has_boundary:
        boundary = analyze_farm_boundary(
            field.boundary_nw_lat, field.boundary_nw_lon,
            field.boundary_ne_lat, field.boundary_ne_lon,
            field.boundary_sw_lat, field.boundary_sw_lon,
            field.boundary_se_lat, field.boundary_se_lon,
        )
        field_data["area_hectares"] = boundary["area_hectares"]
        if not field_data.get("lat"):
            field_data["lat"] = boundary["center_lat"]
        if not field_data.get("lon"):
            field_data["lon"] = boundary["center_lon"]

    db_field = models.Field(**field_data)
    db.add(db_field)
    db.commit()
    db.refresh(db_field)
    return db_field


@app.put("/fields/{field_id}/boundary", response_model=FieldOut, tags=["Fields"])
def update_field_boundary(field_id: int, boundary: FieldBoundaryUpdate, db: Session = Depends(get_db)):
    """Update farm boundary for an existing field. Computes area automatically."""
    field = db.query(models.Field).filter(models.Field.id == field_id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    analysis = analyze_farm_boundary(
        boundary.boundary_nw_lat, boundary.boundary_nw_lon,
        boundary.boundary_ne_lat, boundary.boundary_ne_lon,
        boundary.boundary_sw_lat, boundary.boundary_sw_lon,
        boundary.boundary_se_lat, boundary.boundary_se_lon,
    )

    field.boundary_nw_lat = boundary.boundary_nw_lat
    field.boundary_nw_lon = boundary.boundary_nw_lon
    field.boundary_ne_lat = boundary.boundary_ne_lat
    field.boundary_ne_lon = boundary.boundary_ne_lon
    field.boundary_sw_lat = boundary.boundary_sw_lat
    field.boundary_sw_lon = boundary.boundary_sw_lon
    field.boundary_se_lat = boundary.boundary_se_lat
    field.boundary_se_lon = boundary.boundary_se_lon
    field.area_hectares = analysis["area_hectares"]

    # Update center if not set
    if not field.lat:
        field.lat = analysis["center_lat"]
    if not field.lon:
        field.lon = analysis["center_lon"]

    db.commit()
    db.refresh(field)
    return field


@app.get("/fields/", response_model=List[FieldOut], tags=["Fields"])
def list_fields(farmer_id: Optional[int] = None, db: Session = Depends(get_db)):
    """List all fields. Optionally filter by farmer."""
    q = db.query(models.Field)
    if farmer_id:
        q = q.filter(models.Field.farmer_id == farmer_id)
    return q.all()


@app.get("/fields/{field_id}", response_model=FieldOut, tags=["Fields"])
def get_field(field_id: int, db: Session = Depends(get_db)):
    """Get a field by its database ID."""
    field = db.query(models.Field).filter(models.Field.id == field_id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return field


# =====================================================================
#    4. FIELD AGENT DATA COLLECTION (Core New Workflow)
# =====================================================================

@app.post("/collect/", tags=["Field Agent"])
def submit_field_data(data: AgentDataSubmit, db: Session = Depends(get_db)):
    """
    Field agent submits soil data collected from a farmer's field.

    **This is the core workflow endpoint:**
    1. Agent visits farmer's field with portable sensor kit
    2. Agent records soil readings (temp, pH, NPK, moisture)
    3. When agent has internet, posts data via this endpoint
    4. System runs full AI pipeline → generates recommendation
    5. Farmer can view on dashboard (modern) or receive via call center (traditional)

    Agent identifies farmer by their unique UID (e.g. TF-A1B2C3).
    """
    # Validate agent exists and is active
    agent = db.query(models.SystemUser).filter(
        models.SystemUser.id == data.agent_id,
        models.SystemUser.is_active == True,
    ).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found or inactive")
    if agent.role not in ("field_agent", "admin", "mini_admin"):
        raise HTTPException(status_code=403, detail="Only field agents can submit data")

    # Find farmer by UID
    farmer = db.query(models.Farmer).filter(
        models.Farmer.farmer_uid == data.farmer_uid.upper()
    ).first()
    if not farmer:
        raise HTTPException(
            status_code=404,
            detail=f"Farmer {data.farmer_uid} not found. Register the farmer first."
        )

    # Validate field belongs to this farmer
    field = db.query(models.Field).filter(
        models.Field.id == data.field_id,
        models.Field.farmer_id == farmer.id,
    ).first()
    if not field:
        raise HTTPException(
            status_code=404,
            detail=f"Field {data.field_id} not found for farmer {farmer.farmer_uid}"
        )

    # Process through the full AI pipeline
    result = process_sensor_data(
        device_id=field.device_id,
        temp=data.temp,
        ph=data.ph,
        n=data.n,
        p=data.p,
        k=data.k,
        moisture=data.moisture or 0,
        db=db,
        collected_by=data.agent_id,
    )

    if result.get("status") == "error":
        raise HTTPException(status_code=500, detail=result.get("error"))

    # Log the data collection event
    collection = models.DataCollection(
        agent_id=data.agent_id,
        farmer_id=farmer.id,
        field_id=field.id,
        reading_id=result.get("reading_id"),
        collected_at=data.collected_at or datetime.utcnow(),
        gps_lat=data.gps_lat,
        gps_lon=data.gps_lon,
        notes=data.notes,
        collection_method=data.collection_method or "manual",
    )
    db.add(collection)
    db.commit()

    return {
        "status": "success",
        "message": f"Data collected by {agent.full_name} for farmer {farmer.full_name} ({farmer.farmer_uid})",
        "collection_id": collection.id,
        "agent": {"id": agent.id, "name": agent.full_name, "uid": agent.user_uid},
        "farmer": {"id": farmer.id, "name": farmer.full_name, "uid": farmer.farmer_uid, "is_modern": farmer.is_modern},
        "field": {"id": field.id, "name": field.field_name, "device_id": field.device_id},
        "pipeline_result": result,
    }


@app.get("/collect/history", tags=["Field Agent"])
def get_collection_history(
    agent_id: Optional[int] = None,
    farmer_id: Optional[int] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Get data collection history. Filter by agent or farmer."""
    q = db.query(models.DataCollection).order_by(models.DataCollection.posted_at.desc())
    if agent_id:
        q = q.filter(models.DataCollection.agent_id == agent_id)
    if farmer_id:
        q = q.filter(models.DataCollection.farmer_id == farmer_id)
    collections = q.limit(limit).all()

    results = []
    for c in collections:
        agent = db.query(models.SystemUser).filter(models.SystemUser.id == c.agent_id).first()
        farmer = db.query(models.Farmer).filter(models.Farmer.id == c.farmer_id).first()
        results.append({
            "id": c.id,
            "agent_name": agent.full_name if agent else "Unknown",
            "agent_uid": agent.user_uid if agent else "",
            "farmer_name": farmer.full_name if farmer else "Unknown",
            "farmer_uid": farmer.farmer_uid if farmer else "",
            "field_id": c.field_id,
            "collected_at": c.collected_at.isoformat() if c.collected_at else None,
            "posted_at": c.posted_at.isoformat() if c.posted_at else None,
            "notes": c.notes,
            "method": c.collection_method,
        })
    return results


# =====================================================================
#    4B. HYBRID DATA COLLECTION (Satellite + Physical Sensor)
# =====================================================================

@app.post("/collect/hybrid", tags=["Field Agent"])
def submit_hybrid_data(data: HybridDataSubmit, db: Session = Depends(get_db)):
    """
    HYBRID DATA COLLECTION — Agent provides only pH & NPK from physical sensor.
    Temperature and moisture are auto-fetched from satellite data.

    This reduces the cost of physical sensors to just pH + NPK (~$15-30 device).
    Satellite provides: temperature, moisture, humidity, rainfall, NDVI.
    Physical sensor provides: pH, N, P, K (what satellite CANNOT measure).
    """
    # Validate agent
    agent = db.query(models.SystemUser).filter(
        models.SystemUser.id == data.agent_id,
        models.SystemUser.is_active == True,
    ).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found or inactive")
    if agent.role not in ("field_agent", "admin", "mini_admin"):
        raise HTTPException(status_code=403, detail="Only field agents can submit data")

    # Find farmer
    farmer = db.query(models.Farmer).filter(
        models.Farmer.farmer_uid == data.farmer_uid.upper()
    ).first()
    if not farmer:
        raise HTTPException(status_code=404, detail=f"Farmer {data.farmer_uid} not found")

    # Validate field
    field = db.query(models.Field).filter(
        models.Field.id == data.field_id,
        models.Field.farmer_id == farmer.id,
    ).first()
    if not field:
        raise HTTPException(status_code=404, detail=f"Field {data.field_id} not found for farmer")

    # Get GPS from field or agent's current location
    lat = data.gps_lat or field.lat
    lon = data.gps_lon or field.lon
    if not lat or not lon:
        raise HTTPException(status_code=400, detail="GPS coordinates required for hybrid mode")

    # Merge satellite + physical sensor data
    hybrid = merge_hybrid_data(
        lat=lat, lon=lon,
        physical_ph=data.ph,
        physical_n=data.n,
        physical_p=data.p,
        physical_k=data.k,
    )

    # Use agent overrides if provided, otherwise use satellite
    final_temp = data.temp if data.temp is not None else hybrid["temp"]
    final_moisture = data.moisture if data.moisture is not None else hybrid["moisture"]

    # Process through pipeline
    result = process_sensor_data(
        device_id=field.device_id,
        temp=final_temp,
        ph=hybrid["ph"],
        n=hybrid["n"],
        p=hybrid["p"],
        k=hybrid["k"],
        moisture=final_moisture,
        db=db,
        collected_by=data.agent_id,
    )

    if result.get("status") == "error":
        raise HTTPException(status_code=500, detail=result.get("error"))

    # Log collection
    collection = models.DataCollection(
        agent_id=data.agent_id,
        farmer_id=farmer.id,
        field_id=field.id,
        reading_id=result.get("reading_id"),
        collected_at=data.collected_at or datetime.utcnow(),
        gps_lat=lat,
        gps_lon=lon,
        notes=data.notes,
        collection_method="hybrid",
    )
    db.add(collection)
    db.commit()

    return {
        "status": "success",
        "mode": "hybrid",
        "message": f"Hybrid data: satellite + physical sensors for {farmer.full_name}",
        "collection_id": collection.id,
        "agent": {"id": agent.id, "name": agent.full_name},
        "farmer": {"id": farmer.id, "name": farmer.full_name, "uid": farmer.farmer_uid},
        "field": {"id": field.id, "name": field.field_name, "device_id": field.device_id},
        "data_sources": hybrid["data_quality"],
        "confidence": hybrid["confidence"],
        "satellite_extras": {
            "ndvi": hybrid.get("ndvi"),
            "vegetation_health": hybrid.get("vegetation_health"),
            "precipitation_7day_mm": hybrid.get("precipitation_7day_mm"),
            "humidity": hybrid.get("humidity"),
        },
        "pipeline_result": result,
    }


# =====================================================================
#    4C. SATELLITE DATA ENDPOINTS
# =====================================================================

@app.get("/satellite/data", tags=["Satellite"])
def get_satellite(lat: float, lon: float):
    """Get real-time satellite data for a GPS point (temperature, moisture, NDVI, etc.)."""
    return get_satellite_data(lat, lon)


@app.get("/satellite/soil-baseline", tags=["Satellite"])
def get_soil(lat: float, lon: float):
    """Get baseline soil properties from ISRIC SoilGrids (pH estimate, texture, etc.)."""
    return get_soil_baseline(lat, lon)


@app.get("/satellite/growth-monitor/{field_id}", tags=["Satellite"])
def growth_monitor_field(field_id: int, db: Session = Depends(get_db)):
    """Get satellite-based growth monitoring data for a specific field."""
    field = db.query(models.Field).filter(models.Field.id == field_id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    if not field.lat or not field.lon:
        raise HTTPException(status_code=400, detail="Field has no GPS coordinates")

    farmer = db.query(models.Farmer).filter(models.Farmer.id == field.farmer_id).first()
    monitoring = get_growth_satellite_data(field.lat, field.lon)
    monitoring["field"] = {
        "id": field.id,
        "name": field.field_name,
        "device_id": field.device_id,
        "area_hectares": field.area_hectares,
    }
    monitoring["farmer"] = {
        "name": farmer.full_name if farmer else "Unknown",
        "uid": farmer.farmer_uid if farmer else "",
    }

    # Add boundary info if available
    if field.boundary_nw_lat:
        monitoring["boundary"] = {
            "nw": {"lat": field.boundary_nw_lat, "lon": field.boundary_nw_lon},
            "ne": {"lat": field.boundary_ne_lat, "lon": field.boundary_ne_lon},
            "sw": {"lat": field.boundary_sw_lat, "lon": field.boundary_sw_lon},
            "se": {"lat": field.boundary_se_lat, "lon": field.boundary_se_lon},
        }

    return monitoring


@app.get("/satellite/analyze-boundary", tags=["Satellite"])
def satellite_analyze_boundary(
    nw_lat: float, nw_lon: float,
    ne_lat: float, ne_lon: float,
    sw_lat: float, sw_lon: float,
    se_lat: float, se_lon: float,
):
    """Analyze a farm boundary: compute area, dimensions, and get satellite data for centroid."""
    boundary = analyze_farm_boundary(nw_lat, nw_lon, ne_lat, ne_lon, sw_lat, sw_lon, se_lat, se_lon)
    sat_data = get_satellite_data(boundary["center_lat"], boundary["center_lon"])
    return {**boundary, "satellite_data": sat_data}


# =====================================================================
#    5. SENSOR DATA (Legacy — kept for backward compatibility)
# =====================================================================

@app.post("/sensor-data/", tags=["Sensor Data"])
def receive_sensor_data(data: SensorData, db: Session = Depends(get_db)):
    """
    Receive sensor data by device_id (legacy/direct endpoint).
    Prefer /collect/ for the field agent workflow.
    """
    result = process_sensor_data(
        device_id=data.device_id,
        temp=data.temp,
        ph=data.ph,
        n=data.n,
        p=data.p,
        k=data.k,
        moisture=data.moisture,
        db=db,
    )
    if result.get("status") == "error":
        raise HTTPException(status_code=404, detail=result.get("error"))
    if result.get("status") == "rejected":
        raise HTTPException(status_code=422, detail=result)
    return result


@app.get("/sensor-data/", tags=["Sensor Data"])
def list_sensor_data(
    field_id: Optional[int] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Get recent sensor readings. Optionally filter by field_id."""
    q = db.query(models.SensorReading).order_by(models.SensorReading.timestamp.desc())
    if field_id:
        q = q.filter(models.SensorReading.field_id == field_id)
    return q.limit(limit).all()


@app.get("/recommendations/", tags=["Recommendations"])
def list_recommendations(
    farmer_id: Optional[int] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Get recommendations. If farmer_id given, show only that farmer's."""
    if farmer_id:
        recs = (
            db.query(models.Recommendation)
            .join(models.SensorReading)
            .join(models.Field)
            .filter(models.Field.farmer_id == farmer_id)
            .order_by(models.Recommendation.created_at.desc())
            .limit(limit)
            .all()
        )
    else:
        recs = (
            db.query(models.Recommendation)
            .order_by(models.Recommendation.created_at.desc())
            .limit(limit)
            .all()
        )
    return recs


# =====================================================================
#           6. GROWTH STAGE TRACKER
# =====================================================================

@app.post("/plantings/", response_model=PlantingOut, tags=["Growth Tracker"])
def create_planting(planting: PlantingCreate, db: Session = Depends(get_db)):
    """Farmer reports planting date and crop type."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == planting.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    db_planting = models.FarmerPlanting(
        farmer_id=planting.farmer_id,
        crop=planting.crop,
        planting_date=datetime.combine(planting.planting_date, datetime.min.time()),
        field_id=planting.field_id,
    )
    db.add(db_planting)
    db.commit()
    db.refresh(db_planting)
    return db_planting


@app.get("/plantings/", response_model=List[PlantingOut], tags=["Growth Tracker"])
def list_plantings(farmer_id: Optional[int] = None, db: Session = Depends(get_db)):
    """List plantings. Optionally filter by farmer."""
    q = db.query(models.FarmerPlanting).filter(models.FarmerPlanting.is_active == True)
    if farmer_id:
        q = q.filter(models.FarmerPlanting.farmer_id == farmer_id)
    return q.all()


@app.get("/growth-stage/", tags=["Growth Tracker"])
def get_current_growth_stage(
    crop: str,
    planting_date: date,
    region: Optional[str] = None,
    altitude: Optional[float] = None,
    db: Session = Depends(get_db),
):
    """
    Calculate current growth stage based on crop, planting date, and location.
    Location context (region + altitude) adjusts the AI advice for local conditions.
    """
    days_since_planting = (date.today() - planting_date).days
    if days_since_planting < 0:
        raise HTTPException(status_code=400, detail="Planting date is in the future")

    stage = (
        db.query(models.GrowthStage)
        .filter(
            models.GrowthStage.crop.ilike(f"%{crop}%"),
            models.GrowthStage.days_min <= days_since_planting,
            models.GrowthStage.days_max >= days_since_planting,
        )
        .first()
    )

    # Build location-aware advice
    location_advice = _build_location_growth_advice(crop, days_since_planting, region, altitude)

    if not stage:
        stage = (
            db.query(models.GrowthStage)
            .filter(models.GrowthStage.crop.ilike(f"%{crop}%"))
            .order_by(models.GrowthStage.days_max.desc())
            .first()
        )
        if stage and days_since_planting > stage.days_max:
            return {
                "crop": crop, "days_since_planting": days_since_planting,
                "stage_name": "Harvest / Post-Maturity",
                "description": f"Your {crop} is past maturity ({days_since_planting} days). Time to harvest!",
                "healthy_signs": "Seeds are dry, plant is brown/yellow.",
                "image_url": stage.image_url,
                "location_advice": location_advice,
            }
        return {
            "crop": crop, "days_since_planting": days_since_planting,
            "stage_name": "Unknown", "description": f"No growth stage data for {crop}.",
            "healthy_signs": None, "image_url": None,
            "location_advice": location_advice,
        }

    return {
        "crop": crop, "days_since_planting": days_since_planting,
        "stage_name": stage.stage_name, "description": stage.description,
        "healthy_signs": stage.healthy_signs, "image_url": stage.image_url,
        "location_advice": location_advice,
    }


@app.get("/growth-stage/farmer/{farmer_id}", tags=["Growth Tracker"])
def get_farmer_growth_stages(farmer_id: int, db: Session = Depends(get_db)):
    """Get growth stage status for all active plantings of a farmer."""
    plantings = (
        db.query(models.FarmerPlanting)
        .filter(models.FarmerPlanting.farmer_id == farmer_id, models.FarmerPlanting.is_active == True)
        .all()
    )
    if not plantings:
        raise HTTPException(status_code=404, detail="No active plantings for this farmer")
    results = []
    for p in plantings:
        days = (date.today() - p.planting_date.date()).days
        stage = (
            db.query(models.GrowthStage)
            .filter(models.GrowthStage.crop.ilike(f"%{p.crop}%"),
                    models.GrowthStage.days_min <= days, models.GrowthStage.days_max >= days)
            .first()
        )
        results.append({
            "planting_id": p.id, "crop": p.crop,
            "planting_date": p.planting_date.date().isoformat(),
            "days_since_planting": days,
            "stage_name": stage.stage_name if stage else "Unknown",
            "description": stage.description if stage else "No stage data",
            "healthy_signs": stage.healthy_signs if stage else None,
            "image_url": stage.image_url if stage else None,
        })
    return results


# =====================================================================
#         7. CROP IMAGE GROWTH TRACKING
# =====================================================================

@app.post("/crop-images/upload", tags=["Crop Image Tracking"])
async def upload_crop_image(
    farmer_id: int = Form(...),
    field_id: Optional[int] = Form(None),
    planting_id: Optional[int] = Form(None),
    photo_lat: Optional[float] = Form(None),
    photo_lon: Optional[float] = Form(None),
    files: List[UploadFile] = File(..., description="One or more crop photos from different angles"),
    uploaded_by: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    """
    Upload one or more crop images for a specific farmer.
    Multiple photos from different angles are analyzed individually,
    then combined into an aggregate assessment.
    The AI automatically:
      - Identifies the farmer's active planting (crop + planting date)
      - Calculates days since planting
      - Determines expected growth stage
      - Analyzes **each** image for actual growth stage, health, disease
      - Aggregates results across all images for a best-picture view
    """
    # Validate farmer exists
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="At least one image file is required")

    # Find active planting for this farmer
    planting = None
    if planting_id:
        planting = db.query(models.FarmerPlanting).filter(
            models.FarmerPlanting.id == planting_id,
            models.FarmerPlanting.farmer_id == farmer_id,
        ).first()
    else:
        q = db.query(models.FarmerPlanting).filter(
            models.FarmerPlanting.farmer_id == farmer_id,
            models.FarmerPlanting.is_active == True,
        )
        if field_id:
            q = q.filter(models.FarmerPlanting.field_id == field_id)
        planting = q.order_by(models.FarmerPlanting.planting_date.desc()).first()

    expected_crop = planting.crop if planting else None
    days_since_planting = None
    if planting:
        pdate = planting.planting_date
        if hasattr(pdate, 'date'):
            pdate = pdate.date()
        days_since_planting = (date.today() - pdate).days

    # ── Analyze each image and save to DB ──
    all_results = []
    saved_ids = []

    for file in files:
        image_bytes = await file.read()
        if len(image_bytes) < 100:
            continue  # skip empty/tiny files

        image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        # Run AI analysis
        if expected_crop and days_since_planting is not None and days_since_planting >= 0:
            result = analyze_crop_growth(image_bytes, expected_crop, days_since_planting)
            detected_stage = result.get("detected_stage", "Unknown")
            expected_stage = result.get("expected_stage", "Unknown")
            stage_match = result.get("stage_match", "unknown")
            ai_notes = result.get("growth_assessment", "")
        else:
            result = analyze_crop_image(image_bytes)
            detected_stage = None
            expected_stage = None
            stage_match = "unknown"
            ai_notes = "No active planting found — general image analysis only."

        crop_img = models.CropImage(
            farmer_id=farmer_id,
            field_id=field_id,
            planting_id=planting.id if planting else None,
            uploaded_by=uploaded_by,
            image_filename=file.filename or "upload.jpg",
            image_data=image_b64,
            uploaded_at=datetime.utcnow(),
            expected_crop=expected_crop,
            days_since_planting=days_since_planting,
            expected_stage=expected_stage,
            health_score=result.get("health_score"),
            health_grade=result.get("health_grade"),
            detected_stage=detected_stage,
            vegetation_pct=result.get("total_green_pct"),
            yellow_stress_pct=result.get("yellow_stress_pct"),
            brown_dry_pct=result.get("brown_dry_pct"),
            disease_risk=result.get("disease_risk"),
            drought_risk=result.get("drought_risk"),
            stage_match=stage_match,
            ai_notes=ai_notes,
            photo_lat=photo_lat,
            photo_lon=photo_lon,
        )
        db.add(crop_img)
        db.commit()
        db.refresh(crop_img)

        all_results.append({
            "id": crop_img.id,
            "filename": file.filename,
            "health_score": result.get("health_score"),
            "health_grade": result.get("health_grade"),
            "detected_stage": detected_stage,
            "stage_match": stage_match,
            "disease_risk": result.get("disease_risk"),
            "drought_risk": result.get("drought_risk"),
            "vegetation_pct": result.get("total_green_pct"),
            "yellow_stress_pct": result.get("yellow_stress_pct"),
            "brown_dry_pct": result.get("brown_dry_pct"),
            "growth_assessment": ai_notes,
            "recommendations": result.get("stage_advice") or result.get("recommendations", []),
            "progress_pct": result.get("progress_pct"),
        })
        saved_ids.append(crop_img.id)

    if not all_results:
        raise HTTPException(status_code=400, detail="No valid image files were provided")

    # ── Aggregate results across all images ──
    avg_health = round(sum(r["health_score"] or 0 for r in all_results) / len(all_results), 1)
    avg_veg = round(sum(r["vegetation_pct"] or 0 for r in all_results) / len(all_results), 1)
    avg_yellow = round(sum(r["yellow_stress_pct"] or 0 for r in all_results) / len(all_results), 1)
    avg_brown = round(sum(r["brown_dry_pct"] or 0 for r in all_results) / len(all_results), 1)

    # Worst-case disease/drought risk across images
    risk_order = {"high": 3, "moderate": 2, "low": 1}
    worst_disease = max(all_results, key=lambda r: risk_order.get(r.get("disease_risk", "low"), 0))["disease_risk"]
    worst_drought = max(all_results, key=lambda r: risk_order.get(r.get("drought_risk", "low"), 0))["drought_risk"]

    # Most common stage match
    from collections import Counter
    stage_matches = [r["stage_match"] for r in all_results if r["stage_match"] != "unknown"]
    consensus_match = Counter(stage_matches).most_common(1)[0][0] if stage_matches else "unknown"

    return {
        "images_analyzed": len(all_results),
        "image_ids": saved_ids,
        "farmer_id": farmer_id,
        "farmer_name": farmer.full_name,
        "crop": expected_crop,
        "days_since_planting": days_since_planting,
        "expected_stage": expected_stage,
        # Aggregate scores
        "avg_health_score": avg_health,
        "avg_vegetation_pct": avg_veg,
        "avg_yellow_stress_pct": avg_yellow,
        "avg_brown_dry_pct": avg_brown,
        "worst_disease_risk": worst_disease,
        "worst_drought_risk": worst_drought,
        "consensus_stage_match": consensus_match,
        # Per-image detail
        "per_image": all_results,
    }


@app.get("/crop-images/timeline/{farmer_id}", tags=["Crop Image Tracking"])
def get_growth_timeline(farmer_id: int, planting_id: Optional[int] = None, db: Session = Depends(get_db)):
    """
    Get the full growth timeline for a farmer: all uploaded images with
    AI analysis, ordered by date. Shows crop progression over time.
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    q = db.query(models.CropImage).filter(models.CropImage.farmer_id == farmer_id)
    if planting_id:
        q = q.filter(models.CropImage.planting_id == planting_id)
    images = q.order_by(models.CropImage.uploaded_at.asc()).all()

    timeline = []
    for img in images:
        timeline.append({
            "id": img.id,
            "uploaded_at": img.uploaded_at.isoformat() if img.uploaded_at else None,
            "days_since_planting": img.days_since_planting,
            "expected_crop": img.expected_crop,
            "expected_stage": img.expected_stage,
            "detected_stage": img.detected_stage,
            "stage_match": img.stage_match,
            "health_score": img.health_score,
            "health_grade": img.health_grade,
            "vegetation_pct": img.vegetation_pct,
            "yellow_stress_pct": img.yellow_stress_pct,
            "brown_dry_pct": img.brown_dry_pct,
            "disease_risk": img.disease_risk,
            "drought_risk": img.drought_risk,
            "ai_notes": img.ai_notes,
            "image_filename": img.image_filename,
            "has_image": bool(img.image_data),
        })

    return {
        "farmer_id": farmer_id,
        "farmer_name": farmer.full_name,
        "total_images": len(timeline),
        "timeline": timeline,
    }


@app.get("/crop-images/{image_id}", tags=["Crop Image Tracking"])
def get_crop_image(image_id: int, db: Session = Depends(get_db)):
    """Get a single crop image record with full analysis (including base64 image data)."""
    img = db.query(models.CropImage).filter(models.CropImage.id == image_id).first()
    if not img:
        raise HTTPException(status_code=404, detail="Crop image not found")

    farmer = db.query(models.Farmer).filter(models.Farmer.id == img.farmer_id).first()

    return {
        "id": img.id,
        "farmer_id": img.farmer_id,
        "farmer_name": farmer.full_name if farmer else "Unknown",
        "field_id": img.field_id,
        "planting_id": img.planting_id,
        "image_filename": img.image_filename,
        "image_data_b64": img.image_data,  # base64 string
        "uploaded_at": img.uploaded_at.isoformat() if img.uploaded_at else None,
        "expected_crop": img.expected_crop,
        "days_since_planting": img.days_since_planting,
        "expected_stage": img.expected_stage,
        "detected_stage": img.detected_stage,
        "stage_match": img.stage_match,
        "health_score": img.health_score,
        "health_grade": img.health_grade,
        "vegetation_pct": img.vegetation_pct,
        "yellow_stress_pct": img.yellow_stress_pct,
        "brown_dry_pct": img.brown_dry_pct,
        "disease_risk": img.disease_risk,
        "drought_risk": img.drought_risk,
        "ai_notes": img.ai_notes,
        "photo_lat": img.photo_lat,
        "photo_lon": img.photo_lon,
    }


@app.get("/crop-images/latest/{farmer_id}", tags=["Crop Image Tracking"])
def get_latest_crop_analysis(farmer_id: int, db: Session = Depends(get_db)):
    """Get the most recent crop image analysis for a farmer."""
    img = (
        db.query(models.CropImage)
        .filter(models.CropImage.farmer_id == farmer_id)
        .order_by(models.CropImage.uploaded_at.desc())
        .first()
    )
    if not img:
        raise HTTPException(status_code=404, detail="No crop images found for this farmer")

    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    return {
        "id": img.id,
        "farmer_id": farmer_id,
        "farmer_name": farmer.full_name if farmer else "Unknown",
        "uploaded_at": img.uploaded_at.isoformat() if img.uploaded_at else None,
        "expected_crop": img.expected_crop,
        "days_since_planting": img.days_since_planting,
        "expected_stage": img.expected_stage,
        "detected_stage": img.detected_stage,
        "stage_match": img.stage_match,
        "health_score": img.health_score,
        "health_grade": img.health_grade,
        "disease_risk": img.disease_risk,
        "drought_risk": img.drought_risk,
        "ai_notes": img.ai_notes,
        "has_image": bool(img.image_data),
    }


@app.get("/crop-images/crops/supported", tags=["Crop Image Tracking"])
def get_supported_crops():
    """List all crops with growth stage signatures for AI image analysis."""
    result = {}
    for crop, stages in CROP_STAGE_SIGNATURES.items():
        result[crop] = {
            "total_stages": len(stages),
            "max_days": stages[-1]["days_max"],
            "stages": [
                {
                    "order": s["stage_order"],
                    "name": s["stage_name"],
                    "days": f"{s['days_min']}-{s['days_max']}",
                    "description": s["description"],
                }
                for s in stages
            ],
        }
    return result


# =====================================================================
#         8. CALL-CENTER (Persisted Call Logs + Notifications)
# =====================================================================

@app.post("/send-message/", tags=["Call Center"])
def send_message_to_farmer(req: MessageRequest, db: Session = Depends(get_db)):
    """
    Send advice to a farmer via call center.
    Persists a CallLog record and creates a FarmerNotification so the
    farmer can see the call in their dashboard.
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == req.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    latest_rec = (
        db.query(models.Recommendation)
        .join(models.SensorReading).join(models.Field)
        .filter(models.Field.farmer_id == farmer.id)
        .order_by(models.Recommendation.created_at.desc())
        .first()
    )

    lines = [
        f"📞 TERASYNC CALL-CENTER MESSAGE",
        f"━━━━━━━━━━━━━━━━━━━━━━━━",
        f"Dear {farmer.full_name} (ID: {farmer.farmer_uid}),",
        f"Phone: {farmer.phone}",
        f"Location: {farmer.kebele}, {farmer.woreda or ''}, {farmer.region or ''}",
        f"Type: {'Modern (uses dashboard)' if farmer.is_modern else 'Traditional (voice/SMS)'}",
        f"",
    ]

    if latest_rec:
        lines.extend([
            f"🌾 YOUR AI RECOMMENDATION:",
            f"  Best Crop: {latest_rec.crop}",
            f"  Urea: {latest_rec.urea_kg} kg/ha",
            f"  DAP: {latest_rec.dap_kg} kg/ha",
            f"  NPS: {latest_rec.nps_kg or 0} kg/ha",
            f"  Lime: {latest_rec.lime_ton or 0} ton/ha",
            f"  Advice: {latest_rec.message}",
            f"  Planting: {latest_rec.planting_advice or 'N/A'}",
            f"  Irrigation: {latest_rec.irrigation_advice or 'N/A'}",
            f"  Weather: {latest_rec.weather_summary or 'N/A'}",
            f"",
        ])
    else:
        lines.append("No recommendation yet. A field agent will visit your farm soon.\n")

    if req.message:
        lines.extend([f"📝 NOTE: {req.message}", ""])

    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━")
    lines.append("TeraSync — Helping Ethiopian Farmers Grow More 🇪🇹")

    full_message = "\n".join(lines)

    # ── Persist Call Log ──
    call_log = models.CallLog(
        farmer_id=farmer.id,
        recommendation_id=latest_rec.id if latest_rec else None,
        call_type="advice",
        message=req.message,
        full_transcript=full_message,
    )
    db.add(call_log)
    db.commit()
    db.refresh(call_log)

    # ── Create Farmer Notification ──
    notif_title = "📞 Call Center — New Advice"
    if latest_rec:
        notif_body = (
            f"You received advice from TeraSync Call Center.\n\n"
            f"🌾 Recommended Crop: {latest_rec.crop}\n"
            f"💊 Fertilizer: Urea {latest_rec.urea_kg} kg/ha, DAP {latest_rec.dap_kg} kg/ha, "
            f"NPS {latest_rec.nps_kg or 0} kg/ha, Lime {latest_rec.lime_ton or 0} ton/ha\n"
            f"📋 {latest_rec.message}\n"
            f"🌱 Planting: {latest_rec.planting_advice or 'N/A'}\n"
            f"💧 Irrigation: {latest_rec.irrigation_advice or 'N/A'}"
        )
    else:
        notif_body = "You received a call from TeraSync team. No recommendation available yet — a field agent will visit your farm soon."

    if req.message:
        notif_body += f"\n\n📝 Additional Note: {req.message}"

    notification = models.FarmerNotification(
        farmer_id=farmer.id,
        title=notif_title,
        message=notif_body,
        notification_type="call_center",
        related_call_id=call_log.id,
        related_recommendation_id=latest_rec.id if latest_rec else None,
    )
    db.add(notification)
    db.commit()

    return {
        "status": "message_sent",
        "call_log_id": call_log.id,
        "farmer_name": farmer.full_name,
        "farmer_phone": farmer.phone,
        "farmer_type": "Modern" if farmer.is_modern else "Traditional",
        "delivery_method": "Dashboard Notification" if farmer.is_modern else "Voice Call (Simulated)",
        "message": full_message,
    }


@app.get("/call-logs/", tags=["Call Center"])
def list_call_logs(
    farmer_id: Optional[int] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List call center logs. Optionally filter by farmer."""
    q = db.query(models.CallLog).order_by(models.CallLog.called_at.desc())
    if farmer_id:
        q = q.filter(models.CallLog.farmer_id == farmer_id)
    logs = q.limit(limit).all()
    return [
        {
            "id": log.id,
            "farmer_id": log.farmer_id,
            "farmer_name": log.farmer.full_name if log.farmer else "Unknown",
            "call_type": log.call_type,
            "message": log.message,
            "called_at": log.called_at,
            "has_recommendation": log.recommendation_id is not None,
        }
        for log in logs
    ]


# =====================================================================
#         8B. FARMER NOTIFICATIONS
# =====================================================================

@app.get("/notifications/{farmer_id}", tags=["Notifications"])
def get_farmer_notifications(
    farmer_id: int,
    unread_only: bool = False,
    db: Session = Depends(get_db),
):
    """Get all notifications for a farmer."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    q = db.query(models.FarmerNotification).filter(
        models.FarmerNotification.farmer_id == farmer_id
    ).order_by(models.FarmerNotification.created_at.desc())

    if unread_only:
        q = q.filter(models.FarmerNotification.is_read == False)

    notifs = q.all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "notification_type": n.notification_type,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in notifs
    ]


@app.put("/notifications/{notification_id}/read", tags=["Notifications"])
def mark_notification_read(notification_id: int, db: Session = Depends(get_db)):
    """Mark a notification as read."""
    notif = db.query(models.FarmerNotification).filter(
        models.FarmerNotification.id == notification_id
    ).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"status": "marked_read", "id": notification_id}


@app.put("/notifications/{farmer_id}/read-all", tags=["Notifications"])
def mark_all_notifications_read(farmer_id: int, db: Session = Depends(get_db)):
    """Mark all notifications as read for a farmer."""
    db.query(models.FarmerNotification).filter(
        models.FarmerNotification.farmer_id == farmer_id,
        models.FarmerNotification.is_read == False,
    ).update({"is_read": True})
    db.commit()
    return {"status": "all_marked_read", "farmer_id": farmer_id}


# =====================================================================
#         9. LOCATION-AWARE AI ADVICE HELPERS
# =====================================================================

# Ethiopian region climate/altitude profiles for crop growth advice
REGION_PROFILES = {
    "Oromia": {"climate": "Varied — highland to lowland", "rainfall": "800-1600mm", "season": "Meher (Jun-Sep) + Belg (Feb-May)"},
    "Amhara": {"climate": "Cool highlands", "rainfall": "800-1200mm", "season": "Meher (Jun-Sep)"},
    "Tigray": {"climate": "Semi-arid highlands", "rainfall": "450-700mm", "season": "Short Meher, conservation farming"},
    "South Ethiopia": {"climate": "Diverse — highland to tropical", "rainfall": "1000-1800mm", "season": "Bimodal — Belg + Meher"},
    "South West Ethiopia": {"climate": "Warm humid — tropical highland", "rainfall": "1200-2000mm", "season": "Bimodal — long rains Mar-Jun, short Oct-Dec"},
    "Central Ethiopia": {"climate": "Cool highland — temperate", "rainfall": "900-1400mm", "season": "Meher (Jun-Sep) + Belg (Feb-May)"},
    "Sidama": {"climate": "Mid-altitude tropical", "rainfall": "1000-1400mm", "season": "Bimodal rains"},
    "Afar": {"climate": "Hot arid lowland", "rainfall": "<300mm", "season": "Irrigated year-round"},
    "Benishangul-Gumuz": {"climate": "Warm sub-humid", "rainfall": "900-1400mm", "season": "Meher (May-Oct)"},
    "Gambela": {"climate": "Hot humid lowland", "rainfall": "900-1200mm", "season": "Rain-fed (Apr-Oct)"},
    "Somali": {"climate": "Hot semi-arid", "rainfall": "200-600mm", "season": "Gu (Apr-Jun) + Deyr (Oct-Nov)"},
    "Harari": {"climate": "Semi-arid mid-altitude", "rainfall": "500-800mm", "season": "Bimodal — Belg + Meher"},
    "Dire Dawa": {"climate": "Semi-arid lowland-mid", "rainfall": "400-700mm", "season": "Irrigated + Belg"},
    "Oromia (Addis Ababa Belt)": {"climate": "Cool highland", "rainfall": "1000-1200mm", "season": "Meher (Jun-Sep)"},
}


def _build_location_growth_advice(crop: str, days: int, region: str = None, altitude: float = None) -> dict:
    """Generate location-specific growth advice based on region and altitude."""
    advice = {}
    tips = []

    # Altitude-based adjustments
    if altitude is not None:
        if altitude > 2500:
            advice["altitude_zone"] = "Dega (Cool Highland)"
            tips.append(f"At {altitude:.0f}m altitude, expect slower growth due to cooler temperatures.")
            if crop in ("Teff", "Wheat", "Barley"):
                tips.append(f"{crop} grows well in Dega zone — expect strong yields.")
            elif crop == "Maize":
                tips.append("Maize may take longer to mature at this altitude. Consider early-maturing varieties.")
            elif crop == "Sorghum":
                tips.append("Sorghum prefers warmer lowlands. Growth may be slower here.")
        elif altitude > 1500:
            advice["altitude_zone"] = "Weina Dega (Mid-Highland)"
            tips.append(f"At {altitude:.0f}m altitude — ideal zone for most Ethiopian crops.")
            if crop == "Teff":
                tips.append("Teff thrives in Weina Dega. Expect healthy tillering and grain fill.")
            elif crop == "Maize":
                tips.append("Excellent altitude for maize. BH-660 or BH-540 varieties recommended.")
            elif crop == "Haricot Beans":
                tips.append("Perfect altitude for haricot beans. Watch for bean fly at flowering stage.")
        elif altitude > 500:
            advice["altitude_zone"] = "Kolla (Lowland)"
            tips.append(f"At {altitude:.0f}m altitude — warm lowland zone, faster crop maturity.")
            if crop == "Sorghum":
                tips.append("Sorghum is ideal for Kolla zone. Expect early maturity.")
            elif crop == "Teff":
                tips.append("Teff may face heat stress in lowlands. Ensure adequate moisture.")
            elif crop == "Maize":
                tips.append("Use heat-tolerant maize varieties for lowland planting.")
        else:
            advice["altitude_zone"] = "Bereha (Hot Arid)"
            tips.append(f"At {altitude:.0f}m — very hot zone. Irrigation is essential.")
            tips.append("Only drought-tolerant varieties or irrigated crops recommended.")

    # Region-specific advice
    if region and region in REGION_PROFILES:
        prof = REGION_PROFILES[region]
        advice["region_climate"] = prof["climate"]
        advice["rainfall_pattern"] = prof["rainfall"]
        advice["growing_season"] = prof["season"]

        if "semi-arid" in prof["climate"].lower() or "arid" in prof["climate"].lower():
            tips.append(f"In {region}, rainfall is limited ({prof['rainfall']}). Prioritize soil moisture conservation.")
            tips.append("Use mulching and minimum tillage to retain water.")
        elif "humid" in prof["climate"].lower() or "tropical" in prof["climate"].lower():
            tips.append(f"In {region}, high rainfall expected ({prof['rainfall']}). Watch for fungal diseases.")
            tips.append("Ensure good drainage and wider plant spacing for air circulation.")

        # Crop-specific regional tips
        if region in ("Tigray", "Somali", "Afar") and crop in ("Teff", "Wheat"):
            tips.append(f"Water harvesting techniques recommended for {crop} in {region}.")
        elif region in ("Oromia", "Amhara") and crop == "Teff":
            tips.append(f"Prime {crop} region! Follow broadcast sowing at 25-30 kg/ha seed rate.")
        elif region in ("South Ethiopia", "South West Ethiopia", "Central Ethiopia") and crop == "Maize":
            tips.append("Southern Ethiopia maize belt — watch for stalk borer at vegetative stage.")

    # Growth stage-specific tips based on day
    if days <= 15:
        tips.append(f"Day {days}: Germination/emergence phase. Keep soil moist but not waterlogged.")
    elif days <= 40:
        tips.append(f"Day {days}: Early vegetative growth. Apply first nitrogen (urea) side-dressing now.")
    elif days <= 70:
        tips.append(f"Day {days}: Active growth phase. This is the critical period for water and nutrients.")
    elif days <= 100:
        tips.append(f"Day {days}: Heading/flowering stage. Protect from drought stress and pests.")
    else:
        tips.append(f"Day {days}: Grain filling to maturity. Reduce irrigation, monitor for harvest readiness.")

    advice["tips"] = tips
    return advice


# ── Multilingual crop name dictionaries ──
CROPS_AMHARIC = {
    "Teff": "ጤፍ", "Maize": "በቆሎ", "Wheat": "ስንዴ",
    "Haricot Beans": "ቦሎቄ", "Sorghum": "ማሽላ", "Barley": "ገብስ",
}
CROPS_OROMO = {
    "Teff": "Xaafii", "Maize": "Boqqolloo", "Wheat": "Qamadii",
    "Haricot Beans": "Bolooqee", "Sorghum": "Mishingaa", "Barley": "Garbuu",
}

# ── Farmer-friendly explanations of technical terms ──
# These explain what fertilizers/soil terms mean in simple language so
# farmers understand *why* they need to apply them.
TERM_EXPLANATIONS = {
    "en": {
        "urea": "Urea (helps your crops grow tall, green leaves — it gives nitrogen to the soil)",
        "dap": "DAP (helps strong roots and healthy flowers — it adds phosphorus to the soil)",
        "nps": "NPS (a combined fertilizer — gives nitrogen, phosphorus & sulfur for overall health)",
        "lime": "Lime (a white powder to reduce soil sourness — sour soil makes crops sick)",
        "ph_low": "Your soil is too sour (acidic). Sour soil stops crops from absorbing nutrients. "
                  "Adding lime (white powder) fixes this — spread it on the field and wait 2-3 weeks before planting.",
        "ph_high": "Your soil is too sweet (alkaline). Add animal manure or compost to balance it.",
        "ph_good": "Your soil balance is good — crops can absorb nutrients well.",
        "nitrogen_low": "Your soil lacks nitrogen (the nutrient that makes leaves green and plants tall). "
                        "Apply Urea fertilizer in two parts: half at planting, half after 3-4 weeks.",
        "phosphorus_low": "Your soil lacks phosphorus (the nutrient for strong roots and seeds). "
                          "Apply DAP fertilizer when you plant the seed.",
        "potassium_low": "Your soil lacks potassium (helps the plant fight disease and drought). "
                         "Add potash (KCl) to strengthen your crops.",
        "moisture_dry": "Your soil is very dry. Water the field well before you plant seeds.",
        "moisture_wet": "Your soil has too much water. Wait for the water to drain before planting, or the seeds will rot.",
        "kg_per_ha": "kg per hectare means kilograms of fertilizer for a 100m × 100m area of farmland",
    },
    "am": {
        "urea": "ዩሪያ (ሰብልዎ ረዥም እንዲያድግ እና ቅጠሎች አረንጓዴ እንዲሆኑ ይረዳል — ለአፈር ናይትሮጅን ይሰጣል)",
        "dap": "ዲኤፒ (ጠንካራ ሥር እና ጤናማ አበባ ያስገኛል — ለአፈር ፎስፈረስ ይጨምራል)",
        "nps": "ኤንፒኤስ (የተቀላቀለ ማዳበሪያ — ናይትሮጅን፣ ፎስፈረስ እና ሰልፈር ይሰጣል)",
        "lime": "ኖራ (የአፈር ጎምዛነትን ለመቀነስ — ጎምዛ አፈር ሰብል ያሳምማል)",
        "ph_low": "አፈርዎ በጣም ጎምዛ (አሲዳማ) ነው። ጎምዛ አፈር ሰብል ንጥረ ነገሮችን እንዳይቀበል ያደርጋል። "
                  "ኖራ (ነጭ ዱቄት) ይጨምሩ — በማሳው ላይ ይበትኑ እና ከ2-3 ሳምንት በኋላ ይዝሩ።",
        "ph_high": "አፈርዎ በጣም አልካላይን ነው። የእንስሳት ፍግ ወይም ኮምፖስት ይጨምሩ።",
        "ph_good": "የአፈርዎ ሚዛን ጥሩ ነው — ሰብሎች ንጥረ ነገሮችን በደንብ ይቀበላሉ።",
        "nitrogen_low": "አፈርዎ ናይትሮጅን (ቅጠል አረንጓዴ ያደርጋል) ያነሰው ነው። "
                        "ዩሪያ ማዳበሪያ በሁለት ክፍል ይጨምሩ፡ ግማሹን ሲዘሩ፣ ግማሹን ከ3-4 ሳምንት በኋላ።",
        "phosphorus_low": "አፈርዎ ፎስፈረስ (ለጠንካራ ሥር) ያነሰው ነው። "
                          "ዲኤፒ ማዳበሪያ ዘር ሲዘሩ ይጨምሩ።",
        "potassium_low": "አፈርዎ ፖታሲየም (ሰብል በሽታ እንዲቋቋም ይረዳል) ያነሰው ነው። "
                         "የፖታሽ (KCl) ማዳበሪያ ይጨምሩ።",
        "moisture_dry": "አፈርዎ በጣም ደረቅ ነው። ዘር ከመዝራትዎ በፊት ማሳውን ያጠጡ።",
        "moisture_wet": "አፈርዎ ከመጠን በላይ ውሃ አለው። ውሃው እስኪወጣ ይጠብቁ ያለበለዚያ ዘሩ ይበሰብሳል።",
        "kg_per_ha": "ኪ.ግ. በሄክታር ማለት በ100ሜ × 100ሜ የእርሻ ቦታ ላይ የሚፈለገው ማዳበሪያ መጠን ነው",
    },
    "om": {
        "urea": "Yuuriyaa (biqiltuun keessan dheeraa akka guddatu fi baalli magariisa akka ta'u gargaara — naayitiroojinii biyyeef kenna)",
        "dap": "DAP (hidda cimaa fi daraaraa fayyaa qabu akka argatan gargaara — fosfareesii biyyeetti dabalaa)",
        "nps": "NPS (xaa'oo walitti makamaa — naayitiroojinii, fosfareesii fi salfarii kenna)",
        "lime": "Nooraa (dhangala'aa biyyee hir'isuuf — biyyeen dhangala'aa midhaan dhukkubsa)",
        "ph_low": "Biyyeen keessan baay'ee dhangala'aa (asiidawaa) dha. Biyyeen dhangala'aa midhaan soorata akka hin fudhanne godha. "
                  "Nooraa (daakuu adii) itti dabalaa — lafa irra facaasaa torban 2-3 booda facaasaa.",
        "ph_high": "Biyyeen keessan baay'ee alkaalayinii dha. Kosii beeyladaa ykn kompoorstii itti dabalaa.",
        "ph_good": "Madaalli biyyee keessanii gaarii dha — midhaannis soorata haala gaaariin fudhachuu danda'a.",
        "nitrogen_low": "Biyyeen keessan naayitiroojinii (baala magariisa godha) gahaa hin qabu. "
                        "Xaa'oo Yuuriyaa kutaa lamaan itti dabalaa: walakkaa yeroo facaaftan, walakkaa torban 3-4 booda.",
        "phosphorus_low": "Biyyeen keessan fosfareesii (hidda cimaaf) gahaa hin qabu. "
                          "Xaa'oo DAP yeroo sanyii facaaftan itti dabalaa.",
        "potassium_low": "Biyyeen keessan potaaasiyeemii (dhukkuba ofirraa ittisuu) gahaa hin qabu. "
                         "Xaa'oo potaashii (KCl) itti dabalaa.",
        "moisture_dry": "Biyyeen keessan baay'ee gogaa dha. Sanyii facaasuun dura lafa obaasaa.",
        "moisture_wet": "Biyyeen keessan bishaan baay'ee qaba. Bishaan hanga ba'utti eegaa — yoo kana ta'uu baate sanyiin ni tortora.",
        "kg_per_ha": "kg heektaaraan jechuun hanga xaa'oo lafa qonnaa 100m × 100m irratti barbaachisu jechuudha",
    },
}


def _explain_recommendation_simple(recommendation: dict, lang: str = "en") -> str:
    """
    Take raw recommendation data (pH messages, fertilizer amounts, etc.)
    and return a farmer-friendly explanation of what each item means.
    """
    exp = TERM_EXPLANATIONS.get(lang, TERM_EXPLANATIONS["en"])
    lines = []

    message = recommendation.get("message", "")
    # Parse the original message for technical terms and explain them
    if "acidic" in message.lower() or "ጎምዛ" in message or "asiidawaa" in message.lower():
        lines.append(f"⚠️ {exp['ph_low']}")
    elif "alkaline" in message.lower() or "አልካላይን" in message:
        lines.append(f"⚠️ {exp['ph_high']}")
    elif "good" in message.lower() or "ጥሩ" in message:
        lines.append(f"✅ {exp['ph_good']}")

    if "nitrogen" in message.lower() or "ናይትሮጅን" in message:
        lines.append(f"📌 {exp['nitrogen_low']}")
    if "phosphorus" in message.lower() or "ፎስፈረስ" in message:
        lines.append(f"📌 {exp['phosphorus_low']}")
    if "potassium" in message.lower() or "ፖታሲየም" in message.lower():
        lines.append(f"📌 {exp['potassium_low']}")
    if "very dry" in message.lower() or "ደረቅ" in message:
        lines.append(f"💧 {exp['moisture_dry']}")
    if "waterlogged" in message.lower() or "ውሃ" in message:
        lines.append(f"💧 {exp['moisture_wet']}")

    return "\n".join(lines) if lines else ""


def _generate_farmer_friendly_message(
    farmer_name: str,
    crop: str,
    recommendation: dict,
    region: str = None,
    altitude: float = None,
) -> dict:
    """
    Generate farmer-understandable notification messages.
    Returns Amharic, English, AND Afan Oromo versions.
    Technical terms are explained in simple language farmers understand.
    """
    crop_am = CROPS_AMHARIC.get(crop, crop)
    crop_om = CROPS_OROMO.get(crop, crop)

    urea = recommendation.get("urea_kg", 0)
    dap = recommendation.get("dap_kg", 0)
    nps = recommendation.get("nps_kg", 0)
    lime = recommendation.get("lime_ton", 0)
    message_en = recommendation.get("message", "")
    planting = recommendation.get("planting_advice", "")
    irrigation = recommendation.get("irrigation_advice", "")

    exp_en = TERM_EXPLANATIONS["en"]
    exp_am = TERM_EXPLANATIONS["am"]
    exp_om = TERM_EXPLANATIONS["om"]

    # Location context
    loc_text_en = ""
    loc_text_am = ""
    loc_text_om = ""
    if region:
        loc_text_en = f" (for your area in {region}"
        loc_text_am = f" (ለ{region} አካባቢ"
        loc_text_om = f" (naannoo {region}"
        if altitude:
            loc_text_en += f", {altitude:.0f}m altitude"
            loc_text_am += f"፣ {altitude:.0f}ሜ ከፍታ"
            loc_text_om += f", ol'aansi {altitude:.0f}m"
        loc_text_en += ")"
        loc_text_am += ")"
        loc_text_om += ")"

    # ── English — with simple explanations ──
    en_lines = [
        f"Dear {farmer_name},",
        f"",
        f"TeraSync has a new recommendation for you{loc_text_en}:",
        f"",
        f"🌾 Best Crop: {crop}",
        f"",
        f"📦 Fertilizer to apply:",
        f"  - {exp_en['urea']}: {urea} kg per hectare",
        f"  - {exp_en['dap']}: {dap} kg per hectare",
    ]
    if nps:
        en_lines.append(f"  - {exp_en['nps']}: {nps} kg per hectare")
    if lime:
        en_lines.append(f"  - {exp_en['lime']}: {lime} ton per hectare")
    en_lines.append(f"  💡 {exp_en['kg_per_ha']}")
    en_lines.append(f"")

    # Add simple explanation of soil condition
    soil_explain = _explain_recommendation_simple(recommendation, "en")
    if soil_explain:
        en_lines.append("🔬 What your soil tells us:")
        en_lines.append(soil_explain)
        en_lines.append("")

    if planting:
        en_lines.append(f"🌱 Planting: {planting}")
    if irrigation:
        en_lines.append(f"💧 Water: {irrigation}")
    en_lines.append(f"")
    en_lines.append("— TeraSync Team")

    # ── Amharic — with simple explanations ──
    am_lines = [
        f"ውድ {farmer_name}፣",
        f"",
        f"ቴራሲንክ አዲስ የእርሻ ምክር አዘጋጅቶልዎታል{loc_text_am}፡",
        f"",
        f"🌾 ምርጥ ሰብል: {crop_am} ({crop})",
        f"",
        f"📦 ማዳበሪያ:",
        f"  • {exp_am['urea']}: {urea} ኪ.ግ. በሄክታር",
        f"  • {exp_am['dap']}: {dap} ኪ.ግ. በሄክታር",
    ]
    if nps:
        am_lines.append(f"  • {exp_am['nps']}: {nps} ኪ.ግ. በሄክታር")
    if lime:
        am_lines.append(f"  • {exp_am['lime']}: {lime} ቶን በሄክታር")
    am_lines.append(f"  💡 {exp_am['kg_per_ha']}")
    am_lines.append(f"")

    soil_explain_am = _explain_recommendation_simple(recommendation, "am")
    if soil_explain_am:
        am_lines.append("🔬 አፈርዎ ምን ይናገራል:")
        am_lines.append(soil_explain_am)
        am_lines.append("")

    if planting:
        am_lines.append(f"🌱 ስለ ዘር: {planting}")
    if irrigation:
        am_lines.append(f"💧 ስለ ውሃ: {irrigation}")
    am_lines.append(f"")
    am_lines.append("— ቴራሲንክ ቡድን 🇪🇹")

    # ── Afan Oromo — with simple explanations ──
    om_lines = [
        f"Kabajamoo {farmer_name},",
        f"",
        f"TeraSync gorsa qonnaa haaraa qopheesseera{loc_text_om}:",
        f"",
        f"🌾 Midhaana filatamaa: {crop_om} ({crop})",
        f"",
        f"📦 Xaa'oo itti dabalamuu qabu:",
        f"  • {exp_om['urea']}: {urea} kg heektaaraan",
        f"  • {exp_om['dap']}: {dap} kg heektaaraan",
    ]
    if nps:
        om_lines.append(f"  • {exp_om['nps']}: {nps} kg heektaaraan")
    if lime:
        om_lines.append(f"  • {exp_om['lime']}: {lime} toonii heektaaraan")
    om_lines.append(f"  💡 {exp_om['kg_per_ha']}")
    om_lines.append(f"")

    soil_explain_om = _explain_recommendation_simple(recommendation, "om")
    if soil_explain_om:
        om_lines.append("🔬 Biyyeen keessan maal jedha:")
        om_lines.append(soil_explain_om)
        om_lines.append("")

    if planting:
        om_lines.append(f"🌱 Facaasuu: {planting}")
    if irrigation:
        om_lines.append(f"💧 Bishaan: {irrigation}")
    om_lines.append(f"")
    om_lines.append("— Garee TeraSync 🇪🇹")

    return {
        "english": "\n".join(en_lines),
        "amharic": "\n".join(am_lines),
        "oromo": "\n".join(om_lines),
        "title_en": f"🌾 New Recommendation: {crop}",
        "title_am": f"🌾 አዲስ ምክር: {crop_am}",
        "title_om": f"🌾 Gorsa Haaraa: {crop_om}",
    }


@app.post("/notifications/send-recommendation/{farmer_id}", tags=["Notifications"])
def send_recommendation_notification(
    farmer_id: int,
    language: str = "all",
    db: Session = Depends(get_db),
):
    """
    Generate a farmer-friendly notification from the latest recommendation.
    Creates understandable Amharic + English + Afan Oromo notification.
    language: 'en', 'am', 'om', 'both' (am+en), or 'all' (am+om+en, default)
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    latest_rec = (
        db.query(models.Recommendation)
        .join(models.SensorReading).join(models.Field)
        .filter(models.Field.farmer_id == farmer.id)
        .order_by(models.Recommendation.created_at.desc())
        .first()
    )
    if not latest_rec:
        raise HTTPException(status_code=404, detail="No recommendation found for this farmer")

    # Get farmer location context
    field = db.query(models.Field).filter(models.Field.farmer_id == farmer.id).first()
    altitude = field.altitude_m if field else None
    region = farmer.region

    rec_data = {
        "urea_kg": latest_rec.urea_kg,
        "dap_kg": latest_rec.dap_kg,
        "nps_kg": latest_rec.nps_kg,
        "lime_ton": latest_rec.lime_ton,
        "message": latest_rec.message,
        "planting_advice": latest_rec.planting_advice,
        "irrigation_advice": latest_rec.irrigation_advice,
    }

    msg = _generate_farmer_friendly_message(
        farmer.full_name, latest_rec.crop, rec_data, region, altitude,
    )

    SEP = "\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

    # Build notification body based on language preference
    if language == "am":
        body = msg["amharic"]
        title = msg["title_am"]
    elif language == "en":
        body = msg["english"]
        title = msg["title_en"]
    elif language == "om":
        body = msg["oromo"]
        title = msg["title_om"]
    elif language == "both":
        body = msg["amharic"] + SEP + msg["english"]
        title = msg["title_am"] + " / " + msg["title_en"]
    else:  # "all" — Amharic + Oromo + English
        body = msg["amharic"] + SEP + msg["oromo"] + SEP + msg["english"]
        title = msg["title_am"] + " / " + msg["title_om"] + " / " + msg["title_en"]

    notification = models.FarmerNotification(
        farmer_id=farmer.id,
        title=title,
        message=body,
        notification_type="recommendation",
        related_recommendation_id=latest_rec.id,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    return {
        "status": "notification_sent",
        "notification_id": notification.id,
        "farmer_name": farmer.full_name,
        "language": language,
        "title": title,
        "preview": body[:300] + "..." if len(body) > 300 else body,
    }


@app.post("/notifications/send-growth-advice/{farmer_id}", tags=["Notifications"])
def send_growth_advice_notification(
    farmer_id: int,
    language: str = "all",
    db: Session = Depends(get_db),
):
    """
    Generate a farmer-friendly growth stage update notification.
    Provides understandable advice in Amharic, Afan Oromo, and English.
    language: 'en', 'am', 'om', 'both' (am+en), or 'all' (am+om+en, default)
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    plantings = (
        db.query(models.FarmerPlanting)
        .filter(models.FarmerPlanting.farmer_id == farmer_id, models.FarmerPlanting.is_active == True)
        .all()
    )
    if not plantings:
        raise HTTPException(status_code=404, detail="No active plantings for this farmer")

    field = db.query(models.Field).filter(models.Field.farmer_id == farmer.id).first()
    altitude = field.altitude_m if field else None
    region = farmer.region

    en_parts = [f"Dear {farmer.full_name},\n\nHere is your crop growth update:\n"]
    am_parts = [f"ውድ {farmer.full_name}፣\n\nየሰብል እድገት ዝማኔ:\n"]
    om_parts = [f"Kabajamoo {farmer.full_name},\n\nOdeeffannoo guddina midhaanii:\n"]

    for p in plantings:
        days = (date.today() - p.planting_date.date()).days
        crop_am = CROPS_AMHARIC.get(p.crop, p.crop)
        crop_om = CROPS_OROMO.get(p.crop, p.crop)

        stage = (
            db.query(models.GrowthStage)
            .filter(models.GrowthStage.crop.ilike(f"%{p.crop}%"),
                    models.GrowthStage.days_min <= days, models.GrowthStage.days_max >= days)
            .first()
        )

        loc_advice = _build_location_growth_advice(p.crop, days, region, altitude)

        if stage:
            en_parts.append(f"🌱 {p.crop} (Day {days}): {stage.stage_name}")
            en_parts.append(f"   {stage.description}")
            if stage.healthy_signs:
                en_parts.append(f"   ✅ Look for: {stage.healthy_signs}")

            am_parts.append(f"🌱 {crop_am} (ቀን {days}): {stage.stage_name}")
            am_parts.append(f"   {stage.description}")

            om_parts.append(f"🌱 {crop_om} (Guyyaa {days}): {stage.stage_name}")
            om_parts.append(f"   {stage.description}")
            if stage.healthy_signs:
                om_parts.append(f"   ✅ Mallattoo fayyaa: {stage.healthy_signs}")
        else:
            en_parts.append(f"🌱 {p.crop} (Day {days}): Growth tracking active")
            am_parts.append(f"🌱 {crop_am} (ቀን {days}): እድገት ክትትል")
            om_parts.append(f"🌱 {crop_om} (Guyyaa {days}): Hordoffiin guddina hojjechaa jira")

        # Add location tips
        for tip in loc_advice.get("tips", [])[:2]:
            en_parts.append(f"   💡 {tip}")
            am_parts.append(f"   💡 {tip}")
            om_parts.append(f"   💡 {tip}")
        en_parts.append("")
        am_parts.append("")
        om_parts.append("")

    en_parts.append("— TeraSync Team")
    am_parts.append("— ቴራሲንክ ቡድን 🇪🇹")
    om_parts.append("— Garee TeraSync 🇪🇹")

    en_body = "\n".join(en_parts)
    am_body = "\n".join(am_parts)
    om_body = "\n".join(om_parts)

    SEP = "\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

    if language == "am":
        body = am_body
        title = "🌱 የሰብል እድገት ዝማኔ"
    elif language == "en":
        body = en_body
        title = "🌱 Crop Growth Update"
    elif language == "om":
        body = om_body
        title = "🌱 Odeeffannoo Guddina Midhaanii"
    elif language == "both":
        body = am_body + SEP + en_body
        title = "🌱 የሰብል እድገት / Crop Growth Update"
    else:  # "all"
        body = am_body + SEP + om_body + SEP + en_body
        title = "🌱 የሰብል እድገት / Guddina Midhaanii / Crop Growth Update"

    notification = models.FarmerNotification(
        farmer_id=farmer.id,
        title=title,
        message=body,
        notification_type="growth_update",
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    return {
        "status": "notification_sent",
        "notification_id": notification.id,
        "farmer_name": farmer.full_name,
        "plantings_count": len(plantings),
    }


# =====================================================================
#         10. ADMIN ENDPOINTS
# =====================================================================

@app.get("/growth-stages/", tags=["Admin"])
def list_growth_stages(crop: Optional[str] = None, db: Session = Depends(get_db)):
    """List all growth stages."""
    q = db.query(models.GrowthStage).order_by(models.GrowthStage.crop, models.GrowthStage.stage_order)
    if crop:
        q = q.filter(models.GrowthStage.crop.ilike(f"%{crop}%"))
    return q.all()


@app.get("/dashboard/summary", tags=["Dashboard"])
def dashboard_summary(db: Session = Depends(get_db)):
    """Quick summary stats for admin dashboard."""
    return {
        "total_farmers": db.query(models.Farmer).count(),
        "modern_farmers": db.query(models.Farmer).filter(models.Farmer.is_modern == True).count(),
        "traditional_farmers": db.query(models.Farmer).filter(models.Farmer.is_modern == False).count(),
        "total_fields": db.query(models.Field).count(),
        "total_readings": db.query(models.SensorReading).count(),
        "total_recommendations": db.query(models.Recommendation).count(),
        "active_plantings": db.query(models.FarmerPlanting).filter(models.FarmerPlanting.is_active == True).count(),
        "total_agents": db.query(models.SystemUser).filter(models.SystemUser.role == "field_agent").count(),
        "total_admins": db.query(models.SystemUser).filter(models.SystemUser.role.in_(["admin", "mini_admin"])).count(),
        "total_collections": db.query(models.DataCollection).count(),
    }


# =====================================================================
#                      HEALTH CHECK
# =====================================================================

@app.get("/", tags=["Health"])
def home():
    return {
        "message": "TeraSync API is running! 🌾",
        "docs": "/docs",
        "version": "3.0.0",
        "workflow": "Field Agent → Collect → Post → AI Pipeline → Recommendation",
        "roles": ["Admin", "Mini-Admin", "Field Agent", "Farmer"],
    }


# =====================================================================
#                 PIPELINE MONITORING
# =====================================================================

@app.get("/pipeline/stats", tags=["Pipeline"])
def pipeline_stats():
    """Get current pipeline processing statistics."""
    return get_pipeline_stats()


@app.get("/pipeline/health", tags=["Pipeline"])
def pipeline_health():
    """Check health of all pipeline components."""
    return check_pipeline_health()


if __name__ == "__main__":
    import uvicorn
    print("Starting TeraSync API v3.0...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)