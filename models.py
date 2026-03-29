from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text, Enum
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime
import uuid
import enum


def generate_farmer_id():
    """Generate unique farmer ID like TF-XXXX"""
    return "TF-" + uuid.uuid4().hex[:6].upper()


def generate_device_id():
    """Generate unique device ID like TD-XXXX"""
    return "TD-" + uuid.uuid4().hex[:6].upper()


def generate_agent_id():
    """Generate unique field agent ID like TA-XXXX"""
    return "TA-" + uuid.uuid4().hex[:6].upper()


def generate_admin_id():
    """Generate unique admin ID like TM-XXXX"""
    return "TM-" + uuid.uuid4().hex[:6].upper()


# ====================== USER ROLES ======================
class UserRole(str, enum.Enum):
    ADMIN = "admin"
    MINI_ADMIN = "mini_admin"
    FIELD_AGENT = "field_agent"


# ====================== 1. SYSTEM USERS (Admin / Mini-Admin / Field Agent) ======================
class SystemUser(Base):
    __tablename__ = "system_users"
    id = Column(Integer, primary_key=True, index=True)
    user_uid = Column(String, unique=True, index=True)
    full_name = Column(String, nullable=False)
    phone = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, nullable=True)
    role = Column(String, nullable=False, default=UserRole.FIELD_AGENT.value)
    password_hash = Column(String, nullable=False)     # simple hash for now
    kebele = Column(String, nullable=True)
    woreda = Column(String, nullable=True)
    region = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("system_users.id"), nullable=True)

    # relationships
    data_collections = relationship("DataCollection", back_populates="agent", foreign_keys="DataCollection.agent_id")


# ====================== 2. FARMERS ======================
class Farmer(Base):
    __tablename__ = "farmers"
    id = Column(Integer, primary_key=True, index=True)
    farmer_uid = Column(String, unique=True, index=True, default=generate_farmer_id)
    full_name = Column(String, nullable=False)
    phone = Column(String, unique=True, index=True, nullable=False)
    kebele = Column(String, nullable=False)          # village / sub-district
    woreda = Column(String, nullable=True)            # district
    zone = Column(String, nullable=True)              # zone
    region = Column(String, nullable=True)            # region (e.g. Oromia, Amhara)
    is_modern = Column(Boolean, default=False)        # uses web dashboard?
    language = Column(String, nullable=True, default="Amharic")  # preferred language
    registered_at = Column(DateTime, default=datetime.utcnow)
    registered_by = Column(Integer, ForeignKey("system_users.id"), nullable=True)  # which agent registered

    # relationships
    fields = relationship("Field", back_populates="farmer")
    plantings = relationship("FarmerPlanting", back_populates="farmer")


# ====================== 3. FIELDS ======================
class Field(Base):
    __tablename__ = "fields"
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, unique=True, index=True, default=generate_device_id)
    field_name = Column(String, nullable=True)        # optional friendly name
    lat = Column(Float, nullable=True)                # center latitude
    lon = Column(Float, nullable=True)                # center longitude
    altitude_m = Column(Float, nullable=True)         # altitude in meters
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    last_data_at = Column(DateTime, nullable=True)    # last data collection time

    # ── Farm Boundary (4 GPS corners) ──
    # NW (top-left) ─── NE (top-right)
    # │                          │
    # SW (bottom-left) ─ SE (bottom-right)
    boundary_nw_lat = Column(Float, nullable=True)
    boundary_nw_lon = Column(Float, nullable=True)
    boundary_ne_lat = Column(Float, nullable=True)
    boundary_ne_lon = Column(Float, nullable=True)
    boundary_sw_lat = Column(Float, nullable=True)
    boundary_sw_lon = Column(Float, nullable=True)
    boundary_se_lat = Column(Float, nullable=True)
    boundary_se_lon = Column(Float, nullable=True)
    area_hectares = Column(Float, nullable=True)      # computed from boundary

    # relationships
    farmer = relationship("Farmer", back_populates="fields")
    readings = relationship("SensorReading", back_populates="field")
    plantings = relationship("FarmerPlanting", back_populates="field")


# ====================== 4. DATA COLLECTION LOG ======================
class DataCollection(Base):
    """Tracks every field visit by an agent — the core of the new workflow."""
    __tablename__ = "data_collections"
    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(Integer, ForeignKey("system_users.id"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)
    reading_id = Column(Integer, ForeignKey("sensor_readings.id"), nullable=True)

    # Collection metadata
    collected_at = Column(DateTime, nullable=False)   # when agent took the sample
    posted_at = Column(DateTime, default=datetime.utcnow)  # when posted to server
    gps_lat = Column(Float, nullable=True)            # agent's GPS at collection time
    gps_lon = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)               # agent's field notes
    collection_method = Column(String, default="manual")  # manual | sensor_kit

    # relationships
    agent = relationship("SystemUser", back_populates="data_collections", foreign_keys=[agent_id])


# ====================== 5. SENSOR READINGS ======================
class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    temp = Column(Float)
    ph = Column(Float)
    n = Column(Float)
    p = Column(Float)
    k = Column(Float)
    moisture = Column(Float, nullable=True)
    collected_by = Column(Integer, ForeignKey("system_users.id"), nullable=True)  # field agent who collected
    data_source = Column(String, default="manual")    # manual | hybrid | satellite

    # relationships
    field = relationship("Field", back_populates="readings")
    recommendation = relationship("Recommendation", back_populates="reading", uselist=False)


# ====================== 6. RECOMMENDATIONS ======================
class Recommendation(Base):
    __tablename__ = "recommendations"
    id = Column(Integer, primary_key=True, index=True)
    reading_id = Column(Integer, ForeignKey("sensor_readings.id"), nullable=False)
    crop = Column(String, nullable=False)
    urea_kg = Column(Float)
    dap_kg = Column(Float)
    nps_kg = Column(Float, nullable=True)
    lime_ton = Column(Float, nullable=True)
    planting_advice = Column(Text, nullable=True)
    irrigation_advice = Column(Text, nullable=True)
    message = Column(Text)
    weather_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # relationships
    reading = relationship("SensorReading", back_populates="recommendation")


# ====================== 7. FARMER PLANTINGS ======================
class FarmerPlanting(Base):
    __tablename__ = "farmer_plantings"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    crop = Column(String, nullable=False)
    planting_date = Column(DateTime, nullable=False)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    recorded_by = Column(Integer, ForeignKey("system_users.id"), nullable=True)  # agent/admin who recorded for traditional farmer
    created_at = Column(DateTime, default=datetime.utcnow)

    # relationships
    farmer = relationship("Farmer", back_populates="plantings")
    field = relationship("Field", back_populates="plantings")
    recorder = relationship("SystemUser", backref="recorded_plantings", foreign_keys=[recorded_by])


# ====================== 8. GROWTH STAGES ======================
class GrowthStage(Base):
    __tablename__ = "growth_stages"
    id = Column(Integer, primary_key=True, index=True)
    crop = Column(String, nullable=False, index=True)
    stage_name = Column(String, nullable=False)
    stage_order = Column(Integer, nullable=False, default=1)
    days_min = Column(Integer, nullable=False)
    days_max = Column(Integer, nullable=False)
    description = Column(Text)
    healthy_signs = Column(Text, nullable=True)
    image_url = Column(String, nullable=True)


# ====================== 9. CROP IMAGES (Growth Tracking) ======================
class CropImage(Base):
    """
    Stores every uploaded crop photo, linked to a farmer + field + planting.
    The AI analyzes the image and determines the crop's growth stage,
    health score, and whether it matches the expected stage.
    """
    __tablename__ = "crop_images"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=True)
    planting_id = Column(Integer, ForeignKey("farmer_plantings.id"), nullable=True)
    uploaded_by = Column(Integer, ForeignKey("system_users.id"), nullable=True)  # agent or admin

    # Image metadata
    image_filename = Column(String, nullable=False)
    image_data = Column(Text, nullable=False)            # base64-encoded image
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    # Crop context (what AI expects to see)
    expected_crop = Column(String, nullable=True)         # e.g. "Maize" — from planting record
    days_since_planting = Column(Integer, nullable=True)  # days from planting_date to upload date
    expected_stage = Column(String, nullable=True)        # e.g. "V3-V6 Early Vegetative"

    # AI analysis results
    health_score = Column(Float, nullable=True)           # 0-100
    health_grade = Column(String, nullable=True)          # A-F
    detected_stage = Column(String, nullable=True)        # AI's guess of growth stage
    vegetation_pct = Column(Float, nullable=True)         # % green vegetation
    yellow_stress_pct = Column(Float, nullable=True)
    brown_dry_pct = Column(Float, nullable=True)
    disease_risk = Column(String, nullable=True)          # low / moderate / high
    drought_risk = Column(String, nullable=True)
    stage_match = Column(String, nullable=True)           # "on_track" / "behind" / "ahead" / "unknown"
    ai_notes = Column(Text, nullable=True)                # detailed AI assessment

    # GPS at time of photo
    photo_lat = Column(Float, nullable=True)
    photo_lon = Column(Float, nullable=True)

    # relationships
    farmer = relationship("Farmer", backref="crop_images")
    field = relationship("Field", backref="crop_images")
    planting = relationship("FarmerPlanting", backref="crop_images")
    uploader = relationship("SystemUser", backref="uploaded_images")


# ====================== 10. CALL LOG (Call Center Records) ======================
class CallLog(Base):
    """
    Records every call center interaction — when an admin/agent calls a farmer
    with their recommendation. This creates a notification for the farmer.
    """
    __tablename__ = "call_logs"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    caller_id = Column(Integer, ForeignKey("system_users.id"), nullable=True)  # admin/agent who called
    recommendation_id = Column(Integer, ForeignKey("recommendations.id"), nullable=True)
    call_type = Column(String, default="advice")         # advice | follow_up | alert | general
    message = Column(Text, nullable=True)                 # extra message from caller
    full_transcript = Column(Text, nullable=True)         # the full formatted message
    called_at = Column(DateTime, default=datetime.utcnow)

    # relationships
    farmer = relationship("Farmer", backref="call_logs")
    caller = relationship("SystemUser", backref="calls_made")
    recommendation = relationship("Recommendation", backref="call_logs")


# ====================== 11. FARMER NOTIFICATIONS ======================
class FarmerNotification(Base):
    """
    Notification inbox for farmers. Created when:
    - Call center sends them advice
    - A new recommendation is generated
    - System alert (weather warning, growth stage alert)
    """
    __tablename__ = "farmer_notifications"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String, default="call_center")  # call_center | recommendation | alert | growth_update
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    related_call_id = Column(Integer, ForeignKey("call_logs.id"), nullable=True)
    related_recommendation_id = Column(Integer, ForeignKey("recommendations.id"), nullable=True)

    # relationships
    farmer = relationship("Farmer", backref="notifications")
    call_log = relationship("CallLog", backref="notification")
    recommendation = relationship("Recommendation", backref="notifications")