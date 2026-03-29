"""
TeraSync Field Agent Dashboard — Beautiful Streamlit App
Login with Phone + Agent UID (TA-XXXXXX).
Field agents collect soil data offline, then post via this dashboard when they have internet.
Run:  streamlit run field_agent_dashboard.py --server.port 8503
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import hashlib
import requests

from database import SessionLocal
from models import (
    SystemUser, Farmer, Field, SensorReading, Recommendation,
    DataCollection, FarmerPlanting, CropImage, GrowthStage,
)
from image_analyzer import analyze_crop_image, analyze_crop_growth, CROP_STAGE_SIGNATURES, ETHIOPIA_FARMLANDS
import base64 as b64_mod
from satellite_service import get_satellite_data, get_soil_baseline, merge_hybrid_data, get_growth_satellite_data, analyze_farm_boundary
import folium
from streamlit_folium import st_folium

API_BASE = "http://127.0.0.1:8000"

# =====================================================================
#                    PAGE CONFIG & STYLING
# =====================================================================

st.set_page_config(
    page_title="TeraSync — Field Agent",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    /* ---- GLOBAL ---- */
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .block-container { padding-top: 1.5rem; }

    /* ---- LOGIN PAGE ---- */
    .login-container {
        max-width: 440px;
        margin: 4rem auto;
        padding: 2.5rem 2rem;
        background: white;
        border-radius: 20px;
        box-shadow: 0 12px 48px rgba(0,0,0,0.1), 0 2px 8px rgba(0,0,0,0.06);
        text-align: center;
        border-top: 5px solid #2E7D32;
    }
    .login-logo { font-size: 3.5rem; margin-bottom: 0.3rem; }
    .login-title { font-size: 1.6rem; font-weight: 800; color: #1B5E20; margin-bottom: 0.1rem; letter-spacing: -0.3px; }
    .login-sub { font-size: 0.92rem; color: #888; margin-bottom: 1.5rem; }

    /* ---- AGENT HEADER ---- */
    .agent-header {
        background: linear-gradient(135deg, #1B5E20 0%, #2E7D32 35%, #388E3C 60%, #4CAF50 100%);
        padding: 1.8rem 2.2rem;
        border-radius: 16px;
        margin-bottom: 1.8rem;
        text-align: center;
        color: white;
        box-shadow: 0 8px 32px rgba(27,94,32,0.25);
        position: relative;
        overflow: hidden;
    }
    .agent-header::before {
        content: '';
        position: absolute;
        top: -50%;
        right: -20%;
        width: 300px;
        height: 300px;
        background: radial-gradient(circle, rgba(255,255,255,0.07) 0%, transparent 70%);
        border-radius: 50%;
    }
    .agent-header::after {
        content: '';
        position: absolute;
        bottom: -30%;
        left: -10%;
        width: 200px;
        height: 200px;
        background: radial-gradient(circle, rgba(255,255,255,0.04) 0%, transparent 70%);
        border-radius: 50%;
    }
    .agent-header h1 { margin: 0; font-size: 2rem; font-weight: 800; letter-spacing: -0.5px; text-shadow: 0 2px 8px rgba(0,0,0,0.15); }
    .agent-header p  { margin: 0.3rem 0 0 0; font-size: 1rem; opacity: 0.9; font-weight: 400; }

    /* ---- METRIC CARDS ---- */
    .metric-card {
        background: white;
        border-radius: 16px;
        padding: 1.4rem 1.2rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.06);
        text-align: center;
        border-left: 5px solid #2E7D32;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 30px rgba(0,0,0,0.12);
    }
    .metric-card h3 { margin: 0; color: #2E7D32; font-size: 2.2rem; font-weight: 800; }
    .metric-card p  { margin: 0.3rem 0 0 0; color: #757575; font-size: 0.88rem; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px; }

    /* ---- INFO BOX ---- */
    .info-box {
        background: linear-gradient(135deg, #E8F5E9 0%, #F1F8E9 100%);
        border-left: 5px solid #388E3C;
        padding: 1.1rem 1.4rem;
        border-radius: 0 12px 12px 0;
        margin: 0.8rem 0;
        box-shadow: 0 2px 8px rgba(56,142,60,0.08);
    }

    /* ---- COLLECTION CARD ---- */
    .collect-card {
        background: linear-gradient(135deg, #E8F5E9 0%, #F1F8E9 100%);
        border: 1px solid #81C784;
        border-radius: 16px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(129,199,132,0.12);
        transition: transform 0.2s ease;
    }
    .collect-card:hover { transform: translateY(-2px); }

    /* ---- SUCCESS BOX ---- */
    .success-box {
        background: linear-gradient(135deg, #E8F5E9 0%, #C8E6C9 100%);
        border: 2px solid #4CAF50;
        border-radius: 16px;
        padding: 1.5rem;
        text-align: center;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(76,175,80,0.15);
    }
    .success-box h3 { color: #1B5E20; margin: 0; font-weight: 700; }

    /* ---- SIDEBAR ---- */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0D3B13 0%, #1B5E20 40%, #2E7D32 100%);
        box-shadow: 4px 0 20px rgba(0,0,0,0.15);
    }
    [data-testid="stSidebar"] * { color: white !important; }
    [data-testid="stSidebar"] .stRadio label { font-size: 1.05rem; padding: 0.3rem 0; }
    [data-testid="stSidebar"] hr {
        border-color: rgba(255,255,255,0.15) !important;
        margin: 0.8rem 0;
    }

    /* ---- HIDE BRANDING ---- */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* ---- TAB STYLING ---- */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #F5F5F5;
        border-radius: 12px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 10px 24px;
        font-weight: 600;
        font-size: 0.92rem;
    }
    .stTabs [aria-selected="true"] {
        background: white !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }

    /* ---- BUTTONS ---- */
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    /* ---- DATA TABLES ---- */
    .stDataFrame { border-radius: 12px; overflow: hidden; }

    /* ---- EXPANDER ---- */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 1rem;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================================
#                       DATABASE SESSION
# =====================================================================

def get_db():
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


# =====================================================================
#                       LOGIN SYSTEM
# =====================================================================

def login_page():
    st.markdown("""
    <div class="login-container">
        <div class="login-logo">🌿</div>
        <div class="login-title">TeraSync Field Agent</div>
        <div class="login-sub">Login with your phone number and password</div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        phone = st.text_input("📱 Phone Number", placeholder="+251912345678")
        password = st.text_input("🔑 Password", type="password")

        if st.button("🔐 Login", use_container_width=True, type="primary"):
            if not phone or not password:
                st.error("Enter phone and password")
                return

            db = get_db()
            try:
                pw_hash = hashlib.sha256(password.encode()).hexdigest()
                user = db.query(SystemUser).filter(
                    SystemUser.phone == phone,
                    SystemUser.password_hash == pw_hash,
                    SystemUser.is_active == True,
                    SystemUser.role == "field_agent",
                ).first()

                if user:
                    st.session_state["agent_id"] = user.id
                    st.session_state["agent_name"] = user.full_name
                    st.session_state["agent_uid"] = user.user_uid
                    st.session_state["agent_region"] = user.region or "N/A"
                    st.session_state["logged_in"] = True
                    st.rerun()
                else:
                    st.error("❌ Invalid credentials or not a field agent account")
            finally:
                db.close()


# =====================================================================
#                    SIDEBAR NAVIGATION
# =====================================================================

def sidebar_nav():
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align:center; padding: 1rem 0;">
            <div style="font-size: 2.5rem; margin-bottom: 0.2rem;">🌿</div>
            <div style="font-size: 1.2rem; font-weight: 800; letter-spacing: -0.2px;">Agent Portal</div>
            <div style="font-size: 0.88rem; margin-top: 0.3rem; font-weight: 600;">{st.session_state['agent_name']}</div>
            <div style="font-size: 0.72rem; opacity: 0.65; margin-top: 0.1rem;">{st.session_state['agent_uid']}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        page = st.radio(
            "Navigate",
            [
                "🏠 My Dashboard",
                "📝 Collect Data",
                "📸 Crop Growth Tracker",
                "🌱 Record Planting",
                "🗺️ Farm Map",
                " My Collections",
                "📋 Farmers List",
            ],
            label_visibility="collapsed",
        )

        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

        st.markdown(
            "<div style='text-align:center; padding: 0.5rem 0;'>"
            "<div style='font-size: 0.72rem; color: #A5D6A7;'>"
            "TeraSync v2.0<br>Field Operations 🇪🇹</div>"
            "<div style='font-size: 0.65rem; opacity: 0.4; margin-top: 0.4rem;'>2026</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    return page


# =====================================================================
#                  PAGE: MY DASHBOARD (Home)
# =====================================================================

def page_my_dashboard():
    agent_id = st.session_state["agent_id"]
    db = get_db()
    try:
        # Stats
        total_collections = db.query(DataCollection).filter(DataCollection.agent_id == agent_id).count()
        total_farmers = db.query(Farmer).count()
        today_start = datetime.combine(date.today(), datetime.min.time())
        today_collections = db.query(DataCollection).filter(
            DataCollection.agent_id == agent_id,
            DataCollection.posted_at >= today_start,
        ).count()
        week_start = today_start - timedelta(days=7)
        week_collections = db.query(DataCollection).filter(
            DataCollection.agent_id == agent_id,
            DataCollection.posted_at >= week_start,
        ).count()

        st.markdown(f"""
        <div class="agent-header">
            <h1>📋 Welcome, {st.session_state['agent_name']}</h1>
            <p>Field Agent ({st.session_state['agent_uid']}) • Region: {st.session_state['agent_region']}</p>
        </div>
        """, unsafe_allow_html=True)

        # Metrics row
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f"""
            <div class="metric-card">
                <h3>{total_collections}</h3>
                <p>📊 Total Collections</p>
            </div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""
            <div class="metric-card">
                <h3>{today_collections}</h3>
                <p>📅 Today</p>
            </div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""
            <div class="metric-card">
                <h3>{week_collections}</h3>
                <p>📆 This Week</p>
            </div>""", unsafe_allow_html=True)
        with c4:
            st.markdown(f"""
            <div class="metric-card">
                <h3>{total_farmers}</h3>
                <p>👨‍🌾 Total Farmers</p>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Recent collections
        st.subheader("📋 Recent Collections")
        recent = (
            db.query(DataCollection)
            .filter(DataCollection.agent_id == agent_id)
            .order_by(DataCollection.posted_at.desc())
            .limit(10)
            .all()
        )

        if recent:
            rows = []
            for c in recent:
                farmer = db.query(Farmer).filter(Farmer.id == c.farmer_id).first()
                field = db.query(Field).filter(Field.id == c.field_id).first()
                rows.append({
                    "Date": c.posted_at.strftime("%Y-%m-%d %H:%M") if c.posted_at else "—",
                    "Farmer": f"{farmer.full_name} ({farmer.farmer_uid})" if farmer else "—",
                    "Field": field.field_name or field.device_id if field else "—",
                    "Method": c.collection_method or "manual",
                    "Notes": (c.notes or "—")[:50],
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No collections yet. Go to **📝 Collect Data** to start!")

        # Activity chart (last 7 days)
        st.subheader("📈 Activity (Last 7 Days)")
        daily_counts = []
        for i in range(7):
            d = date.today() - timedelta(days=6 - i)
            d_start = datetime.combine(d, datetime.min.time())
            d_end = d_start + timedelta(days=1)
            count = db.query(DataCollection).filter(
                DataCollection.agent_id == agent_id,
                DataCollection.posted_at >= d_start,
                DataCollection.posted_at < d_end,
            ).count()
            daily_counts.append({"Date": d.strftime("%a %d"), "Collections": count})

        if any(row["Collections"] > 0 for row in daily_counts):
            fig = px.bar(
                pd.DataFrame(daily_counts), x="Date", y="Collections",
                color_discrete_sequence=["#388E3C"],
            )
            fig.update_layout(height=300, margin=dict(t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No activity yet this week.")

    finally:
        db.close()


# =====================================================================
#               PAGE: COLLECT DATA (Core Workflow)
# =====================================================================

def page_collect_data():
    st.markdown("""
    <div class="agent-header">
        <h1>📝 Collect Soil Data</h1>
        <p>Enter soil sensor readings from a farmer's field</p>
    </div>
    """, unsafe_allow_html=True)

    db = get_db()
    try:
        # Step 1: Select farmer
        st.subheader("1️⃣ Select Farmer")
        farmers = db.query(Farmer).order_by(Farmer.full_name).all()

        if not farmers:
            st.warning("No farmers registered. Use **👨‍🌾 Register Farmer** to add one first.")
            return

        farmer_options = {f"{f.full_name} ({f.farmer_uid})": f for f in farmers}
        selected_label = st.selectbox("Search farmer by name or ID", list(farmer_options.keys()))
        farmer = farmer_options[selected_label]

        st.markdown(f"""
        <div class="info-box">
            <strong>Farmer:</strong> {farmer.full_name}<br>
            <strong>ID:</strong> {farmer.farmer_uid} &nbsp;|&nbsp;
            <strong>Phone:</strong> {farmer.phone} &nbsp;|&nbsp;
            <strong>Kebele:</strong> {farmer.kebele} &nbsp;|&nbsp;
            <strong>Type:</strong> {'🖥️ Modern' if farmer.is_modern else '🌿 Traditional'} &nbsp;|&nbsp;
            <strong>Language:</strong> {farmer.language or 'N/A'}
        </div>
        """, unsafe_allow_html=True)

        # Step 2: Select or create field
        st.subheader("2️⃣ Select Field")
        fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()

        if fields:
            field_options = {f"{f.field_name or 'Unnamed'} ({f.device_id})": f for f in fields}
            field_options["➕ Register New Field"] = None
            selected_field_label = st.selectbox("Choose field", list(field_options.keys()))
            selected_field = field_options[selected_field_label]
        else:
            st.info("No fields registered for this farmer. Create one below.")
            selected_field = None

        # New field form
        if selected_field is None:
            st.markdown("**Register New Field:**")
            fc1, fc2 = st.columns(2)
            with fc1:
                new_field_name = st.text_input("Field Name", placeholder="e.g. North Plot")
                new_lat = st.number_input("Center Latitude (GPS)", value=9.0, format="%.6f")
            with fc2:
                new_alt = st.number_input("Altitude (m)", value=1800.0, step=50.0)
                new_lon = st.number_input("Center Longitude (GPS)", value=38.7, format="%.6f")

            # Farm boundary (4 corners)
            st.markdown("**📐 Farm Boundary (4 GPS Corners):**")
            st.caption("Walk to each corner of the farm and record the GPS coordinates.")
            bc1, bc2 = st.columns(2)
            with bc1:
                st.markdown("**↖️ Top-Left (NW)**")
                nw_lat = st.number_input("NW Latitude", value=0.0, format="%.6f", key="nw_lat")
                nw_lon = st.number_input("NW Longitude", value=0.0, format="%.6f", key="nw_lon")
                st.markdown("**↙️ Bottom-Left (SW)**")
                sw_lat = st.number_input("SW Latitude", value=0.0, format="%.6f", key="sw_lat")
                sw_lon = st.number_input("SW Longitude", value=0.0, format="%.6f", key="sw_lon")
            with bc2:
                st.markdown("**↗️ Top-Right (NE)**")
                ne_lat = st.number_input("NE Latitude", value=0.0, format="%.6f", key="ne_lat")
                ne_lon = st.number_input("NE Longitude", value=0.0, format="%.6f", key="ne_lon")
                st.markdown("**↘️ Bottom-Right (SE)**")
                se_lat = st.number_input("SE Latitude", value=0.0, format="%.6f", key="se_lat")
                se_lon = st.number_input("SE Longitude", value=0.0, format="%.6f", key="se_lon")

            if st.button("📌 Register Field"):
                field_data = dict(
                    farmer_id=farmer.id,
                    field_name=new_field_name or "Field",
                    lat=new_lat, lon=new_lon, altitude_m=new_alt,
                )
                # Add boundary if all corners provided
                has_boundary = all([nw_lat, nw_lon, ne_lat, ne_lon, sw_lat, sw_lon, se_lat, se_lon])
                if has_boundary:
                    boundary_info = analyze_farm_boundary(nw_lat, nw_lon, ne_lat, ne_lon, sw_lat, sw_lon, se_lat, se_lon)
                    field_data.update(
                        boundary_nw_lat=nw_lat, boundary_nw_lon=nw_lon,
                        boundary_ne_lat=ne_lat, boundary_ne_lon=ne_lon,
                        boundary_sw_lat=sw_lat, boundary_sw_lon=sw_lon,
                        boundary_se_lat=se_lat, boundary_se_lon=se_lon,
                        area_hectares=boundary_info["area_hectares"],
                    )
                    if not new_lat or new_lat == 9.0:
                        field_data["lat"] = boundary_info["center_lat"]
                    if not new_lon or new_lon == 38.7:
                        field_data["lon"] = boundary_info["center_lon"]

                new_f = Field(**field_data)
                db.add(new_f)
                db.commit()
                db.refresh(new_f)
                msg = f"✅ Field registered: {new_f.field_name} ({new_f.device_id})"
                if has_boundary:
                    msg += f" — Area: {new_f.area_hectares} hectares"
                st.success(msg)
                st.rerun()

            return  # Wait for field to be created

        # Step 3: Choose collection mode
        st.subheader("3️⃣ Data Collection Mode")

        collect_mode = st.radio(
            "How are you collecting data?",
            ["🛰️ Hybrid (Satellite + Physical Sensor)", "📝 Full Manual (All sensors)"],
            horizontal=True,
            help="Hybrid: satellite auto-fills temperature & moisture. You only enter pH, N, P, K.",
        )

        is_hybrid = "Hybrid" in collect_mode

        if is_hybrid:
            # Auto-fetch satellite data for this field
            field_lat = selected_field.lat or 9.0
            field_lon = selected_field.lon or 38.7

            st.markdown("""
            <div class="collect-card">
                <strong>🛰️ Hybrid Mode:</strong> Satellite automatically provides temperature, moisture, humidity & rainfall.<br>
                <strong>📱 You only need to enter:</strong> pH, Nitrogen (N), Phosphorus (P), Potassium (K) from your portable sensor.
            </div>
            """, unsafe_allow_html=True)

            # Fetch satellite data
            with st.spinner("Fetching satellite data..."):
                try:
                    sat_data = get_satellite_data(field_lat, field_lon)
                    sat_temp = sat_data.get("temperature")
                    sat_moisture = sat_data.get("soil_moisture_pct")
                    sat_humidity = sat_data.get("humidity")
                    sat_ndvi = sat_data.get("estimated_ndvi")
                    sat_veg = sat_data.get("vegetation_health", "Unknown")
                    sat_precip = sat_data.get("precipitation_7day_mm", 0)
                except Exception:
                    sat_temp = None
                    sat_moisture = None
                    sat_humidity = None
                    sat_ndvi = None
                    sat_veg = "N/A"
                    sat_precip = 0
                    st.warning("Could not fetch satellite data. Enter all values manually.")

            # Show satellite auto-filled values
            if sat_temp is not None:
                sc1, sc2, sc3, sc4 = st.columns(4)
                with sc1:
                    st.metric("🌡️ Temperature (Satellite)", f"{sat_temp}°C")
                with sc2:
                    st.metric("💧 Soil Moisture (Satellite)", f"{sat_moisture or 'N/A'}%")
                with sc3:
                    st.metric("🌿 Vegetation (NDVI)", f"{sat_ndvi or 'N/A'} — {sat_veg}")
                with sc4:
                    st.metric("🌧️ Rain (7-day)", f"{sat_precip} mm")

            st.markdown("**🔬 Enter Physical Sensor Readings (pH & NPK):**")
            rc1, rc2 = st.columns(2)
            with rc1:
                ph = st.number_input("⚗️ pH Level", min_value=0.0, max_value=14.0, value=6.2, step=0.1)
                n = st.number_input("🟢 Nitrogen (N) mg/kg", min_value=0.0, max_value=500.0, value=50.0, step=5.0)
            with rc2:
                p = st.number_input("🔵 Phosphorus (P) mg/kg", min_value=0.0, max_value=500.0, value=30.0, step=5.0)
                k = st.number_input("🟡 Potassium (K) mg/kg", min_value=0.0, max_value=500.0, value=40.0, step=5.0)

            # Use satellite values (but allow override)
            temp = sat_temp or 22.0
            moisture = sat_moisture or 40.0

        else:
            st.markdown("""
            <div class="collect-card">
                <strong>💡 Tip:</strong> Enter the exact readings from your portable sensor kit.
                Make sure pH is between 0-14 and temperature is reasonable for your area.
            </div>
            """, unsafe_allow_html=True)

            rc1, rc2, rc3 = st.columns(3)
            with rc1:
                temp = st.number_input("🌡️ Temperature (°C)", min_value=-10.0, max_value=60.0, value=22.0, step=0.5)
                ph = st.number_input("⚗️ pH Level", min_value=0.0, max_value=14.0, value=6.2, step=0.1)
            with rc2:
                n = st.number_input("🟢 Nitrogen (N) mg/kg", min_value=0.0, max_value=500.0, value=50.0, step=5.0)
                p = st.number_input("🔵 Phosphorus (P) mg/kg", min_value=0.0, max_value=500.0, value=30.0, step=5.0)
            with rc3:
                k = st.number_input("🟡 Potassium (K) mg/kg", min_value=0.0, max_value=500.0, value=40.0, step=5.0)
                moisture = st.number_input("💧 Moisture (%)", min_value=0.0, max_value=100.0, value=45.0, step=1.0)

        # Step 4: Additional info
        st.subheader("4️⃣ Collection Details")
        dc1, dc2 = st.columns(2)
        with dc1:
            collected_date = st.date_input("📅 Date Collected", value=date.today())
        with dc2:
            gps_lat = st.number_input("📍 GPS Lat (optional)", value=selected_field.lat or 0.0, format="%.6f")
            gps_lon = st.number_input("📍 GPS Lon (optional)", value=selected_field.lon or 0.0, format="%.6f")

        notes = st.text_area("📝 Field Notes (optional)", placeholder="Soil looks dark and moist, good crop residue visible...")

        # Submit
        st.markdown("---")
        submit_label = "🛰️ Submit Hybrid Data" if is_hybrid else "🚀 Submit Data to Server"
        if st.button(submit_label, use_container_width=True, type="primary"):
            with st.spinner("Processing through AI pipeline..."):
                try:
                    if is_hybrid:
                        payload = {
                            "agent_id": st.session_state["agent_id"],
                            "farmer_uid": farmer.farmer_uid,
                            "field_id": selected_field.id,
                            "ph": ph,
                            "n": n,
                            "p": p,
                            "k": k,
                            "temp": None,      # let satellite fill
                            "moisture": None,   # let satellite fill
                            "collected_at": datetime.combine(collected_date, datetime.min.time()).isoformat(),
                            "gps_lat": gps_lat if gps_lat != 0.0 else None,
                            "gps_lon": gps_lon if gps_lon != 0.0 else None,
                            "notes": notes or None,
                            "collection_method": "hybrid",
                        }
                        resp = requests.post(f"{API_BASE}/collect/hybrid", json=payload, timeout=30)
                    else:
                        payload = {
                            "agent_id": st.session_state["agent_id"],
                            "farmer_uid": farmer.farmer_uid,
                            "field_id": selected_field.id,
                            "temp": temp,
                            "ph": ph,
                            "n": n,
                            "p": p,
                            "k": k,
                            "moisture": moisture,
                            "collected_at": datetime.combine(collected_date, datetime.min.time()).isoformat(),
                            "gps_lat": gps_lat if gps_lat != 0.0 else None,
                            "gps_lon": gps_lon if gps_lon != 0.0 else None,
                            "notes": notes or None,
                            "collection_method": "manual",
                        }
                        resp = requests.post(f"{API_BASE}/collect/", json=payload, timeout=30)

                    if resp.status_code == 200:
                        result = resp.json()
                        pipeline = result.get("pipeline_result", {})
                        rec = pipeline.get("recommendation", {})

                        mode_label = "Hybrid (Satellite + Sensor)" if is_hybrid else "Manual"
                        st.markdown(f"""
                        <div class="success-box">
                            <h3>✅ Data Submitted Successfully!</h3>
                            <p>Collection #{result.get('collection_id')} • Mode: {mode_label}<br>
                            Farmer: {farmer.full_name} ({farmer.farmer_uid})</p>
                        </div>
                        """, unsafe_allow_html=True)

                        # Show data source info for hybrid
                        if is_hybrid and "data_sources" in result:
                            sources = result["data_sources"]
                            confidence = result.get("confidence", {})
                            st.info(
                                f"**Data Sources:** "
                                f"Temp={sources.get('temp', '?')}, "
                                f"Moisture={sources.get('moisture', '?')}, "
                                f"pH={sources.get('ph', '?')}, "
                                f"N={sources.get('n', '?')}, "
                                f"P={sources.get('p', '?')}, "
                                f"K={sources.get('k', '?')} | "
                                f"**Confidence: {confidence.get('overall', '?')}**"
                            )

                        if rec:
                            st.markdown(f"""
                            <div class="collect-card">
                                <h4>🌾 AI Recommendation</h4>
                                <p><strong>Best Crop:</strong> {rec.get('crop', 'N/A')}</p>
                                <p><strong>Fertilizer:</strong> Urea {rec.get('urea_kg', 0)} kg/ha,
                                    DAP {rec.get('dap_kg', 0)} kg/ha,
                                    NPS {rec.get('nps_kg', 0)} kg/ha</p>
                                <p><strong>Soil Health:</strong> {rec.get('soil_health_score', 'N/A')}/100
                                    ({rec.get('soil_health_grade', 'N/A')})</p>
                                <p><strong>Advice:</strong> {rec.get('message', 'N/A')}</p>
                            </div>
                            """, unsafe_allow_html=True)

                        st.balloons()
                    else:
                        st.error(f"❌ Server error: {resp.text}")

                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to TeraSync API. Make sure the server is running on port 8000.")
                except Exception as e:
                    st.error(f"❌ Error: {e}")

    finally:
        db.close()


# =====================================================================
#              PAGE: REGISTER FARMER
# =====================================================================

def page_register_farmer():
    st.markdown("""
    <div class="agent-header">
        <h1>👨‍🌾 Register New Farmer</h1>
        <p>Add a farmer to the TeraSync system</p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("register_farmer_form"):
        rc1, rc2 = st.columns(2)
        with rc1:
            full_name = st.text_input("👤 Full Name *", placeholder="Abebe Kebede")
            phone = st.text_input("📱 Phone *", placeholder="+251912345678")
            kebele = st.text_input("🏘️ Kebele (Village) *", placeholder="Meki")
        with rc2:
            woreda = st.text_input("📍 Woreda (District)", placeholder="Dugda")
            zone = st.text_input("🗺️ Zone", placeholder="East Shewa")
            region = st.text_input("🏛️ Region", placeholder="Oromia")

        is_modern = st.checkbox("🖥️ Modern Farmer (has smartphone, can use dashboard)", value=False)
        language = st.selectbox("🌍 Preferred Language", ["Amharic", "Afan Oromo", "Tigrigna", "English"])

        submitted = st.form_submit_button("✅ Register Farmer", use_container_width=True, type="primary")

        if submitted:
            if not full_name or not phone or not kebele:
                st.error("Fill in all required fields (name, phone, kebele)")
            else:
                try:
                    resp = requests.post(f"{API_BASE}/farmers/", json={
                        "full_name": full_name,
                        "phone": phone,
                        "kebele": kebele,
                        "woreda": woreda or None,
                        "zone": zone or None,
                        "region": region or None,
                        "is_modern": is_modern,
                        "language": language,
                    }, timeout=10)

                    if resp.status_code == 200:
                        farmer = resp.json()
                        st.markdown(f"""
                        <div class="success-box">
                            <h3>✅ Farmer Registered!</h3>
                            <p><strong>{farmer['full_name']}</strong></p>
                            <p>TeraSync ID: <strong>{farmer['farmer_uid']}</strong></p>
                            <p>Phone: {farmer['phone']} | Kebele: {farmer['kebele']}</p>
                        </div>
                        """, unsafe_allow_html=True)
                        st.balloons()
                    else:
                        st.error(f"❌ {resp.json().get('detail', 'Registration failed')}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to API server")


# =====================================================================
#              PAGE: MY COLLECTIONS (History)
# =====================================================================

def page_my_collections():
    st.markdown("""
    <div class="agent-header">
        <h1>📊 My Collections</h1>
        <p>All soil data you've collected and posted</p>
    </div>
    """, unsafe_allow_html=True)

    db = get_db()
    try:
        agent_id = st.session_state["agent_id"]
        collections = (
            db.query(DataCollection)
            .filter(DataCollection.agent_id == agent_id)
            .order_by(DataCollection.posted_at.desc())
            .all()
        )

        if not collections:
            st.info("No collections yet. Start collecting data from **📝 Collect Data** page!")
            return

        st.metric("Total Collections", len(collections))

        rows = []
        for c in collections:
            farmer = db.query(Farmer).filter(Farmer.id == c.farmer_id).first()
            field = db.query(Field).filter(Field.id == c.field_id).first()
            reading = db.query(SensorReading).filter(SensorReading.id == c.reading_id).first() if c.reading_id else None
            rec = None
            if reading:
                rec = db.query(Recommendation).filter(Recommendation.reading_id == reading.id).first()

            rows.append({
                "Posted": c.posted_at.strftime("%Y-%m-%d %H:%M") if c.posted_at else "—",
                "Collected": c.collected_at.strftime("%Y-%m-%d") if c.collected_at else "—",
                "Farmer": f"{farmer.full_name}" if farmer else "—",
                "Farmer ID": farmer.farmer_uid if farmer else "—",
                "Field": field.field_name or field.device_id if field else "—",
                "pH": f"{reading.ph:.1f}" if reading else "—",
                "Temp": f"{reading.temp:.1f}°C" if reading else "—",
                "N/P/K": f"{reading.n:.0f}/{reading.p:.0f}/{reading.k:.0f}" if reading else "—",
                "Best Crop": rec.crop if rec else "—",
                "Method": c.collection_method or "manual",
                "Notes": (c.notes or "—")[:40],
            })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True, height=500)

        # Download option
        csv = df.to_csv(index=False)
        st.download_button("📥 Download as CSV", csv, "my_collections.csv", "text/csv")

        # Summary stats
        st.subheader("📈 Collection Summary")
        sc1, sc2 = st.columns(2)

        with sc1:
            # By farmer
            farmer_counts = df["Farmer"].value_counts().reset_index()
            farmer_counts.columns = ["Farmer", "Collections"]
            if len(farmer_counts) > 0:
                fig = px.bar(farmer_counts.head(10), x="Farmer", y="Collections",
                             color_discrete_sequence=["#388E3C"], title="Collections by Farmer")
                fig.update_layout(height=300, margin=dict(t=40, b=10))
                st.plotly_chart(fig, use_container_width=True)

        with sc2:
            # By method
            method_counts = df["Method"].value_counts().reset_index()
            method_counts.columns = ["Method", "Count"]
            fig = px.pie(method_counts, names="Method", values="Count",
                         color_discrete_sequence=["#2E7D32", "#4CAF50", "#81C784"],
                         title="By Collection Method")
            fig.update_layout(height=300, margin=dict(t=40, b=10))
            st.plotly_chart(fig, use_container_width=True)

    finally:
        db.close()


# =====================================================================
#              PAGE: FARMERS LIST
# =====================================================================

def page_farmers_list():
    st.markdown("""
    <div class="agent-header">
        <h1>📋 Farmers List</h1>
        <p>All registered farmers in the system</p>
    </div>
    """, unsafe_allow_html=True)

    db = get_db()
    try:
        # Search
        search = st.text_input("🔍 Search by name, ID, or phone", "")

        q = db.query(Farmer)
        if search:
            q = q.filter(
                (Farmer.full_name.ilike(f"%{search}%")) |
                (Farmer.farmer_uid.ilike(f"%{search}%")) |
                (Farmer.phone.ilike(f"%{search}%"))
            )
        farmers = q.order_by(Farmer.full_name).all()

        if not farmers:
            st.info("No farmers found.")
            return

        st.metric("Farmers Found", len(farmers))

        rows = []
        for f in farmers:
            field_count = db.query(Field).filter(Field.farmer_id == f.id).count()
            rec_count = (
                db.query(Recommendation)
                .join(SensorReading).join(Field)
                .filter(Field.farmer_id == f.id)
                .count()
            )
            rows.append({
                "Name": f.full_name,
                "ID": f.farmer_uid,
                "Phone": f.phone,
                "Kebele": f.kebele,
                "Woreda": f.woreda or "—",
                "Region": f.region or "—",
                "Type": "🖥️ Modern" if f.is_modern else "🌿 Traditional",
                "Language": f.language or "N/A",
                "Fields": field_count,
                "Recommendations": rec_count,
                "Registered": f.registered_at.strftime("%Y-%m-%d") if f.registered_at else "—",
            })

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True, height=500)

        # Farmer detail expand
        st.subheader("👁️ Farmer Detail")
        farmer_pick = st.selectbox(
            "Select a farmer to view details",
            [f"{f.full_name} ({f.farmer_uid})" for f in farmers],
        )
        if farmer_pick:
            uid = farmer_pick.split("(")[-1].replace(")", "").strip()
            farmer = db.query(Farmer).filter(Farmer.farmer_uid == uid).first()
            if farmer:
                fc1, fc2 = st.columns(2)
                with fc1:
                    st.markdown(f"""
                    <div class="info-box">
                        <strong>👤 {farmer.full_name}</strong><br>
                        ID: {farmer.farmer_uid}<br>
                        Phone: {farmer.phone}<br>
                        Kebele: {farmer.kebele}<br>
                        Woreda: {farmer.woreda or '—'}<br>
                        Region: {farmer.region or '—'}<br>
                        Type: {'🖥️ Modern' if farmer.is_modern else '🌿 Traditional'}<br>
                        Language: {farmer.language or 'N/A'}
                    </div>
                    """, unsafe_allow_html=True)
                with fc2:
                    fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()
                    if fields:
                        st.markdown("**📍 Fields:**")
                        for field in fields:
                            st.markdown(f"- **{field.field_name or 'Unnamed'}** ({field.device_id}) — GPS: {field.lat}, {field.lon}")
                    else:
                        st.info("No fields registered yet.")

    finally:
        db.close()


# =====================================================================
#         PAGE: CROP GROWTH TRACKER (AI-Powered per Farmer)
# =====================================================================

def page_crop_growth_tracker():
    st.markdown("""
    <div class="agent-header">
        <h1>📸 Crop Growth Tracker</h1>
        <p>Upload crop photos per farmer • AI knows what they planted • Tracks growth over time</p>
    </div>
    """, unsafe_allow_html=True)

    db = SessionLocal()
    agent_id = st.session_state.get("agent_id")

    tab_upload, tab_history = st.tabs(["📤 Upload & Analyze", "📈 Growth History"])

    # ════ TAB 1: UPLOAD & ANALYZE ════
    with tab_upload:
        st.markdown("""
        <div class="info-box">
            <strong>How it works:</strong><br>
            1️⃣ Select farmer — AI knows what crop they planted<br>
            2️⃣ Upload a photo of their field<br>
            3️⃣ AI detects growth stage + compares with expected stage<br>
            4️⃣ Get specific advice for this crop at this stage
        </div>
        """, unsafe_allow_html=True)

        farmers = db.query(Farmer).all()
        if not farmers:
            st.warning("No farmers registered yet.")
            db.close()
            return

        # Build farmer options showing their active planting
        farmer_opts = {}
        for f in farmers:
            active = db.query(FarmerPlanting).filter(
                FarmerPlanting.farmer_id == f.id,
                FarmerPlanting.is_active == True,
            ).order_by(FarmerPlanting.planting_date.desc()).first()
            crop_info = f" — 🌱 {active.crop} ({active.planting_date.strftime('%Y-%m-%d')})" if active else " — ⚠️ No planting"
            farmer_opts[f"{f.full_name} ({f.farmer_uid}){crop_info}"] = f
        sel_label = st.selectbox("👨‍🌾 Select Farmer", list(farmer_opts.keys()))
        sel_farmer = farmer_opts[sel_label]

        # Show active plantings
        active_plantings = db.query(FarmerPlanting).filter(
            FarmerPlanting.farmer_id == sel_farmer.id,
            FarmerPlanting.is_active == True,
        ).all()

        if active_plantings:
            for ap in active_plantings:
                pdate = ap.planting_date.date() if hasattr(ap.planting_date, 'date') else ap.planting_date
                days = (date.today() - pdate).days
                st.markdown(f"🌱 **{ap.crop}** — planted {pdate} ({days} days ago)")
        else:
            st.warning("⚠️ No active planting for this farmer. Register a planting first.")

        # Select planting if multiple
        planting_sel = None
        if len(active_plantings) > 1:
            p_opts = {f"{p.crop} (planted {p.planting_date.strftime('%Y-%m-%d')})": p for p in active_plantings}
            sel_p_label = st.selectbox("Select planting to track", list(p_opts.keys()))
            planting_sel = p_opts[sel_p_label]
        elif len(active_plantings) == 1:
            planting_sel = active_plantings[0]

        # Upload
        uploaded_files = st.file_uploader(
            "📷 Upload crop photos — multiple angles recommended (JPG, PNG, WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            key="agent_crop_upload",
            accept_multiple_files=True,
            help="Take photos from different angles (top, side, close-up) for best AI analysis",
        )

        if uploaded_files and st.button("🧠 Analyze Crop Growth", type="primary", use_container_width=True):
            crop_name = planting_sel.crop if planting_sel else None
            days_since = None
            if planting_sel:
                pdate = planting_sel.planting_date.date() if hasattr(planting_sel.planting_date, 'date') else planting_sel.planting_date
                days_since = (date.today() - pdate).days

            all_results = []
            with st.spinner(f"🔬 AI is analyzing {len(uploaded_files)} image(s) from different angles..."):
                for ufile in uploaded_files:
                    image_bytes = ufile.getvalue()
                    if len(image_bytes) < 100:
                        continue

                    if crop_name and days_since is not None and days_since >= 0:
                        result = analyze_crop_growth(image_bytes, crop_name, days_since)
                    else:
                        result = analyze_crop_image(image_bytes)

                    # Save to DB
                    img_record = CropImage(
                        farmer_id=sel_farmer.id,
                        planting_id=planting_sel.id if planting_sel else None,
                        uploaded_by=agent_id,
                        image_filename=ufile.name or "upload.jpg",
                        image_data=b64_mod.b64encode(image_bytes).decode("utf-8"),
                        uploaded_at=datetime.utcnow(),
                        expected_crop=crop_name,
                        days_since_planting=days_since,
                        expected_stage=result.get("expected_stage"),
                        health_score=result.get("health_score"),
                        health_grade=result.get("health_grade"),
                        detected_stage=result.get("detected_stage"),
                        vegetation_pct=result.get("total_green_pct"),
                        yellow_stress_pct=result.get("yellow_stress_pct"),
                        brown_dry_pct=result.get("brown_dry_pct"),
                        disease_risk=result.get("disease_risk"),
                        drought_risk=result.get("drought_risk"),
                        stage_match=result.get("stage_match", "unknown"),
                        ai_notes=result.get("growth_assessment", ""),
                    )
                    db.add(img_record)
                    db.commit()

                    all_results.append({"file": ufile, "result": result, "record": img_record})

            if not all_results:
                st.error("No valid images were uploaded.")
            else:
                n = len(all_results)
                st.success(f"✅ {n} image(s) analyzed and saved!")

                # ── AGGREGATE SCORES ──
                avg_health = round(sum(r["result"].get("health_score", 0) for r in all_results) / n, 1)
                avg_veg = round(sum(r["result"].get("total_green_pct", 0) for r in all_results) / n, 1)
                avg_yellow = round(sum(r["result"].get("yellow_stress_pct", 0) for r in all_results) / n, 1)
                avg_brown = round(sum(r["result"].get("brown_dry_pct", 0) for r in all_results) / n, 1)
                risk_order = {"high": 3, "moderate": 2, "low": 1}
                worst_disease = max(all_results, key=lambda r: risk_order.get(r["result"].get("disease_risk", "low"), 0))["result"]["disease_risk"]

                if n > 1:
                    st.markdown(f"""
                    <div class="info-box">
                        <strong>📊 Aggregate Analysis — {n} photos from different angles</strong><br>
                        Combined scores give a more reliable assessment than a single photo.
                    </div>
                    """, unsafe_allow_html=True)

                # Grade from average
                if avg_health >= 80: agg_color = "#2E7D32"
                elif avg_health >= 65: agg_color = "#558B2F"
                elif avg_health >= 50: agg_color = "#F57F17"
                elif avg_health >= 35: agg_color = "#E65100"
                else: agg_color = "#C62828"

                st.markdown(f"""
                <div style="text-align:center; padding:1.5rem; background:white;
                            border-radius:16px; box-shadow:0 4px 20px rgba(0,0,0,0.1);
                            border-top:5px solid {agg_color};">
                    <div style="font-size:3rem; font-weight:800; color:{agg_color};">
                        {avg_health}/100
                    </div>
                    <div style="font-size:1.2rem; font-weight:700; color:{agg_color};">
                        {"Combined" if n > 1 else ""} Health Score
                    </div>
                    <div style="color:#666; margin-top:0.3rem; font-size:0.9rem;">
                        Based on {n} photo{"s" if n > 1 else ""} from {"different angles" if n > 1 else "1 angle"}
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Stage comparison
                if crop_name:
                    st.markdown("---")
                    from collections import Counter as _Counter
                    stage_matches = [r["result"].get("stage_match", "unknown") for r in all_results]
                    consensus = _Counter([s for s in stage_matches if s != "unknown"]).most_common(1)
                    stage_match = consensus[0][0] if consensus else "unknown"
                    match_icons = {"on_track": "✅", "behind": "⚠️", "ahead": "🚀", "unknown": "❓"}
                    match_colors = {"on_track": "#2E7D32", "behind": "#C62828", "ahead": "#1565C0", "unknown": "#666"}

                    sm1, sm2, sm3 = st.columns(3)
                    with sm1:
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3>🌱 {crop_name}</h3>
                            <p>Day {days_since}</p>
                        </div>""", unsafe_allow_html=True)
                    with sm2:
                        exp_stage = all_results[0]["result"].get("expected_stage", "N/A")
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3>{exp_stage}</h3>
                            <p>📋 Expected</p>
                        </div>""", unsafe_allow_html=True)
                    with sm3:
                        det_stage = all_results[0]["result"].get("detected_stage", "N/A")
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3 style="color:{match_colors.get(stage_match, '#666')};">
                                {match_icons.get(stage_match, '?')} {det_stage}
                            </h3>
                            <p>🧠 AI Detected</p>
                        </div>""", unsafe_allow_html=True)

                    assessment = all_results[0]["result"].get("growth_assessment", "")
                    if assessment:
                        st.markdown(f"""
                        <div class="collect-card" style="border-left: 4px solid {match_colors.get(stage_match, '#666')};">
                            <strong>{match_icons.get(stage_match, '')} Growth Assessment:</strong><br>
                            {assessment}
                        </div>
                        """, unsafe_allow_html=True)

                    progress = all_results[0]["result"].get("progress_pct", 0)
                    if progress:
                        st.progress(min(progress / 100, 1.0), text=f"Growth Progress: {progress}%")

                # Metrics
                st.markdown("---")
                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:#2E7D32;">{avg_veg}%</h3>
                        <p>🌿 {"Avg " if n > 1 else ""}Vegetation</p>
                    </div>""", unsafe_allow_html=True)
                with m2:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:#F9A825;">{avg_yellow}%</h3>
                        <p>⚠️ {"Avg " if n > 1 else ""}Stress</p>
                    </div>""", unsafe_allow_html=True)
                with m3:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:#795548;">{avg_brown}%</h3>
                        <p>🏜️ {"Avg " if n > 1 else ""}Dry</p>
                    </div>""", unsafe_allow_html=True)
                with m4:
                    risk_c = {"low": "#2E7D32", "moderate": "#F57F17", "high": "#C62828"}
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:{risk_c.get(worst_disease, '#666')};">{worst_disease.upper()}</h3>
                        <p>🦠 {"Worst " if n > 1 else ""}Disease</p>
                    </div>""", unsafe_allow_html=True)

                # Advice
                advice = all_results[0]["result"].get("stage_advice") or all_results[0]["result"].get("recommendations", [])
                if advice:
                    st.markdown("#### 💡 AI Advice for Farmer")
                    for a in advice:
                        st.markdown(f"- {a}")

                # ── PER-IMAGE GALLERY ──
                if n > 1:
                    st.markdown("---")
                    st.markdown(f"#### 📸 Individual Photos ({n} images)")
                    cols = st.columns(min(n, 4))
                    for idx, item in enumerate(all_results):
                        with cols[idx % min(n, 4)]:
                            st.image(item["file"], caption=f"Photo {idx + 1}", use_container_width=True)
                            sc = item["result"].get("health_score", 0)
                            gr = item["result"].get("health_grade", "?")
                            dr = item["result"].get("disease_risk", "low")
                            st.markdown(f"**Score:** {sc}/100 (Grade {gr})")
                            st.markdown(f"**Disease:** {dr}")

    # ════ TAB 2: GROWTH HISTORY ════
    with tab_history:
        st.markdown("### 📈 Growth History by Farmer")

        farmers = db.query(Farmer).all()
        if not farmers:
            st.warning("No farmers registered.")
            db.close()
            return

        farmer_opts_h = {f"{f.full_name} ({f.farmer_uid})": f for f in farmers}
        sel_fh = st.selectbox("Select Farmer", list(farmer_opts_h.keys()), key="hist_farmer")
        farmer_h = farmer_opts_h[sel_fh]

        images = (
            db.query(CropImage)
            .filter(CropImage.farmer_id == farmer_h.id)
            .order_by(CropImage.uploaded_at.desc())
            .all()
        )

        if not images:
            st.info(f"No crop images for {farmer_h.full_name} yet. Upload some photos in the Upload tab.")
        else:
            st.markdown(f"**{len(images)} images** for {farmer_h.full_name}")

            # Trend chart
            if len(images) >= 2:
                chart_data = pd.DataFrame([{
                    "Day": img.days_since_planting or 0,
                    "Health": img.health_score or 0,
                    "Green %": img.vegetation_pct or 0,
                } for img in reversed(images)])
                fig = px.line(chart_data, x="Day", y=["Health", "Green %"],
                              title="📈 Health Trend", markers=True)
                fig.update_layout(height=300, yaxis_title="Score")
                st.plotly_chart(fig, use_container_width=True)

            # Image cards
            for img in images:
                match_icons = {"on_track": "✅", "behind": "⚠️", "ahead": "🚀", "unknown": "❓"}
                sm = img.stage_match or "unknown"
                with st.container():
                    ic1, ic2 = st.columns([1, 2])
                    with ic1:
                        if img.image_data:
                            try:
                                decoded = b64_mod.b64decode(img.image_data)
                                st.image(decoded, use_container_width=True)
                            except Exception:
                                st.markdown("📷 *Image unavailable*")
                    with ic2:
                        date_str = img.uploaded_at.strftime("%Y-%m-%d %H:%M") if img.uploaded_at else "?"
                        st.markdown(
                            f"**📅 {date_str}** | Day {img.days_since_planting or '?'} "
                            f"| 🌱 {img.expected_crop or '?'} | "
                            f"Score: **{img.health_score or 0}/100** | "
                            f"{match_icons.get(sm, '?')} {img.detected_stage or 'N/A'}"
                        )
                        if img.ai_notes:
                            st.caption(img.ai_notes)
                    st.markdown("---")

    db.close()


#         PAGE: FARM MAP (Satellite View)
# =====================================================================

def page_farm_map():
    st.markdown("""
    <div class="agent-header">
        <h1>🗺️ Farm Locations Map</h1>
        <p>Satellite view of all registered farmer fields across Ethiopia</p>
    </div>
    """, unsafe_allow_html=True)

    db = get_db()
    try:
        fields = db.query(Field).all()
        farmers = {f.id: f for f in db.query(Farmer).all()}

        # Center on Ethiopia
        m = folium.Map(location=[9.0, 38.7], zoom_start=6, tiles=None)

        # Esri World Imagery — often clearer/higher-res than Google
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery", name="🌍 Esri HD Imagery",
            overlay=False, control=True,
        ).add_to(m)

        # Google Satellite (same imagery as Google Earth)
        folium.TileLayer(
            tiles="https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
            attr="Google Satellite", name="🛰️ Google Satellite",
            overlay=False, control=True,
        ).add_to(m)

        # Google Hybrid (satellite + labels)
        folium.TileLayer(
            tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
            attr="Google Hybrid", name="🗺️ Hybrid",
            overlay=False, control=True,
        ).add_to(m)

        # Google Terrain (topographic — slope/altitude)
        folium.TileLayer(
            tiles="https://mt1.google.com/vt/lyrs=p&x={x}&y={y}&z={z}",
            attr="Google Terrain", name="⛰️ Terrain",
            overlay=False, control=True,
        ).add_to(m)

        folium.TileLayer(tiles="OpenStreetMap", name="📍 Street",
                         overlay=False, control=True).add_to(m)

        # ── NASA GIBS — DAILY LIVE Satellite Imagery (no API key) ──
        yesterday = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")

        # MODIS Terra True Color (daily RGB photo from space)
        folium.TileLayer(
            tiles=f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                  f"MODIS_Terra_CorrectedReflectance_TrueColor/default/"
                  f"{yesterday}/GoogleMapsCompatible_Level9/{{z}}/{{y}}/{{x}}.jpg",
            attr=f"NASA GIBS MODIS ({yesterday})",
            name=f"📸 LIVE Daily ({yesterday})",
            overlay=False, control=True,
        ).add_to(m)

        # VIIRS SNPP True Color (newer, ~375m res)
        folium.TileLayer(
            tiles=f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                  f"VIIRS_SNPP_CorrectedReflectance_TrueColor/default/"
                  f"{yesterday}/GoogleMapsCompatible_Level9/{{z}}/{{y}}/{{x}}.jpg",
            attr=f"NASA GIBS VIIRS ({yesterday})",
            name=f"📸 LIVE VIIRS ({yesterday})",
            overlay=False, control=True,
        ).add_to(m)

        # MODIS NDVI overlay (vegetation health)
        folium.TileLayer(
            tiles="https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                  "MODIS_Terra_NDVI_8Day/default/2026-02-18/"
                  "GoogleMapsCompatible_Level9/{z}/{y}/{x}.png",
            attr="NASA MODIS NDVI",
            name="🌿 NDVI Vegetation",
            overlay=True, opacity=0.6, control=True,
        ).add_to(m)

        # Registered fields — show polygons for fields with boundaries, markers for others
        farm_layer = folium.FeatureGroup(name="🌾 Farm Fields")
        boundary_layer = folium.FeatureGroup(name="📐 Farm Boundaries")
        for field in fields:
            if field.lat and field.lon:
                farmer = farmers.get(field.farmer_id)
                name = farmer.full_name if farmer else "Unknown"

                # Check if field has boundary
                has_boundary = all([
                    field.boundary_nw_lat, field.boundary_nw_lon,
                    field.boundary_ne_lat, field.boundary_ne_lon,
                    field.boundary_sw_lat, field.boundary_sw_lon,
                    field.boundary_se_lat, field.boundary_se_lon,
                ])

                area_text = f"Area: {field.area_hectares} ha<br>" if field.area_hectares else ""

                popup_html = f"""
                <div style="min-width:220px;">
                <b>🌾 {field.field_name or 'Field'}</b><br>
                Farmer: {name}<br>
                ID: {field.device_id}<br>
                GPS: {field.lat:.4f}°N, {field.lon:.4f}°E<br>
                {area_text}
                <a href="http://127.0.0.1:8000/satellite/growth-monitor/{field.id}" target="_blank">
                    📡 View Satellite Data
                </a>
                </div>
                """

                if has_boundary:
                    # Draw polygon for farm boundary
                    coords = [
                        [field.boundary_nw_lat, field.boundary_nw_lon],
                        [field.boundary_ne_lat, field.boundary_ne_lon],
                        [field.boundary_se_lat, field.boundary_se_lon],
                        [field.boundary_sw_lat, field.boundary_sw_lon],
                    ]
                    folium.Polygon(
                        locations=coords,
                        popup=folium.Popup(popup_html, max_width=280),
                        tooltip=f"{field.field_name or 'Field'} — {name} ({field.area_hectares or '?'} ha)",
                        color="#388E3C",
                        fill=True,
                        fillColor="#66BB6A",
                        fillOpacity=0.3,
                        weight=2,
                    ).add_to(boundary_layer)

                # Always add center marker
                folium.Marker(
                    [field.lat, field.lon],
                    popup=folium.Popup(popup_html, max_width=280),
                    tooltip=f"{field.field_name} — {name}",
                    icon=folium.Icon(color="green", icon="leaf", prefix="fa"),
                ).add_to(farm_layer)

        farm_layer.add_to(m)
        boundary_layer.add_to(m)

        # Ethiopian agricultural zones (color-coded by region)
        region_colors = {
            "Oromia": "blue", "Amhara": "purple", "Tigray": "red",
            "South Ethiopia": "orange", "South West Ethiopia": "darkred",
            "Central Ethiopia": "lightgreen", "Sidama": "orange",
            "Afar": "cadetblue", "Benishangul-Gumuz": "darkgreen",
            "Gambela": "darkgreen", "Somali": "beige",
            "Harari": "pink", "Dire Dawa": "pink",
            "Oromia (Addis Ababa Belt)": "darkblue",
        }
        ref_layer = folium.FeatureGroup(name="📍 Ethiopian Agri-Zones")
        for loc in ETHIOPIA_FARMLANDS:
            popup = f"""
            <b>📍 {loc['name']}</b><br>
            Region: {loc.get('region', 'N/A')}<br>
            Zone: {loc['zone']}<br>
            Crops: {loc['crop_type']}<br>
            Altitude: {loc['altitude']}m
            """
            marker_color = region_colors.get(loc.get('region', ''), 'blue')
            folium.Marker(
                [loc["lat"], loc["lon"]],
                popup=folium.Popup(popup, max_width=280),
                tooltip=f"{loc['name']} — {loc.get('region', '')} — {loc['crop_type']}",
                icon=folium.Icon(color=marker_color, icon="map-marker", prefix="fa"),
            ).add_to(ref_layer)
        ref_layer.add_to(m)

        folium.LayerControl(collapsed=False).add_to(m)

        st_folium(m, width=None, height=520, use_container_width=True)

        field_count = sum(1 for f in fields if f.lat and f.lon)
        boundary_count = sum(1 for f in fields if f.boundary_nw_lat)
        st.markdown(f"""
        <div class="info-box">
            🟢 <strong>{field_count} registered fields</strong> &nbsp;|&nbsp;
            📐 <strong>{boundary_count} with boundaries</strong> &nbsp;|&nbsp;
            🔵🟣🔴🟠 <strong>{len(ETHIOPIA_FARMLANDS)} Ethiopian agricultural zones</strong><br>
            Toggle layers and switch between Satellite / Hybrid / Street views using the control panel.
        </div>
        """, unsafe_allow_html=True)

        # ── LIVE SATELLITE IMAGERY TOOLS ──
        st.markdown("---")
        st.markdown("### 📡 Live Satellite Imagery Tools")
        scol1, scol2 = st.columns(2)
        with scol1:
            st.markdown(
                "🌍 **NASA Worldview** — Daily satellite images, free\n\n"
                "[→ Open NASA Worldview](https://worldview.earthdata.nasa.gov/?v=29.5,2.5,48.5,16.5&l=MODIS_Terra_CorrectedReflectance_TrueColor)"
            )
        with scol2:
            st.markdown(
                "🛰️ **Sentinel Hub EO Browser** — 10m Sentinel-2 images every 5 days\n\n"
                "[→ Open EO Browser](https://apps.sentinel-hub.com/eo-browser/?zoom=7&lat=9.0&lng=38.7)"
            )

        # Satellite Growth Monitor for a selected field
        st.markdown("---")
        st.subheader("🛰️ Satellite Growth Monitor")
        fields_with_gps = [f for f in fields if f.lat and f.lon]
        if fields_with_gps:
            field_options = {
                f"{f.field_name or 'Field'} ({f.device_id}) — {farmers.get(f.farmer_id, type('', (), {'full_name': 'Unknown'})()).full_name if farmers.get(f.farmer_id) else 'Unknown'}": f
                for f in fields_with_gps
            }
            selected_label = st.selectbox("Select a field to monitor via satellite:", list(field_options.keys()))
            sel_field = field_options[selected_label]

            if st.button("📡 Fetch Satellite Data", type="primary"):
                with st.spinner("Fetching satellite growth monitoring data..."):
                    try:
                        monitor = get_growth_satellite_data(sel_field.lat, sel_field.lon)

                        mc1, mc2, mc3, mc4 = st.columns(4)
                        with mc1:
                            st.metric("🌿 NDVI", f"{monitor.get('ndvi', 'N/A')}")
                        with mc2:
                            st.metric("🌡️ Temperature", f"{monitor.get('temperature', 'N/A')}°C")
                        with mc3:
                            st.metric("💧 Soil Moisture", f"{monitor.get('soil_moisture_pct', 'N/A')}%")
                        with mc4:
                            st.metric("🚰 Drought Risk", monitor.get("drought_risk", "N/A"))

                        mc5, mc6, mc7, mc8 = st.columns(4)
                        with mc5:
                            st.metric("🌿 Veg. Health", monitor.get("vegetation_health", "N/A"))
                        with mc6:
                            st.metric("💨 Humidity", f"{monitor.get('humidity', 'N/A')}%")
                        with mc7:
                            st.metric("🌧️ Rain (7d)", f"{monitor.get('precipitation_7day_mm', 0)} mm")
                        with mc8:
                            st.metric("☀️ Solar", f"{monitor.get('solar_radiation_mj', 'N/A')} MJ")

                        # Satellite recommendations
                        recs = monitor.get("satellite_recommendations", [])
                        if recs:
                            st.markdown("**🤖 AI Satellite Recommendations:**")
                            for r in recs:
                                st.markdown(f"- {r}")

                        # Soil baseline
                        baseline = monitor.get("soil_baseline", {})
                        if baseline:
                            st.markdown(f"**🏔️ Soil Baseline:** Texture: {baseline.get('texture', 'N/A')} | "
                                        f"pH (est): {baseline.get('estimated_ph', 'N/A')} | "
                                        f"Org Carbon: {baseline.get('organic_carbon', 'N/A')} g/kg")

                    except Exception as e:
                        st.error(f"Error fetching satellite data: {e}")
        else:
            st.info("No fields with GPS coordinates registered yet.")

        # Ethiopian locations table
        with st.expander("📋 Ethiopian Agricultural Zone Details"):
            zone_df = pd.DataFrame(ETHIOPIA_FARMLANDS)
            st.dataframe(
                zone_df[["name", "region", "zone", "crop_type", "altitude", "lat", "lon"]],
                use_container_width=True, hide_index=True,
            )

    finally:
        db.close()


# =====================================================================
#     PAGE: RECORD PLANTING (For Farmer — Agent records on behalf)
# =====================================================================

def page_record_planting():
    st.markdown("""
    <div class="agent-header">
        <h1>🌱 Record Planting</h1>
        <p>Record what a farmer has planted • For traditional or non-mobile farmers, enter their planting info here</p>
    </div>
    """, unsafe_allow_html=True)

    db = SessionLocal()
    agent_id = st.session_state.get("agent_id")

    tab_record, tab_active = st.tabs(["📝 Record New Planting", "📋 Active Plantings"])

    with tab_record:
        st.markdown("""
        <div class="info-box">
            <strong>Why record plantings?</strong><br>
            • Our AI tracks crop growth stages based on planting date<br>
            • Farmers get stage-specific advice (when to fertilize, irrigate, harvest)<br>
            • For traditional farmers who don't use the dashboard, <strong>you</strong> enter this for them<br>
            • After recording, the farmer will receive a notification about their planting
        </div>
        """, unsafe_allow_html=True)

        farmers = db.query(Farmer).order_by(Farmer.full_name).all()
        if not farmers:
            st.warning("No farmers registered yet. Register a farmer first.")
            db.close()
            return

        # Show farmer type to help agent prioritize traditional farmers
        farmer_opts = {}
        for f in farmers:
            # Check if they have existing plantings
            existing = db.query(FarmerPlanting).filter(
                FarmerPlanting.farmer_id == f.id,
                FarmerPlanting.is_active == True,
            ).count()
            type_badge = "🟢 Modern" if f.is_modern else "🟡 Traditional"
            plant_badge = f"({existing} active)" if existing > 0 else "(no planting)"
            farmer_opts[f"{type_badge} {f.full_name} ({f.farmer_uid}) {plant_badge}"] = f

        sel_label = st.selectbox("👨‍🌾 Select Farmer", list(farmer_opts.keys()))
        sel_farmer = farmer_opts[sel_label]

        # Show farmer location info
        st.markdown(
            f'<div style="background:#F5F5F5;padding:0.8rem 1.2rem;border-radius:8px;margin:0.8rem 0;">'
            f'📍 <strong>{sel_farmer.kebele}</strong>, {sel_farmer.woreda or ""}, '
            f'{sel_farmer.zone or ""}, {sel_farmer.region or "N/A"} | '
            f'📱 {sel_farmer.phone} | '
            f'{"🖥️ Uses dashboard" if sel_farmer.is_modern else "📞 Traditional (no dashboard)"} | '
            f'🌍 {sel_farmer.language or "N/A"}'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Check AI recommendation for this farmer
        farmer_fields = db.query(Field).filter(Field.farmer_id == sel_farmer.id).all()
        field_ids = [f.id for f in farmer_fields]
        suggested_crop = None
        if field_ids:
            latest_rec = (
                db.query(Recommendation)
                .join(SensorReading)
                .filter(SensorReading.field_id.in_(field_ids))
                .order_by(Recommendation.created_at.desc())
                .first()
            )
            if latest_rec:
                suggested_crop = latest_rec.crop
                st.markdown(
                    f'<div style="background:#E8F5E9;border-left:4px solid #43A047;padding:0.8rem 1.2rem;'
                    f'border-radius:0 8px 8px 0;margin-bottom:1rem;">'
                    f'🧠 <strong>AI Recommendation:</strong> Based on soil analysis, this farmer should plant '
                    f'<strong>{latest_rec.crop}</strong>. '
                    f'(Urea: {latest_rec.urea_kg} kg/ha, DAP: {latest_rec.dap_kg} kg/ha)'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        crop_list = ["Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"]
        default_idx = crop_list.index(suggested_crop) if suggested_crop in crop_list else 0
        plant_crop = st.selectbox("🌾 Crop Planted", crop_list, index=default_idx, key="agent_plant_crop")
        plant_date = st.date_input("📅 Planting Date", value=date.today(), key="agent_plant_date")

        # Field selection
        if farmer_fields:
            field_opts = {"— Select field —": None}
            for f in farmer_fields:
                field_opts[f"{f.device_id} — {f.field_name or 'unnamed'}"] = f.id
            sel_field = st.selectbox("📍 Field", list(field_opts.keys()), key="agent_plant_field")
            field_id = field_opts[sel_field]
        else:
            field_id = None
            st.info("No fields registered for this farmer yet.")

        if st.button("✅ Record Planting", type="primary", use_container_width=True, key="agent_record_planting"):
            planting = FarmerPlanting(
                farmer_id=sel_farmer.id,
                crop=plant_crop,
                planting_date=datetime.combine(plant_date, datetime.min.time()),
                field_id=field_id,
                recorded_by=agent_id,
            )
            db.add(planting)
            db.commit()
            db.refresh(planting)

            st.success(f"✅ Recorded! {plant_crop} planted on {plant_date.strftime('%B %d, %Y')} for {sel_farmer.full_name}")

            # Send notification to the farmer about the planting
            from models import FarmerNotification
            amharic_crops = {
                "Teff": "ጤፍ", "Maize": "በቆሎ", "Wheat": "ስንዴ",
                "Haricot Beans": "ቦሎቄ", "Sorghum": "ማሽላ",
            }
            oromo_crops = {
                "Teff": "Xaafii", "Maize": "Boqqolloo", "Wheat": "Qamadii",
                "Haricot Beans": "Bolooqee", "Sorghum": "Mishingaa",
            }
            crop_am = amharic_crops.get(plant_crop, plant_crop)
            crop_om = oromo_crops.get(plant_crop, plant_crop)

            SEP = "\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

            notif = FarmerNotification(
                farmer_id=sel_farmer.id,
                title=f"🌱 ዘርተዋል / Facaafame / Planting Recorded — {crop_am}",
                message=(
                    f"ውድ {sel_farmer.full_name}፣\n\n"
                    f"የመስክ ወኪል {crop_am} ({plant_crop}) መዝራትዎን መዝግቧል።\n"
                    f"📅 የተዘራበት ቀን: {plant_date.strftime('%B %d, %Y')}\n\n"
                    f"ቴራሲንክ የሰብልዎን እድገት ይከታተላል እና በወቅቱ ምክር ይሰጥዎታል።\n\n"
                    f"{SEP}"
                    f"Kabajamoo {sel_farmer.full_name},\n\n"
                    f"Bakka bu'aan dirree {crop_om} ({plant_crop}) facaasuu keessan galmeesseera.\n"
                    f"📅 Guyyaa facaafame: {plant_date.strftime('%B %d, %Y')}\n\n"
                    f"TeraSync guddina midhaana keessanii hordofee yeroo sirriin gorsa isiniif erga.\n\n"
                    f"{SEP}"
                    f"Dear {sel_farmer.full_name},\n\n"
                    f"A field agent has recorded that you planted {plant_crop} on "
                    f"{plant_date.strftime('%B %d, %Y')}.\n\n"
                    f"TeraSync will track your crop's growth and send you advice at the right time.\n\n"
                    f"— TeraSync Team 🇪🇹"
                ),
                notification_type="growth_update",
            )
            db.add(notif)
            db.commit()
            st.info(f"🔔 Notification sent to {sel_farmer.full_name}'s dashboard.")

    with tab_active:
        st.markdown("### 📋 All Active Plantings")
        st.markdown("View all farmers with active plantings — track growth status.")

        all_plantings = (
            db.query(FarmerPlanting)
            .filter(FarmerPlanting.is_active == True)
            .order_by(FarmerPlanting.planting_date.desc())
            .limit(100)
            .all()
        )

        if all_plantings:
            rows = []
            for p in all_plantings:
                days = (date.today() - p.planting_date.date()).days
                farmer_obj = p.farmer
                crop_emoji = {"Teff": "🌾", "Maize": "🌽", "Wheat": "🌾", "Haricot Beans": "🫘", "Sorghum": "🌿"}.get(p.crop, "🌱")

                # Get current stage
                stage = db.query(GrowthStage).filter(
                    GrowthStage.crop.ilike(f"%{p.crop}%"),
                    GrowthStage.days_min <= days,
                    GrowthStage.days_max >= days,
                ).first()

                rows.append({
                    "Farmer": farmer_obj.full_name if farmer_obj else "Unknown",
                    "Type": "🟢" if farmer_obj and farmer_obj.is_modern else "🟡",
                    "Crop": f"{crop_emoji} {p.crop}",
                    "Planted": p.planting_date.strftime("%Y-%m-%d"),
                    "Day": days,
                    "Stage": stage.stage_name if stage else ("Harvest!" if days > 120 else "—"),
                    "Recorded By": "Agent" if p.recorded_by else "Farmer",
                })

            import pandas as pd_agent
            st.dataframe(pd_agent.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No active plantings recorded yet.")

    db.close()


# =====================================================================
#                       MAIN APP
# =====================================================================

def main():
    if not st.session_state.get("logged_in"):
        login_page()
        return

    page = sidebar_nav()

    if page == "🏠 My Dashboard":
        page_my_dashboard()
    elif page == "📝 Collect Data":
        page_collect_data()
    elif page == "📸 Crop Growth Tracker":
        page_crop_growth_tracker()
    elif page == "🌱 Record Planting":
        page_record_planting()
    elif page == "🗺️ Farm Map":
        page_farm_map()
    elif page == " My Collections":
        page_my_collections()
    elif page == "📋 Farmers List":
        page_farmers_list()


if __name__ == "__main__":
    main()
