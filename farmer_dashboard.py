"""
TeraSync Farmer Dashboard — Login with Phone + TeraSync ID
Farmers can ONLY see their own data (recommendations, growth stages, fields).
Run:  streamlit run farmer_dashboard.py --server.port 8502
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta

from database import SessionLocal
from models import (
    Farmer, Field, SensorReading, Recommendation,
    FarmerPlanting, GrowthStage, FarmerNotification,
)

# =====================================================================
#                    PAGE CONFIG & STYLING
# =====================================================================

st.set_page_config(
    page_title="TeraSync — My Farm",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Theme CSS injection ──
_theme = st.session_state.get("farmer_theme", "🌿 Green (Default)")
_THEME_CSS = ""
if _theme == "🌙 Dark":
    _THEME_CSS = """
    <style>
    .main .block-container { background: #121212 !important; color: #E0E0E0 !important; }
    .f-card { background: #1E1E1E !important; border-top-color: #43A047 !important; }
    .f-card h3 { color: #66BB6A !important; }
    .f-card p { color: #BDBDBD !important; }
    .rec-card-f { background: linear-gradient(135deg, #1B2E1B 0%, #1E2E1E 100%) !important; border-left-color: #43A047 !important; }
    .rec-card-f h4 { color: #81C784 !important; }
    .profile-card { background: #1E1E1E !important; color: #E0E0E0 !important; }
    .login-container { background: #1E1E1E !important; color: #E0E0E0 !important; }
    .stTabs [data-baseweb="tab-list"] { background: #2C2C2C !important; }
    .stTabs [aria-selected="true"] { background: #333 !important; }
    </style>
    """
elif _theme == "☀️ Light":
    _THEME_CSS = """
    <style>
    .main .block-container { background: #FAFAFA !important; }
    .farmer-header { background: linear-gradient(135deg, #388E3C 0%, #66BB6A 100%) !important; }
    section[data-testid="stSidebar"] { background: linear-gradient(180deg, #2E7D32 0%, #43A047 40%, #66BB6A 100%) !important; }
    </style>
    """
if _THEME_CSS:
    st.markdown(_THEME_CSS, unsafe_allow_html=True)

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
        border-top: 5px solid #43A047;
    }
    .login-logo { font-size: 3.5rem; margin-bottom: 0.3rem; }
    .login-title { font-size: 1.6rem; font-weight: 800; color: #1B5E20; margin-bottom: 0.1rem; letter-spacing: -0.3px; }
    .login-sub { font-size: 0.92rem; color: #888; margin-bottom: 1.5rem; }

    /* ---- MAIN HEADER ---- */
    .farmer-header {
        background: linear-gradient(135deg, #1B5E20 0%, #2E7D32 40%, #43A047 70%, #66BB6A 100%);
        padding: 1.4rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.4rem;
        color: white;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 6px 24px rgba(27,94,32,0.2);
        position: relative;
        overflow: hidden;
    }
    .farmer-header::before {
        content: '';
        position: absolute;
        top: -40%;
        right: -15%;
        width: 200px;
        height: 200px;
        background: radial-gradient(circle, rgba(255,255,255,0.06) 0%, transparent 70%);
        border-radius: 50%;
    }
    .farmer-header h2 { margin: 0; font-size: 1.5rem; font-weight: 800; }
    .farmer-header p  { margin: 0; font-size: 0.9rem; opacity: 0.85; }

    /* ---- METRIC CARDS ---- */
    .f-card {
        background: white;
        border-radius: 16px;
        padding: 1.4rem 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.06);
        text-align: center;
        border-top: 5px solid #43A047;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .f-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 32px rgba(0,0,0,0.12);
    }
    .f-card h3 { margin: 0; color: #2E7D32; font-size: 2.2rem; font-weight: 800; }
    .f-card p  { margin: 0.2rem 0 0 0; color: #757575; font-size: 0.82rem; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px; }

    /* ---- RECOMMENDATION CARD ---- */
    .rec-card-f {
        background: linear-gradient(135deg, #E8F5E9 0%, #F1F8E9 100%);
        border-left: 6px solid #43A047;
        border-radius: 0 16px 16px 0;
        padding: 1.5rem 1.8rem;
        margin: 0.8rem 0;
        box-shadow: 0 4px 16px rgba(67,160,71,0.1);
        transition: transform 0.2s ease;
    }
    .rec-card-f:hover { transform: translateX(4px); }
    .rec-card-f h4 { margin: 0 0 0.4rem 0; color: #1B5E20; font-weight: 700; }

    /* ---- STAGE PROGRESS ---- */
    .stage-active {
        background: linear-gradient(135deg, #E8F5E9 0%, #C8E6C9 100%);
        border: 2px solid #43A047;
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
        box-shadow: 0 3px 12px rgba(67,160,71,0.12);
    }
    .stage-done {
        background: #F5F5F5;
        border: 1px solid #BDBDBD;
        border-radius: 14px;
        padding: 0.8rem 1.2rem;
        margin: 0.4rem 0;
        opacity: 0.7;
    }
    .stage-future {
        background: #FAFAFA;
        border: 1px dashed #E0E0E0;
        border-radius: 14px;
        padding: 0.8rem 1.2rem;
        margin: 0.4rem 0;
        opacity: 0.5;
    }

    /* ---- PROFILE CARD ---- */
    .profile-card {
        background: white;
        border-radius: 20px;
        padding: 2.2rem;
        box-shadow: 0 6px 28px rgba(0,0,0,0.08);
        border-left: 6px solid #1B5E20;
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

    /* ---- NOTIFICATION CARDS ---- */
    .notif-unread {
        background: linear-gradient(135deg, #E8F5E9 0%, #F1F8E9 100%);
        border-left: 5px solid #43A047;
        border-radius: 0 14px 14px 0;
        padding: 1.2rem 1.4rem;
        margin: 0.6rem 0;
        box-shadow: 0 2px 12px rgba(67,160,71,0.1);
    }
    .notif-read {
        background: #FAFAFA;
        border-left: 5px solid #BDBDBD;
        border-radius: 0 14px 14px 0;
        padding: 1.2rem 1.4rem;
        margin: 0.6rem 0;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================================
#                       DB HELPER
# =====================================================================

def get_db():
    """Get a database session. Always call db.close() when done."""
    return SessionLocal()


# =====================================================================
#               MULTILINGUAL SUPPORT & FARMER-FRIENDLY HELPERS
# =====================================================================

CROPS_AM = {"Teff": "ጤፍ", "Maize": "በቆሎ", "Wheat": "ስንዴ", "Haricot Beans": "ቦሎቄ", "Sorghum": "ማሽላ", "Barley": "ገብስ"}
CROPS_OM = {"Teff": "Xaafii", "Maize": "Boqqolloo", "Wheat": "Qamadii", "Haricot Beans": "Bolooqee", "Sorghum": "Mishingaa", "Barley": "Garbuu"}
CROPS_TI = {"Teff": "ጣፍ", "Maize": "ባሕሪ", "Wheat": "ስርናይ", "Haricot Beans": "ኣተር", "Sorghum": "ማሽላ", "Barley": "ስገም"}
CROP_EMOJIS = {"Teff": "🌾", "Maize": "🌽", "Wheat": "🌾", "Haricot Beans": "🫘", "Sorghum": "🌿", "Barley": "🌾"}

# Simple term explanations so farmers understand technical recommendations
FERT_EXPLAIN = {
    "en": {
        "Urea": "helps leaves grow green & tall",
        "DAP": "strengthens roots & seeds",
        "NPS": "combined fertilizer for overall soil health",
        "Lime": "white powder to fix sour soil",
        "kg/ha": "(kilograms for a 100m×100m farm area)",
    },
    "am": {
        "Urea": "ቅጠል አረንጓዴና ረዥም እንዲያድግ ይረዳል",
        "DAP": "ሥርና ዘር ያጠናክራል",
        "NPS": "ለጠቅላላ የአፈር ጤና የተቀላቀለ ማዳበሪያ",
        "Lime": "ጎምዛ አፈር ለማስተካከል ነጭ ዱቄት",
        "kg/ha": "(በ100ሜ×100ሜ የእርሻ ቦታ)",
    },
    "om": {
        "Urea": "baalli magariisa guddachuuf gargaara",
        "DAP": "hidda fi sanyii cimsuu",
        "NPS": "xaa'oo walitti makamaa fayyaa biyyeef",
        "Lime": "daakuu adii biyyee dhangala'aa sirreessuuf",
        "kg/ha": "(kg lafa qonnaa 100m×100m)",
    },
    "ti": {
        "Urea": "ቆጽሊ ልምልም ክኸውን ይሕግዝ",
        "DAP": "ሱር ከምኡውን ዘርኢ የጠንክር",
        "NPS": "ንጠቕላላ ጥዕና መሬት ዝሕዋስ ድኹዕ",
        "Lime": "ጸዊዕ መሬት ንምዕራይ ጻዕዳ ሓመድ",
        "kg/ha": "(ኪሎ ንሓደ 100ሜ×100ሜ ናይ ሕርሻ ቦታ)",
    },
}

SOIL_EXPLAIN = {
    "en": {
        "acidic": "⚠️ Your soil is sour — add lime (white powder) before planting",
        "alkaline": "⚠️ Your soil is too sweet — add animal manure to balance",
        "good_ph": "✅ Your soil balance is good for this crop",
        "low_n": "📌 Soil lacks nitrogen — apply Urea (half when planting, half after 3 weeks)",
        "low_p": "📌 Soil lacks phosphorus — apply DAP when planting seeds",
        "low_k": "📌 Soil lacks potassium — add potash to fight crop disease",
        "dry": "💧 Soil is very dry — water well before planting",
        "wet": "💧 Too much water — wait for drainage or seeds may rot",
    },
    "am": {
        "acidic": "⚠️ አፈርዎ ጎምዛ ነው — ከመዝራትዎ በፊት ኖራ ይጨምሩ",
        "alkaline": "⚠️ አፈርዎ አልካላይን ነው — የእንስሳት ፍግ ይጨምሩ",
        "good_ph": "✅ የአፈርዎ ሚዛን ለዚህ ሰብል ጥሩ ነው",
        "low_n": "📌 አፈርዎ ናይትሮጅን ያነሰው ነው — ዩሪያ በሁለት ክፍል ይጨምሩ",
        "low_p": "📌 ፎስፈረስ ያነሰው ነው — ዘር ሲዘሩ ዲኤፒ ይጨምሩ",
        "low_k": "📌 ፖታሲየም ያነሰው ነው — ፖታሽ ማዳበሪያ ይጨምሩ",
        "dry": "💧 አፈርዎ ደረቅ ነው — ከመዝራት በፊት ያጠጡ",
        "wet": "💧 ውሃ በዛ — ውሃ እስኪወጣ ይጠብቁ",
    },
    "om": {
        "acidic": "⚠️ Biyyeen keessan dhangala'aa dha — nooraa itti dabalaa",
        "alkaline": "⚠️ Biyyeen keessan alkaalayinii dha — kosii beeyladaa itti dabalaa",
        "good_ph": "✅ Madaalli biyyee keessanii midhaana kanaaf gaarii dha",
        "low_n": "📌 Biyyeen keessan naayitiroojinii hin qabu — Yuuriyaa kutaa lamaan itti dabalaa",
        "low_p": "📌 Fosfareesii hin qabu — yeroo facaaftan DAP itti dabalaa",
        "low_k": "📌 Potaaasiyeemii hin qabu — potaashii dhukkuba ittisuuf itti dabalaa",
        "dry": "💧 Biyyeen baay'ee gogaa — hin facaasin dura obaasaa",
        "wet": "💧 Bishaan baay'eedha — bishaan hanga ba'utti eegaa",
    },
    "ti": {
        "acidic": "⚠️ መሬትኩም ጸዊዕ እዩ — ቅድሚ ምዝራእ ኖራ ወስኹ",
        "alkaline": "⚠️ መሬትኩም ኣልካላይን እዩ — ናይ እንስሳ ድኹዕ ወስኹ",
        "good_ph": "✅ ሚዛን መሬትኩም ንዚ ዓይነት እኽሊ ጽቡቕ እዩ",
        "low_n": "📌 መሬትኩም ናይትሮጅን ስኢኑ — ዩሪያ ብኽልተ ክፋል ወስኹ",
        "low_p": "📌 ፎስፈረስ ስኢኑ — ዘርኢ ክትዝርኡ ከለኹም DAP ወስኹ",
        "low_k": "📌 ፖታሲየም ስኢኑ — ፖታሽ ድኹዕ ወስኹ",
        "dry": "💧 መሬትኩም ደረቕ እዩ — ቅድሚ ምዝራእ ኣጠስዩ",
        "wet": "💧 ማይ ኣዝዩ ብዙሕ — ማይ ክሳብ ዝወጽእ ተጸበዩ",
    },
}

UI_LABELS = {
    "en": {
        "what_soil_says": "🔬 What your soil report means:",
        "fert_guide": "📦 Your fertilizer guide:",
        "note_explain": "💡 What do these mean?",
    },
    "am": {
        "what_soil_says": "🔬 የአፈር ሪፖርቱ ምን ማለት ነው:",
        "fert_guide": "📦 የማዳበሪያ መመሪያዎ:",
        "note_explain": "💡 እነዚህ ምን ማለት ናቸው?",
    },
    "om": {
        "what_soil_says": "🔬 Gabaasni biyyee keessanii maal jechuudha:",
        "fert_guide": "📦 Qajeelfama xaa'oo keessanii:",
        "note_explain": "💡 Kunneen maal jechuudha?",
    },
    "ti": {
        "what_soil_says": "🔬 ጸብጻብ መሬትኩም እንታይ ማለት እዩ:",
        "fert_guide": "📦 መምርሒ ድኹዕኩም:",
        "note_explain": "💡 እዚኦም እንታይ ማለት እዮም?",
    },
}


def _get_lang():
    """Get the farmer's selected language from session state."""
    return st.session_state.get("farmer_lang", "en")


def _parse_soil_hints(message: str, lang: str = "en") -> list:
    """Parse the recommendation message and return simple farmer-friendly hints."""
    exp = SOIL_EXPLAIN.get(lang, SOIL_EXPLAIN["en"])
    hints = []
    msg_lower = message.lower()
    if "acidic" in msg_lower or "ጎምዛ" in message:
        hints.append(exp["acidic"])
    elif "alkaline" in msg_lower or "አልካላይን" in message:
        hints.append(exp["alkaline"])
    elif "good" in msg_lower or "ጥሩ" in message:
        hints.append(exp["good_ph"])
    if "nitrogen" in msg_lower:
        hints.append(exp["low_n"])
    if "phosphorus" in msg_lower:
        hints.append(exp["low_p"])
    if "potassium" in msg_lower:
        hints.append(exp["low_k"])
    if "very dry" in msg_lower:
        hints.append(exp["dry"])
    if "waterlogged" in msg_lower:
        hints.append(exp["wet"])
    return hints


def _render_rec_card(rec, lang: str = "en", show_full: bool = True):
    """Render a single recommendation card with farmer-friendly explanations."""
    fexp = FERT_EXPLAIN.get(lang, FERT_EXPLAIN["en"])
    ui = UI_LABELS.get(lang, UI_LABELS["en"])
    crop_emoji = CROP_EMOJIS.get(rec.crop, "🌱")
    crop_am = CROPS_AM.get(rec.crop, rec.crop)
    crop_om = CROPS_OM.get(rec.crop, rec.crop)

    # Crop name by language
    crop_display = rec.crop
    if lang == "am":
        crop_display = f"{crop_am} ({rec.crop})"
    elif lang == "om":
        crop_display = f"{crop_om} ({rec.crop})"
    elif lang == "ti":
        crop_ti = CROPS_TI.get(rec.crop, rec.crop)
        crop_display = f"{crop_ti} ({rec.crop})"

    # Fertilizer table with explanations
    fert_html = (
        f'<p style="font-weight:600;margin-bottom:0.4rem;">{ui["fert_guide"]}</p>'
        f'<table style="width:100%;font-size:0.95rem;">'
        f'<tr><td>💊 <strong>Urea:</strong> {rec.urea_kg} kg/ha</td>'
        f'<td style="color:#666;font-size:0.82rem;">({fexp["Urea"]})</td></tr>'
        f'<tr><td>💊 <strong>DAP:</strong> {rec.dap_kg} kg/ha</td>'
        f'<td style="color:#666;font-size:0.82rem;">({fexp["DAP"]})</td></tr>'
    )
    if rec.nps_kg:
        fert_html += (
            f'<tr><td>💊 <strong>NPS:</strong> {rec.nps_kg} kg/ha</td>'
            f'<td style="color:#666;font-size:0.82rem;">({fexp["NPS"]})</td></tr>'
        )
    if rec.lime_ton:
        fert_html += (
            f'<tr><td>🧱 <strong>Lime:</strong> {rec.lime_ton} ton/ha</td>'
            f'<td style="color:#666;font-size:0.82rem;">({fexp["Lime"]})</td></tr>'
        )
    fert_html += f'</table>'
    fert_html += f'<p style="color:#888;font-size:0.78rem;margin-top:0.3rem;">💡 kg/ha {fexp["kg/ha"]}</p>'

    # Soil condition hints
    hints = _parse_soil_hints(rec.message or "", lang)
    hints_html = ""
    if hints and show_full:
        hints_html = f'<div style="background:#FFF8E1;border-radius:8px;padding:0.8rem;margin-top:0.8rem;">'
        hints_html += f'<p style="font-weight:600;margin:0 0 0.4rem 0;">{ui["what_soil_says"]}</p>'
        for h in hints:
            hints_html += f'<p style="margin:0.2rem 0;">{h}</p>'
        hints_html += '</div>'

    extra_html = ""
    if show_full:
        extra_html = (
            f'<p style="margin-top:0.8rem;">🌱 <strong>Planting:</strong> {rec.planting_advice or "N/A"}</p>'
            f'<p>💧 <strong>Irrigation:</strong> {rec.irrigation_advice or "N/A"}</p>'
            f'<p>🌤️ <strong>Weather:</strong> {rec.weather_summary or "No weather data"}</p>'
        )

    st.markdown(
        f'<div class="rec-card-f">'
        f'<h4>{crop_emoji} {crop_display}</h4>'
        f'{fert_html}'
        f'{hints_html}'
        f'{extra_html}'
        f'<small style="color:#888;">{rec.created_at.strftime("%B %d, %Y at %I:%M %p") if rec.created_at else ""}</small>'
        f'</div>',
        unsafe_allow_html=True,
    )


# =====================================================================
#                    SESSION STATE INIT
# =====================================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.farmer_id = None
    st.session_state.farmer_name = ""
    st.session_state.farmer_uid = ""
    st.session_state.farmer_phone = ""


# =====================================================================
#                      LOGIN PAGE
# =====================================================================

def show_login():
    # Center the login form
    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        st.markdown('<div class="login-logo">🌾</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-title">TeraSync — Farmer Portal</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-sub">Login with your Phone Number & TeraSync ID</div>', unsafe_allow_html=True)

        st.markdown("")

        with st.form("login_form"):
            phone = st.text_input(
                "📱 Phone Number",
                placeholder="+251911234567",
                help="Enter the phone number you registered with",
            )
            farmer_uid = st.text_input(
                "🆔 TeraSync ID",
                placeholder="TF-A1B2C3",
                help="Your unique TeraSync farmer ID (given at registration)",
            )
            st.markdown("")
            submitted = st.form_submit_button(
                "🔓 Login to My Farm",
                use_container_width=True,
                type="primary",
            )

        if submitted:
            if not phone or not farmer_uid:
                st.error("Please enter both Phone Number and TeraSync ID")
                return

            db = get_db()
            farmer = (
                db.query(Farmer)
                .filter(
                    Farmer.phone == phone.strip(),
                    Farmer.farmer_uid == farmer_uid.strip().upper(),
                )
                .first()
            )
            db.close()

            if farmer:
                st.session_state.logged_in = True
                st.session_state.farmer_id = farmer.id
                st.session_state.farmer_name = farmer.full_name
                st.session_state.farmer_uid = farmer.farmer_uid
                st.session_state.farmer_phone = farmer.phone
                st.rerun()
            else:
                st.error("❌ Invalid phone number or TeraSync ID. Please check and try again.")
                st.info("💡 If you haven't registered yet, contact the TeraSync call center.")

        # Demo hint
        st.markdown("---")
        st.markdown(
            "<small style='color:#999; text-align:center; display:block;'>"
            "🔒 Only registered farmers can log in.<br>"
            "Contact your local agricultural office or call TeraSync support."
            "</small>",
            unsafe_allow_html=True,
        )


# =====================================================================
#                  FARMER DASHBOARD (AFTER LOGIN)
# =====================================================================

def show_dashboard():
    db = get_db()
    farmer = db.query(Farmer).filter(Farmer.id == st.session_state.farmer_id).first()

    if not farmer:
        st.error("Session error. Please log in again.")
        st.session_state.logged_in = False
        db.close()
        st.rerun()
        return

    # ---- SIDEBAR ----
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align:center; padding: 1rem 0 0.3rem 0;">
            <div style="font-size: 2.5rem; margin-bottom: 0.2rem;">🌾</div>
            <div style="font-size: 1.2rem; font-weight: 800;">My Farm</div>
            <div style="font-size: 0.9rem; margin-top: 0.3rem; font-weight: 600;">{farmer.full_name}</div>
            <div style="font-size: 0.72rem; opacity: 0.65; margin-top: 0.1rem;">ID: {farmer.farmer_uid}</div>
        </div>
        """, unsafe_allow_html=True)

        # Language preference
        lang_opts = {"🇬🇧 English": "en", "🇪🇹 አማርኛ (Amharic)": "am", "🇪🇹 Afaan Oromoo": "om", "🇪🇹 ትግርኛ (Tigrinya)": "ti"}
        selected_lang_label = st.selectbox(
            "🌍 Language / ቋንቋ / Afaan / ቋንቋ",
            list(lang_opts.keys()),
            index=0,
            key="lang_selector",
        )
        st.session_state.farmer_lang = lang_opts[selected_lang_label]

        st.markdown("---")

        # Theme preference
        theme_opts = ["🌿 Green (Default)", "🌙 Dark", "☀️ Light"]
        selected_theme = st.selectbox("🎨 Theme", theme_opts, index=0, key="theme_selector")
        st.session_state.farmer_theme = selected_theme

        st.markdown("---")

        # Check unread notification count
        _notif_count = db.query(FarmerNotification).filter(
            FarmerNotification.farmer_id == farmer.id,
            FarmerNotification.is_read == False,
        ).count()
        _notif_label = f"🔔 Notifications ({_notif_count})" if _notif_count > 0 else "🔔 Notifications"

        page = st.radio(
            "📍 Menu",
            [
                "🏠 My Dashboard",
                _notif_label,
                "🧠 My Recommendations",
                "🌱 My Growth Tracker",
                "🗺️ My Fields",
                "🌤️ Weather & Season",
                "📖 Help & About",
                "👤 My Profile",
            ],
            index=0,
        )

        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.farmer_id = None
            st.rerun()

        st.markdown(
            "<div style='text-align:center; padding: 0.5rem 0;'>"
            "<div style='font-size: 0.72rem; color: #A5D6A7;'>"
            "TeraSync v2.0<br>Helping Ethiopian Farmers 🇪🇹</div>"
            "<div style='font-size: 0.65rem; opacity: 0.4; margin-top: 0.4rem;'>2026</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    # ---- HEADER ----
    farmer_type_badge = (
        '<span style="background:#43A047;color:white;padding:4px 12px;border-radius:20px;font-size:0.8rem;">🖥️ Modern</span>'
        if farmer.is_modern else
        '<span style="background:#FF9800;color:white;padding:4px 12px;border-radius:20px;font-size:0.8rem;">🌿 Traditional</span>'
    )
    st.markdown(
        f'<div class="farmer-header">'
        f'<div><h2>👋 Welcome, {farmer.full_name}</h2>'
        f'<p>{farmer.kebele}, {farmer.woreda or ""}, {farmer.region or ""} &nbsp; {farmer_type_badge}</p></div>'
        f'<div style="text-align:right;"><p style="font-size:1.1rem;font-weight:bold;">{farmer.farmer_uid}</p>'
        f'<p>📱 {farmer.phone}</p></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ==================================================================
    #                    🏠 MY DASHBOARD
    # ==================================================================
    if page == "🏠 My Dashboard":

        # Get farmer's data counts
        my_fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()
        field_ids = [f.id for f in my_fields]

        my_readings_count = 0
        my_recs_count = 0
        if field_ids:
            my_readings_count = db.query(SensorReading).filter(SensorReading.field_id.in_(field_ids)).count()
            my_recs_count = (
                db.query(Recommendation)
                .join(SensorReading)
                .filter(SensorReading.field_id.in_(field_ids))
                .count()
            )

        my_plantings_count = db.query(FarmerPlanting).filter(
            FarmerPlanting.farmer_id == farmer.id,
            FarmerPlanting.is_active == True,
        ).count()

        # Metric cards
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="f-card"><h3>{len(my_fields)}</h3><p>My Fields</p></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="f-card"><h3>{my_readings_count}</h3><p>Sensor Readings</p></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="f-card"><h3>{my_recs_count}</h3><p>Recommendations</p></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="f-card"><h3>{my_plantings_count}</h3><p>Active Plantings</p></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Unread Notifications Alert ──
        unread_notifs = (
            db.query(FarmerNotification)
            .filter(FarmerNotification.farmer_id == farmer.id, FarmerNotification.is_read == False)
            .order_by(FarmerNotification.created_at.desc())
            .limit(3)
            .all()
        )
        if unread_notifs:
            st.markdown(
                f'<div style="background:#FFF3E0;border-left:4px solid #FF9800;padding:1rem 1.2rem;'
                f'border-radius:0 10px 10px 0;margin-bottom:1rem;">'
                f'<strong>🔔 You have {len(unread_notifs)} new notification(s)</strong> — '
                f'Go to <strong>🔔 Notifications</strong> in the menu to read them.'
                f'</div>',
                unsafe_allow_html=True,
            )
            # Show latest notification preview
            latest_notif = unread_notifs[0]
            st.markdown(
                f'<div class="rec-card-f">'
                f'<h4>📬 Latest: {latest_notif.title}</h4>'
                f'<p>{latest_notif.message[:200]}{"..." if len(latest_notif.message) > 200 else ""}</p>'
                f'<small style="color:#888;">{latest_notif.created_at.strftime("%B %d, %Y at %H:%M") if latest_notif.created_at else "—"}</small>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # Latest recommendation
        lang = _get_lang()
        st.markdown("### 🧠 Latest Recommendation")
        if field_ids:
            latest_rec = (
                db.query(Recommendation)
                .join(SensorReading)
                .filter(SensorReading.field_id.in_(field_ids))
                .order_by(Recommendation.created_at.desc())
                .first()
            )
            if latest_rec:
                _render_rec_card(latest_rec, lang=lang, show_full=True)
            else:
                st.info("No recommendations yet. A field agent will visit your farm soon.")
        else:
            st.info("No fields registered yet. A field agent will set up your farm profile.")

        # Active plantings
        st.markdown("### 🌱 My Active Plantings")
        plantings = (
            db.query(FarmerPlanting)
            .filter(FarmerPlanting.farmer_id == farmer.id, FarmerPlanting.is_active == True)
            .order_by(FarmerPlanting.created_at.desc())
            .all()
        )
        if plantings:
            for p in plantings:
                days = (date.today() - p.planting_date.date()).days
                stage = (
                    db.query(GrowthStage)
                    .filter(
                        GrowthStage.crop.ilike(f"%{p.crop}%"),
                        GrowthStage.days_min <= days,
                        GrowthStage.days_max >= days,
                    )
                    .first()
                )
                crop_emoji = CROP_EMOJIS.get(p.crop, "🌱")
                crop_name = p.crop
                if lang == "am":
                    crop_name = f"{CROPS_AM.get(p.crop, p.crop)} ({p.crop})"
                elif lang == "om":
                    crop_name = f"{CROPS_OM.get(p.crop, p.crop)} ({p.crop})"
                elif lang == "ti":
                    crop_name = f"{CROPS_TI.get(p.crop, p.crop)} ({p.crop})"
                stage_name = stage.stage_name if stage else "Unknown"
                st.markdown(
                    f'<div class="rec-card-f">'
                    f'<h4>{crop_emoji} {crop_name} — Day {days}</h4>'
                    f'<p><strong>Stage:</strong> {stage_name} &nbsp; | &nbsp; '
                    f'<strong>Planted:</strong> {p.planting_date.strftime("%B %d, %Y")}</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No active plantings. Report a planting in the Growth Tracker.")

        # Recent sensor data chart
        if field_ids:
            st.markdown("### 📊 My Recent Soil Data")
            readings = (
                db.query(SensorReading)
                .filter(SensorReading.field_id.in_(field_ids))
                .order_by(SensorReading.timestamp.desc())
                .limit(20)
                .all()
            )
            if readings:
                df = pd.DataFrame([{
                    "Time": r.timestamp,
                    "Temp (°C)": r.temp,
                    "pH": r.ph,
                    "N": r.n,
                    "P": r.p,
                    "K": r.k,
                    "Moisture": r.moisture,
                } for r in readings])
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=df["Time"], y=df["Temp (°C)"], name="Temp °C", line=dict(color="#E53935", width=2)))
                fig.add_trace(go.Scatter(x=df["Time"], y=df["pH"], name="pH", line=dict(color="#1E88E5", width=2)))
                fig.add_trace(go.Scatter(x=df["Time"], y=df["Moisture"], name="Moisture %", line=dict(color="#00897B", width=2)))
                fig.update_layout(height=320, margin=dict(t=10, b=10, l=10, r=10), legend=dict(orientation="h", y=1.1))
                st.plotly_chart(fig, use_container_width=True)

        # Modern vs Traditional info section
        st.markdown("---")
        if farmer.is_modern:
            st.markdown("""
            <div style="background: linear-gradient(135deg, #E8F5E9 0%, #C8E6C9 100%);
                        border-radius: 12px; padding: 1.5rem; margin: 1rem 0;">
                <h4 style="color: #1B5E20; margin: 0 0 0.5rem 0;">🖥️ You're a Modern Farmer</h4>
                <p style="color: #333;">As a modern farmer, you have full access to:</p>
                <ul style="color: #555;">
                    <li><strong>Real-time soil data charts</strong> — track trends over time</li>
                    <li><strong>Detailed AI recommendations</strong> — crop, fertilizer, planting & irrigation</li>
                    <li><strong>Growth stage tracker</strong> — monitor crop development</li>
                    <li><strong>Field management</strong> — view all your fields and their data</li>
                    <li><strong>Weather-integrated advice</strong> — recommendations adjust to climate</li>
                </ul>
                <p style="color: #666; font-size: 0.85rem;">💡 Check this dashboard regularly for updated recommendations.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="background: linear-gradient(135deg, #FFF3E0 0%, #FFE0B2 100%);
                        border-radius: 12px; padding: 1.5rem; margin: 1rem 0;">
                <h4 style="color: #E65100; margin: 0 0 0.5rem 0;">🌿 Traditional Farmer — Key Info</h4>
                <p style="color: #333;">Here is your simple recommendation summary:</p>
                <ul style="color: #555; font-size: 1.1rem;">
                    <li>📞 <strong>Call center</strong> can read you your latest recommendation</li>
                    <li>👨‍🌾 <strong>Field agent</strong> visits your farm to collect soil data</li>
                    <li>🌾 <strong>Best crop</strong> and <strong>fertilizer amounts</strong> are shown above</li>
                    <li>📱 <strong>SMS updates</strong> coming soon!</li>
                </ul>
                <p style="color: #666; font-size: 0.85rem;">
                    💡 If you need help understanding your recommendation,
                    ask your field agent or call the TeraSync support number.
                </p>
            </div>
            """, unsafe_allow_html=True)

    # ==================================================================
    #                 🧠 MY RECOMMENDATIONS
    # ==================================================================
    elif page == "🧠 My Recommendations":
        st.markdown("### 🧠 All My Recommendations")
        lang = _get_lang()

        my_fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()
        field_ids = [f.id for f in my_fields]

        if not field_ids:
            st.info("No fields registered yet. A field agent will set up your farm.")
        else:
            crop_filter = st.selectbox("Filter by Crop", ["All", "Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"])

            q = (
                db.query(Recommendation)
                .join(SensorReading)
                .filter(SensorReading.field_id.in_(field_ids))
                .order_by(Recommendation.created_at.desc())
            )
            if crop_filter != "All":
                q = q.filter(Recommendation.crop == crop_filter)

            recs = q.limit(30).all()

            if recs:
                st.markdown(f"**{len(recs)} recommendation(s) found**")

                for r in recs:
                    _render_rec_card(r, lang=lang, show_full=True)

                # Fertilizer summary chart
                st.markdown("### 📊 My Fertilizer Summary")
                df_r = pd.DataFrame([{
                    "Crop": r.crop,
                    "Urea": r.urea_kg,
                    "DAP": r.dap_kg,
                    "NPS": r.nps_kg or 0,
                } for r in recs])
                avg = df_r.groupby("Crop")[["Urea", "DAP", "NPS"]].mean().round(1).reset_index()
                fig = px.bar(
                    avg, x="Crop", y=["Urea", "DAP", "NPS"],
                    barmode="group",
                    color_discrete_sequence=["#43A047", "#1E88E5", "#FB8C00"],
                    labels={"value": "kg/ha", "variable": "Fertilizer"},
                )
                fig.update_layout(height=300, margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No recommendations yet. Waiting for field agent to collect data.")

    # ==================================================================
    #                🌱 MY GROWTH TRACKER
    # ==================================================================
    elif page == "🌱 My Growth Tracker":
        st.markdown("### 🌱 My Growth Tracker")

        tab1, tab2 = st.tabs(["📊 My Plantings", "📝 Report New Planting"])

        with tab1:
            plantings = (
                db.query(FarmerPlanting)
                .filter(FarmerPlanting.farmer_id == farmer.id, FarmerPlanting.is_active == True)
                .order_by(FarmerPlanting.created_at.desc())
                .all()
            )

            if not plantings:
                st.info("No active plantings. Use the 'Report New Planting' tab to add one.")
            else:
                for p in plantings:
                    days = (date.today() - p.planting_date.date()).days
                    crop_emoji = {"Teff": "🌾", "Maize": "🌽", "Wheat": "🌾", "Haricot Beans": "🫘", "Sorghum": "🌿"}.get(p.crop, "🌱")

                    st.markdown(f"---")
                    st.markdown(f"## {crop_emoji} {p.crop} — Planted {p.planting_date.strftime('%B %d, %Y')}")
                    st.markdown(f"**📅 Day {days} after planting**")

                    # Get all stages for this crop
                    all_stages = (
                        db.query(GrowthStage)
                        .filter(GrowthStage.crop.ilike(f"%{p.crop}%"))
                        .order_by(GrowthStage.stage_order)
                        .all()
                    )

                    if all_stages:
                        max_days = max(s.days_max for s in all_stages)
                        progress = max(0.0, min(days / max_days, 1.0)) if max_days > 0 else 0.0
                        st.progress(progress, text=f"🌿 Growth Progress: {int(progress * 100)}%")

                        current_stage = None
                        for s in all_stages:
                            if s.days_min <= days <= s.days_max:
                                current_stage = s

                        # Timeline
                        for s in all_stages:
                            is_current = current_stage and s.id == current_stage.id
                            is_past = days > s.days_max

                            if is_current:
                                st.markdown(
                                    f'<div class="stage-active">'
                                    f'<strong>🔵 {s.stage_name}</strong> (Day {s.days_min}–{s.days_max}) '
                                    f'&nbsp; ← <strong style="color:#1B5E20;">YOU ARE HERE</strong><br>'
                                    f'<span style="color:#333;">{s.description}</span><br>'
                                    f'<span style="color:#2E7D32;">✅ Healthy signs: {s.healthy_signs or "N/A"}</span>'
                                    f'</div>',
                                    unsafe_allow_html=True,
                                )
                            elif is_past:
                                st.markdown(
                                    f'<div class="stage-done">'
                                    f'✅ <strong>{s.stage_name}</strong> (Day {s.days_min}–{s.days_max}) — Completed'
                                    f'</div>',
                                    unsafe_allow_html=True,
                                )
                            else:
                                st.markdown(
                                    f'<div class="stage-future">'
                                    f'⏳ <strong>{s.stage_name}</strong> (Day {s.days_min}–{s.days_max}) — Upcoming'
                                    f'</div>',
                                    unsafe_allow_html=True,
                                )

                        if days > max_days:
                            st.success(f"🎉 Your {p.crop} is past maturity ({days} days). Time to harvest!")
                    else:
                        st.warning(f"No growth stage data available for {p.crop}.")

        with tab2:
            st.markdown("### Report a New Planting")
            st.markdown(
                '<div class="info-box">'
                'Tell us what you planted and when. This helps our AI track your crop growth '
                'and send you the right advice at the right time.'
                '</div>',
                unsafe_allow_html=True,
            )

            # Check if farmer has recommendations to suggest crops
            my_fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()
            field_ids = [f.id for f in my_fields]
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
                        f'🧠 <strong>AI Suggestion:</strong> Based on your soil data, we recommend planting '
                        f'<strong>{latest_rec.crop}</strong>. '
                        f'(Urea: {latest_rec.urea_kg} kg/ha, DAP: {latest_rec.dap_kg} kg/ha)'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            crop_list = ["Teff", "Maize", "Wheat", "Haricot Beans", "Sorghum"]
            default_idx = crop_list.index(suggested_crop) if suggested_crop in crop_list else 0
            plant_crop = st.selectbox("🌾 What did you plant?", crop_list, index=default_idx)
            plant_date = st.date_input("📅 When did you plant?", value=date.today())

            if my_fields:
                field_opts = {"Select a field": None}
                for f in my_fields:
                    field_opts[f"{f.device_id} ({f.field_name or 'unnamed'})"] = f.id
                sel_field = st.selectbox("📍 Which field?", list(field_opts.keys()))
                field_id = field_opts[sel_field]
            else:
                field_id = None
                st.info("No fields linked to your account yet.")

            if st.button("✅ Record My Planting", type="primary", use_container_width=True):
                planting = FarmerPlanting(
                    farmer_id=farmer.id,
                    crop=plant_crop,
                    planting_date=datetime.combine(plant_date, datetime.min.time()),
                    field_id=field_id,
                )
                db.add(planting)
                db.commit()
                st.success(f"🎉 Recorded! {plant_crop} planted on {plant_date.strftime('%B %d, %Y')}")
                st.info("Go to 'My Plantings' tab to track your crop's growth stage.")

    # ==================================================================
    #                🗺️ MY FIELDS
    # ==================================================================
    elif page == "🗺️ My Fields":
        st.markdown("### 🗺️ My Fields & Devices")

        my_fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()

        if not my_fields:
            st.info(
                "No fields are linked to your account yet.\n\n"
                "Your agricultural office will register your field and IoT device."
            )
        else:
            for f in my_fields:
                with st.expander(f"📡 {f.device_id} — {f.field_name or 'Unnamed Field'}", expanded=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Device ID:** {f.device_id}")
                        st.write(f"**Field Name:** {f.field_name or 'Not set'}")
                        st.write(f"**Altitude:** {f.altitude_m or 'N/A'} m")
                    with col2:
                        st.write(f"**Latitude:** {f.lat or 'N/A'}")
                        st.write(f"**Longitude:** {f.lon or 'N/A'}")

                    # Latest reading for this field
                    latest = (
                        db.query(SensorReading)
                        .filter(SensorReading.field_id == f.id)
                        .order_by(SensorReading.timestamp.desc())
                        .first()
                    )
                    if latest:
                        st.markdown("**📊 Latest Sensor Reading:**")
                        mc1, mc2, mc3, mc4, mc5, mc6 = st.columns(6)
                        mc1.metric("🌡️ Temp", f"{latest.temp}°C")
                        mc2.metric("🧪 pH", f"{latest.ph}")
                        mc3.metric("🟢 N", f"{latest.n}")
                        mc4.metric("🔵 P", f"{latest.p}")
                        mc5.metric("🟠 K", f"{latest.k}")
                        mc6.metric("💧 Moist", f"{latest.moisture}%")
                        st.caption(f"Measured: {latest.timestamp.strftime('%B %d, %Y at %I:%M %p')}")
                    else:
                        st.info("No sensor data received from this device yet.")

            # Soil data history
            st.markdown("### 📈 My Soil Data History")
            field_ids = [f.id for f in my_fields]
            readings = (
                db.query(SensorReading)
                .filter(SensorReading.field_id.in_(field_ids))
                .order_by(SensorReading.timestamp.desc())
                .limit(50)
                .all()
            )
            if readings:
                df = pd.DataFrame([{
                    "Time": r.timestamp,
                    "Temp (°C)": r.temp,
                    "pH": r.ph,
                    "N (mg/kg)": r.n,
                    "P (mg/kg)": r.p,
                    "K (mg/kg)": r.k,
                    "Moisture (%)": r.moisture,
                } for r in readings])

                selected = st.multiselect(
                    "Select data to view",
                    ["Temp (°C)", "pH", "N (mg/kg)", "P (mg/kg)", "K (mg/kg)", "Moisture (%)"],
                    default=["Temp (°C)", "pH", "Moisture (%)"],
                )
                if selected:
                    fig = go.Figure()
                    colors = ["#E53935", "#1E88E5", "#43A047", "#FB8C00", "#8E24AA", "#00ACC1"]
                    for i, s in enumerate(selected):
                        fig.add_trace(go.Scatter(x=df["Time"], y=df[s], name=s, line=dict(color=colors[i % 6], width=2)))
                    fig.update_layout(height=350, margin=dict(t=10, b=10), legend=dict(orientation="h", y=1.1))
                    st.plotly_chart(fig, use_container_width=True)

                st.dataframe(df, use_container_width=True, hide_index=True)

    # ==================================================================    #                    🔔 RECEIVED NOTIFICATIONS
    # ==================================================================
    elif "🔔 Notifications" in page:
        lang = _get_lang()
        notif_headers = {
            "en": ("### 🔔 Received Notifications",
                   "These are messages sent to you by the TeraSync call center and system alerts. "
                   "When TeraSync team calls you with farming advice, the message is saved here."),
            "am": ("### 🔔 የተቀበሏቸው ማሳወቂያዎች",
                   "እነዚህ ከቴራሲንክ ጥሪ ማዕከል እና ከስርዓት ማንቂያዎች የተላኩ መልዕክቶች ናቸው። "
                   "ቴራሲንክ ቡድን ስለ እርሻ ምክር ሲደውልዎ መልዕክቱ እዚህ ይቀመጣል።"),
            "om": ("### 🔔 Beeksisa Fudhattan",
                   "Kunneen ergaa wiirtuu bilbilaa TeraSync fi akeekkachiisa sirnaatiin ergaman. "
                   "Gareen TeraSync gorsa qonnaa isinii yeroo bilbilu ergaan asitti kuufama."),
        }
        hdr = notif_headers.get(lang, notif_headers["en"])
        st.markdown(hdr[0])
        st.markdown(
            f'<div class="info-box">{hdr[1]}</div>',
            unsafe_allow_html=True,
        )

        notifications = (
            db.query(FarmerNotification)
            .filter(FarmerNotification.farmer_id == farmer.id)
            .order_by(FarmerNotification.created_at.desc())
            .all()
        )

        if notifications:
            unread = [n for n in notifications if not n.is_read]
            read = [n for n in notifications if n.is_read]

            # Unread count badge
            if unread:
                st.markdown(
                    f'<div style="background:#FFF3E0;border-left:4px solid #FF9800;padding:0.8rem 1.2rem;'
                    f'border-radius:0 8px 8px 0;margin-bottom:1rem;">'
                    f'<strong>🔔 You have {len(unread)} unread notification(s)</strong>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                # Mark all as read button
                if st.button("✅ Mark All as Read", use_container_width=True):
                    for n in unread:
                        n.is_read = True
                    db.commit()
                    st.success("All notifications marked as read!")
                    st.rerun()

            # Show notifications
            for n in notifications:
                bg = "#FFF8E1" if not n.is_read else "#F5F5F5"
                border = "#FF9800" if not n.is_read else "#BDBDBD"
                badge = " 🟡 NEW" if not n.is_read else ""
                type_icon = {
                    "call_center": "📞",
                    "recommendation": "🧠",
                    "alert": "⚠️",
                    "growth_update": "🌱",
                }.get(n.notification_type, "🔔")

                st.markdown(
                    f'<div style="background:{bg};border-left:4px solid {border};'
                    f'padding:1.2rem 1.4rem;border-radius:0 12px 12px 0;margin:0.6rem 0;">'
                    f'<h4 style="margin:0 0 0.4rem 0;">{type_icon} {n.title}{badge}</h4>'
                    f'<p style="white-space:pre-wrap;margin:0.4rem 0;">{n.message}</p>'
                    f'<small style="color:#999;">{n.created_at.strftime("%B %d, %Y at %H:%M") if n.created_at else "—"}</small>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                # Mark individual as read
                if not n.is_read:
                    if st.button(f"Mark as read", key=f"read_{n.id}"):
                        n.is_read = True
                        db.commit()
                        st.rerun()
        else:
            st.markdown(
                '<div style="text-align:center;padding:3rem;">'
                '<h2>📬</h2>'
                '<h3>No Notifications Yet</h3>'
                '<p style="color:#666;">When the TeraSync call center contacts you with farming advice, '
                'the messages will appear here.</p>'
                '</div>',
                unsafe_allow_html=True,
            )
            if not farmer.is_modern:
                st.info(
                    "📞 As a traditional farmer, the call center will read you your recommendations. "
                    "Check back here for a record of all calls."
                )

    # ==================================================================
    #                🌤️ WEATHER & SEASON
    # ==================================================================
    elif page == "🌤️ Weather & Season":
        lang = _get_lang()
        weather_titles = {
            "en": "### 🌤️ Weather & Season Guide",
            "am": "### 🌤️ የአየር ሁኔታ እና ወቅት መመሪያ",
            "om": "### 🌤️ Haala Qilleensaa fi Qajeelfama Yeroo",
            "ti": "### 🌤️ ኩነታት ኣየር ን ወቕቲ መምርሒ",
        }
        st.markdown(weather_titles.get(lang, weather_titles["en"]))

        # Ethiopian seasons
        today = date.today()
        month = today.month
        if month in [6, 7, 8, 9]:
            season_name = {"en": "Kiremt (Main Rainy)", "am": "ክረምት (ዋና ዝናብ)", "om": "Ganna (Rooba Guddaa)", "ti": "ክረምቲ (ቀንዲ ዝናብ)"}
            season_icon = "🌧️"
            season_color = "#1E88E5"
            season_advice = {
                "en": "Main planting season. Plant Teff, Maize, Wheat, Sorghum. Monitor soil moisture — avoid waterlogging.",
                "am": "ዋና የመዝራት ወቅት ነው። ጤፍ፣ በቆሎ፣ ስንዴ፣ ማሽላ ይዝሩ። የአፈር ውሃ ይከታተሉ።",
                "om": "Yeroo facaafannaa guddaadha. Xaafii, Boqqolloo, Qamadii, Mishingaa facaasaa. Jiidha biyyee hordofaa.",
                "ti": "ቀንዲ ናይ ምዝራእ ግዜ እዩ። ጣፍ፣ ባሕሪ፣ ስርናይ፣ ማሽላ ዝርኡ።",
            }
        elif month in [10, 11, 12, 1]:
            season_name = {"en": "Bega (Dry/Harvest)", "am": "በጋ (ደረቅ/ምርት)", "om": "Bona (Gogiinsa/Sassaabaa)", "ti": "በጋ (ደረቕ/ምህረት)"}
            season_icon = "☀️"
            season_color = "#FF8F00"
            season_advice = {
                "en": "Harvest season for Kiremt crops. Dry and store grain properly. Prepare fields for next planting.",
                "am": "የክረምት ሰብሎች የምርት ወቅት ነው። ምርትዎን ደርቆ ያስቀምጡ። ለቀጣይ ዝርያ ማሳዎን ያዘጋጁ።",
                "om": "Yeroo sassaabaa midhaan Gannaadha. Midhaana gogsitanii kuusaa. Lafa qonnaa qophessaa.",
                "ti": "ናይ ክረምቲ ዓይነት ምህረት ግዜ እዩ። ዓይነት ኣንቀጽቁ ኣቐምጡ።",
            }
        elif month in [2, 3, 4, 5]:
            season_name = {"en": "Belg (Short Rainy)", "am": "በልግ (አጭር ዝናብ)", "om": "Arfaasaa (Rooba Gabaabaa)", "ti": "በልቂ (ሓጺር ዝናብ)"}
            season_icon = "🌦️"
            season_color = "#43A047"
            season_advice = {
                "en": "Short rains — good for quick-growing crops like Haricot Beans. Supplemental irrigation may be needed.",
                "am": "አጭር ዝናብ — ለፈጣን ሰብሎች እንደ ቦሎቄ ጥሩ ነው። ተጨማሪ መስኖ ሊያስፈልግ ይችላል።",
                "om": "Roobni gabaabaa — midhaana dafqaan guddatu kan akka Bolooqeef gaarii. Bishaansuuriin barbaachisuu danda'a.",
                "ti": "ሓጺር ዝናብ — ንቕልጡፍ ዓይነት ከም ኣተር ጽቡቕ እዩ። ተወሳኺ መስኖ ከድሊ ይኽእል።",
            }
        else:
            season_name = {"en": "Transition", "am": "ሽግግር", "om": "Ce'umsa", "ti": "ሽግግር"}
            season_icon = "🔄"
            season_color = "#9E9E9E"
            season_advice = {"en": "Transition period.", "am": "የሽግግር ወቅት።", "om": "Yeroo ce'umsaa.", "ti": "ግዜ ሽግግር።"}

        sn = season_name.get(lang, season_name["en"])
        sa = season_advice.get(lang, season_advice["en"])

        st.markdown(
            f'<div style="background:linear-gradient(135deg, {season_color}22, {season_color}11);'
            f'border-left:6px solid {season_color};border-radius:0 16px 16px 0;padding:1.5rem 2rem;margin-bottom:1.5rem;">'
            f'<h3 style="margin:0 0 0.5rem 0;">{season_icon} {sn}</h3>'
            f'<p style="font-size:1.1rem;margin:0;">{sa}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Crop calendar
        st.markdown("### 📅 Ethiopian Crop Calendar")
        cal_data = {
            "Crop": ["🌾 Teff", "🌽 Maize", "🌾 Wheat", "🫘 Haricot Beans", "🌿 Sorghum", "🌾 Barley"],
            "Plant": ["Jun–Jul", "Apr–May", "Jun–Aug", "Mar–Apr / Jul–Aug", "May–Jun", "Jun–Jul"],
            "Harvest": ["Nov–Dec", "Sep–Oct", "Nov–Jan", "Jun–Jul / Nov–Dec", "Oct–Dec", "Nov–Dec"],
            "Days to Maturity": ["90–120", "90–150", "100–130", "70–90", "110–150", "90–120"],
            "Best Regions": ["Central, Amhara, Oromia", "All lowlands", "Highlands (>2000m)", "Nationwide", "Lowlands, Oromia", "Highlands"],
        }
        st.dataframe(pd.DataFrame(cal_data), use_container_width=True, hide_index=True)

        # Soil health quick guide
        st.markdown("### 🧪 Soil Health Quick Guide")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(
                '<div class="f-card" style="border-top-color:#1E88E5;">'
                '<h3 style="color:#1E88E5;font-size:1.5rem;">pH</h3>'
                '<p>SOIL ACIDITY</p>'
                '<p style="font-size:0.9rem;color:#555;text-transform:none;">'
                '• 0–5.5 = Acidic (add Lime)<br>'
                '• 5.5–7.5 = Ideal ✅<br>'
                '• 7.5–14 = Alkaline (add manure)'
                '</p></div>',
                unsafe_allow_html=True,
            )
        with col2:
            st.markdown(
                '<div class="f-card" style="border-top-color:#43A047;">'
                '<h3 style="color:#43A047;font-size:1.5rem;">NPK</h3>'
                '<p>SOIL NUTRIENTS</p>'
                '<p style="font-size:0.9rem;color:#555;text-transform:none;">'
                '• N (Nitrogen) → leaf growth<br>'
                '• P (Phosphorus) → roots & seeds<br>'
                '• K (Potassium) → disease resistance'
                '</p></div>',
                unsafe_allow_html=True,
            )
        with col3:
            st.markdown(
                '<div class="f-card" style="border-top-color:#00897B;">'
                '<h3 style="color:#00897B;font-size:1.5rem;">💧</h3>'
                '<p>MOISTURE</p>'
                '<p style="font-size:0.9rem;color:#555;text-transform:none;">'
                '• 0–20% = Very dry (irrigate)<br>'
                '• 20–60% = Good range ✅<br>'
                '• 60–100% = Too wet (drain)'
                '</p></div>',
                unsafe_allow_html=True,
            )

        # What TeraSync sensors measure
        st.markdown("### 📡 What Our Sensors Measure")
        sensors = [
            ("🧪 pH Sensor", "Measures soil acidity/alkalinity (0–14)", "#1E88E5"),
            ("🌱 NPK Sensor", "Nitrogen, Phosphorus, Potassium (0–1999 mg/kg)", "#43A047"),
            ("💧 Moisture Sensor", "Soil water content (0–100%)", "#00897B"),
            ("🌡️ Temperature", "Soil & air temperature (-40 to 80°C)", "#E53935"),
        ]
        cols = st.columns(4)
        for i, (name, desc, color) in enumerate(sensors):
            with cols[i]:
                st.markdown(
                    f'<div style="background:white;border-radius:16px;padding:1.2rem;text-align:center;'
                    f'box-shadow:0 4px 16px rgba(0,0,0,0.06);border-top:5px solid {color};">'
                    f'<h4 style="color:{color};margin:0 0 0.5rem 0;">{name}</h4>'
                    f'<p style="color:#666;font-size:0.85rem;margin:0;">{desc}</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    # ==================================================================
    #                📖 HELP & ABOUT
    # ==================================================================
    elif page == "📖 Help & About":
        lang = _get_lang()
        help_titles = {
            "en": "### 📖 Help & About TeraSync",
            "am": "### 📖 እርዳታ እና ስለ ቴራሲንክ",
            "om": "### 📖 Gargaarsa fi Waa'ee TeraSync",
            "ti": "### 📖 ሓገዝ ን ብዛዕባ TeraSync",
        }
        st.markdown(help_titles.get(lang, help_titles["en"]))

        # What TeraSync does
        st.markdown(
            '<div style="background:linear-gradient(135deg, #E8F5E9, #C8E6C9);border-radius:16px;padding:2rem;margin-bottom:1.5rem;">'
            '<h3 style="color:#1B5E20;margin:0 0 1rem 0;">🌾 What TeraSync Does</h3>'
            '<table style="width:100%;font-size:1rem;line-height:2.2;">'
            '<tr><td style="width:50px;text-align:center;">📡</td><td><strong>IoT Soil Sensors</strong> — Measures pH, NPK, Moisture, Temperature in real-time</td></tr>'
            '<tr><td style="text-align:center;">🧠</td><td><strong>AI Crop Recommendation</strong> — Best crop + exact fertilizer amounts based on YOUR soil</td></tr>'
            '<tr><td style="text-align:center;">📱</td><td><strong>3 Dashboards</strong> — Farmer (you), Admin, and Field Agent dashboards</td></tr>'
            '<tr><td style="text-align:center;">🌍</td><td><strong>4 Languages</strong> — English, አማርኛ, Afaan Oromoo, ትግርኛ</td></tr>'
            '<tr><td style="text-align:center;">🌱</td><td><strong>Growth Tracker</strong> — Tracks your crop from seed to harvest stage-by-stage</td></tr>'
            '<tr><td style="text-align:center;">🔔</td><td><strong>Notifications</strong> — Call center messages & system alerts saved here</td></tr>'
            '<tr><td style="text-align:center;">📞</td><td><strong>Call Center</strong> — Traditional farmers get advice via phone calls</td></tr>'
            '<tr><td style="text-align:center;">📊</td><td><strong>Soil Data History</strong> — All your sensor readings stored & charted over time</td></tr>'
            '<tr><td style="text-align:center;">🌤️</td><td><strong>Weather & Season Guide</strong> — Ethiopian crop calendar & seasonal advice</td></tr>'
            '<tr><td style="text-align:center;">🗺️</td><td><strong>Field Management</strong> — GPS-tagged fields with dedicated IoT devices</td></tr>'
            '</table>'
            '</div>',
            unsafe_allow_html=True,
        )

        # How it works step by step
        st.markdown("### ⚙️ How TeraSync Works")
        steps = [
            ("1️⃣", "Probe", "Field agent inserts sensor probe into your soil"),
            ("2️⃣", "Read", "IoT sensors measure pH, NPK, Moisture, Temperature"),
            ("3️⃣", "Analyse", "AI engine analyses data + weather + altitude + region"),
            ("4️⃣", "Recommend", "Best crop + fertilizer (Urea, DAP, NPS, Lime) calculated"),
            ("5️⃣", "Deliver", "Results shown on dashboard OR read via call center"),
            ("6️⃣", "Track", "Growth tracker monitors crop progress stage by stage"),
        ]
        cols = st.columns(3)
        for i, (num, title, desc) in enumerate(steps):
            with cols[i % 3]:
                st.markdown(
                    f'<div style="background:white;border-radius:14px;padding:1.2rem;margin-bottom:0.8rem;'
                    f'box-shadow:0 3px 12px rgba(0,0,0,0.06);border-left:5px solid #43A047;min-height:100px;">'
                    f'<h4 style="color:#1B5E20;margin:0 0 0.3rem 0;">{num} {title}</h4>'
                    f'<p style="color:#555;font-size:0.9rem;margin:0;">{desc}</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        # FAQ
        st.markdown("### ❓ Frequently Asked Questions")
        faqs = [
            ("How often should I test my soil?",
             "At least once before each planting season, or whenever you notice crop problems."),
            ("How does the AI choose my crop?",
             "It analyses your soil NPK, pH, moisture, your region, altitude, and current weather to find the best match."),
            ("What fertilizers does TeraSync recommend?",
             "Urea (for nitrogen), DAP (for phosphorus), NPS (combined), and Lime (to fix acidic soil). "
             "Exact amounts in kg/ha are calculated for your specific soil."),
            ("I'm a traditional farmer — how do I get my results?",
             "The TeraSync call center will phone you and explain your recommendation in your language. "
             "The message is also saved in your Notifications tab."),
            ("What is the Growth Tracker?",
             "After you report a planting, the system tracks your crop day-by-day through stages "
             "(germination → vegetative → flowering → maturity → harvest) and tells you what to expect."),
            ("How many languages does TeraSync support?",
             "4 languages: English, Amharic (አማርኛ), Afaan Oromoo, and Tigrinya (ትግርኛ). "
             "Select your language in the sidebar."),
            ("What sensors does the device have?",
             "pH sensor (0–14), NPK sensor (0–1999 mg/kg), Moisture sensor (0–100%), "
             "and Temperature sensor (-40 to 80°C). All readings are instant."),
        ]
        for q, a in faqs:
            with st.expander(q):
                st.write(a)

        # Version info
        st.markdown("---")
        st.markdown(
            '<div style="text-align:center;padding:1rem;opacity:0.6;">'
            '<p>🌾 <strong>TeraSync v2.0</strong> — Smart Soil Monitoring & Crop Recommendation</p>'
            '<p>Built for Ethiopian Farmers 🇪🇹 | 2026</p>'
            '</div>',
            unsafe_allow_html=True,
        )

    # ==================================================================    #                👤 MY PROFILE
    # ==================================================================
    elif page == "👤 My Profile":
        st.markdown("### 👤 My Profile")

        st.markdown(
            f'<div class="profile-card">'
            f'<h2 style="color:#1B5E20; margin-top:0;">👤 {farmer.full_name}</h2>'
            f'<table style="width:100%; font-size:1.05rem; line-height:2;">'
            f'<tr><td style="width:180px; color:#666;"><strong>TeraSync ID</strong></td><td style="font-weight:600; color:#1B5E20; font-size:1.2rem;">{farmer.farmer_uid}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Phone</strong></td><td>{farmer.phone}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Kebele</strong></td><td>{farmer.kebele}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Woreda</strong></td><td>{farmer.woreda or "N/A"}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Zone</strong></td><td>{farmer.zone or "N/A"}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Region</strong></td><td>{farmer.region or "N/A"}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Account Type</strong></td><td>{"🟢 Modern (Web Dashboard)" if farmer.is_modern else "🟡 Traditional (Call Center)"}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Language</strong></td><td>{farmer.language or "N/A"}</td></tr>'
            f'<tr><td style="color:#666;"><strong>Registered</strong></td><td>{farmer.registered_at.strftime("%B %d, %Y")}</td></tr>'
            f'</table>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown("<br>", unsafe_allow_html=True)

        # Quick stats
        st.markdown("### 📊 My Account Summary")
        my_fields = db.query(Field).filter(Field.farmer_id == farmer.id).all()
        field_ids = [f.id for f in my_fields]

        readings_count = 0
        recs_count = 0
        if field_ids:
            readings_count = db.query(SensorReading).filter(SensorReading.field_id.in_(field_ids)).count()
            recs_count = db.query(Recommendation).join(SensorReading).filter(SensorReading.field_id.in_(field_ids)).count()

        plantings_count = db.query(FarmerPlanting).filter(FarmerPlanting.farmer_id == farmer.id).count()

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="f-card"><h3>{len(my_fields)}</h3><p>Fields</p></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="f-card"><h3>{readings_count}</h3><p>Readings</p></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="f-card"><h3>{recs_count}</h3><p>Recommendations</p></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="f-card"><h3>{plantings_count}</h3><p>Plantings</p></div>', unsafe_allow_html=True)

    db.close()


# =====================================================================
#                    MAIN ROUTING
# =====================================================================

if st.session_state.logged_in:
    show_dashboard()
else:
    show_login()
