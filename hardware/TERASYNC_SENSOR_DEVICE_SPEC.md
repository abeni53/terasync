# TeraSync Soil Sensor Device — Hardware Specification & Prototype Guide
> **Version:** 3.1 — March 2026  
> **Project:** TeraSync — Smart Soil Monitoring & Crop Recommendation System  
> **Purpose:** Self-powered, stake-mounted soil sensor — records locally, agent transfers data manually (NO WiFi — rural Ethiopia)

---

## 1. WHAT THE DEVICE MEASURES

TeraSync's `SensorReading` model tracks 6 soil parameters, but **not all need physical sensors**:

| # | Parameter | DB Column | Unit | Source | Why It Matters |
|---|-----------|-----------|------|--------|----------------|
| 1 | **Soil Temperature** | `temp` | °C | 🛰️ **TeraSync API** (satellite) | Affects nutrient uptake, germination timing |
| 2 | **Soil pH** | `ph` | pH | 📡 **DEVICE SENSOR** | Determines soil acidity/alkalinity, crop suitability |
| 3 | **Nitrogen (N)** | `n` | mg/kg | 📡 **DEVICE SENSOR** | Essential for leaf growth, chlorophyll |
| 4 | **Phosphorus (P)** | `p` | mg/kg | 📡 **DEVICE SENSOR** | Root development, flowering |
| 5 | **Potassium (K)** | `k` | mg/kg | 📡 **DEVICE SENSOR** | Disease resistance, water regulation |
| 6 | **Soil Moisture** | `moisture` | % | 🛰️ **TeraSync API** (satellite) | Irrigation decisions, drought assessment |

### Hybrid Mode Architecture — Corrected Data Flow (No WiFi)
```
  ┌──────────────────────────────────────────────────────────────────┐
  │              TeraSync HYBRID DATA FLOW (v3.1 — No WiFi)         │
  │                                                                  │
  │  DEVICE (in field)     FIELD AGENT        TeraSync SERVER       │
  │  ┌──────────────┐    ┌─────────────┐    ┌──────────────────┐    │
  │  │ pH = 6.8     │    │ Reads OLED  │    │ Agent enters     │    │
  │  │ N  = 45 mg/kg│───▶│ OR USB-C    │───▶│ data via Field   │    │
  │  │ P  = 32 mg/kg│    │ CSV download│    │ Agent Dashboard  │    │
  │  │ K  = 180mg/kg│    │             │    │                  │    │
  │  │ (SPIFFS local│    └─────────────┘    │ Server fetches:  │    │
  │  │  storage)    │                       │ → Temp = 22.5°C  │    │
  │  └──────────────┘                       │ → Moisture = 34% │    │
  │                                         │ (satellite data) │    │
  │                                         │                  │    │
  │  NO WiFi needed!                        │ MERGED → DB      │    │
  │  Rural Ethiopia has                     │ data_source:     │    │
  │  no WiFi coverage                       │   "hybrid"       │    │
  │                                         └──────────────────┘    │
  └──────────────────────────────────────────────────────────────────┘
```

> **Key Clarification:** The device does NOT use WiFi — rural Ethiopian farms have no internet coverage. It reads pH + NPK from soil and **stores readings locally on SPIFFS flash memory**. The field agent reads values from the OLED screen or downloads them via USB-C serial cable. The agent then manually enters the data into the **TeraSync Field Agent Dashboard**. The server fetches temperature and moisture from satellite data sources (NASA POWER API / Open-Meteo) using the farm's GPS coordinates, and merges all 6 values into one `SensorReading` record with `data_source = "hybrid"`.

> **GPS:** Comes from the field agent's smartphone (not from the device).

---

## 2. DEVICE DESIGN — Stake-Mounted Solar Sensor

### v3.0 Design Overview (matches reference image)

```
    ┌────────────┐
    │ ▓▓▓▓▓▓▓▓▓ │  ← Solar Panel (5V, 1W)
    │ ▓▓▓▓▓▓▓▓▓ │     Trickle-charges LiPo for recording
    ├────────────┤
    │            │  ← Black IP68 Enclosure (60×60×45mm)
    │ ┌────────┐ │
    │ │  OLED  │ │  ← 0.96" OLED Display (front face)
    │ └────────┘ │     Shows pH, N, P, K values
    │  TeraSync  │  ← Branding label
    │ pH+NPK Sen │
    │  [USB-C]───│──── USB-C port (charging + data download)
    ├────┬──┬────┤
    │    │  │    │  ← Prong guide tubes (sealed)
    │    │  │    │
    │    │  │    │  ← 2× Stainless Steel NPK Prongs
    │    │  │    │     (5mm dia, 150mm long, 30mm apart)
    │    │  │    │
    │    ▽  ▽    │  ← Pointed tips (go into soil)
    │            │
    ◉            │  ← pH Probe (silver bulb on cable)
    │            │     Hangs beside prongs, goes into soil
    ◯            │  ← Glass tip (pointed)
```

### Key Design Features
| Feature | Detail |
|---------|--------|
| **Form factor** | Compact box on metal stake prongs (portable, plant anywhere) |
| **Power** | 5V 1W solar panel → TP4056 → 3.7V LiPo (1500mAh) — self-sustaining |
| **Connectivity** | **NONE (no WiFi)** — rural Ethiopia has no internet coverage |
| **Data transfer** | Agent reads OLED screen OR downloads CSV via USB-C serial cable |
| **Display** | SSD1306 0.96" OLED on front face (pH, N, P, K, battery, record count) |
| **Waterproofing** | IP68 — fully sealed, O-ring gasket, potted cable entries |
| **Probes** | 2 NPK prongs (integrated through bottom) + 1 pH bulb (on cable) |
| **Storage** | SPIFFS flash (1MB) — stores ~200+ readings locally |
| **Enclosure** | 3D printed PETG (black), post-sealed with silicone |
| **Weight** | ~170g (without soil on prongs) |
| **Field life** | Solar keeps battery topped up; records every 30min automatically |

---

## 3. SENSORS — Only 2 Physical Sensors Needed!

### Budget Prototype (~$30–50 USD) — Perfect for Thesis Demo

| Parameter | Sensor | Model | Interface | Price | Accuracy |
|-----------|--------|-------|-----------|-------|----------|
| **pH** | Analog pH Sensor Kit | **SEN0161 (DFRobot)** or **E-201-C** electrode + BNC board | Analog (via ADS1115 ADC) | $12–18 | ±0.1 pH |
| **Nitrogen (N)** | NPK Soil Sensor (RS485) | **JXBS-3001-NPK** or **RS485 NPK Sensor** | RS485 (Modbus) | $15–25 | ±2% |
| **Phosphorus (P)** | *(same sensor)* | Combined in NPK sensor above | RS485 | included | ±2% |
| **Potassium (K)** | *(same sensor)* | Combined in NPK sensor above | RS485 | included | ±2% |
| ~~Temperature~~ | ~~DS18B20~~ | **NOT NEEDED** — TeraSync server provides from satellite data | — | $0 | — |
| ~~Moisture~~ | ~~Capacitive v1.2~~ | **NOT NEEDED** — TeraSync server provides from satellite data | — | $0 | — |

> **Cost Saving:** By leveraging satellite data (served via our API), we eliminate 2 sensors (~$5–7 savings) and reduce complexity. The device becomes smaller, cheaper, and more reliable.

### Higher Accuracy Option (~$80–130 USD)

| Parameter | Sensor | Model | Notes |
|-----------|--------|-------|-------|
| pH | Industrial pH Probe | **Atlas Scientific pH Kit** | Lab-grade, ±0.002 pH, I2C |
| NPK | Industrial NPK | **JXCT NPK (RS485)** | Stainless steel, field-rated |

---

## 4. MICROCONTROLLER SELECTION

### Recommended: **ESP32 DevKit V1** ($5–8)

| Feature | Why |
|---------|-----|
| **WiFi/BT built-in** | Not used for data transfer, but available for future |
| 18 ADC channels | Enough for pH via ADS1115 |
| 3 UART ports | One for RS485 NPK sensor |
| GPIO pins: 34 | Plenty for all sensors + UI |
| 3.3V + 5V | Compatible with all sensors |
| Deep sleep: ~10µA | Solar can keep it alive indefinitely |
| SPIFFS: 1MB flash | Stores 200+ readings locally |
| Cost | $5–8 on AliExpress/Amazon |

### Why ESP32 for v3.1 (even without WiFi):
- **Cheapest** MCU with SPIFFS, 3 UARTs, I2C, deep sleep, and USB serial
- **Deep sleep** between readings = solar panel easily keeps battery charged
- **SPIFFS flash** stores readings locally until agent downloads
- **USB serial** for data download via USB-C cable to laptop
- WiFi capability exists but is **intentionally disabled** (rural Ethiopia has no coverage)
- Future option: if coverage improves, WiFi can be enabled with a firmware update

---

## 5. ADDITIONAL COMPONENTS NEEDED

| Component | Purpose | Price |
|-----------|---------|-------|
| **MAX485 Module** (TTL to RS485) | Interface for NPK sensor | $1–2 |
| **ADS1115** (16-bit ADC) | Better analog accuracy for pH sensor | $2–3 |
| **5V 1W Mini Solar Panel** (80×60mm) | Self-charging power source | $3–5 |
| **TP4056 Charge Module** (USB-C) | Manages LiPo charging (solar + USB backup) | $1 |
| **3.7V LiPo Battery** (1500mAh flat) | Stores power, fits 40×40×5mm | $4–6 |
| **128x64 OLED Display** (SSD1306) | Shows pH, N, P, K, battery, record count on front face | $3–5 |
| **Push Button** (×1) | READ/DOWNLOAD combo button (short=read, long=USB download) | $0.25 |
| **Status LED** (×1, RGB) | Battery/reading status indicator | $0.30 |
| **Waterproof Enclosure** | 3D printed PETG (black), see `.scad` file | ~$3 filament |
| **O-ring Gasket** (60mm square) | IP68 seal between box and lid | $0.50 |
| **Stainless Steel Rods** (5mm × 150mm, ×2) | NPK soil prongs (electrodes) | $2–3 |
| **pH Probe Cable** (BNC, 1m) | Connects pH bulb to ADS1115 board | included with SEN0161 |
| **Silicone Sealant** | Seal prong exits, cable entries | $1 |
| **Wires, connectors** | Internal wiring | $2–3 |

### Total BOM (Bill of Materials) — Budget Option
| Category | Cost |
|----------|------|
| Sensors (2 physical: pH + NPK) | $27–43 |
| Microcontroller (ESP32) | $5–8 |
| Solar + power system | $8–12 |
| Display + UI (OLED, button, LED) | $4–6 |
| Enclosure + hardware (print, rods, seals) | $7–10 |
| **TOTAL** | **$49–75** |

> **v3.1 vs v3.0:** Removed WiFi antenna ($1–2) and simplified design. Solar panel provides power for local recording only. No internet required — perfect for rural Ethiopia where WiFi coverage doesn’t exist.

---

## 6. COMPLETE WIRING DIAGRAM

```
                    ┌──────────────────────────────┐
                    │        ESP32 DevKit V1       │
                    │    (WiFi disabled — local     │
                    │     recording only)           │
                    │                              │
  pH Probe ────────┤ GPIO36 (ADC1_CH0, via ADS1115)│
  (BNC → ADS1115)  │                              │
                    │                              │
  NPK Prongs ──┐   │                              │
  (RS485)      │   │                              │
       ┌───────┘   │                              │
  MAX485 Module ───┤ GPIO16 (RX2) ← RO            │
                   ┤ GPIO17 (TX2) → DI            │
                   ┤ GPIO5  → DE+RE (direction)    │
                    │                              │
  ADS1115 ─────────┤ GPIO21 (SDA) — I2C           │
  (16-bit ADC)     ┤ GPIO22 (SCL) — I2C           │
                    │                              │
  OLED Display ────┤ GPIO21 (SDA) — I2C (shared)  │
  (SSD1306)        ┤ GPIO22 (SCL) — I2C (shared)  │
                    │                              │
  Button ──────────┤ GPIO12 (INPUT_PULLUP)         │
  RGB LED ─────────┤ GPIO25 (R), 26 (G), 27 (B)   │
                    │                              │
  Battery ─────────┤ VIN (3.7V → onboard regulator)│
                    └──────────────────────────────┘

  SOLAR POWER PATH:
  Solar Panel (5V 1W) → TP4056 (charge controller)
                             │
                             ├──→ LiPo 3.7V 1500mAh (stores energy)
                             │
                             └──→ ESP32 VIN (powers everything)
                                  └──→ Sensor VCC (5V from solar/battery)

  USB-C BACKUP:
  USB-C port on TP4056 → charges battery when no sun
                       → also allows CSV data download via serial

  ❌ REMOVED (provided by TeraSync server from satellite data):
  ─── DS18B20 (GPIO4) — Temperature
  ─── Capacitive v1.2 (ADS1115 CH1) — Moisture
```

### Pin Assignment Table

| Pin | Connected To | Protocol | Notes |
|-----|-------------|----------|-------|
| GPIO36 | ADS1115 CH0 (pH) | I2C | Via ADS1115 for 16-bit precision |
| GPIO16 | MAX485 RO | UART2 RX | NPK sensor receive |
| GPIO17 | MAX485 DI | UART2 TX | NPK sensor transmit |
| GPIO5 | MAX485 DE+RE | Digital | RS485 direction control |
| GPIO21 | ADS1115 SDA + OLED SDA | I2C | Shared bus |
| GPIO22 | ADS1115 SCL + OLED SCL | I2C | Shared bus |
| GPIO12 | Push Button | Digital | Short=READ, Long=DOWNLOAD |
| GPIO25 | LED Red | Digital | Error / low battery |
| GPIO26 | LED Green | Digital | Ready / success |
| GPIO27 | LED Blue | Digital | Reading in progress |
| GPIO34 | Battery voltage divider | ADC | Monitor charge level |
| ~~GPIO4~~ | ~~DS18B20~~ | ~~1-Wire~~ | **Removed** — server provides temp |
| ~~GPIO39~~ | ~~Moisture ADC~~ | ~~I2C~~ | **Removed** — server provides moisture |

---

## 7. HOW THE DEVICE WORKS (User Flow)

```
  Field Agent Plants Device in Soil
           │
           ▼
  ┌──────────────────────────────────┐
  │ 1. Stake device into soil        │ → Push NPK prongs 15cm deep
  │    (push prongs into ground)     │ → Hang pH bulb in adjacent soil hole
  │                                  │ → Solar panel facing up/south
  └─────────┬────────────────────────┘
            │
            ▼
  ┌──────────────────────────────────┐
  │ 2. Device auto-wakes             │ → Solar charges battery
  │    (solar powers on)             │ → OLED shows "TeraSync v3.1"
  │    OR press button to wake       │ → Ready to record!
  └─────────┬────────────────────────┘
            │
            ▼
  ┌──────────────────────────────────┐
  │ 3. Press button (short press)    │ → Blue LED blinks (reading...)
  │    = READ sensors                │ → Reads pH from ADS1115
  │                                  │ → Reads N, P, K from RS485
  │                                  │ → Takes 5–10 seconds
  └─────────┬────────────────────────┘
            │
            ▼
  ┌──────────────────────────────────┐
  │ 4. OLED Display Shows:          │
  │    ┌──────────────────────────┐  │
  │    │  TeraSync v3.1  R:24   │  │
  │    │ ─────────────────────── │  │
  │    │  pH:  6.8               │  │
  │    │  N:   45 mg/kg          │  │
  │    │  P:   32 mg/kg          │  │
  │    │  K:   180 mg/kg         │  │
  │    │ ─────────────────────── │  │
  │    │  🔋 85%  ☀️ Charging     │  │
  │    │  Temp+Moist: via Server │  │
  │    └──────────────────────────┘  │
  └─────────┬────────────────────────┘
            │
            ▼
  ┌──────────────────────────────────┐
  │ 5. Reading stored locally!       │ → Saved to SPIFFS flash
  │    Auto-records every 30 min     │ → Stores up to 200+ readings
  │                                  │
  │    Agent collects data by:       │
  │    a) Reading OLED screen values  │ → Enter into dashboard manually
  │    b) USB-C cable to laptop       │ → Long press = download CSV
  │       (open serial monitor)       │ → Copy CSV into dashboard
  └─────────┬────────────────────────┘
            │
            ▼
  ┌──────────────────────────────────┐
  │ 6. Agent enters data into        │
  │    TeraSync Field Agent           │
  │    Dashboard (port 8503)          │
  │    → Server auto-fills temp &    │
  │      moisture from satellite!    │
  │    → Complete 6-param reading    │
  │      in SensorReading database   │
  └──────────────────────────────────┘
```

### Auto-Read Mode (Unattended Local Recording)
When planted in the field with solar power, the device:
1. Wakes from deep sleep every 30 minutes
2. Reads pH + NPK sensors automatically
3. Stores reading locally in SPIFFS flash memory
4. Goes back to deep sleep (draws ~10µA)
5. Solar panel keeps battery charged indefinitely
6. Agent visits periodically to collect readings!

---

## 8. PHYSICAL DIMENSIONS & ENCLOSURE DESIGN

```
  FRONT VIEW                    SIDE VIEW

    ┌────────────┐    ┌──┐
    │ ▓▓▓▓▓▓▓▓▓ │    │▓▓│ ← solar panel (6mm)
    ├────────────┤    ├──┤
    │  ┌──────┐  │    │  │
    │  │ OLED │  │    │  │ 45mm (box)
    │  └──────┘  │    │  │
    │  TeraSync  │    │  │
    ├────┬──┬────┤    ├──┤
    │    │  │    │    ││││
    │    │  │    │    ││││
    │    │  │    │    ││││ 150mm (prongs)
    │    │  │    │    ││││
    │    ▼  ▼    │    │▼▼│
       60mm              60mm

  TOP VIEW (solar panel)
  ┌──────────────┐
  │ ▓▓▓▓▓▓▓▓▓▓ │ ← solar cells
  │ ▓▓▓▓▓▓▓▓▓▓ │
  │ ▓▓▓▓▓▓▓▓▓▓ │
  └──────────────┘

  BOTTOM VIEW
  ┌──────────────┐
  │              │
  │    ◉    ◉   │ ← NPK prong pass-through (sealed)
  │              │ ← pH cable exit (left side, sealed)
  └──────────────┘
```

### Enclosure Specs
| Dimension | Value |
|-----------|-------|
| Box size | **60 × 60 × 45 mm** (very compact!) |
| Prong length | 150 mm (go into soil) |
| Prong diameter | 5 mm stainless steel |
| Prong separation | 30 mm center-to-center |
| Wall thickness | 2.5 mm |
| Material | **PETG** (3D printed, black — UV & water resistant) |
| IP Rating | **IP68** (fully waterproof — sealed gasket + silicone) |
| Color | **Black** (professional look, UV resistant) |
| Solar panel | Integrated into lid, ~50×50mm active area |
| Display | 0.96" OLED behind sealed front window |
| Gasket | Silicone O-ring in lid groove |
| Cable entry | pH cable through left side (potted with silicone) |
| Total height | ~200mm (box + prongs) |
| Total weight | ~170g |

---

## 9. 3D PRINTING INSTRUCTIONS

### File: `terasync_device_enclosure.scad` (see companion file)

1. **Software needed:** [OpenSCAD](https://openscad.org/) (free, open-source)
2. Open `terasync_device_enclosure.scad` in OpenSCAD
3. Change `DISPLAY_MODE` at the top:
   - **1** = Assembled device planted in soil (with soil block)
   - **2** = **Exploded view** (all parts separated with labels — best for presentations!)
   - **3** = Transparent X-ray (see internals through shell)
   - **4** = Enclosure + lid only (for STL export/printing)
   - **5** = Internal components only
   - **6** = Side angle view (matches reference photo)
4. Press F5 to preview, F6 to render
5. Export as STL: File → Export → STL
6. Slice in **Cura** or **PrusaSlicer** with these settings:

| Setting | Value |
|---------|-------|
| Layer height | 0.2 mm |
| Infill | 25% (for water resistance) |
| Supports | Yes (for cable hole, prong guides) |
| Material | **PETG black** (weather resistant) or ASA |
| Nozzle | 0.4 mm |
| Print time | ~2–3 hours (box) + ~1 hour (lid) |

### Post-Print Waterproofing:
1. Seal the lid gasket groove with silicone O-ring
2. Apply silicone sealant around prong entry points
3. Pot the pH cable exit with marine-grade silicone
4. Apply thin coat of XTC-3D or epoxy on exterior for IP68
5. Test: submerge in water for 30 min, check for leaks

---

## 10. SENSOR PURCHASE LINKS (AliExpress / Amazon)

| Component | Search Term | ~Price |
|-----------|-------------|--------|
| pH Sensor Kit | "DFRobot SEN0161 pH sensor Arduino" or "analog pH sensor BNC" | $12–18 |
| NPK Soil Sensor | "RS485 soil NPK sensor Modbus" or "JXBS-3001-NPK" | $15–25 |
| ESP32 DevKit V1 | "ESP32 DevKit V1 CP2102" | $5–8 |
| ADS1115 | "ADS1115 16-bit ADC module I2C" | $2–3 |
| MAX485 Module | "MAX485 RS485 TTL module" | $1 |
| SSD1306 OLED 0.96" | "SSD1306 128x64 OLED I2C" | $3–5 |
| 5V 1W Mini Solar Panel | "5V 1W mini solar panel 80x60mm" | $3–5 |
| TP4056 USB-C | "TP4056 type-C lithium charger module" | $1 |
| 3.7V 1500mAh LiPo | "3.7V 1500mAh flat lithium polymer battery 40x40" | $4–6 |
| Stainless Steel Rod 5mm | "stainless steel rod 5mm 150mm" (×2) | $2–3 |
| Silicone O-ring 60mm | "60mm square silicone gasket" | $0.50 |
| PETG Filament (black) | "PETG 1.75mm black filament" | ~$3 (for this print) |

> ❌ **Removed from BOM:** DS18B20 (~$3), Capacitive moisture sensor (~$3), MT3608 boost converter (~$1), Toggle switch ($0.50), SMA WiFi antenna ($1–2) — not needed! WiFi is impossible in rural Ethiopia.

**Total order: ~$49–75** (buy from AliExpress for cheaper, Amazon for faster)

---

## 11. FIRMWARE OVERVIEW (ESP32 Arduino Code)

See `terasync_firmware.ino` for the complete code. Key features:

### v3.1 Firmware Features (No WiFi):
1. **Local recording** — reads pH + NPK, stores in SPIFFS flash memory
2. **OLED display** — shows readings, battery level, record count
3. **USB-C download** — long press button dumps all readings as CSV via serial
4. **Solar charging monitor** — reads battery voltage via GPIO34 ADC
5. **Auto-read mode** — wakes every 30 minutes, reads, stores, sleeps
6. **Deep sleep** — draws only ~10µA between readings (solar easily compensates)
7. **No WiFi** — rural Ethiopia has no internet; data transferred manually by agent

### Data Flow:
```
  Device reads pH + NPK
       │
       ├──▶ Store locally in SPIFFS flash memory
       │
       ├──[Agent visits]──▶ Reads OLED screen values
       │                     OR plugs USB-C cable to laptop
       │                     Long press = download CSV
       │
       └──[Agent enters data]──▶ TeraSync Field Agent Dashboard
                                   Server adds temp + moisture
                                   from satellite data
```

---

## 12. THESIS PRESENTATION TIPS

When presenting the hardware prototype:

1. **Show the exploded 3D view** — Use `DISPLAY_MODE = 2` in OpenSCAD to show all parts separated with component labels
2. **Show the soil-planted view** — `DISPLAY_MODE = 1` shows the device staked into brown soil
3. **Show the X-ray view** — `DISPLAY_MODE = 3` to see internal components through the casing
4. **Explain the data flow** — "The device reads pH and NPK, stores locally. The field agent reads the OLED or downloads via USB-C. They enter data into the TeraSync dashboard. The server fills temperature and moisture **from satellite data** — making it a true hybrid IoT system!"
5. **Cost argument** — "$49–75 device + free satellite data = complete 6-parameter soil analysis. Commercial soil testers cost $500+!"
6. **Solar argument** — "Self-powered by solar — can be left in the field for weeks, recording automatically every 30 minutes"
7. **No WiFi is realistic** — "Rural Ethiopian farms have no internet coverage. Our design works offline — the field agent bridges the gap!"
8. **Demo the workflow** — stake in soil → press button → values on OLED → agent reads + enters into dashboard

### Key v3.1 Advantages Over v2.0:
| Feature | v2.0 (old) | v3.1 (new) |
|---------|-----------|------------|
| Form factor | Handheld green box | Stake-mounted black device |
| Power | USB-C charged LiPo | **Solar + LiPo** (self-sustaining) |
| Data transfer | Manual entry into dashboard | **Local SPIFFS + OLED + USB-C** |
| Connectivity | None (manual only) | **None** (WiFi impossible in rural Ethiopia) |
| Waterproofing | IP54 (splash) | **IP68** (submersible) |
| Operation | Agent must be present | **Unattended recording** (auto-read every 30min) |
| Enclosure size | 130 × 90 × 42 mm | **60 × 60 × 45 mm** (much smaller) |
| Probes | External cables | **Integrated prongs** through bottom |
| Storage | None | **200+ readings** in SPIFFS flash |

---

## 13. ALTERNATIVE: If You Can't Build Hardware

If time or budget is tight, you can:
1. **3D print just the enclosure** — shows the design/concept (Mode 4)
2. **Use the sensor simulator** (`sensor_simulator.py`) to generate realistic data
3. **Present the CAD model** — rotate the exploded view (Mode 2) in OpenSCAD during presentation
4. **Show the BOM & cost table** — proves you know exactly what's needed and it's affordable
5. **Mark "hardware deployment" as future work** in your thesis

This is completely acceptable for a Computer Science thesis — the software system IS the main contribution. The hardware design shows you've thought through the complete IoT pipeline.
