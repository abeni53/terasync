# TeraSync – Smart Soil Monitoring & Crop Recommendation System
### For Ethiopian Farmers | Final Year Project 2026

---

## Project Overview
TeraSync is a complete system to **maximize crop yield** for Ethiopian farmers by solving unmeasured soil resources and weather problems.

### How It Works
1. **IoT Device** planted in soil measures: Temperature, pH, Nutrients (N, P, K), Moisture
2. **Device sends data** to central server via HTTP POST
3. **Server + AI** analyzes soil data, fetches weather from Open-Meteo API, generates recommendations:
   - Best seed type (Teff, Maize, Wheat, Haricot Beans, Sorghum)
   - Exact fertilizer amounts (Urea, DAP, NPS, Lime)
   - Planting time & irrigation advice
4. **Delivery**: Call-center calls the farmer OR modern farmers view results on web dashboard

---

## Tech Stack
| Component | Technology |
|-----------|-----------|
| Backend API | FastAPI 3.0 (Python 3.13) |
| Database | PostgreSQL + SQLAlchemy + Alembic |
| Dashboards | Streamlit (3 portals) |
| AI Services | Crop image analysis, soil analysis, satellite integration |
| IoT Protocol | HTTP POST (ESP32 + sensors) |
| Weather API | Open-Meteo (free, no API key) |
| Satellite | NASA GIBS, Sentinel Hub, MODIS NDVI |
| Maps | Folium + Leaflet (Esri, Google, NASA tiles) |

---

## Database Tables (11 Tables)
| Table | Purpose |
|-------|---------|
| `system_users` | Admin, mini-admin, and field agent accounts |
| `farmers` | Farmer registration with unique ID, phone, location |
| `fields` | IoT device / field registration with GPS + boundaries |
| `sensor_readings` | Soil data from devices |
| `recommendations` | AI-generated crop & fertilizer recommendations |
| `data_collections` | Field agent data collection records |
| `farmer_plantings` | Planting records with crop and date |
| `growth_stages` | Growth stage reference data |
| `crop_images` | AI-analyzed crop photos with health scores |
| `call_logs` | Call center communication records |
| `farmer_notifications` | Trilingual notifications (EN/AM/OM) |

---

## 3 Dashboards
| Portal | File | Port | Access |
|--------|------|------|--------|
| 🏛️ Admin | `dashboard.py` | 8501 | No login — full system management |
| 🌾 Farmer | `farmer_dashboard.py` | 8502 | Login with Phone + TeraSync ID |
| 🌿 Field Agent | `field_agent_dashboard.py` | 8503 | Login with Phone + Password |

---

## Ethiopian Regions (14)
Oromia, Amhara, Tigray, **South Ethiopia**, **South West Ethiopia**, **Central Ethiopia**, Sidama, Somali, Afar, Benishangul-Gumuz, Gambela, Harari, Dire Dawa, Addis Ababa

---

## API Endpoints (37+)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/farmers/` | Register new farmer |
| GET | `/farmers/` | List/search farmers (filter by location, type) |
| GET | `/farmers/{id}` | Get farmer by ID |
| GET | `/farmers/uid/{uid}` | Get farmer by TeraSync UID |
| GET | `/farmers/by-location/` | Filter farmers by kebele/woreda/region |
| POST | `/fields/` | Register field with device |
| GET | `/fields/` | List fields |
| POST | `/sensor-data/` | Receive soil sensor data + auto-recommend |
| GET | `/sensor-data/` | List sensor readings |
| GET | `/recommendations/` | List recommendations |
| POST | `/collect/` | Field agent manual data collection |
| POST | `/collect/hybrid` | Hybrid collection (satellite + manual) |
| POST | `/plantings/` | Report planting date |
| GET | `/plantings/` | List plantings |
| GET | `/growth-stage/` | Get current growth stage for crop |
| GET | `/growth-stage/farmer/{id}` | All growth stages for farmer |
| POST | `/notifications/send-recommendation/{id}` | Send trilingual AI notification |
| POST | `/send-message/` | Call-center message |
| GET | `/growth-stages/` | List all growth stage data |
| GET | `/satellite/growth-monitor/{id}` | Satellite growth data for field |
| GET | `/dashboard/summary` | Dashboard statistics |

---

## How to Run

### 1. Setup
```powershell
cd terasync_full
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Database
- Open pgAdmin → Create database `terasync_db`
- Edit `.env` file with your PostgreSQL credentials

### 3. Run Migrations
```powershell
alembic upgrade head
python seed_growth_stages.py
```

### 4. Start Services (4 separate terminals)
```powershell
# Terminal 1 — Backend API
python main.py
```
→ http://127.0.0.1:8000/docs

```powershell
# Terminal 2 — Admin Dashboard
streamlit run dashboard.py --server.port 8501
```
→ http://127.0.0.1:8501

```powershell
# Terminal 3 — Farmer Dashboard
streamlit run farmer_dashboard.py --server.port 8502
```
→ http://127.0.0.1:8502

```powershell
# Terminal 4 — Field Agent Dashboard
streamlit run field_agent_dashboard.py --server.port 8503
```
→ http://127.0.0.1:8503

---

## Features
- **Farmer Registration** with unique TeraSync ID (TF-XXXXXX)
- **Location-based categorization** (kebele, woreda, zone, region — 14 Ethiopian regions)
- **Automatic AI recommendation** when sensor data received
- **Satellite + sensor hybrid data collection** for field agents
- **Crop image AI analysis** — health score, disease & drought detection, growth stage tracking
- **Interactive maps** — Esri, Google, NASA GIBS satellite, MODIS NDVI overlays
- **Weather integration** via Open-Meteo (free)
- **Growth Stage Tracking** — 5 crops × 6 stages with AI comparison
- **Trilingual notifications** — English, Amharic (አማርኛ), Afan Oromo
- **Call center** with full farmer message generation & logging
- **Field agent portal** — data collection, farmer registration, crop tracking
- **Analytics** — soil trends, crop distribution, farmer stats

---

## Project Structure
```
terasync_full/
├── .env                          # Database credentials
├── alembic.ini                   # Alembic config
├── database.py                   # SQLAlchemy engine & session
├── main.py                       # FastAPI backend (37+ endpoints)
├── models.py                     # 11 database table models
├── requirements.txt              # Python dependencies
├── dashboard.py                  # 🏛️ Admin Dashboard (Streamlit)
├── farmer_dashboard.py           # 🌾 Farmer Portal (Streamlit)
├── field_agent_dashboard.py      # 🌿 Field Agent Portal (Streamlit)
├── recommendation_engine.py      # AI recommendation logic
├── image_analyzer.py             # Crop image AI analysis
├── satellite_service.py          # NASA/Sentinel satellite integration
├── weather_service.py            # Open-Meteo weather data
├── soil_analyzer.py              # Soil analysis engine
├── data_pipeline.py              # Data processing pipeline
├── seed_growth_stages.py         # Seed growth stage reference data
├── generate_ati_pitch.py         # ATI BYS pitch deck generator (v4)
├── generate_pitch_deck.py        # Investor pitch deck generator
├── hardware/
│   ├── terasync_firmware.ino     # ESP32 firmware (v3.1)
│   ├── terasync_device_enclosure.scad  # 3D printable enclosure
│   └── TERASYNC_SENSOR_DEVICE_SPEC.md  # Hardware specification
├── docs/
│   ├── TERASYNC_BUSINESS_PLAN.md # Full business plan
│   ├── PRESENTATION_BRIEF.md     # Pitch presentation guide
│   ├── content2.txt              # Non-technical project brief
│   ├── SESSION_LOG.md            # Development session logs
│   └── CHAT_SESSION_2026_03_04.md
└── migrations/
    ├── env.py
    └── versions/                 # Auto-generated migrations
```

---

*TeraSync v4.0 · March 2026 — Helping Ethiopian Farmers Grow More 🇪🇹*
