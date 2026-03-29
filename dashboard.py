"""
TeraSync Dashboard — Beautiful Streamlit Web App
Run:  streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta

from database import SessionLocal
from models import (
    Farmer, Field, SensorReading, Recommendation,
    FarmerPlanting, GrowthStage, SystemUser, DataCollection, CropImage,
    CallLog, FarmerNotification,
)
from recommendation_engine import fetch_weather, generate_recommendation
from image_analyzer import analyze_crop_image, analyze_crop_growth, CROP_STAGE_SIGNATURES, ETHIOPIA_FARMLANDS
from satellite_service import get_satellite_data, get_growth_satellite_data, get_soil_baseline
import hashlib
import folium
from streamlit_folium import st_folium

# =====================================================================
#                    PAGE CONFIG & STYLING
# =====================================================================

st.set_page_config(
    page_title="TeraSync — Ethiopian Farmers",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for beautiful styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    /* ---- GLOBAL ---- */
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .block-container { padding-top: 1.5rem; }

    /* ---- MAIN HEADER ---- */
    .main-header {
        background: linear-gradient(135deg, #1B5E20 0%, #2E7D32 40%, #43A047 70%, #66BB6A 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.8rem;
        text-align: center;
        color: white;
        box-shadow: 0 8px 32px rgba(27,94,32,0.25);
        position: relative;
        overflow: hidden;
    }
    .main-header::before {
        content: '';
        position: absolute;
        top: -50%;
        right: -20%;
        width: 300px;
        height: 300px;
        background: radial-gradient(circle, rgba(255,255,255,0.08) 0%, transparent 70%);
        border-radius: 50%;
    }
    .main-header h1 { margin: 0; font-size: 2.2rem; font-weight: 800; letter-spacing: -0.5px; text-shadow: 0 2px 8px rgba(0,0,0,0.15); }
    .main-header p  { margin: 0.4rem 0 0 0; font-size: 1.05rem; opacity: 0.92; font-weight: 400; }

    /* ---- METRIC CARDS ---- */
    .metric-card {
        background: white;
        border-radius: 16px;
        padding: 1.4rem 1.2rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.06);
        text-align: center;
        border-left: 5px solid #388E3C;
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
        border-left: 5px solid #43A047;
        padding: 1.1rem 1.4rem;
        border-radius: 0 12px 12px 0;
        margin: 0.8rem 0;
        box-shadow: 0 2px 8px rgba(67,160,71,0.08);
    }

    /* ---- RECOMMENDATION CARD ---- */
    .rec-card {
        background: linear-gradient(135deg, #FFF8E1 0%, #FFFDE7 100%);
        border: 1px solid #FFD54F;
        border-radius: 16px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(255,213,79,0.15);
        transition: transform 0.2s ease;
    }
    .rec-card:hover { transform: translateY(-2px); }

    /* ---- STAGE CARD ---- */
    .stage-card {
        background: white;
        border: 2px solid #81C784;
        border-radius: 14px;
        padding: 1.2rem;
        margin: 0.5rem 0;
        transition: border-color 0.2s ease;
    }
    .stage-card:hover { border-color: #43A047; }

    /* ---- CALL MESSAGE ---- */
    .call-msg {
        background: linear-gradient(135deg, #1a2332 0%, #263238 100%);
        color: #4FC3F7;
        font-family: 'JetBrains Mono', 'Fira Code', 'Courier New', monospace;
        padding: 1.8rem;
        border-radius: 14px;
        white-space: pre-wrap;
        line-height: 1.7;
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
        border: 1px solid rgba(79,195,247,0.15);
    }

    /* ---- SIDEBAR ---- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0D3B13 0%, #1B5E20 40%, #2E7D32 100%);
        box-shadow: 4px 0 20px rgba(0,0,0,0.15);
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3,
    section[data-testid="stSidebar"] .stMarkdown li {
        color: white !important;
    }
    section[data-testid="stSidebar"] hr {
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

    /* ---- DATA TABLES ---- */
    .stDataFrame { border-radius: 12px; overflow: hidden; }

    /* ---- BUTTONS ---- */
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
        padding: 0.5rem 1.5rem;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    /* ---- EXPANDER ---- */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 1rem;
        border-radius: 10px;
    }

    /* ---- CLICKABLE METRIC CARD FOOTER ---- */
    .card-go {
        margin-top: -10px;
    }
    .card-go .stButton > button {
        background: linear-gradient(135deg, #E8F5E9, #F1F8E9) !important;
        border: none !important;
        border-radius: 0 0 14px 14px !important;
        padding: 0.2rem 0 !important;
        font-size: 0.68rem !important;
        color: #388E3C !important;
        font-weight: 700 !important;
        letter-spacing: 1px !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.03) !important;
        min-height: 0 !important;
        height: auto !important;
        text-transform: uppercase !important;
        opacity: 0.6 !important;
        transition: all 0.2s ease !important;
    }
    .card-go .stButton > button:hover {
        opacity: 1 !important;
        background: linear-gradient(135deg, #C8E6C9, #A5D6A7) !important;
        transform: none !important;
        box-shadow: 0 2px 10px rgba(46,125,50,0.15) !important;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================================
#                       DB SESSION HELPER
# =====================================================================

def get_db():
    """Get a database session. Always call db.close() when done."""
    return SessionLocal()


# =====================================================================
#                           SIDEBAR
# =====================================================================

# Navigation pages list
NAV_PAGES = [
    "🏠 Home Dashboard",
    "👥 User Management",
    "👨‍🌾 Farmer Management",
    "🗺️ Farm Map & Detection",
    "📸 Crop Growth Tracker",
    "🧠 AI Recommendations",
    "🌱 Growth Stage Tracker",
    "📞 Call Center",
    "📊 Analytics",
]

# Session-state navigation helper
if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = NAV_PAGES[0]

def go_to(page_name: str):
    """Navigate to a page via session state (called from card buttons).
    Only sets nav_page — the radio key is synced before the widget renders."""
    st.session_state["nav_page"] = page_name

def _on_sidebar_radio_change():
    """Callback: fired when the sidebar radio is clicked by the user."""
    st.session_state["nav_page"] = st.session_state["sidebar_radio"]

# Sync radio widget to nav_page BEFORE the widget renders (safe, no error)
if "sidebar_radio" in st.session_state:
    if st.session_state["sidebar_radio"] != st.session_state["nav_page"]:
        st.session_state["sidebar_radio"] = st.session_state["nav_page"]

with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 1.2rem 0 0.5rem 0;">
        <div style="font-size: 2.8rem; margin-bottom: 0.2rem;">🌾</div>
        <div style="font-size: 1.4rem; font-weight: 800; letter-spacing: -0.3px;">TeraSync</div>
        <div style="font-size: 0.78rem; opacity: 0.75; margin-top: 0.15rem;">Smart Soil Monitoring</div>
        <div style="font-size: 0.72rem; opacity: 0.6;">For Ethiopian Farmers</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")

    page = st.radio(
        "📍 Navigation",
        NAV_PAGES,
        key="sidebar_radio",
        on_change=_on_sidebar_radio_change,
    )

    # Always use nav_page as the single source of truth for page routing
    page = st.session_state["nav_page"]

    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; padding: 0.5rem 0;'>"
        "<div style='font-size: 0.85rem; font-weight: 600;'>🇪🇹 Ethiopia First</div>"
        "<div style='font-size: 0.72rem; color: #A5D6A7; margin-top: 0.3rem;'>"
        "Helping farmers increase yield<br>using local technology</div>"
        "<div style='font-size: 0.65rem; opacity: 0.4; margin-top: 0.6rem;'>v2.0 &middot; 2026</div>"
        "</div>",
        unsafe_allow_html=True,
    )


# =====================================================================
#                    🏠 HOME DASHBOARD
# =====================================================================

if page == "🏠 Home Dashboard":
    # Header
    st.markdown(
        '<div class="main-header">'
        '<h1>🌾 TeraSync Dashboard</h1>'
        '<p>Smart Soil Monitoring & Crop Recommendation System for Ethiopian Farmers</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    # Summary metrics
    total_farmers = db.query(Farmer).count()
    modern_farmers = db.query(Farmer).filter(Farmer.is_modern == True).count()
    total_fields = db.query(Field).count()
    total_readings = db.query(SensorReading).count()
    total_recs = db.query(Recommendation).count()
    active_plantings = db.query(FarmerPlanting).filter(FarmerPlanting.is_active == True).count()
    total_agents = db.query(SystemUser).filter(SystemUser.role == "field_agent").count()
    total_collections = db.query(DataCollection).count()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f'<div class="metric-card"><h3>{total_farmers}</h3><p>👨‍🌾 Total Farmers</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_farmers", use_container_width=True):
            st.session_state["farmer_filter"] = "All"
            go_to("👨‍🌾 Farmer Management")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown(
            f'<div class="metric-card"><h3>{total_agents}</h3><p>📋 Field Agents</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_agents", use_container_width=True):
            go_to("👥 User Management")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with c3:
        st.markdown(
            f'<div class="metric-card"><h3>{total_collections}</h3><p>📊 Data Collections</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_collections", use_container_width=True):
            go_to("📊 Analytics")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with c4:
        st.markdown(
            f'<div class="metric-card"><h3>{total_recs}</h3><p>🧠 Recommendations</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_recs", use_container_width=True):
            go_to("🧠 AI Recommendations")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        st.markdown(
            f'<div class="metric-card"><h3>{modern_farmers}</h3><p>🖥️ Modern Farmers</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_modern", use_container_width=True):
            st.session_state["farmer_filter"] = "Modern"
            go_to("👨‍🌾 Farmer Management")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with c6:
        st.markdown(
            f'<div class="metric-card"><h3>{total_farmers - modern_farmers}</h3><p>🌿 Traditional Farmers</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_trad", use_container_width=True):
            st.session_state["farmer_filter"] = "Traditional"
            go_to("👨‍🌾 Farmer Management")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with c7:
        st.markdown(
            f'<div class="metric-card"><h3>{total_fields}</h3><p>📍 Fields</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_fields", use_container_width=True):
            go_to("🗺️ Farm Map & Detection")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with c8:
        st.markdown(
            f'<div class="metric-card"><h3>{total_readings}</h3><p>🌡️ Sensor Readings</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="card-go">', unsafe_allow_html=True)
        if st.button("view →", key="nav_readings", use_container_width=True):
            go_to("📊 Analytics")
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Charts row
    with st.expander("📊 Charts — Farmers by Region & Sensor Readings", expanded=True):
        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown("#### 📊 Farmers by Region")
            farmers = db.query(Farmer).all()
            if farmers:
                df = pd.DataFrame([{
                    "Region": f.region or "Unknown",
                    "Woreda": f.woreda or "Unknown",
                    "Kebele": f.kebele,
                    "Type": "Modern" if f.is_modern else "Traditional",
                } for f in farmers])
                fig = px.pie(
                    df, names="Region",
                    color_discrete_sequence=px.colors.sequential.Greens_r,
                    hole=0.4,
                )
                fig.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=300)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No farmers registered yet. Go to **Farmer Management** to add some.")

        with col_right:
            st.markdown("#### 🌡️ Recent Sensor Readings")
            readings = (
                db.query(SensorReading)
                .order_by(SensorReading.timestamp.desc())
                .limit(20)
                .all()
            )
            if readings:
                df_r = pd.DataFrame([{
                    "Time": r.timestamp,
                    "Temp (°C)": r.temp,
                    "pH": r.ph,
                    "N": r.n,
                    "P": r.p,
                    "K": r.k,
                } for r in readings])
                fig2 = go.Figure()
                fig2.add_trace(go.Scatter(x=df_r["Time"], y=df_r["Temp (°C)"], name="Temp", line=dict(color="#E53935")))
                fig2.add_trace(go.Scatter(x=df_r["Time"], y=df_r["pH"], name="pH", line=dict(color="#1E88E5")))
                fig2.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=300, legend=dict(orientation="h"))
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No sensor data yet. Field agents will collect data from the field.")

    # Recent recommendations table
    with st.expander("🧠 Recent Recommendations", expanded=False):
        recs = db.query(Recommendation).order_by(Recommendation.created_at.desc()).limit(10).all()
        if recs:
            df_rec = pd.DataFrame([{
                "ID": r.id,
                "Crop": r.crop,
                "Urea (kg)": r.urea_kg,
                "DAP (kg)": r.dap_kg,
                "NPS (kg)": r.nps_kg or 0,
                "Lime (ton)": r.lime_ton or 0,
                "Message": (r.message or "")[:80],
                "Date": r.created_at,
            } for r in recs])
            st.dataframe(df_rec, use_container_width=True, hide_index=True)
        else:
            st.info("No recommendations yet.")

    db.close()


# =====================================================================
#               � USER MANAGEMENT (Admin CRUD)
# =====================================================================

elif page == "👥 User Management":
    st.markdown(
        '<div class="main-header">'
        '<h1>👥 User Management</h1>'
        '<p>Manage Admins, Mini-Admins, and Field Agents</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    tab_list, tab_add, tab_activity = st.tabs(["📋 All Users", "➕ Add User", "📊 Agent Activity"])

    # ---- All Users ----
    with tab_list:
        # Filters
        fc1, fc2 = st.columns(2)
        with fc1:
            role_filter = st.selectbox("Filter by Role", ["All", "admin", "mini_admin", "field_agent"])
        with fc2:
            status_filter = st.selectbox("Filter by Status", ["All", "Active", "Inactive"])

        q = db.query(SystemUser)
        if role_filter != "All":
            q = q.filter(SystemUser.role == role_filter)
        if status_filter == "Active":
            q = q.filter(SystemUser.is_active == True)
        elif status_filter == "Inactive":
            q = q.filter(SystemUser.is_active == False)

        users = q.order_by(SystemUser.created_at.desc()).all()

        if users:
            st.markdown(f"**{len(users)} user(s) found**")
            df_users = pd.DataFrame([{
                "UID": u.user_uid,
                "Name": u.full_name,
                "Phone": u.phone,
                "Email": u.email or "—",
                "Role": u.role.replace("_", " ").title(),
                "Region": u.region or "—",
                "Woreda": u.woreda or "—",
                "Active": "✅" if u.is_active else "❌",
                "Created": u.created_at.strftime("%Y-%m-%d") if u.created_at else "—",
            } for u in users])
            st.dataframe(df_users, use_container_width=True, hide_index=True)

            # User actions
            st.markdown("---")
            st.subheader("🔧 Manage User")
            user_pick = st.selectbox(
                "Select user to manage",
                [f"{u.full_name} ({u.user_uid}) - {u.role}" for u in users],
            )
            if user_pick:
                uid_str = user_pick.split("(")[1].split(")")[0]
                sel_user = db.query(SystemUser).filter(SystemUser.user_uid == uid_str).first()
                if sel_user:
                    with st.expander(f"👤 {sel_user.full_name} — Details & Actions", expanded=True):
                        uc1, uc2, uc3 = st.columns(3)
                        with uc1:
                            st.markdown(f"""
                            <div class="info-box">
                                <strong>👤 {sel_user.full_name}</strong><br>
                                UID: {sel_user.user_uid}<br>
                                Phone: {sel_user.phone}<br>
                                Role: {sel_user.role}<br>
                                Region: {sel_user.region or '—'}<br>
                                Status: {'Active ✅' if sel_user.is_active else 'Inactive ❌'}
                            </div>
                            """, unsafe_allow_html=True)

                        with uc2:
                            # Collection stats for this user
                            coll_count = db.query(DataCollection).filter(DataCollection.agent_id == sel_user.id).count()
                            st.metric("Collections", coll_count)

                        with uc3:
                            if sel_user.is_active:
                                if st.button("🚫 Deactivate User", key="deactivate"):
                                    sel_user.is_active = False
                                    db.commit()
                                    st.success(f"User {sel_user.full_name} deactivated")
                                    st.rerun()
                            else:
                                if st.button("✅ Reactivate User", key="reactivate"):
                                    sel_user.is_active = True
                                    db.commit()
                                    st.success(f"User {sel_user.full_name} reactivated")
                                    st.rerun()
        else:
            st.info("No users found matching your filters.")

    # ---- Add New User ----
    with tab_add:
        st.markdown("### ➕ Register New System User")
        ac1, ac2 = st.columns(2)
        with ac1:
            new_name = st.text_input("Full Name *", placeholder="e.g. Dawit Assefa", key="new_user_name")
            new_phone = st.text_input("Phone *", placeholder="+251912345678", key="new_user_phone")
            new_email = st.text_input("Email", placeholder="optional", key="new_user_email")
            new_password = st.text_input("Password *", type="password", key="new_user_pw")
        with ac2:
            new_role = st.selectbox("Role *", ["field_agent", "mini_admin", "admin"], key="new_user_role")
            new_kebele = st.text_input("Kebele", key="new_user_kebele")
            new_woreda = st.text_input("Woreda", key="new_user_woreda")
            new_region = st.selectbox("Region", [
                "", "Oromia", "Amhara", "Tigray", "South Ethiopia",
                "South West Ethiopia", "Central Ethiopia", "Sidama",
                "Somali", "Afar", "Benishangul-Gumuz",
                "Gambela", "Harari", "Dire Dawa", "Addis Ababa",
            ], key="new_user_region")

        if st.button("✅ Create User", type="primary", use_container_width=True):
            if not new_name or not new_phone or not new_password:
                st.error("Name, phone, and password are required")
            else:
                existing = db.query(SystemUser).filter(SystemUser.phone == new_phone).first()
                if existing:
                    st.error(f"Phone {new_phone} already registered to {existing.full_name}")
                else:
                    import models as m
                    if new_role == "admin":
                        uid = m.generate_admin_id()
                    elif new_role == "field_agent":
                        uid = m.generate_agent_id()
                    else:
                        uid = "TN-" + m.uuid.uuid4().hex[:6].upper()

                    new_user = SystemUser(
                        user_uid=uid,
                        full_name=new_name,
                        phone=new_phone,
                        email=new_email or None,
                        role=new_role,
                        password_hash=hashlib.sha256(new_password.encode()).hexdigest(),
                        kebele=new_kebele or None,
                        woreda=new_woreda or None,
                        region=new_region or None,
                    )
                    db.add(new_user)
                    db.commit()
                    db.refresh(new_user)
                    st.success(f"🎉 User created!")
                    st.markdown(f"""
                    <div class="info-box">
                        <strong>UID:</strong> {new_user.user_uid}<br>
                        <strong>Name:</strong> {new_user.full_name}<br>
                        <strong>Role:</strong> {new_user.role}<br>
                        <strong>Phone:</strong> {new_user.phone}
                    </div>
                    """, unsafe_allow_html=True)

    # ---- Agent Activity ----
    with tab_activity:
        st.markdown("### 📊 Field Agent Activity")
        agents = db.query(SystemUser).filter(SystemUser.role == "field_agent").all()

        if agents:
            activity_rows = []
            for agent in agents:
                total = db.query(DataCollection).filter(DataCollection.agent_id == agent.id).count()
                from datetime import datetime, timedelta
                week_ago = datetime.utcnow() - timedelta(days=7)
                week_count = db.query(DataCollection).filter(
                    DataCollection.agent_id == agent.id,
                    DataCollection.posted_at >= week_ago,
                ).count()
                last = db.query(DataCollection).filter(
                    DataCollection.agent_id == agent.id
                ).order_by(DataCollection.posted_at.desc()).first()

                activity_rows.append({
                    "Agent": agent.full_name,
                    "UID": agent.user_uid,
                    "Region": agent.region or "—",
                    "Total Collections": total,
                    "This Week": week_count,
                    "Last Active": last.posted_at.strftime("%Y-%m-%d %H:%M") if last else "Never",
                    "Status": "✅ Active" if agent.is_active else "❌ Inactive",
                })

            df_activity = pd.DataFrame(activity_rows)
            st.dataframe(df_activity, use_container_width=True, hide_index=True)

            # Bar chart
            if any(r["Total Collections"] > 0 for r in activity_rows):
                fig = px.bar(
                    df_activity, x="Agent", y="Total Collections",
                    color="This Week",
                    color_continuous_scale="Greens",
                    title="Collections per Agent",
                )
                fig.update_layout(height=350, margin=dict(t=40, b=10))
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No field agents registered yet. Add one in the **➕ Add User** tab.")

    db.close()


# =====================================================================
#               🗺️ FARM MAP & IMAGE DETECTION
# =====================================================================

elif page == "🗺️ Farm Map & Detection":
    st.markdown(
        '<div class="main-header">'
        '<h1>🗺️ Farm Map & Crop Image Detection</h1>'
        '<p>Satellite view of Ethiopian farmlands • AI-powered crop health analysis from images</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    tab_map, tab_detect, tab_demo = st.tabs([
        "🛰️ Farm Location Map",
        "📷 Crop Image Detection",
        "🌾 Ethiopia Farm Locations",
    ])

    # ── TAB 1: SATELLITE MAP ──────────────────────────────
    with tab_map:
        st.markdown("### 🛰️ Interactive Farm Map — Ethiopia")
        st.markdown("""
        <div class="info-box">
            <strong>Google Satellite View</strong> — Showing all registered farm fields
            with GPS coordinates, plus key Ethiopian agricultural zones across all regions.
        </div>
        """, unsafe_allow_html=True)

        db = get_db()
        fields = db.query(Field).all()
        farmers = {f.id: f for f in db.query(Farmer).all()}

        # Center on Ethiopia
        center_lat, center_lon = 9.02, 38.75
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=6,
            tiles=None,
        )

        # Esri World Imagery — often clearer/higher resolution than Google
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery",
            name="🌍 Esri HD Imagery",
            overlay=False,
            control=True,
        ).add_to(m)

        # Google Satellite (same imagery as Google Earth)
        folium.TileLayer(
            tiles="https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
            attr="Google Satellite",
            name="🛰️ Google Satellite",
            overlay=False,
            control=True,
        ).add_to(m)

        # Google Hybrid (satellite + labels)
        folium.TileLayer(
            tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
            attr="Google Hybrid",
            name="🗺️ Google Hybrid",
            overlay=False,
            control=True,
        ).add_to(m)

        # Google Terrain (topographic — useful for altitude/slope)
        folium.TileLayer(
            tiles="https://mt1.google.com/vt/lyrs=p&x={x}&y={y}&z={z}",
            attr="Google Terrain",
            name="⛰️ Terrain",
            overlay=False,
            control=True,
        ).add_to(m)

        # OpenStreetMap as fallback
        folium.TileLayer(
            tiles="OpenStreetMap",
            name="📍 Street Map",
            overlay=False,
            control=True,
        ).add_to(m)

        # ── NASA GIBS — DAILY LIVE Satellite Imagery (no API key needed) ──
        # MODIS updates daily, ~3-hour lag. 250m resolution.
        yesterday = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
        two_days_ago = (date.today() - timedelta(days=2)).strftime("%Y-%m-%d")

        # MODIS Terra True Color (daily RGB photo from space)
        folium.TileLayer(
            tiles=f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                  f"MODIS_Terra_CorrectedReflectance_TrueColor/default/"
                  f"{yesterday}/GoogleMapsCompatible_Level9/{{z}}/{{y}}/{{x}}.jpg",
            attr=f"NASA GIBS MODIS ({yesterday})",
            name=f"📸 LIVE Daily Image ({yesterday})",
            overlay=False,
            control=True,
        ).add_to(m)

        # VIIRS SNPP True Color (newer satellite, ~375m res)
        folium.TileLayer(
            tiles=f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                  f"VIIRS_SNPP_CorrectedReflectance_TrueColor/default/"
                  f"{yesterday}/GoogleMapsCompatible_Level9/{{z}}/{{y}}/{{x}}.jpg",
            attr=f"NASA GIBS VIIRS ({yesterday})",
            name=f"📸 LIVE VIIRS ({yesterday})",
            overlay=False,
            control=True,
        ).add_to(m)

        # MODIS NDVI overlay (vegetation health — green = healthy, brown = stressed)
        folium.TileLayer(
            tiles="https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                  "MODIS_Terra_NDVI_8Day/default/2026-02-18/"
                  "GoogleMapsCompatible_Level9/{z}/{y}/{x}.png",
            attr="NASA MODIS NDVI",
            name="🌿 NDVI Vegetation (8-day)",
            overlay=True,
            opacity=0.6,
            control=True,
        ).add_to(m)

        # --- Plot registered farm fields (GREEN markers + boundary polygons) ---
        farm_group = folium.FeatureGroup(name="🌾 Registered Farms")
        boundary_group = folium.FeatureGroup(name="📐 Farm Boundaries")
        field_count = 0
        boundary_count = 0
        for field in fields:
            if field.lat and field.lon:
                farmer = farmers.get(field.farmer_id)
                farmer_name = farmer.full_name if farmer else "Unknown"
                farmer_type = "Modern 🖥️" if (farmer and farmer.is_modern) else "Traditional 🌿"
                area_text = f"<b>Area:</b> {field.area_hectares} ha<br>" if field.area_hectares else ""
                popup_html = f"""
                <div style="font-family:Arial; min-width:220px;">
                    <h4 style="color:#1B5E20; margin:0;">🌾 {field.field_name or 'Farm Field'}</h4>
                    <hr style="margin:4px 0;">
                    <b>Field ID:</b> {field.device_id}<br>
                    <b>Farmer:</b> {farmer_name}<br>
                    <b>Type:</b> {farmer_type}<br>
                    <b>GPS:</b> {field.lat:.4f}°N, {field.lon:.4f}°E<br>
                    <b>Altitude:</b> {field.altitude_m or 'N/A'} m<br>
                    {area_text}
                    <a href="http://127.0.0.1:8000/satellite/growth-monitor/{field.id}"
                       target="_blank" style="color:#E64A19;">
                        📡 View Satellite Data
                    </a>
                </div>
                """
                folium.Marker(
                    location=[field.lat, field.lon],
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"🌾 {field.field_name} — {farmer_name}",
                    icon=folium.Icon(color="green", icon="leaf", prefix="fa"),
                ).add_to(farm_group)
                field_count += 1

                # Draw boundary polygon if available
                has_boundary = all([
                    field.boundary_nw_lat, field.boundary_nw_lon,
                    field.boundary_ne_lat, field.boundary_ne_lon,
                    field.boundary_sw_lat, field.boundary_sw_lon,
                    field.boundary_se_lat, field.boundary_se_lon,
                ])
                if has_boundary:
                    coords = [
                        [field.boundary_nw_lat, field.boundary_nw_lon],
                        [field.boundary_ne_lat, field.boundary_ne_lon],
                        [field.boundary_se_lat, field.boundary_se_lon],
                        [field.boundary_sw_lat, field.boundary_sw_lon],
                    ]
                    folium.Polygon(
                        locations=coords,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"📐 {field.field_name or 'Field'} — {farmer_name} ({field.area_hectares or '?'} ha)",
                        color="#E64A19",
                        fill=True,
                        fillColor="#FF9800",
                        fillOpacity=0.3,
                        weight=2,
                    ).add_to(boundary_group)
                    boundary_count += 1

        farm_group.add_to(m)
        boundary_group.add_to(m)

        # --- Plot Ethiopian agricultural zones (color-coded by region) ---
        demo_group = folium.FeatureGroup(name="📍 Ethiopian Agri-Zones")
        region_colors = {
            "Oromia": "blue", "Amhara": "purple", "Tigray": "red",
            "South Ethiopia": "orange", "South West Ethiopia": "darkred",
            "Central Ethiopia": "lightgreen", "Sidama": "orange",
            "Afar": "cadetblue", "Benishangul-Gumuz": "darkgreen",
            "Gambela": "darkgreen", "Somali": "beige",
            "Harari": "pink", "Dire Dawa": "pink",
            "Oromia (Addis Ababa Belt)": "darkblue",
        }
        for loc in ETHIOPIA_FARMLANDS:
            popup_html = f"""
            <div style="font-family:Arial; min-width:220px;">
                <h4 style="color:#0D47A1; margin:0;">📍 {loc['name']}</h4>
                <hr style="margin:4px 0;">
                <b>Region:</b> {loc.get('region', 'N/A')}<br>
                <b>Zone:</b> {loc['zone']}<br>
                <b>Crops:</b> {loc['crop_type']}<br>
                <b>Altitude:</b> {loc['altitude']} m<br>
                <b>GPS:</b> {loc['lat']:.4f}°N, {loc['lon']:.4f}°E<br>
                <p style="color:#555; font-size:0.85em; margin-top:6px;">
                    {loc['description']}
                </p>
            </div>
            """
            marker_color = region_colors.get(loc.get('region', ''), 'blue')
            folium.Marker(
                location=[loc["lat"], loc["lon"]],
                popup=folium.Popup(popup_html, max_width=320),
                tooltip=f"📍 {loc['name']} — {loc.get('region', '')} — {loc['crop_type']}",
                icon=folium.Icon(color=marker_color, icon="map-marker", prefix="fa"),
            ).add_to(demo_group)
        demo_group.add_to(m)

        # Layer control
        folium.LayerControl(collapsed=False).add_to(m)

        # Render map
        st_folium(m, width=None, height=550, use_container_width=True)

        st.markdown(f"""
        <div class="info-box">
            <strong>Map Legend:</strong><br>
            🟢 <strong>Green markers</strong> — Registered farm fields ({field_count} fields)<br>
            � <strong>Orange polygons</strong> — Farm boundaries ({boundary_count} fields with boundaries)<br>
            �🔵🟣🔴🟠 <strong>Color-coded markers</strong> — {len(ETHIOPIA_FARMLANDS)} Ethiopian agricultural zones across all regions<br>
            🛰️ Use the layer toggle (top-right) to switch between Satellite, Hybrid, and Street views
        </div>
        """, unsafe_allow_html=True)

        # ── LIVE SATELLITE IMAGERY TOOLS ──
        st.markdown("---")
        st.markdown("### 📡 Live Satellite Imagery Tools")
        lcol1, lcol2, lcol3 = st.columns(3)
        with lcol1:
            st.markdown(
                "🌍 **NASA Worldview**\n\n"
                "- Daily satellite images\n"
                "- MODIS, VIIRS, Landsat\n"
                "- Free, no registration\n\n"
                "[→ Open NASA Worldview](https://worldview.earthdata.nasa.gov/?v=29.5,2.5,48.5,16.5&l=MODIS_Terra_CorrectedReflectance_TrueColor)"
            )
        with lcol2:
            st.markdown(
                "🛰️ **Sentinel Hub EO Browser**\n\n"
                "- Sentinel-2 (10m resolution!)\n"
                "- Updated every 5 days\n"
                "- Free account required\n\n"
                "[→ Open EO Browser](https://apps.sentinel-hub.com/eo-browser/?zoom=7&lat=9.0&lng=38.7)"
            )
        with lcol3:
            st.markdown(
                "📊 **NDVI Vegetation Health**\n\n"
                "- Toggle the 🌿 NDVI layer above\n"
                "- Green = healthy vegetation\n"
                "- Brown = stressed / bare soil\n"
                "- Updated every 8 days"
            )

        db.close()

    # ── TAB 2: CROP IMAGE DETECTION ──────────────────────
    with tab_detect:
        st.markdown("### 📷 AI Crop Health Detection")
        st.markdown("""
        <div class="info-box">
            <strong>Upload a photo</strong> of a crop field or plant, and our AI will analyze:<br>
            🌿 Vegetation health &nbsp;|&nbsp; ⚠️ Disease risk &nbsp;|&nbsp;
            🚰 Drought stress &nbsp;|&nbsp; 📊 Health score (0-100)
        </div>
        """, unsafe_allow_html=True)

        uploaded_files = st.file_uploader(
            "Upload crop/field photos — multiple angles recommended (JPG, PNG, WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            help="Take photos from different angles (top, side, close-up) for best results",
            accept_multiple_files=True,
        )

        if uploaded_files:
            all_det_results = []
            with st.spinner(f"🔍 Analyzing {len(uploaded_files)} image(s) with AI..."):
                for uf in uploaded_files:
                    img_bytes = uf.getvalue()
                    if len(img_bytes) < 100:
                        continue
                    res = analyze_crop_image(img_bytes)
                    all_det_results.append({"file": uf, "result": res})

            if not all_det_results:
                st.error("No valid images were uploaded.")
            else:
                n_det = len(all_det_results)

                # ── AGGREGATE SCORE ──
                avg_score = round(sum(r["result"]["health_score"] for r in all_det_results) / n_det, 1)
                avg_veg_d = round(sum(r["result"]["total_green_pct"] for r in all_det_results) / n_det, 1)
                avg_yellow_d = round(sum(r["result"]["yellow_stress_pct"] for r in all_det_results) / n_det, 1)
                avg_brown_d = round(sum(r["result"]["brown_dry_pct"] for r in all_det_results) / n_det, 1)
                risk_ord = {"high": 3, "moderate": 2, "low": 1}
                worst_dr = max(all_det_results, key=lambda r: risk_ord.get(r["result"].get("disease_risk", "low"), 0))["result"]["disease_risk"]
                worst_drt = max(all_det_results, key=lambda r: risk_ord.get(r["result"].get("drought_risk", "low"), 0))["result"]["drought_risk"]

                if avg_score >= 80: det_color = "#2E7D32"
                elif avg_score >= 65: det_color = "#558B2F"
                elif avg_score >= 50: det_color = "#F57F17"
                elif avg_score >= 35: det_color = "#E65100"
                else: det_color = "#C62828"

                if n_det > 1:
                    st.markdown(f"""
                    <div class="info-box">
                        <strong>📊 Combined analysis from {n_det} photos</strong> — Multiple angles give more reliable results.
                    </div>
                    """, unsafe_allow_html=True)

                # Image gallery + main score
                if n_det == 1:
                    col_img, col_result = st.columns([1, 1])
                    with col_img:
                        st.markdown("#### 📸 Uploaded Image")
                        st.image(all_det_results[0]["file"], use_container_width=True)
                    with col_result:
                        st.markdown("#### 🧠 AI Analysis Results")
                        result = all_det_results[0]["result"]
                        st.markdown(f"""
                        <div style="text-align:center; padding:1.5rem; background:white;
                                    border-radius:16px; box-shadow:0 4px 20px rgba(0,0,0,0.1);
                                    border-top:5px solid {det_color};">
                            <div style="font-size:3.5rem; font-weight:800; color:{det_color};">
                                {result['health_score']}/100
                            </div>
                            <div style="font-size:1.4rem; font-weight:700; color:{det_color};">
                                Grade {result['health_grade']} — {result['health_grade_label']}
                            </div>
                            <div style="color:#666; margin-top:0.3rem;">
                                {result['dominant_category']}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    # Show aggregate score
                    st.markdown(f"""
                    <div style="text-align:center; padding:1.5rem; background:white;
                                border-radius:16px; box-shadow:0 4px 20px rgba(0,0,0,0.1);
                                border-top:5px solid {det_color};">
                        <div style="font-size:3.5rem; font-weight:800; color:{det_color};">
                            {avg_score}/100
                        </div>
                        <div style="font-size:1.2rem; font-weight:600; color:{det_color};">
                            Combined Health Score from {n_det} photos
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Per-image gallery
                    st.markdown(f"#### 📸 Uploaded Photos ({n_det})")
                    g_cols = st.columns(min(n_det, 4))
                    for gi, item in enumerate(all_det_results):
                        with g_cols[gi % min(n_det, 4)]:
                            st.image(item["file"], caption=f"Photo {gi + 1}", use_container_width=True)
                            sc_d = item["result"]["health_score"]
                            gr_d = item["result"]["health_grade"]
                            st.markdown(f"**{sc_d}/100** (Grade {gr_d})")

                st.markdown("<br>", unsafe_allow_html=True)

                # Detailed metrics (use aggregate)
                result = all_det_results[0]["result"]
                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:#2E7D32;">{avg_veg_d}%</h3>
                        <p>🌿 {"Avg " if n_det > 1 else ""}Vegetation Cover</p>
                    </div>""", unsafe_allow_html=True)
                with m2:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:#F9A825;">{avg_yellow_d}%</h3>
                        <p>⚠️ {"Avg " if n_det > 1 else ""}Yellow / Stress</p>
                    </div>""", unsafe_allow_html=True)
                with m3:
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:#795548;">{avg_brown_d}%</h3>
                        <p>🏜️ {"Avg " if n_det > 1 else ""}Dry / Soil</p>
                    </div>""", unsafe_allow_html=True)
                with m4:
                    risk_color = {"low": "#2E7D32", "moderate": "#F57F17", "high": "#C62828"}
                    st.markdown(f"""
                    <div class="metric-card">
                        <h3 style="color:{risk_color.get(worst_dr, '#666')};">
                            {worst_dr.upper()}
                        </h3>
                        <p>🦠 {"Worst " if n_det > 1 else ""}Disease Risk</p>
                    </div>""", unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)

                # Risk assessment
                dc1, dc2 = st.columns(2)
                with dc1:
                    st.markdown("#### 🦠 Disease Assessment")
                    dr_emoji = {"low": "✅", "moderate": "⚠️", "high": "🔴"}
                    st.markdown(f"""
                    <div class="rec-card">
                        <strong>Risk Level:</strong> {dr_emoji.get(worst_dr, '')} {worst_dr.upper()}<br>
                        <p style="margin-top:0.5rem;">{result['disease_description']}</p>
                    </div>
                    """, unsafe_allow_html=True)

                with dc2:
                    st.markdown("#### 🚰 Drought Assessment")
                    drt_emoji = {"low": "✅", "moderate": "⚠️", "high": "🔴"}
                    st.markdown(f"""
                    <div class="rec-card">
                        <strong>Risk Level:</strong> {drt_emoji.get(worst_drt, '')} {worst_drt.upper()}<br>
                        <p style="margin-top:0.5rem;">{result['drought_description']}</p>
                    </div>
                    """, unsafe_allow_html=True)

                # Recommendations
                st.markdown("#### 💡 AI Recommendations")
                for rec in result["recommendations"]:
                    st.markdown(f"- {rec}")

                # Color distribution chart (from first image)
                st.markdown("#### 🎨 Image Color Analysis")
                dist = result["color_distribution"]
                filtered = {k: v for k, v in dist.items() if v > 1.0}
                if filtered:
                    labels = {
                        "healthy_green": "🌿 Healthy Green",
                        "dark_green": "🌲 Dark Green",
                        "moderate_green": "🌱 Moderate Green",
                        "yellow_stress": "⚠️ Yellow/Stress",
                        "brown_dry": "🏜️ Brown/Dry",
                        "bare_soil": "🟤 Bare Soil",
                        "water_or_sky": "💧 Water/Sky",
                        "gray_neutral": "⬜ Neutral",
                        "shadow": "⬛ Shadow",
                        "sky_or_bright": "☀️ Bright",
                        "other": "❓ Other",
                    }
                    colors_map = {
                        "healthy_green": "#2E7D32",
                        "dark_green": "#1B5E20",
                        "moderate_green": "#66BB6A",
                        "yellow_stress": "#F9A825",
                        "brown_dry": "#795548",
                        "bare_soil": "#A1887F",
                        "water_or_sky": "#42A5F5",
                        "gray_neutral": "#9E9E9E",
                        "shadow": "#424242",
                        "sky_or_bright": "#FFF176",
                        "other": "#BDBDBD",
                    }
                    chart_data = pd.DataFrame([{
                        "Category": labels.get(k, k),
                        "Percentage": v,
                        "Color": colors_map.get(k, "#999"),
                    } for k, v in sorted(filtered.items(), key=lambda x: -x[1])])

                    fig = px.bar(
                        chart_data, x="Category", y="Percentage",
                        color="Category",
                        color_discrete_map={labels.get(k, k): colors_map.get(k, "#999") for k in filtered},
                    )
                    fig.update_layout(
                        height=350, margin=dict(t=20, b=20),
                        showlegend=False, yaxis_title="Coverage %",
                    )
                    st.plotly_chart(fig, use_container_width=True)

                st.caption(
                    f"Based on {n_det} image(s) | "
                    f"Vegetation Index: {result['vegetation_score']}/100 | "
                    f"Pixels analyzed: {result['pixels_analyzed']:,}"
                )

    # ── TAB 3: ETHIOPIA FARM LOCATIONS ────────────────────
    with tab_demo:
        st.markdown("### 🇪🇹 Ethiopia — Agricultural Zones Map")
        st.markdown(f"""
        <div class="info-box">
            <strong>{len(ETHIOPIA_FARMLANDS)} key farmland locations</strong> across
            all Ethiopian regions — Oromia, Amhara, Tigray, South Ethiopia,
            South West Ethiopia, Central Ethiopia, Sidama, Afar,
            Benishangul-Gumuz, Gambela, Somali, Harari, Dire Dawa, and Addis Ababa belt.
        </div>
        """, unsafe_allow_html=True)

        # Filter by region
        all_regions = sorted(set(loc.get('region', 'Unknown') for loc in ETHIOPIA_FARMLANDS))
        selected_region = st.selectbox(
            "🏛️ Filter by Region",
            ["All Regions"] + all_regions,
        )
        filtered_locs = (
            ETHIOPIA_FARMLANDS if selected_region == "All Regions"
            else [loc for loc in ETHIOPIA_FARMLANDS if loc.get('region') == selected_region]
        )

        st.metric("Locations Shown", len(filtered_locs))

        # Region color palette
        region_card_colors = {
            "Oromia": "#388E3C", "Amhara": "#7B1FA2", "Tigray": "#C62828",
            "South Ethiopia": "#E65100", "South West Ethiopia": "#BF360C",
            "Central Ethiopia": "#33691E", "Sidama": "#EF6C00",
            "Afar": "#00838F", "Benishangul-Gumuz": "#2E7D32",
            "Gambela": "#1B5E20", "Somali": "#4E342E",
            "Harari": "#AD1457", "Dire Dawa": "#C2185B",
            "Oromia (Addis Ababa Belt)": "#1565C0",
        }

        # Interactive cards for each location
        for i in range(0, len(filtered_locs), 3):
            cols = st.columns(3)
            for j, col in enumerate(cols):
                if i + j < len(filtered_locs):
                    loc = filtered_locs[i + j]
                    border_color = region_card_colors.get(loc.get('region', ''), '#388E3C')
                    with col:
                        st.markdown(f"""
                        <div style="background:white; border-radius:14px; padding:1.2rem;
                                    box-shadow:0 3px 15px rgba(0,0,0,0.08);
                                    border-top:4px solid {border_color}; margin-bottom:1rem;">
                            <h4 style="margin:0 0 0.3rem 0; color:{border_color};">
                                📍 {loc['name']}
                            </h4>
                            <div style="font-size:0.8rem; color:white; background:{border_color};
                                        display:inline-block; padding:2px 8px; border-radius:10px;
                                        margin-bottom:0.3rem;">
                                {loc.get('region', 'N/A')}
                            </div>
                            <div style="font-size:0.85rem; color:#666;">
                                <strong>Zone:</strong> {loc['zone']}<br>
                                <strong>Crops:</strong> {loc['crop_type']}<br>
                                <strong>Altitude:</strong> {loc['altitude']} m<br>
                                <strong>GPS:</strong> {loc['lat']:.4f}°N, {loc['lon']:.4f}°E
                            </div>
                            <p style="font-size:0.82rem; color:#888; margin-top:0.5rem; margin-bottom:0;">
                                {loc['description']}
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

        # Summary stats
        st.markdown("---")
        st.markdown("#### 📊 Country-Wide Summary")
        zone_df = pd.DataFrame(ETHIOPIA_FARMLANDS)

        # Region distribution pie
        sc1, sc2 = st.columns(2)
        with sc1:
            fig = px.scatter_mapbox(
                zone_df, lat="lat", lon="lon",
                hover_name="name",
                hover_data=["region", "zone", "crop_type", "altitude"],
                color="region",
                size=[12] * len(zone_df),
                mapbox_style="open-street-map",
                zoom=5, center={"lat": 9.0, "lon": 38.7},
            )
            fig.update_layout(height=450, margin=dict(t=10, b=10, l=10, r=10))
            st.plotly_chart(fig, use_container_width=True)

        with sc2:
            region_counts = zone_df['region'].value_counts().reset_index()
            region_counts.columns = ['Region', 'Locations']
            fig = px.bar(
                region_counts, x='Region', y='Locations',
                color='Region',
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig.update_layout(height=450, margin=dict(t=20, b=20), showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # Altitude bar chart
        st.markdown("#### 🏔️ Altitude Profile Across Ethiopia")
        fig = px.bar(
            zone_df.sort_values('altitude', ascending=False),
            x="name", y="altitude", color="region",
            color_discrete_sequence=px.colors.qualitative.Set2,
            labels={"name": "Location", "altitude": "Altitude (m)"},
        )
        fig.update_layout(
            height=400, margin=dict(t=20, b=20),
            xaxis_tickangle=-45,
        )
        st.plotly_chart(fig, use_container_width=True)


# =====================================================================
#               👨‍🌾 FARMER MANAGEMENT
# =====================================================================

elif page == "👨‍🌾 Farmer Management":
    st.markdown(
        '<div class="main-header">'
        '<h1>👨‍🌾 Farmer Management</h1>'
        '<p>Register, search and manage farmers by name, ID, location</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    # Pick up filter from home dashboard card click
    incoming_filter = st.session_state.pop("farmer_filter", "All")

    tab_all, tab_reg, tab_del = st.tabs(["📋 All Farmers", "➕ Register Farmer", "🗑️ Delete Farmer"])

    # ---- All Farmers (with search & filter) ----
    with tab_all:
        st.markdown("### 📋 All Farmers")

        # Inline search & filter bar
        sf1, sf2, sf3, sf4 = st.columns([2, 2, 2, 1.5])
        with sf1:
            search_name = st.text_input("🔍 Search by Name", placeholder="Type name...", key="af_name")
        with sf2:
            search_uid = st.text_input("🔍 Search by TeraSync ID", placeholder="e.g. TF-A1B2C3", key="af_uid")
        with sf3:
            search_region = st.selectbox("🌍 Filter by Region", [
                "All", "Oromia", "Amhara", "Tigray", "South Ethiopia",
                "South West Ethiopia", "Central Ethiopia", "Sidama",
                "Somali", "Afar", "Addis Ababa",
            ], key="af_region")
        with sf4:
            type_options = ["All", "Modern", "Traditional"]
            type_default = type_options.index(incoming_filter) if incoming_filter in type_options else 0
            search_type = st.selectbox("👤 Farmer Type", type_options, index=type_default, key="af_type")

        # Build query with all filters
        q = db.query(Farmer)
        if search_name:
            q = q.filter(Farmer.full_name.ilike(f"%{search_name}%"))
        if search_uid:
            q = q.filter(Farmer.farmer_uid == search_uid.strip().upper())
        if search_region != "All":
            q = q.filter(Farmer.region == search_region)
        if search_type == "Modern":
            q = q.filter(Farmer.is_modern == True)
        elif search_type == "Traditional":
            q = q.filter(Farmer.is_modern == False)

        results = q.order_by(Farmer.registered_at.desc()).all()

        if results:
            st.markdown(f"**Showing {len(results)} farmer(s)**")

            df = pd.DataFrame([{
                "UID": f.farmer_uid,
                "Name": f.full_name,
                "Phone": f.phone,
                "Kebele": f.kebele,
                "Woreda": f.woreda or "",
                "Region": f.region or "",
                "Type": "🖥️ Modern" if f.is_modern else "🌿 Traditional",
                "Language": f.language or "N/A",
                "Registered": f.registered_at,
            } for f in results])
            st.dataframe(df, use_container_width=True, hide_index=True)

            # Expandable detail cards per farmer
            with st.expander("👤 Expand individual farmer details", expanded=False):
                for f in results:
                    with st.expander(f"👤 {f.full_name}  —  {f.farmer_uid}  |  {f.kebele}, {f.region or ''}"):
                        fc1, fc2 = st.columns(2)
                        with fc1:
                            st.write(f"**ID:** {f.farmer_uid}")
                            st.write(f"**Phone:** {f.phone}")
                            st.write(f"**Type:** {'🟢 Modern' if f.is_modern else '🟡 Traditional'}")
                            st.write(f"**Language:** {f.language or 'N/A'}")
                        with fc2:
                            st.write(f"**Kebele:** {f.kebele}")
                            st.write(f"**Woreda:** {f.woreda or 'N/A'}")
                            st.write(f"**Zone:** {f.zone or 'N/A'}")
                            st.write(f"**Region:** {f.region or 'N/A'}")

            # Location summary chart
            with st.expander("📍 Farmers by Location", expanded=False):
                loc_df = df.groupby("Region").size().reset_index(name="Count")
                fig = px.bar(
                    loc_df, x="Region", y="Count",
                    color="Count",
                    color_continuous_scale="Greens",
                )
                fig.update_layout(margin=dict(t=20, b=20), height=300)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No farmers match your search criteria.")

    # ---- Register ----
    with tab_reg:
        st.markdown("### Register New Farmer")
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full Name *", placeholder="e.g. Abebe Bekele")
            phone = st.text_input("Phone Number *", placeholder="e.g. +251911234567")
            kebele = st.text_input("Kebele (Village) *", placeholder="e.g. Debre Birhan 01")
            woreda = st.text_input("Woreda (District)", placeholder="e.g. Debre Birhan")
        with col2:
            zone = st.text_input("Zone", placeholder="e.g. North Shewa")
            region = st.selectbox("Region", [
                "", "Oromia", "Amhara", "Tigray", "South Ethiopia",
                "South West Ethiopia", "Central Ethiopia", "Sidama",
                "Somali", "Afar", "Benishangul-Gumuz",
                "Gambela", "Harari", "Dire Dawa", "Addis Ababa",
            ])
            is_modern = st.checkbox("Modern Farmer (uses web dashboard)")
            language = st.selectbox("🌍 Preferred Language", ["Amharic", "Afan Oromo", "Tigrigna", "English"])

        if st.button("✅ Register Farmer", type="primary", use_container_width=True):
            if not full_name or not phone or not kebele:
                st.error("Please fill in all required fields (Name, Phone, Kebele)")
            else:
                existing = db.query(Farmer).filter(Farmer.phone == phone).first()
                if existing:
                    st.error(f"Phone {phone} already registered to {existing.full_name} ({existing.farmer_uid})")
                else:
                    farmer = Farmer(
                        full_name=full_name,
                        phone=phone,
                        kebele=kebele,
                        woreda=woreda or None,
                        zone=zone or None,
                        region=region or None,
                        is_modern=is_modern,
                        language=language,
                    )
                    db.add(farmer)
                    db.commit()
                    db.refresh(farmer)
                    st.success(f"🎉 Farmer registered successfully!")
                    st.markdown(
                        f'<div class="info-box">'
                        f'<strong>TeraSync ID:</strong> {farmer.farmer_uid}<br>'
                        f'<strong>Name:</strong> {farmer.full_name}<br>'
                        f'<strong>Location:</strong> {farmer.kebele}, {farmer.woreda or ""}, {farmer.region or ""}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    # ---- Delete Farmer ----
    with tab_del:
        st.markdown("### 🗑️ Delete a Farmer")
        st.markdown("""
        <div class="info-box" style="border-left: 4px solid #C62828;">
            <strong>⚠️ Warning:</strong> Deleting a farmer will permanently remove their record.
            Related fields, plantings, sensor readings, and crop images may also be affected.
            This action <strong>cannot be undone</strong>.
        </div>
        """, unsafe_allow_html=True)

        del_farmers = db.query(Farmer).order_by(Farmer.full_name).all()
        if del_farmers:
            del_options = {f"{f.full_name} — {f.farmer_uid} ({f.phone})": f for f in del_farmers}
            del_selected = st.selectbox(
                "Select farmer to delete",
                [""] + list(del_options.keys()),
                key="del_farmer_select",
            )

            if del_selected and del_selected in del_options:
                farmer_to_del = del_options[del_selected]

                # Show farmer details before deletion
                dc1, dc2 = st.columns(2)
                with dc1:
                    st.markdown(f"""
                    <div class="metric-card" style="border-top: 3px solid #C62828;">
                        <h3>👤 {farmer_to_del.full_name}</h3>
                        <p>ID: {farmer_to_del.farmer_uid}</p>
                    </div>""", unsafe_allow_html=True)
                with dc2:
                    st.markdown(f"""
                    <div class="metric-card" style="border-top: 3px solid #C62828;">
                        <h3>📍 {farmer_to_del.kebele}</h3>
                        <p>{farmer_to_del.woreda or '—'}, {farmer_to_del.region or '—'}</p>
                    </div>""", unsafe_allow_html=True)

                # Count related data
                field_count = db.query(Field).filter(Field.farmer_id == farmer_to_del.id).count()
                planting_count = db.query(FarmerPlanting).filter(FarmerPlanting.farmer_id == farmer_to_del.id).count()
                image_count = db.query(CropImage).filter(CropImage.farmer_id == farmer_to_del.id).count()

                if field_count or planting_count or image_count:
                    st.markdown(f"""
                    <div class="info-box" style="border-left: 4px solid #F57F17;">
                        <strong>📦 Related data that will be affected:</strong><br>
                        🌾 {field_count} field(s) &nbsp;|&nbsp;
                        🌱 {planting_count} planting(s) &nbsp;|&nbsp;
                        📸 {image_count} crop image(s)
                    </div>
                    """, unsafe_allow_html=True)

                # Confirmation
                confirm_name = st.text_input(
                    f"Type **{farmer_to_del.full_name}** to confirm deletion",
                    placeholder=farmer_to_del.full_name,
                    key="del_confirm_name",
                )

                col_del, col_cancel = st.columns(2)
                with col_del:
                    if st.button("🗑️ Permanently Delete Farmer", type="primary", use_container_width=True):
                        if confirm_name.strip() == farmer_to_del.full_name.strip():
                            try:
                                # Delete related records first
                                fields = db.query(Field).filter(Field.farmer_id == farmer_to_del.id).all()
                                for field in fields:
                                    db.query(SensorReading).filter(SensorReading.field_id == field.id).delete()
                                db.query(Field).filter(Field.farmer_id == farmer_to_del.id).delete()
                                db.query(FarmerPlanting).filter(FarmerPlanting.farmer_id == farmer_to_del.id).delete()
                                db.query(CropImage).filter(CropImage.farmer_id == farmer_to_del.id).delete()
                                db.delete(farmer_to_del)
                                db.commit()
                                st.success(f"✅ Farmer **{farmer_to_del.full_name}** ({farmer_to_del.farmer_uid}) has been permanently deleted.")
                                st.rerun()
                            except Exception as e:
                                db.rollback()
                                st.error(f"❌ Error deleting farmer: {e}")
                        else:
                            st.error(f"❌ Name does not match. Type exactly: **{farmer_to_del.full_name}**")
                with col_cancel:
                    st.button("Cancel", use_container_width=True, disabled=True)
        else:
            st.info("No farmers in the system to delete.")

    db.close()


# =====================================================================
#              � CROP GROWTH TRACKER (AI Image Analysis per Farmer)
# =====================================================================

elif page == "📸 Crop Growth Tracker":
    st.markdown(
        '<div class="main-header">'
        '<h1>📸 Crop Growth Tracker</h1>'
        '<p>Upload crop photos per farmer • AI detects growth stage • Track progress over time</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    tab_upload, tab_timeline, tab_compare = st.tabs([
        "📤 Upload & Analyze",
        "📈 Growth Timeline",
        "🔬 Stage Knowledge Base",
    ])

    # ════════════════ TAB 1: UPLOAD & ANALYZE ════════════════
    with tab_upload:
        st.markdown("### 📤 Upload Crop Photo for a Farmer")
        st.markdown("""
        <div class="info-box">
            <strong>How it works:</strong><br>
            1️⃣ Select a farmer (the AI knows what crop they planted)<br>
            2️⃣ Upload a photo of their crop field<br>
            3️⃣ AI analyzes → detects growth stage → compares with expected stage<br>
            4️⃣ Get specific advice for this crop at this stage
        </div>
        """, unsafe_allow_html=True)

        farmers = db.query(Farmer).all()
        if not farmers:
            st.warning("No farmers registered yet. Go to Farmer Management first.")
        else:
            # Select farmer
            farmer_opts = {}
            for f in farmers:
                # Show active planting info if available
                active = db.query(FarmerPlanting).filter(
                    FarmerPlanting.farmer_id == f.id,
                    FarmerPlanting.is_active == True,
                ).order_by(FarmerPlanting.planting_date.desc()).first()
                crop_info = f" — 🌱 {active.crop} (planted {active.planting_date.strftime('%Y-%m-%d')})" if active else " — ⚠️ No active planting"
                farmer_opts[f"{f.full_name} ({f.farmer_uid}){crop_info}"] = f
            sel_farmer_label = st.selectbox("👨‍🌾 Select Farmer", list(farmer_opts.keys()))
            sel_farmer = farmer_opts[sel_farmer_label]

            # Show farmer's active plantings
            active_plantings = db.query(FarmerPlanting).filter(
                FarmerPlanting.farmer_id == sel_farmer.id,
                FarmerPlanting.is_active == True,
            ).all()

            if active_plantings:
                st.markdown("**Active Plantings:**")
                for ap in active_plantings:
                    pdate = ap.planting_date.date() if hasattr(ap.planting_date, 'date') else ap.planting_date
                    days = (date.today() - pdate).days
                    st.markdown(f"- 🌱 **{ap.crop}** — planted {pdate} ({days} days ago)")
            else:
                st.warning("⚠️ This farmer has no active planting recorded. Please register a planting first in 'Growth Stage Tracker'.")

            # Select planting if multiple
            planting_id_sel = None
            if len(active_plantings) > 1:
                p_opts = {f"{p.crop} (planted {p.planting_date.strftime('%Y-%m-%d')})": p.id for p in active_plantings}
                sel_p = st.selectbox("Select which planting to track", list(p_opts.keys()))
                planting_id_sel = p_opts[sel_p]
            elif len(active_plantings) == 1:
                planting_id_sel = active_plantings[0].id

            # Upload images
            uploaded_files = st.file_uploader(
                "📷 Upload crop photos — multiple angles recommended (JPG, PNG, WEBP)",
                type=["jpg", "jpeg", "png", "webp"],
                help="Take photos from different angles (top, side, close-up) for best AI analysis",
                key="crop_growth_upload",
                accept_multiple_files=True,
            )

            if uploaded_files and st.button("🧠 Analyze with AI", type="primary", use_container_width=True):
                # Find the planting
                planting = None
                if planting_id_sel:
                    planting = db.query(FarmerPlanting).filter(FarmerPlanting.id == planting_id_sel).first()
                elif active_plantings:
                    planting = active_plantings[0]

                crop_name = planting.crop if planting else None
                days_since = None
                if planting:
                    pdate = planting.planting_date.date() if hasattr(planting.planting_date, 'date') else planting.planting_date
                    days_since = (date.today() - pdate).days

                import base64 as b64
                all_results = []
                all_bytes = []

                with st.spinner(f"🔬 AI is analyzing {len(uploaded_files)} image(s) from different angles..."):
                    for ufile in uploaded_files:
                        image_bytes = ufile.getvalue()
                        if len(image_bytes) < 100:
                            continue

                        if crop_name and days_since is not None and days_since >= 0:
                            result = analyze_crop_growth(image_bytes, crop_name, days_since)
                        else:
                            result = analyze_crop_image(image_bytes)

                        # Save to database
                        img_record = CropImage(
                            farmer_id=sel_farmer.id,
                            field_id=None,
                            planting_id=planting.id if planting else None,
                            image_filename=ufile.name or "upload.jpg",
                            image_data=b64.b64encode(image_bytes).decode("utf-8"),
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
                        all_bytes.append(image_bytes)

                if not all_results:
                    st.error("No valid images were uploaded.")
                else:
                    n = len(all_results)
                    st.success(f"✅ {n} image(s) analyzed and saved!")

                    # ── AGGREGATE SUMMARY ──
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
                    if avg_health >= 80: agg_grade, agg_color = "A", "#2E7D32"
                    elif avg_health >= 65: agg_grade, agg_color = "B", "#558B2F"
                    elif avg_health >= 50: agg_grade, agg_color = "C", "#F57F17"
                    elif avg_health >= 35: agg_grade, agg_color = "D", "#E65100"
                    else: agg_grade, agg_color = "F", "#C62828"

                    st.markdown(f"""
                    <div style="text-align:center; padding:1.5rem; background:white;
                                border-radius:16px; box-shadow:0 4px 20px rgba(0,0,0,0.1);
                                border-top:5px solid {agg_color};">
                        <div style="font-size:3rem; font-weight:800; color:{agg_color};">
                            {avg_health}/100
                        </div>
                        <div style="font-size:1.2rem; font-weight:700; color:{agg_color};">
                            {"Combined" if n > 1 else ""} Grade {agg_grade}
                        </div>
                        <div style="color:#666; margin-top:0.3rem; font-size:0.9rem;">
                            Based on {n} photo{"s" if n > 1 else ""} from {"different angles" if n > 1 else "1 angle"}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Stage match info
                    if crop_name:
                        st.markdown("---")
                        # Use most common stage match across images
                        from collections import Counter as _Counter
                        stage_matches = [r["result"].get("stage_match", "unknown") for r in all_results]
                        consensus = _Counter([s for s in stage_matches if s != "unknown"]).most_common(1)
                        stage_match = consensus[0][0] if consensus else "unknown"
                        match_icons = {"on_track": "✅", "behind": "⚠️", "ahead": "🚀", "unknown": "❓"}
                        match_colors = {"on_track": "#2E7D32", "behind": "#E65100", "ahead": "#1565C0", "unknown": "#666"}

                        sm1, sm2, sm3, sm4 = st.columns(4)
                        with sm1:
                            st.markdown(f"""
                            <div class="metric-card">
                                <h3>🌱 {crop_name}</h3>
                                <p>Crop Type</p>
                            </div>""", unsafe_allow_html=True)
                        with sm2:
                            st.markdown(f"""
                            <div class="metric-card">
                                <h3>📅 Day {days_since}</h3>
                                <p>Since Planting</p>
                            </div>""", unsafe_allow_html=True)
                        with sm3:
                            exp_stage = all_results[0]["result"].get("expected_stage", "N/A")
                            st.markdown(f"""
                            <div class="metric-card">
                                <h3>{exp_stage}</h3>
                                <p>📋 Expected Stage</p>
                            </div>""", unsafe_allow_html=True)
                        with sm4:
                            det_stage = all_results[0]["result"].get("detected_stage", "N/A")
                            st.markdown(f"""
                            <div class="metric-card">
                                <h3 style="color:{match_colors.get(stage_match, '#666')};">
                                    {match_icons.get(stage_match, '?')} {det_stage}
                                </h3>
                                <p>🧠 AI Detected Stage</p>
                            </div>""", unsafe_allow_html=True)

                        # Growth assessment
                        assessment = all_results[0]["result"].get("growth_assessment", "")
                        if assessment:
                            st.markdown(f"""
                            <div class="rec-card" style="border-left: 4px solid {match_colors.get(stage_match, '#666')};">
                                <strong>{match_icons.get(stage_match, '')} Growth Assessment:</strong><br>
                                {assessment}
                            </div>
                            """, unsafe_allow_html=True)

                        progress = all_results[0]["result"].get("progress_pct", 0)
                        if progress:
                            st.progress(min(progress / 100, 1.0), text=f"Growth Progress: {progress}%")

                        cues = all_results[0]["result"].get("visual_cues_expected")
                        if cues:
                            st.markdown(f"**👁️ What to look for at this stage:** {cues}")

                    # Aggregate metrics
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
                            <p>🏜️ {"Avg " if n > 1 else ""}Dry/Soil</p>
                        </div>""", unsafe_allow_html=True)
                    with m4:
                        risk_c = {"low": "#2E7D32", "moderate": "#F57F17", "high": "#C62828"}
                        st.markdown(f"""
                        <div class="metric-card">
                            <h3 style="color:{risk_c.get(worst_disease, '#666')};">{worst_disease.upper()}</h3>
                            <p>🦠 {"Worst " if n > 1 else ""}Disease Risk</p>
                        </div>""", unsafe_allow_html=True)

                    # AI Advice
                    advice_list = all_results[0]["result"].get("stage_advice") or all_results[0]["result"].get("recommendations", [])
                    if advice_list:
                        st.markdown("#### 💡 AI Crop Advice")
                        for adv in advice_list:
                            st.markdown(f"- {adv}")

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

    # ════════════════ TAB 2: GROWTH TIMELINE ════════════════
    with tab_timeline:
        st.markdown("### 📈 Crop Growth Timeline by Farmer")
        st.markdown("""
        <div class="info-box">
            View all crop photos uploaded for a farmer over time — track how the crop is progressing
            with health scores, growth stages, and AI assessments.
        </div>
        """, unsafe_allow_html=True)

        farmers = db.query(Farmer).all()
        if not farmers:
            st.warning("No farmers registered.")
        else:
            farmer_opts_tl = {f"{f.full_name} ({f.farmer_uid})": f for f in farmers}
            sel_f_tl = st.selectbox("Select Farmer", list(farmer_opts_tl.keys()), key="tl_farmer")
            farmer_tl = farmer_opts_tl[sel_f_tl]

            images = (
                db.query(CropImage)
                .filter(CropImage.farmer_id == farmer_tl.id)
                .order_by(CropImage.uploaded_at.desc())
                .all()
            )

            if not images:
                st.info(f"No crop images uploaded yet for {farmer_tl.full_name}. Use the 'Upload & Analyze' tab to add photos.")
            else:
                st.markdown(f"#### 📊 {len(images)} images for **{farmer_tl.full_name}**")

                # Health score trend chart
                if len(images) >= 2:
                    chart_data = pd.DataFrame([{
                        "Date": img.uploaded_at.strftime("%Y-%m-%d") if img.uploaded_at else "?",
                        "Day": img.days_since_planting or 0,
                        "Health Score": img.health_score or 0,
                        "Vegetation %": img.vegetation_pct or 0,
                        "Stage": img.detected_stage or "?",
                    } for img in reversed(images)])

                    fig = px.line(
                        chart_data, x="Day", y=["Health Score", "Vegetation %"],
                        title="📈 Crop Health Over Time",
                        markers=True,
                    )
                    fig.update_layout(height=350, yaxis_title="Score / %", xaxis_title="Days Since Planting")
                    st.plotly_chart(fig, use_container_width=True)

                # Image timeline cards
                for img in images:
                    import base64 as b64_mod
                    match_icons = {"on_track": "✅", "behind": "⚠️", "ahead": "🚀", "unknown": "❓"}
                    match_colors = {"on_track": "#2E7D32", "behind": "#E65100", "ahead": "#1565C0", "unknown": "#666"}
                    sm = img.stage_match or "unknown"

                    date_str = img.uploaded_at.strftime("%Y-%m-%d %H:%M") if img.uploaded_at else "Unknown"
                    exp_label = f"📅 {date_str} — Day {img.days_since_planting or '?'} | {img.expected_crop or '?'} | Score {img.health_score or 0}/100 ({match_icons.get(sm, '?')} {sm.replace('_', ' ').title()})"
                    with st.expander(exp_label, expanded=False):
                        tc1, tc2 = st.columns([1, 2])
                        with tc1:
                            # Decode and show thumbnail
                            if img.image_data:
                                try:
                                    decoded = b64_mod.b64decode(img.image_data)
                                    st.image(decoded, use_container_width=True)
                                except Exception:
                                    st.markdown("📷 *Image unavailable*")
                        with tc2:
                            st.markdown(f"""
                            **📅 {date_str}** — Day {img.days_since_planting or '?'}
                            | 🌱 {img.expected_crop or '?'}

                            | Metric | Value |
                            |--------|-------|
                            | Health Score | **{img.health_score or 0}/100** (Grade {img.health_grade or '?'}) |
                            | Expected Stage | {img.expected_stage or 'N/A'} |
                            | Detected Stage | {match_icons.get(sm, '?')} {img.detected_stage or 'N/A'} |
                            | Status | **{sm.replace('_', ' ').title()}** |
                            | Disease Risk | {img.disease_risk or 'N/A'} |
                            | Vegetation | {img.vegetation_pct or 0}% |
                            """)
                            if img.ai_notes:
                                st.markdown(f"*{img.ai_notes}*")

    # ════════════════ TAB 3: STAGE KNOWLEDGE BASE ════════════════
    with tab_compare:
        st.markdown("### 🔬 Crop Growth Stage Knowledge Base")
        st.markdown("""
        <div class="info-box">
            Reference guide: what each crop looks like at every growth stage.
            The AI uses this knowledge to identify your crop's current stage from photos.
        </div>
        """, unsafe_allow_html=True)

        for crop_name, stages in CROP_STAGE_SIGNATURES.items():
            crop_emoji = {"Teff": "🌾", "Maize": "🌽", "Wheat": "🌾", "Haricot Beans": "🫘", "Sorghum": "🌿"}.get(crop_name, "🌱")
            with st.expander(f"{crop_emoji} {crop_name} — {len(stages)} stages ({stages[-1]['days_max']} days to maturity)", expanded=False):
                for s in stages:
                    g_range = f"{s['expected_green'][0]}-{s['expected_green'][1]}%"
                    b_range = f"{s['expected_brown'][0]}-{s['expected_brown'][1]}%"
                    st.markdown(f"""
                    **Stage {s['stage_order']}: {s['stage_name']}** (Day {s['days_min']}–{s['days_max']})

                    {s['description']}

                    - 👁️ Visual cues: *{s.get('visual_cues', 'N/A')}*
                    - 🌿 Expected green: {g_range} | 🏜️ Expected brown: {b_range}

                    ---
                    """)

    db.close()


# =====================================================================
#              🧠 AI RECOMMENDATIONS
# =====================================================================

elif page == "🧠 AI Recommendations":
    st.markdown(
        '<div class="main-header">'
        '<h1>🧠 AI Recommendations</h1>'
        '<p>View all crop & fertilizer recommendations generated by the AI engine</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    tab_view, tab_summary, tab_fertilizer = st.tabs(["📋 All Recommendations", "📊 Crop Analytics", "💊 Fertilizer Guide"])

    # ──── Tab 1: All Recommendations ────
    with tab_view:
        col1, col2, col3 = st.columns(3)
        with col1:
            farmers = db.query(Farmer).order_by(Farmer.full_name).all()
            farmer_opts = {"All Farmers": None}
            for f in farmers:
                farmer_opts[f"{f.full_name} ({f.farmer_uid})"] = f.id
            selected_farmer = st.selectbox("Filter by Farmer", list(farmer_opts.keys()))
        with col2:
            crop_filter = st.selectbox("Filter by Crop", ["All", "Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"])
        with col3:
            total_recs = db.query(Recommendation).count()
            st.metric("Total Recommendations", total_recs)

        q = db.query(Recommendation).order_by(Recommendation.created_at.desc())

        farmer_id = farmer_opts[selected_farmer]
        if farmer_id:
            q = q.join(SensorReading).join(Field).filter(Field.farmer_id == farmer_id)
        if crop_filter != "All":
            q = q.filter(Recommendation.crop == crop_filter)

        recs = q.limit(50).all()

        if recs:
            st.markdown(f"**Showing {len(recs)} recommendations**")

            for r in recs:
                crop_emoji = {"Teff": "🌾", "Maize": "🌽", "Wheat": "🌾", "Haricot Beans": "🫘", "Sorghum": "🌿"}.get(r.crop, "🌱")
                # Get farmer name for this recommendation
                farmer_name = "—"
                if r.reading and r.reading.field and r.reading.field.farmer:
                    farmer_name = r.reading.field.farmer.full_name

                date_label = r.created_at.strftime("%Y-%m-%d") if r.created_at else "—"
                with st.expander(f"{crop_emoji} {r.crop} — Rec #{r.id} | {farmer_name} | {date_label}", expanded=False):
                    st.markdown(
                        f'<div class="rec-card">'
                        f'<h4>{crop_emoji} {r.crop}  —  Rec #{r.id}  |  Farmer: {farmer_name}</h4>'
                        f'<table style="width:100%;"><tr>'
                        f'<td><strong>Urea:</strong> {r.urea_kg} kg/ha</td>'
                        f'<td><strong>DAP:</strong> {r.dap_kg} kg/ha</td>'
                        f'<td><strong>NPS:</strong> {r.nps_kg or 0} kg/ha</td>'
                        f'<td><strong>Lime:</strong> {r.lime_ton or 0} ton/ha</td>'
                        f'</tr></table>'
                        f'<p>📋 {r.message}</p>'
                        f'<p>🌱 <em>{r.planting_advice or "N/A"}</em></p>'
                        f'<p>💧 <em>{r.irrigation_advice or "N/A"}</em></p>'
                        f'<p>🌤️ <em>{r.weather_summary or "No weather data"}</em></p>'
                        f'<small style="color:#999;">Generated: {r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "—"}</small>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No recommendations found. Field agents need to collect soil data first!")

    # ──── Tab 2: Crop Analytics ────
    with tab_summary:
        all_recs = db.query(Recommendation).all()
        if all_recs:
            df_recs = pd.DataFrame([{
                "Crop": r.crop,
                "Urea (kg/ha)": r.urea_kg,
                "DAP (kg/ha)": r.dap_kg,
                "NPS (kg/ha)": r.nps_kg or 0,
                "Lime (ton/ha)": r.lime_ton or 0,
            } for r in all_recs])

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("#### 🌾 Crop Distribution")
                crop_counts = df_recs["Crop"].value_counts().reset_index()
                crop_counts.columns = ["Crop", "Count"]
                fig = px.pie(crop_counts, names="Crop", values="Count",
                             color_discrete_sequence=["#81C784", "#FFD54F", "#EF9A9A", "#90CAF9", "#CE93D8"],
                             hole=0.3)
                fig.update_layout(margin=dict(t=20, b=20), height=320)
                st.plotly_chart(fig, use_container_width=True)

            with col2:
                st.markdown("#### 💊 Average Fertilizer by Crop")
                avg = df_recs.groupby("Crop")[["Urea (kg/ha)", "DAP (kg/ha)", "NPS (kg/ha)"]].mean().round(1)
                fig = px.bar(avg.reset_index(), x="Crop",
                             y=["Urea (kg/ha)", "DAP (kg/ha)", "NPS (kg/ha)"],
                             barmode="group",
                             color_discrete_sequence=["#43A047", "#1E88E5", "#FB8C00"])
                fig.update_layout(margin=dict(t=20, b=20), height=320)
                st.plotly_chart(fig, use_container_width=True)

            # Recommendations over time
            st.markdown("#### 📈 Recommendations Over Time")
            time_data = pd.DataFrame([{
                "Date": r.created_at.date() if r.created_at else None,
                "Crop": r.crop,
            } for r in all_recs if r.created_at])
            if not time_data.empty:
                time_counts = time_data.groupby(["Date", "Crop"]).size().reset_index(name="Count")
                fig = px.line(time_counts, x="Date", y="Count", color="Crop",
                              color_discrete_sequence=["#43A047", "#FFD54F", "#E53935", "#1E88E5", "#CE93D8"])
                fig.update_layout(margin=dict(t=20, b=20), height=300)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No recommendations available yet.")

    # ──── Tab 3: Fertilizer Guide ────
    with tab_fertilizer:
        st.markdown("### 💊 Ethiopian Fertilizer Application Guide")
        st.markdown("""
        <div class="info-box">
        The AI recommends fertilizer amounts based on soil analysis, weather conditions, and crop type.
        Below is a reference guide for common Ethiopian crops.
        </div>
        """, unsafe_allow_html=True)

        fert_data = [
            {"Crop": "🌾 Teff", "Urea (kg/ha)": "50-100", "DAP (kg/ha)": "100-150", "NPS (kg/ha)": "100-150", "Lime": "If pH < 5.5", "Season": "Meher (Jun-Sep)"},
            {"Crop": "🌽 Maize", "Urea (kg/ha)": "100-200", "DAP (kg/ha)": "100-200", "NPS (kg/ha)": "100-150", "Lime": "If pH < 5.5", "Season": "Meher (Jun-Sep)"},
            {"Crop": "🌾 Wheat", "Urea (kg/ha)": "100-150", "DAP (kg/ha)": "100-150", "NPS (kg/ha)": "100-150", "Lime": "If pH < 5.5", "Season": "Meher (Jun-Sep)"},
            {"Crop": "🫘 Haricot Beans", "Urea (kg/ha)": "25-50", "DAP (kg/ha)": "50-100", "NPS (kg/ha)": "50-100", "Lime": "If pH < 5.5", "Season": "Belg/Meher"},
            {"Crop": "🌿 Sorghum", "Urea (kg/ha)": "50-100", "DAP (kg/ha)": "100-150", "NPS (kg/ha)": "100-150", "Lime": "If pH < 5.5", "Season": "Meher (Jun-Sep)"},
        ]
        st.dataframe(pd.DataFrame(fert_data), use_container_width=True, hide_index=True)

        st.markdown("#### 📝 Application Timing")
        st.markdown("""
        - **DAP/NPS**: Apply at planting time (basal application)
        - **Urea**: Split application — ½ at planting, ½ at tillering/knee-height
        - **Lime**: Apply 2-4 weeks before planting if soil pH < 5.5
        - **Organic matter**: Compost 5-10 ton/ha improves all soil types
        """)

    db.close()


# =====================================================================
#             🌱 GROWTH STAGE TRACKER
# =====================================================================

elif page == "🌱 Growth Stage Tracker":
    st.markdown(
        '<div class="main-header">'
        '<h1>🌱 Growth Stage Tracker</h1>'
        '<p>Track plant growth stages — compare your plants with healthy reference images</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    tab1, tab2, tab3 = st.tabs(["🔍 Check Growth Stage", "📝 Report Planting", "📋 All Growth Stages"])

    # ---- Check Growth Stage ----
    with tab1:
        st.markdown("### Check Current Growth Stage")
        st.markdown(
            '<div class="info-box">'
            '<strong>Location-Aware AI:</strong> Select region and altitude for advice '
            'tailored to your specific Ethiopian agro-ecological zone.'
            '</div>',
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns(2)
        with col1:
            crop = st.selectbox("Select Crop", ["Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"])
        with col2:
            planting_dt = st.date_input("Planting Date", value=date.today() - timedelta(days=30))

        # Location selection
        col_loc1, col_loc2 = st.columns(2)
        with col_loc1:
            regions_list = sorted(set(loc["region"] for loc in ETHIOPIA_FARMLANDS))
            sel_region = st.selectbox("📍 Region", ["— Select —"] + regions_list, key="gs_region")
        with col_loc2:
            # Filter locations by selected region
            if sel_region != "— Select —":
                region_locs = [loc for loc in ETHIOPIA_FARMLANDS if loc["region"] == sel_region]
                loc_opts = {f"{loc['name']} ({loc['altitude']}m)": loc for loc in region_locs}
                sel_loc_label = st.selectbox("📍 Location", ["— Any —"] + list(loc_opts.keys()), key="gs_loc")
                if sel_loc_label != "— Any —":
                    sel_location = loc_opts[sel_loc_label]
                else:
                    sel_location = None
            else:
                st.selectbox("📍 Location", ["Select a region first"], disabled=True, key="gs_loc_disabled")
                sel_location = None

        if st.button("🔍 Check Stage", type="primary", use_container_width=True):
            days = (date.today() - planting_dt).days
            if days < 0:
                st.error("Planting date cannot be in the future!")
            else:
                stage = (
                    db.query(GrowthStage)
                    .filter(
                        GrowthStage.crop.ilike(f"%{crop}%"),
                        GrowthStage.days_min <= days,
                        GrowthStage.days_max >= days,
                    )
                    .first()
                )

                st.markdown(f"### 📅 Day {days} after planting")

                # Show location context
                region_name = sel_region if sel_region != "— Select —" else None
                altitude_val = sel_location["altitude"] if sel_location else None

                if region_name or sel_location:
                    loc_info = []
                    if region_name:
                        loc_info.append(f"**Region:** {region_name}")
                    if sel_location:
                        loc_info.append(f"**Location:** {sel_location['name']}")
                        loc_info.append(f"**Altitude:** {sel_location['altitude']}m")
                        loc_info.append(f"**Zone:** {sel_location['zone']}")
                        loc_info.append(f"**Local Crops:** {sel_location['crop_type']}")
                    st.markdown(
                        '<div style="background:#E8F5E9;border-left:4px solid #43A047;padding:0.8rem 1.2rem;'
                        'border-radius:0 8px 8px 0;margin-bottom:1rem;">'
                        f'📍 {"  •  ".join(loc_info)}'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                if stage:
                    # Progress bar
                    all_stages = (
                        db.query(GrowthStage)
                        .filter(GrowthStage.crop.ilike(f"%{crop}%"))
                        .order_by(GrowthStage.stage_order)
                        .all()
                    )
                    max_days = max(s.days_max for s in all_stages) if all_stages else 120
                    progress = min(days / max_days, 1.0)

                    st.progress(progress, text=f"Growth Progress: {int(progress*100)}%")

                    # Stage timeline
                    st.markdown("#### 📊 Growth Timeline")
                    for s in all_stages:
                        is_current = s.id == stage.id
                        icon = "🟢" if days > s.days_max else ("🔵" if is_current else "⚪")
                        label = f"**{icon} {s.stage_name}** (Day {s.days_min}-{s.days_max})"
                        if is_current:
                            label += "  ← **YOU ARE HERE**"
                        st.markdown(label)

                    st.markdown("---")

                    # Current stage details
                    st.markdown(
                        f'<div class="stage-card">'
                        f'<h3>🌿 Current Stage: {stage.stage_name}</h3>'
                        f'<p><strong>📖 Description:</strong> {stage.description}</p>'
                        f'<p><strong>✅ Healthy Signs:</strong> {stage.healthy_signs or "N/A"}</p>'
                        f'<p><strong>📸 Reference Image:</strong> {stage.image_url or "No image available"}</p>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    # Location-specific AI advice
                    if region_name or altitude_val:
                        st.markdown("#### 🧠 Location-Based AI Advice")
                        try:
                            import requests as req_lib
                            params = {"crop": crop, "planting_date": planting_dt.isoformat()}
                            if region_name:
                                params["region"] = region_name
                            if altitude_val:
                                params["altitude"] = altitude_val
                            resp = req_lib.get("http://127.0.0.1:8000/growth-stage/", params=params, timeout=5)
                            if resp.ok:
                                loc_data = resp.json().get("location_advice", {})
                                if loc_data.get("altitude_zone"):
                                    st.info(f"🏔️ **Agro-Ecological Zone:** {loc_data['altitude_zone']}")
                                if loc_data.get("region_climate"):
                                    st.markdown(f"🌤️ **Climate:** {loc_data['region_climate']} | **Rainfall:** {loc_data.get('rainfall_pattern', 'N/A')} | **Season:** {loc_data.get('growing_season', 'N/A')}")
                                for tip in loc_data.get("tips", []):
                                    st.markdown(f"💡 {tip}")
                        except Exception:
                            pass

                else:
                    last = (
                        db.query(GrowthStage)
                        .filter(GrowthStage.crop.ilike(f"%{crop}%"))
                        .order_by(GrowthStage.days_max.desc())
                        .first()
                    )
                    if last and days > last.days_max:
                        st.success(f"🎉 Your {crop} is past maturity! ({days} days). Time to harvest!")
                    else:
                        st.warning(f"No growth stage data for {crop} at day {days}.")

    # ---- Report Planting ----
    with tab2:
        st.markdown("### Report New Planting")
        st.markdown(
            '<div class="info-box">'
            '📝 Record what a farmer has planted. For traditional farmers who cannot access the dashboard, '
            'an admin or field agent can enter this on their behalf.'
            '</div>',
            unsafe_allow_html=True,
        )

        farmers = db.query(Farmer).all()
        if not farmers:
            st.warning("No farmers registered. Register a farmer first.")
        else:
            farmer_opts = {f"{f.full_name} ({f.farmer_uid}) — {'🟢 Modern' if f.is_modern else '🟡 Traditional'}": f.id for f in farmers}
            sel_farmer = st.selectbox("Select Farmer", list(farmer_opts.keys()))
            plant_crop = st.selectbox("Crop Planted", ["Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"], key="plant_crop")
            plant_date = st.date_input("Planting Date", value=date.today(), key="plant_date")

            fields = db.query(Field).filter(Field.farmer_id == farmer_opts[sel_farmer]).all()
            field_opts = {f"{f.device_id} — {f.field_name or 'unnamed'}": f.id for f in fields}
            field_opts["None"] = None
            sel_field = st.selectbox("Field (optional)", list(field_opts.keys()))

            if st.button("📝 Record Planting", type="primary"):
                planting = FarmerPlanting(
                    farmer_id=farmer_opts[sel_farmer],
                    crop=plant_crop,
                    planting_date=datetime.combine(plant_date, datetime.min.time()),
                    field_id=field_opts[sel_field],
                    recorded_by=st.session_state.get("user_id"),
                )
                db.add(planting)
                db.commit()
                st.success(f"✅ Planting recorded! {plant_crop} planted on {plant_date}")

                # Offer to send notification
                farmer_obj = db.query(Farmer).filter(Farmer.id == farmer_opts[sel_farmer]).first()
                if farmer_obj:
                    st.info(f"💡 Go to Call Center to send growth advice to {farmer_obj.full_name}.")

    # ---- All Growth Stages ----
    with tab3:
        st.markdown("### 📚 Growth Stage Reference Guide")
        for crop_name in ["Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"]:
            stages = (
                db.query(GrowthStage)
                .filter(GrowthStage.crop == crop_name)
                .order_by(GrowthStage.stage_order)
                .all()
            )
            if stages:
                crop_emoji = {"Teff": "🌾", "Maize": "🌽", "Wheat": "🌾", "Haricot Beans": "🫘", "Sorghum": "🌿"}[crop_name]
                with st.expander(f"{crop_emoji} {crop_name} — {len(stages)} stages", expanded=False):
                    df = pd.DataFrame([{
                        "#": s.stage_order,
                        "Stage": s.stage_name,
                        "Days": f"{s.days_min}-{s.days_max}",
                        "Description": s.description,
                        "Healthy Signs": s.healthy_signs or "",
                    } for s in stages])
                    st.dataframe(df, use_container_width=True, hide_index=True)

    db.close()


# =====================================================================
#                📞 CALL CENTER
# =====================================================================

elif page == "📞 Call Center":
    st.markdown(
        '<div class="main-header">'
        '<h1>📞 Call Center</h1>'
        '<p>Call farmers with their AI recommendations — all calls are logged and create notifications</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    tab_call, tab_ai_notify, tab_history, tab_notified = st.tabs([
        "📞 Make a Call", "🧠 Send AI Notification", "📋 Call History", "✅ Notified Farmers",
    ])

    # ──── Tab 1: Make a Call ────
    with tab_call:
        farmers = db.query(Farmer).order_by(Farmer.full_name).all()
        if not farmers:
            st.warning("No farmers registered. Register a farmer first in **Farmer Management**.")
        else:
            farmer_opts = {f"👤 {f.full_name} — {f.farmer_uid} | {f.phone}": f.id for f in farmers}
            sel = st.selectbox("Select Farmer to Call", list(farmer_opts.keys()))
            extra_msg = st.text_area("Additional Message (Optional)", placeholder="Type any extra advice...")

            if st.button("📞 Send Advice to Farmer", type="primary", use_container_width=True):
                fid = farmer_opts[sel]
                farmer = db.query(Farmer).filter(Farmer.id == fid).first()

                # Get latest recommendation
                latest_rec = (
                    db.query(Recommendation)
                    .join(SensorReading)
                    .join(Field)
                    .filter(Field.farmer_id == farmer.id)
                    .order_by(Recommendation.created_at.desc())
                    .first()
                )

                lines = []
                lines.append("📞 TERASYNC CALL-CENTER MESSAGE")
                lines.append("━" * 50)
                lines.append(f"Dear {farmer.full_name} (ID: {farmer.farmer_uid}),")
                lines.append(f"Phone: {farmer.phone}")
                lines.append(f"Location: {farmer.kebele}, {farmer.woreda or ''}, {farmer.region or ''}")
                lines.append("")

                if latest_rec:
                    lines.append("🌾 YOUR RECOMMENDATION:")
                    lines.append(f"  Crop:       {latest_rec.crop}")
                    lines.append(f"  Urea:       {latest_rec.urea_kg} kg/ha")
                    lines.append(f"  DAP:        {latest_rec.dap_kg} kg/ha")
                    lines.append(f"  NPS:        {latest_rec.nps_kg or 0} kg/ha")
                    lines.append(f"  Lime:       {latest_rec.lime_ton or 0} ton/ha")
                    lines.append(f"  Message:    {latest_rec.message}")
                    lines.append(f"  Planting:   {latest_rec.planting_advice or 'N/A'}")
                    lines.append(f"  Irrigation: {latest_rec.irrigation_advice or 'N/A'}")
                    lines.append(f"  Weather:    {latest_rec.weather_summary or 'N/A'}")
                else:
                    lines.append("⚠️  No recommendation available yet.")
                    lines.append("    A field agent will visit your farm soon.")

                if extra_msg:
                    lines.append("")
                    lines.append(f"📝 ADDITIONAL NOTE: {extra_msg}")

                lines.append("")
                lines.append("━" * 50)
                lines.append("TeraSync — Helping Ethiopian Farmers Grow More 🇪🇹")

                full_message = "\n".join(lines)

                # ── Persist Call Log ──
                call_log = CallLog(
                    farmer_id=farmer.id,
                    recommendation_id=latest_rec.id if latest_rec else None,
                    call_type="advice",
                    message=extra_msg or None,
                    full_transcript=full_message,
                )
                db.add(call_log)
                db.commit()
                db.refresh(call_log)

                # ── Create Farmer Notification (AI-friendly trilingual) ──
                amharic_crops = {
                    "Teff": "ጤፍ", "Maize": "በቆሎ", "Wheat": "ስንዴ",
                    "Haricot Beans": "ቦሎቄ", "Sorghum": "ማሽላ",
                }
                oromo_crops = {
                    "Teff": "Xaafii", "Maize": "Boqqolloo", "Wheat": "Qamadii",
                    "Haricot Beans": "Bolooqee", "Sorghum": "Mishingaa",
                }

                SEP = "\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                if latest_rec:
                    crop_am = amharic_crops.get(latest_rec.crop, latest_rec.crop)
                    crop_om = oromo_crops.get(latest_rec.crop, latest_rec.crop)

                    # Amharic version
                    am_body = (
                        f"ውድ {farmer.full_name}፣\n\n"
                        f"ቴራሲንክ ከጥሪ ማዕከል አዲስ ምክር ልኳል።\n\n"
                        f"🌾 ምርጥ ሰብል: {crop_am} ({latest_rec.crop})\n"
                        f"ማዳበሪያ:\n"
                        f"  • ዩሪያ (ቅጠል አረንጓዴ ያደርጋል): {latest_rec.urea_kg} ኪ.ግ. በሄክታር\n"
                        f"  • ዲኤፒ (ሥርና ዘር ያጠናክራል): {latest_rec.dap_kg} ኪ.ግ. በሄክታር\n"
                        f"  • ኤንፒኤስ (የተቀላቀለ ማዳበሪያ): {latest_rec.nps_kg or 0} ኪ.ግ. በሄክታር\n"
                    )
                    if latest_rec.lime_ton and latest_rec.lime_ton > 0:
                        am_body += f"  • ኖራ (ጎምዛ አፈር ያስተካክላል): {latest_rec.lime_ton} ቶን በሄክታር\n"
                    am_body += (
                        f"\n📋 {latest_rec.message}\n"
                        f"🌱 ስለ ዘር: {latest_rec.planting_advice or 'N/A'}\n"
                        f"💧 ስለ ውሃ: {latest_rec.irrigation_advice or 'N/A'}\n"
                        f"\n— ቴራሲንክ ቡድን 🇪🇹"
                    )

                    # Afan Oromo version
                    om_body = (
                        f"Kabajamoo {farmer.full_name},\n\n"
                        f"Wiirtuu bilbilaa TeraSync irraa gorsi haaraan ergameera.\n\n"
                        f"🌾 Midhaana filatamaa: {crop_om} ({latest_rec.crop})\n"
                        f"Xaa'oo:\n"
                        f"  • Yuuriyaa (baala magariisa guddisa): {latest_rec.urea_kg} kg/hek\n"
                        f"  • DAP (hidda fi sanyii cimsuu): {latest_rec.dap_kg} kg/hek\n"
                        f"  • NPS (xaa'oo walitti makamaa): {latest_rec.nps_kg or 0} kg/hek\n"
                    )
                    if latest_rec.lime_ton and latest_rec.lime_ton > 0:
                        om_body += f"  • Nooraa (biyyee dhangala'aa sirreessa): {latest_rec.lime_ton} toonii/hek\n"
                    om_body += (
                        f"\n📋 {latest_rec.message}\n"
                        f"🌱 Facaasuu: {latest_rec.planting_advice or 'N/A'}\n"
                        f"💧 Bishaan: {latest_rec.irrigation_advice or 'N/A'}\n"
                        f"\n— Garee TeraSync 🇪🇹"
                    )

                    # English version
                    en_body = (
                        f"Dear {farmer.full_name},\n\n"
                        f"TeraSync Call Center has new advice for you.\n\n"
                        f"🌾 Recommended Crop: {latest_rec.crop}\n"
                        f"Fertilizer:\n"
                        f"  • Urea (helps green leaf growth): {latest_rec.urea_kg} kg/ha\n"
                        f"  • DAP (strengthens roots & seeds): {latest_rec.dap_kg} kg/ha\n"
                        f"  • NPS (combined fertilizer): {latest_rec.nps_kg or 0} kg/ha\n"
                    )
                    if latest_rec.lime_ton and latest_rec.lime_ton > 0:
                        en_body += f"  • Lime (fixes sour soil): {latest_rec.lime_ton} ton/ha\n"
                    en_body += (
                        f"\n📋 {latest_rec.message}\n"
                        f"🌱 Planting: {latest_rec.planting_advice or 'N/A'}\n"
                        f"💧 Irrigation: {latest_rec.irrigation_advice or 'N/A'}\n"
                        f"\n— TeraSync Team"
                    )

                    notif_title = f"📞 የጥሪ ማዕከል / Bilbila / Call Center — {crop_am}"
                    notif_body = am_body + SEP + om_body + SEP + en_body
                else:
                    notif_title = "📞 የጥሪ ማዕከል / Bilbila / Call Center"
                    notif_body = (
                        f"ውድ {farmer.full_name}፣\n"
                        f"ቴራሲንክ ቡድን ደውሎልዎታል። እስካሁን ምክር አልተዘጋጀም — "
                        f"የመስክ ወኪል ቅርብ ጊዜ እርሻዎትን ይጎበኛል።\n\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                        f"Kabajamoo {farmer.full_name},\n"
                        f"Gareen TeraSync isinii bilbile. Gorsi amma hin qophaa'in — "
                        f"bakka bu'aan dirree dhihootti qonnaa keessan daawwata.\n\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                        f"Dear {farmer.full_name},\n"
                        f"TeraSync team called you. No recommendation yet — "
                        f"a field agent will visit your farm soon."
                    )

                if extra_msg:
                    notif_body += f"\n\n📝 ተጨማሪ / Dabalataa / Note: {extra_msg}"

                notification = FarmerNotification(
                    farmer_id=farmer.id,
                    title=notif_title,
                    message=notif_body,
                    notification_type="call_center",
                    related_call_id=call_log.id,
                    related_recommendation_id=latest_rec.id if latest_rec else None,
                )
                db.add(notification)
                db.commit()

                st.markdown("### ✅ Message Sent & Logged!")
                st.markdown(f'<div class="call-msg">{full_message}</div>', unsafe_allow_html=True)
                st.success(f"📋 Call Log #{call_log.id} saved | 🔔 Notification sent to {farmer.full_name}'s dashboard")
                st.balloons()

    # ──── Tab 2: Send AI Notification ────
    with tab_ai_notify:
        st.markdown("### 🧠 Send AI-Generated Notification")
        st.markdown(
            '<div class="info-box">'
            'Send farmer-friendly notifications in <strong>Amharic + Afan Oromo + English</strong> directly to farmers. '
            'The AI generates clear, understandable advice — explaining what fertilizers mean and why they matter — '
            'from their latest recommendation or growth status.'
            '</div>',
            unsafe_allow_html=True,
        )

        farmers_for_notif = db.query(Farmer).order_by(Farmer.full_name).all()
        if not farmers_for_notif:
            st.warning("No farmers registered.")
        else:
            col_sel, col_lang = st.columns([3, 1])
            with col_sel:
                notif_farmer_opts = {
                    f"{'🟢' if f.is_modern else '🟡'} {f.full_name} ({f.farmer_uid}) — {f.region or 'N/A'}": f.id
                    for f in farmers_for_notif
                }
                sel_notif_farmer = st.selectbox("Select Farmer", list(notif_farmer_opts.keys()), key="ai_notif_farmer")
            with col_lang:
                lang_choice = st.selectbox("Language", ["all", "both", "am", "om", "en"], key="ai_notif_lang",
                                           format_func=lambda x: {"all": "🌍 All 3", "both": "🇪🇹 Am+En", "am": "🇪🇹 አማርኛ", "om": "🇪🇹 Oromoo", "en": "🇬🇧 English"}.get(x, x))

            notif_type = st.radio(
                "Notification Type",
                ["🌾 AI Recommendation", "🌱 Growth Stage Update"],
                horizontal=True, key="ai_notif_type",
            )

            fid_for_notif = notif_farmer_opts[sel_notif_farmer]

            # Preview farmer info
            preview_farmer = db.query(Farmer).filter(Farmer.id == fid_for_notif).first()
            if preview_farmer:
                st.markdown(
                    f'<div style="background:#F5F5F5;padding:0.8rem 1.2rem;border-radius:8px;margin:0.8rem 0;">'
                    f'📍 <strong>Location:</strong> {preview_farmer.kebele}, '
                    f'{preview_farmer.woreda or ""}, {preview_farmer.region or "N/A"} | '
                    f'📱 <strong>Phone:</strong> {preview_farmer.phone} | '
                    f'🏷️ <strong>Type:</strong> {"Modern" if preview_farmer.is_modern else "Traditional"} | '
                    f'🌍 <strong>Language:</strong> {preview_farmer.language or "N/A"}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            if st.button("📨 Generate & Send Notification", type="primary", use_container_width=True, key="send_ai_notif"):
                import requests as req_lib
                try:
                    if "Recommendation" in notif_type:
                        resp = req_lib.post(
                            f"http://127.0.0.1:8000/notifications/send-recommendation/{fid_for_notif}",
                            params={"language": lang_choice}, timeout=10,
                        )
                    else:
                        resp = req_lib.post(
                            f"http://127.0.0.1:8000/notifications/send-growth-advice/{fid_for_notif}",
                            params={"language": lang_choice}, timeout=10,
                        )

                    if resp.ok:
                        result = resp.json()
                        st.success(f"✅ Notification sent to {result.get('farmer_name', 'farmer')}!")
                        st.markdown(f"**Notification ID:** {result.get('notification_id', '—')}")
                        if result.get("preview"):
                            st.markdown("**Preview:**")
                            st.code(result["preview"])
                    else:
                        error_detail = resp.json().get("detail", resp.text)
                        st.error(f"❌ Failed: {error_detail}")
                except Exception as e:
                    st.error(f"❌ Error: {e}")

            # Bulk send section
            st.markdown("---")
            st.markdown("#### 📤 Bulk Send to All Farmers with Recommendations")
            st.caption("Send AI-generated multilingual (Amharic + Oromo + English) notifications to all farmers who have recommendations.")
            if st.button("📨 Send to All Farmers", key="bulk_ai_notif"):
                import requests as req_lib
                all_farmers = db.query(Farmer).all()
                sent = 0
                failed = 0
                for f in all_farmers:
                    try:
                        resp = req_lib.post(
                            f"http://127.0.0.1:8000/notifications/send-recommendation/{f.id}",
                            params={"language": "all"}, timeout=10,
                        )
                        if resp.ok:
                            sent += 1
                        else:
                            failed += 1
                    except Exception:
                        failed += 1
                st.success(f"✅ Sent: {sent} | ❌ Failed/No Data: {failed}")

    with tab_history:
        st.markdown("### 📋 All Call Center Records")

        call_logs = db.query(CallLog).order_by(CallLog.called_at.desc()).limit(100).all()
        if call_logs:
            st.markdown(f"**{len(call_logs)} call(s) recorded**")
            for log in call_logs:
                farmer = log.farmer
                if farmer:
                    with st.expander(f"📞 Call #{log.id} — {farmer.full_name} ({farmer.farmer_uid}) — {log.called_at.strftime('%Y-%m-%d %H:%M') if log.called_at else '—'}"):
                        col1, col2 = st.columns([2, 1])
                        with col1:
                            st.markdown(f"**Farmer:** {farmer.full_name} ({farmer.phone})")
                            st.markdown(f"**Location:** {farmer.kebele}, {farmer.woreda or ''}, {farmer.region or ''}")
                            st.markdown(f"**Call Type:** {log.call_type}")
                            if log.message:
                                st.markdown(f"**Extra Message:** {log.message}")
                        with col2:
                            st.markdown(f"**Has Recommendation:** {'✅ Yes' if log.recommendation_id else '❌ No'}")
                            st.markdown(f"**Called At:** {log.called_at.strftime('%Y-%m-%d %H:%M') if log.called_at else '—'}")

                        if log.full_transcript:
                            st.markdown(f'<div class="call-msg" style="font-size:0.85rem;">{log.full_transcript}</div>', unsafe_allow_html=True)
        else:
            st.info("No call records yet. Make your first call in the **📞 Make a Call** tab.")

    with tab_notified:
        st.markdown("### ✅ Farmers Who Received Notifications")
        st.markdown(
            '<div class="info-box">'
            'This shows all farmers who have been contacted via the call center. '
            'Farmers can view these notifications in their dashboard.'
            '</div>',
            unsafe_allow_html=True,
        )

        # Get all farmers with at least one notification
        from sqlalchemy import func, Integer
        notified_query = (
            db.query(
                Farmer.id,
                Farmer.full_name,
                Farmer.farmer_uid,
                Farmer.phone,
                Farmer.kebele,
                Farmer.region,
                Farmer.is_modern,
                func.count(FarmerNotification.id).label("total_notifications"),
                func.sum(
                    func.cast(FarmerNotification.is_read == False, Integer)
                ).label("unread_count"),
                func.max(FarmerNotification.created_at).label("last_notified"),
            )
            .join(FarmerNotification, FarmerNotification.farmer_id == Farmer.id)
            .group_by(Farmer.id, Farmer.full_name, Farmer.farmer_uid, Farmer.phone, Farmer.kebele, Farmer.region, Farmer.is_modern)
            .order_by(func.max(FarmerNotification.created_at).desc())
            .all()
        )

        if notified_query:
            st.markdown(f"**{len(notified_query)} farmer(s) have received notifications**")

            rows = []
            for row in notified_query:
                rows.append({
                    "Farmer": row.full_name,
                    "ID": row.farmer_uid,
                    "Phone": row.phone,
                    "Location": f"{row.kebele}, {row.region or ''}",
                    "Type": "🖥️ Modern" if row.is_modern else "🌿 Traditional",
                    "Language": row.language if hasattr(row, 'language') and row.language else "N/A",
                    "Total Calls": row.total_notifications,
                    "Unread": row.unread_count or 0,
                    "Last Notified": row.last_notified.strftime("%Y-%m-%d %H:%M") if row.last_notified else "—",
                })

            df_notified = pd.DataFrame(rows)
            st.dataframe(df_notified, use_container_width=True, hide_index=True)

            # Show farmers NOT yet notified
            st.markdown("---")
            notified_ids = [row.id for row in notified_query]
            unnotified = db.query(Farmer).filter(~Farmer.id.in_(notified_ids)).order_by(Farmer.full_name).all() if notified_ids else db.query(Farmer).all()

            if unnotified:
                with st.expander(f"🔔 Farmers NOT Yet Contacted ({len(unnotified)})", expanded=False):
                    st.warning(f"{len(unnotified)} farmer(s) have NOT received any call center notification yet:")
                    unnotified_rows = []
                    for f in unnotified:
                        # Check if they have recommendations
                        has_rec = (
                            db.query(Recommendation)
                            .join(SensorReading).join(Field)
                            .filter(Field.farmer_id == f.id)
                            .first()
                        )
                        unnotified_rows.append({
                            "Farmer": f.full_name,
                            "ID": f.farmer_uid,
                            "Phone": f.phone,
                            "Location": f"{f.kebele}, {f.region or ''}",
                            "Has Recommendation": "✅ Yes" if has_rec else "❌ No",
                            "Action": "📞 Go to Make a Call tab" if has_rec else "⏳ Needs field data first",
                        })
                    st.dataframe(pd.DataFrame(unnotified_rows), use_container_width=True, hide_index=True)
            else:
                st.success("🎉 All farmers have been contacted!")

        else:
            st.info("No farmers have been notified yet. Make your first call in the **📞 Make a Call** tab.")

    db.close()


# =====================================================================
#                📊 ANALYTICS
# =====================================================================

elif page == "📊 Analytics":
    st.markdown(
        '<div class="main-header">'
        '<h1>📊 Analytics & Reports</h1>'
        '<p>Visualize soil data trends, recommendations, and farmer distribution</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    db = get_db()

    tab1, tab2, tab3 = st.tabs(["🌡️ Soil Trends", "🌾 Crop Analytics", "👨‍🌾 Farmer Stats"])

    with tab1:
        st.markdown("### Soil Data Trends")
        readings = db.query(SensorReading).order_by(SensorReading.timestamp.desc()).limit(100).all()
        if readings:
            df = pd.DataFrame([{
                "Time": r.timestamp,
                "Temperature (°C)": r.temp,
                "pH": r.ph,
                "Nitrogen (N)": r.n,
                "Phosphorus (P)": r.p,
                "Potassium (K)": r.k,
                "Moisture (%)": r.moisture,
            } for r in readings])

            metric_choice = st.multiselect(
                "Select metrics to display",
                ["Temperature (°C)", "pH", "Nitrogen (N)", "Phosphorus (P)", "Potassium (K)", "Moisture (%)"],
                default=["Temperature (°C)", "pH"],
            )

            if metric_choice:
                fig = go.Figure()
                colors = ["#E53935", "#1E88E5", "#43A047", "#FB8C00", "#8E24AA", "#00ACC1"]
                for i, m in enumerate(metric_choice):
                    fig.add_trace(go.Scatter(
                        x=df["Time"], y=df[m],
                        name=m, line=dict(color=colors[i % len(colors)], width=2),
                    ))
                fig.update_layout(
                    height=400, margin=dict(t=20, b=20),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02),
                    xaxis_title="Time", yaxis_title="Value",
                )
                st.plotly_chart(fig, use_container_width=True)

            # Summary stats
            with st.expander("📈 Summary Statistics", expanded=False):
                st.dataframe(
                    df[["Temperature (°C)", "pH", "Nitrogen (N)", "Phosphorus (P)", "Potassium (K)", "Moisture (%)"]].describe().round(2),
                    use_container_width=True,
                )
        else:
            st.info("No sensor data available yet.")

    with tab2:
        st.markdown("### Crop Recommendation Analytics")
        recs = db.query(Recommendation).all()
        if recs:
            df_r = pd.DataFrame([{
                "Crop": r.crop,
                "Urea (kg)": r.urea_kg,
                "DAP (kg)": r.dap_kg,
                "NPS (kg)": r.nps_kg or 0,
                "Lime (ton)": r.lime_ton or 0,
            } for r in recs])

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("#### Crop Distribution")
                fig = px.pie(df_r, names="Crop", color_discrete_sequence=["#81C784", "#FFD54F", "#EF9A9A"], hole=0.3)
                fig.update_layout(margin=dict(t=20, b=20), height=300)
                st.plotly_chart(fig, use_container_width=True)

            with col2:
                st.markdown("#### Average Fertilizer by Crop")
                avg = df_r.groupby("Crop")[["Urea (kg)", "DAP (kg)", "NPS (kg)"]].mean().round(1)
                fig = px.bar(avg.reset_index(), x="Crop", y=["Urea (kg)", "DAP (kg)", "NPS (kg)"],
                             barmode="group", color_discrete_sequence=["#43A047", "#1E88E5", "#FB8C00"])
                fig.update_layout(margin=dict(t=20, b=20), height=300)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No recommendations yet.")

    with tab3:
        st.markdown("### Farmer Distribution")
        farmers = db.query(Farmer).all()
        if farmers:
            df_f = pd.DataFrame([{
                "Name": f.full_name,
                "Region": f.region or "Unknown",
                "Woreda": f.woreda or "Unknown",
                "Kebele": f.kebele,
                "Type": "Modern" if f.is_modern else "Traditional",
            } for f in farmers])

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("#### By Region")
                fig = px.bar(
                    df_f.groupby("Region").size().reset_index(name="Count"),
                    x="Region", y="Count", color="Count",
                    color_continuous_scale="Greens",
                )
                fig.update_layout(margin=dict(t=20, b=20), height=300)
                st.plotly_chart(fig, use_container_width=True)

            with col2:
                st.markdown("#### Modern vs Traditional")
                type_counts = df_f["Type"].value_counts().reset_index()
                type_counts.columns = ["Type", "Count"]
                fig = px.pie(type_counts, names="Type", values="Count",
                             color_discrete_sequence=["#43A047", "#FFA726"], hole=0.4)
                fig.update_layout(margin=dict(t=20, b=20), height=300)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No farmers registered yet.")

    db.close()
