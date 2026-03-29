"""
TeraSync — Crop Image Analysis Engine
Analyzes uploaded field/crop photos to detect:
  - Vegetation health (greenness / chlorophyll index)
  - Disease indicators (brown/yellow patches)
  - Soil exposure (bare ground)
  - Drought stress (wilting indicators)
  - Overall crop health score

Uses PIL-based color analysis — no external API required.
"""

import io
import math
from PIL import Image, ImageStat, ImageFilter
from collections import Counter


# ─────────────────────────────────────────────
#  Ethiopian Farmland Locations (All Regions)
# ─────────────────────────────────────────────

ETHIOPIA_FARMLANDS = [
    # ── OROMIA REGION ──
    {
        "name": "Meki – Dugda Woreda",
        "lat": 8.1500, "lon": 38.8200,
        "altitude": 1636, "region": "Oromia",
        "zone": "East Shewa",
        "crop_type": "Wheat / Teff",
        "description": "Rift Valley irrigated agriculture along Lake Ziway basin",
    },
    {
        "name": "Adama / Nazret",
        "lat": 8.5400, "lon": 39.2700,
        "altitude": 1712, "region": "Oromia",
        "zone": "East Shewa",
        "crop_type": "Teff / Maize",
        "description": "Major agricultural hub in the Central Rift Valley",
    },
    {
        "name": "Bishoftu / Debre Zeit",
        "lat": 8.7520, "lon": 38.9860,
        "altitude": 1920, "region": "Oromia",
        "zone": "East Shewa",
        "crop_type": "Vegetables / Teff",
        "description": "Highland agriculture with volcanic lake-fed irrigation",
    },
    {
        "name": "Asella – Arsi Zone",
        "lat": 7.9500, "lon": 39.1300,
        "altitude": 2430, "region": "Oromia",
        "zone": "Arsi",
        "crop_type": "Wheat / Barley",
        "description": "Ethiopia's breadbasket — prime wheat and barley highlands",
    },
    {
        "name": "Jimma – Coffee Highlands",
        "lat": 7.6700, "lon": 36.8300,
        "altitude": 1780, "region": "Oromia",
        "zone": "Jimma",
        "crop_type": "Coffee / Spices",
        "description": "Origin of Arabica coffee — lush green forest-agriculture mix",
    },
    {
        "name": "Bale Robe – Bale Zone",
        "lat": 7.1300, "lon": 40.0000,
        "altitude": 2480, "region": "Oromia",
        "zone": "Bale",
        "crop_type": "Wheat / Barley",
        "description": "Highland wheat belt near Bale Mountains National Park",
    },
    {
        "name": "Shashemene",
        "lat": 7.2000, "lon": 38.5800,
        "altitude": 1672, "region": "Oromia",
        "zone": "West Arsi",
        "crop_type": "Maize / Haricot bean",
        "description": "Fertile mid-altitude farmland in the southern Rift Valley",
    },
    {
        "name": "Ambo",
        "lat": 8.9800, "lon": 37.8500,
        "altitude": 2101, "region": "Oromia",
        "zone": "West Shewa",
        "crop_type": "Teff / Wheat",
        "description": "Western highland farming with rich volcanic soils",
    },
    {
        "name": "Nekemte",
        "lat": 9.0900, "lon": 36.5500,
        "altitude": 2088, "region": "Oromia",
        "zone": "East Wollega",
        "crop_type": "Maize / Coffee",
        "description": "Transitional highland-lowland agriculture zone",
    },
    {
        "name": "Haramaya – East Hararghe",
        "lat": 9.4100, "lon": 42.0000,
        "altitude": 1980, "region": "Oromia",
        "zone": "East Hararghe",
        "crop_type": "Sorghum / Chat / Groundnut",
        "description": "Semi-arid farming with Haramaya University research station",
    },
    {
        "name": "Batu / Ziway",
        "lat": 7.9330, "lon": 38.7170,
        "altitude": 1640, "region": "Oromia",
        "zone": "East Shewa",
        "crop_type": "Horticulture / Onion",
        "description": "Lake Ziway shore irrigation-based vegetable farming",
    },
    {
        "name": "Woliso",
        "lat": 8.5340, "lon": 37.9730,
        "altitude": 2060, "region": "Oromia",
        "zone": "South-West Shewa",
        "crop_type": "Teff / Chickpea",
        "description": "Rich highland soils at the edge of the Rift Valley escarpment",
    },

    # ── AMHARA REGION ──
    {
        "name": "Bahir Dar – Lake Tana",
        "lat": 11.5936, "lon": 37.3886,
        "altitude": 1820, "region": "Amhara",
        "zone": "West Gojjam",
        "crop_type": "Rice / Teff / Maize",
        "description": "Major farming zone around Lake Tana with rice paddy irrigation",
    },
    {
        "name": "Debre Birhan",
        "lat": 9.6800, "lon": 39.5300,
        "altitude": 2840, "region": "Amhara",
        "zone": "North Shewa",
        "crop_type": "Barley / Faba bean / Wheat",
        "description": "Cool highland farming — center for barley and pulse crops",
    },
    {
        "name": "Gondar – Fertile Lowlands",
        "lat": 12.6030, "lon": 37.4521,
        "altitude": 2133, "region": "Amhara",
        "zone": "Central Gondar",
        "crop_type": "Teff / Sorghum / Sesame",
        "description": "Historic highland farming with terraced agriculture traditions",
    },
    {
        "name": "Dessie – Wollo",
        "lat": 11.1333, "lon": 39.6333,
        "altitude": 2470, "region": "Amhara",
        "zone": "South Wollo",
        "crop_type": "Wheat / Barley / Lentil",
        "description": "Highland pulse and cereal belt with diversified farming",
    },
    {
        "name": "Debre Markos",
        "lat": 10.3500, "lon": 37.7333,
        "altitude": 2446, "region": "Amhara",
        "zone": "East Gojjam",
        "crop_type": "Teff / Finger millet / Maize",
        "description": "Teff heartland of Ethiopia — prime production zone",
    },
    {
        "name": "Kombolcha",
        "lat": 11.0833, "lon": 39.7333,
        "altitude": 1842, "region": "Amhara",
        "zone": "South Wollo",
        "crop_type": "Sorghum / Maize / Chickpea",
        "description": "Agro-industrial corridor with intensive farming",
    },

    # ── TIGRAY REGION ──
    {
        "name": "Mekelle Area",
        "lat": 13.4967, "lon": 39.4753,
        "altitude": 2254, "region": "Tigray",
        "zone": "Southern Tigray",
        "crop_type": "Wheat / Barley / Teff",
        "description": "Terraced highland agriculture with ancient irrigation canals",
    },
    {
        "name": "Axum – Agricultural Plains",
        "lat": 14.1209, "lon": 38.7469,
        "altitude": 2131, "region": "Tigray",
        "zone": "Central Tigray",
        "crop_type": "Teff / Finger millet",
        "description": "Ancient farming area with conservation agriculture practices",
    },
    {
        "name": "Adwa",
        "lat": 14.1667, "lon": 38.9000,
        "altitude": 1907, "region": "Tigray",
        "zone": "Central Tigray",
        "crop_type": "Sorghum / Teff / Sesame",
        "description": "Semi-arid farming with water harvesting micro-dams",
    },
    {
        "name": "Shire / Inda Selassie",
        "lat": 14.1000, "lon": 38.2833,
        "altitude": 1953, "region": "Tigray",
        "zone": "North Western Tigray",
        "crop_type": "Sesame / Sorghum / Cotton",
        "description": "Lowland cash crop farming transitioning to mechanized agriculture",
    },

    # ── SOUTH ETHIOPIA / SOUTH WEST ETHIOPIA / CENTRAL ETHIOPIA ──
    {
        "name": "Hawassa – Sidama",
        "lat": 7.0622, "lon": 38.4763,
        "altitude": 1708, "region": "Sidama",
        "zone": "Sidama",
        "crop_type": "Coffee / Enset / Maize",
        "description": "Enset (false banana) zone with shade-grown coffee agroforestry",
    },
    {
        "name": "Arba Minch – Gamo",
        "lat": 6.0389, "lon": 37.5514,
        "altitude": 1285, "region": "South Ethiopia",
        "zone": "Gamo",
        "crop_type": "Banana / Cotton / Mango",
        "description": "Tropical fruit and cotton farming in the Rift Valley lowlands",
    },
    {
        "name": "Wolaita Sodo",
        "lat": 6.8500, "lon": 37.7500,
        "altitude": 1854, "region": "South Ethiopia",
        "zone": "Wolaita",
        "crop_type": "Enset / Sweet Potato / Teff",
        "description": "Densely populated farming zone — pioneer of enset cultivation",
    },
    {
        "name": "Hosanna – Hadiya",
        "lat": 7.5500, "lon": 37.8500,
        "altitude": 2177, "region": "Central Ethiopia",
        "zone": "Hadiya",
        "crop_type": "Wheat / Enset / Barley",
        "description": "Highland mixed farming with integrated enset-cereal system",
    },

    # ── AFAR REGION ──
    {
        "name": "Awash Fentale – Irrigated",
        "lat": 8.9833, "lon": 39.9500,
        "altitude": 960, "region": "Afar",
        "zone": "Zone 3",
        "crop_type": "Cotton / Sugarcane",
        "description": "Awash River irrigated plantation agriculture — cotton and sugar",
    },
    {
        "name": "Dubti – Tendaho",
        "lat": 11.7333, "lon": 41.0833,
        "altitude": 380, "region": "Afar",
        "zone": "Zone 1",
        "crop_type": "Sugarcane / Cotton",
        "description": "Tendaho sugar plantation — Ethiopia's lowland agro-industry hub",
    },

    # ── BENISHANGUL-GUMUZ ──
    {
        "name": "Assosa",
        "lat": 10.0667, "lon": 34.5333,
        "altitude": 1570, "region": "Benishangul-Gumuz",
        "zone": "Assosa",
        "crop_type": "Soybean / Maize / Sorghum",
        "description": "Emerging commercial farming frontier with fertile soils",
    },
    {
        "name": "Pawe – Resettlement Area",
        "lat": 11.2000, "lon": 36.4167,
        "altitude": 1120, "region": "Benishangul-Gumuz",
        "zone": "Metekel",
        "crop_type": "Maize / Sorghum / Niger seed",
        "description": "Productive farming corridor along the Blue Nile basin",
    },

    # ── GAMBELA ──
    {
        "name": "Gambela Town",
        "lat": 8.2500, "lon": 34.5833,
        "altitude": 526, "region": "Gambela",
        "zone": "Anuak",
        "crop_type": "Rice / Maize / Sorghum",
        "description": "Lowland river-fed agriculture with rain-fed rice potential",
    },

    # ── SOMALI REGION ──
    {
        "name": "Jijiga – Eastern Farming",
        "lat": 9.3500, "lon": 42.7833,
        "altitude": 1609, "region": "Somali",
        "zone": "Fafan",
        "crop_type": "Sorghum / Maize / Chat",
        "description": "Semi-arid agropastoral zone with irrigated pockets",
    },
    {
        "name": "Gode – Shebelle River",
        "lat": 5.9500, "lon": 43.4500,
        "altitude": 295, "region": "Somali",
        "zone": "Shabelle",
        "crop_type": "Maize / Sesame / Onion",
        "description": "Shebelle River flood-recession and irrigated farming",
    },

    # ── HARARI & DIRE DAWA ──
    {
        "name": "Harar – Walled City Farms",
        "lat": 9.3100, "lon": 42.1200,
        "altitude": 1885, "region": "Harari",
        "zone": "Harari",
        "crop_type": "Chat / Coffee / Sorghum",
        "description": "Peri-urban farming around the ancient walled city of Harar",
    },
    {
        "name": "Dire Dawa – Peri-urban",
        "lat": 9.6000, "lon": 41.8500,
        "altitude": 1204, "region": "Dire Dawa",
        "zone": "Dire Dawa",
        "crop_type": "Vegetables / Chat / Fruit",
        "description": "Irrigated peri-urban horticulture and fruit orchards",
    },

    # ── ADDIS ABABA SURROUNDINGS ──
    {
        "name": "Holeta – Research Hub",
        "lat": 9.0600, "lon": 38.4900,
        "altitude": 2400, "region": "Oromia (Addis Ababa Belt)",
        "zone": "Oromia Special Zone",
        "crop_type": "Teff / Wheat / Vegetables",
        "description": "EIAR research center zone — agricultural technology testing ground",
    },
    {
        "name": "Sululta – Highland",
        "lat": 9.1800, "lon": 38.7500,
        "altitude": 2600, "region": "Oromia (Addis Ababa Belt)",
        "zone": "Oromia Special Zone",
        "crop_type": "Dairy / Barley / Vegetables",
        "description": "Cool highland dairy and barley farming supplying Addis Ababa",
    },
]

# Keep backward compatibility alias
OROMIA_FARMLANDS = ETHIOPIA_FARMLANDS


# ─────────────────────────────────────────────
#             Color Classification
# ─────────────────────────────────────────────

def _classify_pixel(r, g, b):
    """Classify a single pixel into vegetation categories."""
    # Brightness
    brightness = (r + g + b) / 3

    # Very dark or very bright → ignore
    if brightness < 20:
        return "shadow"
    if brightness > 240:
        return "sky_or_bright"

    # Green dominance → healthy vegetation
    if g > r and g > b:
        green_excess = g - max(r, b)
        if green_excess > 30:
            if g > 120:
                return "healthy_green"
            else:
                return "dark_green"
        elif green_excess > 10:
            return "moderate_green"

    # Yellow/brown → possible disease or dry crop
    if r > 100 and g > 80 and b < 100:
        if abs(r - g) < 40:
            return "yellow_stress"
        elif r > g:
            return "brown_dry"

    # Brown/orange → bare soil or dead vegetation
    if r > g and r > b and r > 80:
        if g < 100 and b < 80:
            return "bare_soil"

    # Blue-ish → water or sky
    if b > r and b > g and b > 100:
        return "water_or_sky"

    # Gray → uncertain / stone / road
    if abs(r - g) < 20 and abs(g - b) < 20:
        return "gray_neutral"

    return "other"


def _dominant_colors_sample(img, sample_size=5000):
    """Sample pixels and classify them into categories."""
    # Resize for speed
    w, h = img.size
    if w * h > sample_size:
        scale = math.sqrt(sample_size / (w * h))
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))))

    pixels = list(img.getdata())
    categories = Counter()
    for px in pixels:
        if len(px) >= 3:
            cat = _classify_pixel(px[0], px[1], px[2])
            categories[cat] += 1

    total = sum(categories.values()) or 1
    return {k: round(v / total * 100, 1) for k, v in categories.items()}, total


# ─────────────────────────────────────────────
#   Vegetation Index (Excess Green Index)
# ─────────────────────────────────────────────

def _compute_excess_green(img, sample_size=5000):
    """Compute Excess Green Index (ExG) from RGB image.
    ExG = 2*G - R - B,  normalized to 0-255 range.
    Higher values → more vegetation.
    """
    w, h = img.size
    if w * h > sample_size:
        scale = math.sqrt(sample_size / (w * h))
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))))

    pixels = list(img.getdata())
    exg_values = []
    for px in pixels:
        if len(px) >= 3:
            r, g, b = px[0], px[1], px[2]
            total = r + g + b
            if total > 0:
                rn = r / total
                gn = g / total
                bn = b / total
                exg = 2 * gn - rn - bn  # ranges roughly -1 to +1
                exg_values.append(exg)

    if not exg_values:
        return 0.0

    avg_exg = sum(exg_values) / len(exg_values)
    # Map from [-1, 1] → [0, 100]
    score = max(0, min(100, (avg_exg + 0.5) * 100))
    return round(score, 1)


# ─────────────────────────────────────────────
#       Main Analysis Function
# ─────────────────────────────────────────────

def analyze_crop_image(image_bytes: bytes) -> dict:
    """
    Analyze an uploaded crop/field image.

    Returns a comprehensive analysis dictionary with:
      - vegetation_score (0-100)
      - health_grade (A-F)
      - color_distribution (dict of %)
      - disease_risk (low/moderate/high)
      - drought_risk (low/moderate/high)
      - recommendations (list of strings)
      - image_size, dominant_category, etc.
    """
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = img.size

    # 1) Color distribution
    color_dist, total_pixels = _dominant_colors_sample(img)

    # 2) Excess Green Index → vegetation score
    exg_score = _compute_excess_green(img)

    # 3) Key percentages
    healthy_pct = color_dist.get("healthy_green", 0) + color_dist.get("dark_green", 0)
    moderate_pct = color_dist.get("moderate_green", 0)
    total_green = healthy_pct + moderate_pct
    yellow_pct = color_dist.get("yellow_stress", 0)
    brown_pct = color_dist.get("brown_dry", 0) + color_dist.get("bare_soil", 0)
    water_pct = color_dist.get("water_or_sky", 0)

    # 4) Composite health score
    health_score = min(100, round(
        (total_green * 0.8) +
        (exg_score * 0.2) -
        (yellow_pct * 0.5) -
        (brown_pct * 0.3)
    ))
    health_score = max(0, health_score)

    # 5) Grade
    if health_score >= 85:
        grade = "A"
        grade_label = "Excellent"
        grade_color = "#2E7D32"
    elif health_score >= 70:
        grade = "B"
        grade_label = "Good"
        grade_color = "#558B2F"
    elif health_score >= 55:
        grade = "C"
        grade_label = "Fair"
        grade_color = "#F9A825"
    elif health_score >= 35:
        grade = "D"
        grade_label = "Poor"
        grade_color = "#E65100"
    else:
        grade = "F"
        grade_label = "Critical"
        grade_color = "#B71C1C"

    # 6) Disease risk
    if yellow_pct > 25:
        disease_risk = "high"
        disease_desc = "Significant yellow/chlorotic patches detected — possible nutrient deficiency or fungal infection"
    elif yellow_pct > 12:
        disease_risk = "moderate"
        disease_desc = "Some yellowing visible — monitor closely for early blight or nitrogen deficiency"
    else:
        disease_risk = "low"
        disease_desc = "No significant disease indicators detected in the image"

    # 7) Drought risk
    if brown_pct > 30:
        drought_risk = "high"
        drought_desc = "High bare soil / brown vegetation — severe drought stress or post-harvest field"
    elif brown_pct > 15 or (yellow_pct + brown_pct) > 25:
        drought_risk = "moderate"
        drought_desc = "Some dry patches visible — consider irrigation schedule review"
    else:
        drought_risk = "low"
        drought_desc = "Adequate moisture levels indicated by vegetation color"

    # 8) Recommendations
    recommendations = []

    if health_score >= 70:
        recommendations.append("✅ Crop appears healthy — continue current management practices")
    if yellow_pct > 10:
        recommendations.append("⚠️ Apply nitrogen-rich fertilizer (Urea 50 kg/ha) to address yellowing")
    if brown_pct > 20:
        recommendations.append("🚰 Increase irrigation frequency — signs of water stress detected")
    if brown_pct > 40:
        recommendations.append("🌾 Consider soil mulching to retain moisture and reduce bare soil exposure")
    if total_green > 60 and yellow_pct < 5:
        recommendations.append("🌱 Excellent vegetation cover — optimal time for top-dressing fertilizer")
    if total_green < 30 and brown_pct > 30:
        recommendations.append("📋 Schedule field agent visit for detailed soil testing")
        recommendations.append("🌿 Consider cover cropping to improve soil health before next season")
    if water_pct > 15:
        recommendations.append("💧 Waterlogging risk detected — check drainage system")
    if health_score < 40:
        recommendations.append("🔬 Urgent: Collect soil sample and send for lab analysis")
        recommendations.append("📞 Contact local agricultural extension office for pest/disease assessment")

    if not recommendations:
        recommendations.append("📊 Image analysis complete — combine with soil data for best results")

    # 9) Dominant category
    if total_green > 50:
        dominant = "Healthy Vegetation"
    elif total_green > 30:
        dominant = "Mixed Vegetation"
    elif brown_pct > 40:
        dominant = "Bare Soil / Dry Field"
    elif yellow_pct > 20:
        dominant = "Stressed Crop"
    else:
        dominant = "Mixed Terrain"

    return {
        "health_score": health_score,
        "health_grade": grade,
        "health_grade_label": grade_label,
        "health_grade_color": grade_color,
        "vegetation_score": round(exg_score, 1),
        "total_green_pct": round(total_green, 1),
        "healthy_green_pct": round(healthy_pct, 1),
        "yellow_stress_pct": round(yellow_pct, 1),
        "brown_dry_pct": round(brown_pct, 1),
        "water_pct": round(water_pct, 1),
        "dominant_category": dominant,
        "disease_risk": disease_risk,
        "disease_description": disease_desc,
        "drought_risk": drought_risk,
        "drought_description": drought_desc,
        "recommendations": recommendations,
        "image_width": width,
        "image_height": height,
        "pixels_analyzed": total_pixels,
        "color_distribution": color_dist,
    }


# ─────────────────────────────────────────────
#   CROP-AWARE GROWTH STAGE DETECTION
# ─────────────────────────────────────────────

# Knowledge base: what each crop looks like at each stage (color signature)
CROP_STAGE_SIGNATURES = {
    "Teff": [
        {
            "stage_order": 1, "stage_name": "Germination / Seedling",
            "days_min": 0, "days_max": 10,
            "expected_green": (10, 40), "expected_brown": (30, 70),
            "description": "Mostly bare soil with tiny green sprouts emerging",
            "visual_cues": "Thin green lines on brown soil, sparse coverage",
        },
        {
            "stage_order": 2, "stage_name": "Tillering",
            "days_min": 11, "days_max": 35,
            "expected_green": (30, 65), "expected_brown": (10, 40),
            "description": "Dense short green carpet, tillers developing",
            "visual_cues": "Uniform green mat close to ground, thickening stand",
        },
        {
            "stage_order": 3, "stage_name": "Stem Elongation",
            "days_min": 36, "days_max": 55,
            "expected_green": (50, 85), "expected_brown": (5, 25),
            "description": "Tall green stalks, dense canopy covering soil",
            "visual_cues": "Tall grass-like plants, very green, soil barely visible",
        },
        {
            "stage_order": 4, "stage_name": "Heading / Flowering",
            "days_min": 56, "days_max": 75,
            "expected_green": (40, 75), "expected_brown": (5, 20),
            "description": "Seed heads emerging, some light brown/cream panicles visible",
            "visual_cues": "Green with cream/light brown tops, airy panicles",
        },
        {
            "stage_order": 5, "stage_name": "Grain Filling / Maturity",
            "days_min": 76, "days_max": 120,
            "expected_green": (5, 35), "expected_brown": (25, 60),
            "description": "Turning golden-brown, ready for harvest",
            "visual_cues": "Golden brown field, drooping panicles, dry appearance",
        },
    ],
    "Maize": [
        {
            "stage_order": 1, "stage_name": "VE - Emergence",
            "days_min": 0, "days_max": 10,
            "expected_green": (5, 25), "expected_brown": (40, 80),
            "description": "Mostly bare soil with small green spikes emerging",
            "visual_cues": "Rows of tiny green spikes in brown soil, very sparse",
        },
        {
            "stage_order": 2, "stage_name": "V3-V6 - Early Vegetative",
            "days_min": 11, "days_max": 30,
            "expected_green": (20, 55), "expected_brown": (20, 50),
            "description": "Small young plants with 3-6 leaves visible in rows",
            "visual_cues": "Short plants in visible rows, soil still visible between",
        },
        {
            "stage_order": 3, "stage_name": "V8-V12 - Mid Vegetative",
            "days_min": 31, "days_max": 50,
            "expected_green": (45, 80), "expected_brown": (5, 30),
            "description": "Rapid growth, plants knee-to-waist high, rows closing in",
            "visual_cues": "Dense green canopy forming, thick stems visible",
        },
        {
            "stage_order": 4, "stage_name": "VT - Tasseling",
            "days_min": 51, "days_max": 65,
            "expected_green": (55, 90), "expected_brown": (2, 15),
            "description": "Full height, tassels visible at top, very green",
            "visual_cues": "Tall dense green field, light-colored tassels at top",
        },
        {
            "stage_order": 5, "stage_name": "R1-R2 - Silking / Blister",
            "days_min": 66, "days_max": 80,
            "expected_green": (50, 85), "expected_brown": (3, 20),
            "description": "Silk threads on ears, still very green",
            "visual_cues": "Dense green with visible ears, some silk browning",
        },
        {
            "stage_order": 6, "stage_name": "R3-R4 - Milk / Dough",
            "days_min": 81, "days_max": 100,
            "expected_green": (35, 70), "expected_brown": (10, 35),
            "description": "Lower leaves starting to yellow, ears filling",
            "visual_cues": "Green upper canopy, yellowing lower leaves, heavy ears",
        },
        {
            "stage_order": 7, "stage_name": "R5-R6 - Dent / Maturity",
            "days_min": 101, "days_max": 140,
            "expected_green": (5, 30), "expected_brown": (30, 65),
            "description": "Plant drying, leaves brown/yellow, ready for harvest",
            "visual_cues": "Brown/tan stalks, dry husks, field looks dry",
        },
    ],
    "Wheat": [
        {
            "stage_order": 1, "stage_name": "Germination / Seedling",
            "days_min": 0, "days_max": 12,
            "expected_green": (10, 35), "expected_brown": (30, 70),
            "description": "Small green shoots emerging from soil",
            "visual_cues": "Thin green lines in rows on brown soil",
        },
        {
            "stage_order": 2, "stage_name": "Tillering",
            "days_min": 13, "days_max": 40,
            "expected_green": (35, 70), "expected_brown": (10, 35),
            "description": "Bushy plants with multiple stems, green carpet",
            "visual_cues": "Dense green low carpet, soil covered",
        },
        {
            "stage_order": 3, "stage_name": "Stem Elongation / Booting",
            "days_min": 41, "days_max": 65,
            "expected_green": (50, 85), "expected_brown": (3, 20),
            "description": "Tall green stems, flag leaves visible",
            "visual_cues": "Tall upright green stems, dense stand",
        },
        {
            "stage_order": 4, "stage_name": "Heading / Flowering",
            "days_min": 66, "days_max": 85,
            "expected_green": (35, 70), "expected_brown": (5, 25),
            "description": "Wheat heads emerging with golden awns",
            "visual_cues": "Green stalks with golden/light brown heads on top",
        },
        {
            "stage_order": 5, "stage_name": "Grain Filling / Maturity",
            "days_min": 86, "days_max": 130,
            "expected_green": (3, 25), "expected_brown": (35, 70),
            "description": "Turning golden, grain hardening, harvest ready",
            "visual_cues": "Golden-brown field, heavy drooping heads",
        },
    ],
    "Haricot Beans": [
        {
            "stage_order": 1, "stage_name": "Germination / Emergence",
            "days_min": 0, "days_max": 8,
            "expected_green": (5, 25), "expected_brown": (40, 75),
            "description": "Cotyledons pushing through soil",
            "visual_cues": "Pairs of round seed-leaves in soil rows",
        },
        {
            "stage_order": 2, "stage_name": "Seedling / Vegetative",
            "days_min": 9, "days_max": 25,
            "expected_green": (25, 60), "expected_brown": (15, 45),
            "description": "Trifoliate leaves expanding, bushy growth",
            "visual_cues": "Small bushy green plants with broad leaves in rows",
        },
        {
            "stage_order": 3, "stage_name": "Flowering",
            "days_min": 26, "days_max": 45,
            "expected_green": (45, 80), "expected_brown": (5, 25),
            "description": "Full canopy, white/purple flowers visible",
            "visual_cues": "Dense green canopy with small flowers, full cover",
        },
        {
            "stage_order": 4, "stage_name": "Pod Development",
            "days_min": 46, "days_max": 65,
            "expected_green": (35, 70), "expected_brown": (8, 30),
            "description": "Green pods hanging, some lower yellowing",
            "visual_cues": "Green plants with visible long pods, slight yellowing",
        },
        {
            "stage_order": 5, "stage_name": "Pod Filling / Maturity",
            "days_min": 66, "days_max": 90,
            "expected_green": (5, 30), "expected_brown": (30, 65),
            "description": "Pods dry and brown, leaves falling",
            "visual_cues": "Brown dry pods, defoliated stems, harvest ready",
        },
    ],
    "Sorghum": [
        {
            "stage_order": 1, "stage_name": "Emergence",
            "days_min": 0, "days_max": 10,
            "expected_green": (5, 25), "expected_brown": (40, 75),
            "description": "Single shoot pushing through soil",
            "visual_cues": "Scattered green spikes in bare soil",
        },
        {
            "stage_order": 2, "stage_name": "Vegetative Growth",
            "days_min": 11, "days_max": 45,
            "expected_green": (30, 70), "expected_brown": (10, 40),
            "description": "Rapid leaf growth, thick stems forming",
            "visual_cues": "Broad-leaved green plants getting taller",
        },
        {
            "stage_order": 3, "stage_name": "Booting / Heading",
            "days_min": 46, "days_max": 70,
            "expected_green": (45, 85), "expected_brown": (5, 25),
            "description": "Boot swelling, head emerging from leaf sheath",
            "visual_cues": "Very tall green plants, heads starting to emerge",
        },
        {
            "stage_order": 4, "stage_name": "Flowering / Grain Fill",
            "days_min": 71, "days_max": 100,
            "expected_green": (30, 65), "expected_brown": (10, 35),
            "description": "Flower opening, then grain filling in the head",
            "visual_cues": "Green stalks with reddish/brown grain heads",
        },
        {
            "stage_order": 5, "stage_name": "Maturity",
            "days_min": 101, "days_max": 140,
            "expected_green": (5, 25), "expected_brown": (35, 70),
            "description": "Plant drying, grain hard, harvest ready",
            "visual_cues": "Brown stalks, heavy dark grain heads",
        },
    ],
}


def analyze_crop_growth(image_bytes: bytes, crop: str, days_since_planting: int) -> dict:
    """
    Crop-aware image analysis: knows what crop the farmer planted and how many
    days ago, then determines:
      - What growth stage the image shows
      - Whether the crop is on track, behind, or ahead
      - Specific advice for this crop at this stage

    Returns everything from analyze_crop_image() plus growth stage assessment.
    """
    # 1) Run base image analysis
    base = analyze_crop_image(image_bytes)

    green_pct = base["total_green_pct"]
    yellow_pct = base["yellow_stress_pct"]
    brown_pct = base["brown_dry_pct"]

    # 2) Look up crop signatures
    crop_key = None
    for k in CROP_STAGE_SIGNATURES:
        if k.lower() in crop.lower() or crop.lower() in k.lower():
            crop_key = k
            break

    if not crop_key:
        # Unknown crop — return base analysis with "unknown" stage info
        base.update({
            "crop": crop,
            "days_since_planting": days_since_planting,
            "expected_stage": "Unknown",
            "detected_stage": "Unknown",
            "stage_match": "unknown",
            "growth_assessment": f"No growth stage data for '{crop}'. General image analysis provided.",
            "visual_cues_expected": None,
            "stage_advice": base["recommendations"],
        })
        return base

    stages = CROP_STAGE_SIGNATURES[crop_key]

    # 3) Find EXPECTED stage based on days since planting
    expected_stage = None
    for s in stages:
        if s["days_min"] <= days_since_planting <= s["days_max"]:
            expected_stage = s
            break
    if not expected_stage:
        if days_since_planting > stages[-1]["days_max"]:
            expected_stage = {
                "stage_order": len(stages) + 1,
                "stage_name": "Harvest / Post-Maturity",
                "days_min": stages[-1]["days_max"] + 1,
                "days_max": 999,
                "expected_green": (0, 15),
                "expected_brown": (40, 90),
                "description": f"Past maturity at {days_since_planting} days. Time to harvest!",
                "visual_cues": "Dry brown field, harvest-ready",
            }
        else:
            expected_stage = stages[0]

    # 4) DETECT actual stage from image color signature
    #    Compare image's green/brown percentages against each stage's expected range
    best_match = None
    best_score = -999
    for s in stages:
        g_min, g_max = s["expected_green"]
        b_min, b_max = s["expected_brown"]

        # Score: how well does the image match this stage's signature?
        # Closer to the expected range center = higher score
        g_center = (g_min + g_max) / 2
        b_center = (b_min + b_max) / 2

        g_score = max(0, 50 - abs(green_pct - g_center))
        b_score = max(0, 50 - abs(brown_pct - b_center))

        # Bonus if within range
        if g_min <= green_pct <= g_max:
            g_score += 20
        if b_min <= brown_pct <= b_max:
            b_score += 20

        total_score = g_score + b_score
        if total_score > best_score:
            best_score = total_score
            best_match = s

    detected_stage = best_match if best_match else expected_stage

    # 5) Determine stage_match (on_track / behind / ahead)
    if detected_stage["stage_order"] == expected_stage["stage_order"]:
        stage_match = "on_track"
        match_desc = f"✅ Your {crop_key} looks right on track for day {days_since_planting}!"
    elif detected_stage["stage_order"] < expected_stage["stage_order"]:
        stage_match = "behind"
        match_desc = (
            f"⚠️ Your {crop_key} appears to be in '{detected_stage['stage_name']}' "
            f"but should be in '{expected_stage['stage_name']}' by day {days_since_planting}. "
            f"Growth may be delayed — check nutrients, water, and sunlight."
        )
    else:
        stage_match = "ahead"
        match_desc = (
            f"🚀 Your {crop_key} looks ahead of schedule! "
            f"Image suggests '{detected_stage['stage_name']}' while expected is "
            f"'{expected_stage['stage_name']}' at day {days_since_planting}. Great growing conditions!"
        )

    # 6) Build crop-specific advice
    stage_advice = list(base["recommendations"])  # start with generic advice
    if stage_match == "behind":
        stage_advice.insert(0, f"📈 Growth seems behind schedule. Ensure adequate fertilizer for {crop_key}.")
        if yellow_pct > 10:
            stage_advice.append(f"🌿 Yellowing at {detected_stage['stage_name']} stage — likely nitrogen deficiency.")
    elif stage_match == "on_track":
        stage_advice.insert(0, f"✅ {crop_key} growth is on schedule for day {days_since_planting}.")
    elif stage_match == "ahead":
        stage_advice.insert(0, f"🌟 Excellent growth! {crop_key} is developing faster than expected.")

    # Add expected healthy signs
    expected_signs = expected_stage.get("visual_cues") or expected_stage.get("description", "")

    # 7) Return enriched result
    base.update({
        "crop": crop_key,
        "days_since_planting": days_since_planting,
        "expected_stage": expected_stage["stage_name"],
        "expected_stage_order": expected_stage["stage_order"],
        "detected_stage": detected_stage["stage_name"],
        "detected_stage_order": detected_stage["stage_order"],
        "stage_match": stage_match,
        "growth_assessment": match_desc,
        "visual_cues_expected": expected_signs,
        "detected_stage_description": detected_stage["description"],
        "stage_advice": stage_advice,
        "total_stages": len(stages),
        "progress_pct": round(
            min(100, (days_since_planting / stages[-1]["days_max"]) * 100), 1
        ),
    })
    return base


# ─────────────────────────────────────────────
#       Quick test
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Create a simple test image (green-dominated)
    test_img = Image.new("RGB", (100, 100), (60, 140, 50))
    buf = io.BytesIO()
    test_img.save(buf, format="PNG")
    result = analyze_crop_image(buf.getvalue())
    print("Test analysis:")
    for k, v in result.items():
        if k != "color_distribution":
            print(f"  {k}: {v}")
    print("  ✓ Image analyzer working!")

    # Test crop-aware analysis
    print("\n--- Crop-Aware Growth Analysis ---")
    result2 = analyze_crop_growth(buf.getvalue(), "Maize", 35)
    for k in ["crop", "days_since_planting", "expected_stage", "detected_stage",
              "stage_match", "growth_assessment", "progress_pct"]:
        print(f"  {k}: {result2[k]}")
    print("  ✓ Crop-aware analyzer working!")
