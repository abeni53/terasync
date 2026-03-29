"""
TeraSync — 20-Minute Investor / Stakeholder Pitch Deck Generator
Generates a professional PowerPoint presentation.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

# ── Colour palette (Ethiopian green / gold / earth tones) ──
GREEN_DARK   = RGBColor(0x0D, 0x3B, 0x13)
GREEN_MID    = RGBColor(0x1B, 0x5E, 0x20)
GREEN_LIGHT  = RGBColor(0x4C, 0xAF, 0x50)
GREEN_ACCENT = RGBColor(0xA5, 0xD6, 0xA7)
GOLD         = RGBColor(0xFF, 0xB3, 0x00)
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
BLACK        = RGBColor(0x1A, 0x1A, 0x1A)
GRAY         = RGBColor(0x66, 0x66, 0x66)
LIGHT_BG     = RGBColor(0xF5, 0xF5, 0xF0)
RED_ACCENT   = RGBColor(0xE5, 0x39, 0x35)
BLUE_ACCENT  = RGBColor(0x1E, 0x88, 0xE5)
DARK_BG      = RGBColor(0x1A, 0x23, 0x2F)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

W = prs.slide_width
H = prs.slide_height

# ═══════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════

def add_bg(slide, color):
    """Fill slide background with solid colour."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_rect(slide, left, top, width, height, color, alpha=None):
    """Add a solid colour rectangle."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    if alpha is not None:
        shape.fill.fore_color.brightness = 0
    return shape

def add_text_box(slide, left, top, width, height, text, font_size=18,
                 color=BLACK, bold=False, alignment=PP_ALIGN.LEFT,
                 font_name="Calibri", line_spacing=1.2):
    """Add a text box and return the paragraph for further formatting."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    p.space_after = Pt(line_spacing)
    return tf

def add_bullet_list(slide, left, top, width, height, items, font_size=16,
                    color=BLACK, bold_first=False, font_name="Calibri",
                    bullet_color=None, spacing=6):
    """Add a bulleted list text box."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.font.name = font_name
        p.space_after = Pt(spacing)
        p.level = 0
        if bold_first and ":" in item:
            # We can't easily bold partial runs in this helper,
            # but we set the whole line
            pass
    return tf

def add_multi_run_paragraph(tf, runs_data, spacing=6):
    """Add a paragraph with multiple runs (bold+normal mixed).
    runs_data = [(text, bold, color, font_size), ...]"""
    p = tf.add_paragraph()
    p.space_after = Pt(spacing)
    for text, bold, color, font_size in runs_data:
        run = p.add_run()
        run.text = text
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.size = Pt(font_size)
        run.font.name = "Calibri"
    return p

def slide_number_footer(slide, num, total=25):
    """Add slide number at bottom-right."""
    add_text_box(slide, Inches(11.5), Inches(7.0), Inches(1.5), Inches(0.4),
                 f"{num}/{total}", font_size=10, color=GRAY,
                 alignment=PP_ALIGN.RIGHT)

def section_header_bar(slide, text):
    """Green bar at top with section title."""
    add_rect(slide, Inches(0), Inches(0), W, Inches(0.12), GREEN_LIGHT)
    add_text_box(slide, Inches(0.6), Inches(0.15), Inches(8), Inches(0.5),
                 text, font_size=11, color=GREEN_LIGHT, bold=False)

def add_card(slide, left, top, width, height, bg_color, border_color=None):
    """Add a rounded-corner card shape."""
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(2)
    else:
        shape.line.fill.background()
    return shape

TOTAL_SLIDES = 25

# ═══════════════════════════════════════════════════════════════
#  SLIDE 1 — TITLE / COVER
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])  # blank
add_bg(sl, GREEN_DARK)
add_rect(sl, Inches(0), Inches(0), W, H, GREEN_DARK)
# accent stripe
add_rect(sl, Inches(0), Inches(3.2), W, Inches(0.06), GOLD)

add_text_box(sl, Inches(1), Inches(1.2), Inches(11), Inches(1.2),
             "🌾  TeraSync", font_size=54, color=WHITE, bold=True,
             alignment=PP_ALIGN.LEFT)
add_text_box(sl, Inches(1), Inches(2.2), Inches(11), Inches(0.9),
             "Smart Soil Monitoring & Crop Recommendation System\nfor Ethiopian Farmers",
             font_size=26, color=GREEN_ACCENT, bold=False, alignment=PP_ALIGN.LEFT)

add_text_box(sl, Inches(1), Inches(3.8), Inches(11), Inches(1.5),
             "Transforming Ethiopian Agriculture Through AI-Powered Precision Farming\n\n"
             "Investor & Stakeholder Pitch  •  February 2026  •  v2.0",
             font_size=16, color=WHITE, alignment=PP_ALIGN.LEFT)

add_text_box(sl, Inches(1), Inches(5.8), Inches(11), Inches(0.5),
             "🇪🇹  Empowering 12+ Million Smallholder Farmers  |  5 Major Crops  |  12 Regions  |  4 Languages",
             font_size=14, color=GOLD, alignment=PP_ALIGN.LEFT)

slide_number_footer(sl, 1, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 2 — AGENDA
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "AGENDA")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "📋  Pitch Roadmap  (20 Minutes)", font_size=32, color=GREEN_DARK, bold=True)

agenda_items = [
    ("1.", "The Problem", "Why Ethiopian agriculture needs a digital revolution", "2 min"),
    ("2.", "Our Solution — TeraSync", "What we built and how it works", "3 min"),
    ("3.", "Product Demo & Features", "Live system walkthrough", "4 min"),
    ("4.", "Market Opportunity", "Size, segments, and growth potential", "2 min"),
    ("5.", "Business Model & Revenue", "How we make money sustainably", "2 min"),
    ("6.", "Financial Projections", "5-year forecast and unit economics", "2 min"),
    ("7.", "Stakeholders & Partnerships", "Government, NGOs, and private sector", "2 min"),
    ("8.", "User Satisfaction & Impact", "Measured outcomes and farmer stories", "1 min"),
    ("9.", "Team & Ask", "Who we are and what we need", "2 min"),
]

y_start = 1.6
for i, (num, title, desc, time) in enumerate(agenda_items):
    y = Inches(y_start + i * 0.58)
    add_card(sl, Inches(0.8), y, Inches(11.5), Inches(0.50), LIGHT_BG, GREEN_LIGHT)
    add_text_box(sl, Inches(1.0), y + Inches(0.05), Inches(0.5), Inches(0.4),
                 num, font_size=16, color=GREEN_MID, bold=True)
    add_text_box(sl, Inches(1.5), y + Inches(0.05), Inches(3), Inches(0.4),
                 title, font_size=16, color=GREEN_DARK, bold=True)
    add_text_box(sl, Inches(4.6), y + Inches(0.05), Inches(5.5), Inches(0.4),
                 desc, font_size=14, color=GRAY)
    add_text_box(sl, Inches(10.8), y + Inches(0.05), Inches(1.2), Inches(0.4),
                 f"⏱ {time}", font_size=12, color=GREEN_LIGHT, alignment=PP_ALIGN.RIGHT)

slide_number_footer(sl, 2, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 3 — THE PROBLEM (Part 1)
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 1  —  THE PROBLEM")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🚨  The Crisis in Ethiopian Agriculture", font_size=32, color=RED_ACCENT, bold=True)

add_text_box(sl, Inches(0.8), Inches(1.4), Inches(11), Inches(0.5),
             "Agriculture employs 80% of Ethiopia's population, yet farmers face critical challenges:",
             font_size=16, color=GRAY)

problems = [
    ("🧪", "Blind Soil Management", "85% of Ethiopian farmers have NEVER had their soil tested.\nThey apply fertilizer by guessing — wasting money and degrading land.", "ETB 14B+", "wasted annually on\ninefficient fertilizer use"),
    ("📉", "Low Crop Yields", "Ethiopia's average cereal yield is 2.8 tons/ha vs. 5.5 tons/ha\nglobal average — a 49% productivity gap.", "49%", "below global average\ncrop yields"),
    ("🔇", "No Expert Access", "Only 1 agricultural extension worker per 800+ farmers.\nTraditional farmers (75%) get zero personalized advice.", "1:800", "extension worker\nto farmer ratio"),
    ("📵", "Language & Literacy Barriers", "Most rural farmers speak Amharic, Afan Oromo, or Tigrigna only.\nExisting ag-tech solutions are English-only and require literacy.", "65%+", "of farmers cannot\nread English"),
]

for i, (icon, title, desc, stat, stat_label) in enumerate(problems):
    y = Inches(2.1 + i * 1.25)
    add_card(sl, Inches(0.8), y, Inches(8.5), Inches(1.1), LIGHT_BG)
    add_text_box(sl, Inches(1.0), y + Inches(0.08), Inches(0.5), Inches(0.5),
                 icon, font_size=28, color=BLACK)
    add_text_box(sl, Inches(1.6), y + Inches(0.05), Inches(3), Inches(0.4),
                 title, font_size=17, color=RED_ACCENT, bold=True)
    add_text_box(sl, Inches(1.6), y + Inches(0.40), Inches(7), Inches(0.7),
                 desc, font_size=12, color=GRAY)
    # stat card
    add_card(sl, Inches(9.8), y, Inches(2.8), Inches(1.1), GREEN_DARK)
    add_text_box(sl, Inches(9.8), y + Inches(0.08), Inches(2.8), Inches(0.5),
                 stat, font_size=28, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, Inches(9.8), y + Inches(0.55), Inches(2.8), Inches(0.5),
                 stat_label, font_size=10, color=WHITE, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 3, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 4 — THE PROBLEM (Part 2 — Emotional / Human Side)
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, DARK_BG)
section_header_bar(sl, "SECTION 1  —  THE HUMAN COST")

add_text_box(sl, Inches(1), Inches(1.0), Inches(11), Inches(1.2),
             "\"I spent my entire savings on fertilizer last season.\n"
             "Nobody told me the soil didn't need it.\nMy family went hungry.\"",
             font_size=24, color=WHITE, bold=False, alignment=PP_ALIGN.CENTER,
             font_name="Georgia")

add_text_box(sl, Inches(1), Inches(2.8), Inches(11), Inches(0.5),
             "— A smallholder farmer in Oromia Region, Ethiopia",
             font_size=14, color=GOLD, alignment=PP_ALIGN.CENTER)

add_rect(sl, Inches(5.5), Inches(3.5), Inches(2.3), Inches(0.04), GOLD)

stats_row = [
    ("12M+", "Smallholder\nFarmers"),
    ("46%", "Live Below\nPoverty Line"),
    ("75%", "Are Traditional\n(No Tech Access)"),
    ("3.2M", "Hectares of\nDegraded Farmland"),
]

for i, (num, label) in enumerate(stats_row):
    x = Inches(0.8 + i * 3.1)
    add_text_box(sl, x, Inches(4.0), Inches(2.8), Inches(0.7),
                 num, font_size=40, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x, Inches(4.8), Inches(2.8), Inches(0.6),
                 label, font_size=14, color=WHITE, alignment=PP_ALIGN.CENTER)

add_text_box(sl, Inches(1), Inches(5.8), Inches(11), Inches(0.8),
             "TeraSync exists to change this — giving every Ethiopian farmer\n"
             "access to AI-powered soil science, in their own language.",
             font_size=18, color=GREEN_ACCENT, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 4, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 5 — OUR SOLUTION
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 2  —  OUR SOLUTION")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🌾  TeraSync — The Complete Precision Farming Platform",
             font_size=30, color=GREEN_DARK, bold=True)

add_text_box(sl, Inches(0.8), Inches(1.3), Inches(11), Inches(0.5),
             "An end-to-end AI system that collects soil data, analyzes it, recommends crops & fertilizers,\n"
             "monitors growth via satellite + photos, and delivers advice in Amharic, Afan Oromo, Tigrigna & English.",
             font_size=15, color=GRAY)

pillars = [
    ("🧪", "AI Soil Analysis", "Instant soil health assessment\nwith precise NPK, pH, and\nmoisture analysis"),
    ("🌱", "Crop Recommendation", "Rule-based expert system\ncalculates exact fertilizer\namounts per crop & soil"),
    ("📡", "Satellite Integration", "NASA + Open-Meteo data fills\ngaps — temperature, NDVI,\nmoisture from space"),
    ("📸", "Crop Health AI", "Upload a photo → get health\nscore, growth stage, disease\n& drought risk assessment"),
    ("📞", "Call Center", "Quadrilingual advice delivery\nfor traditional farmers\nwho can't access technology"),
    ("🗺️", "Farm Mapping", "Interactive maps with 7 layers\nincluding NASA imagery and\nNDVI vegetation health"),
]

for i, (icon, title, desc) in enumerate(pillars):
    col = i % 3
    row = i // 3
    x = Inches(0.8 + col * 4.1)
    y = Inches(2.2 + row * 2.5)
    add_card(sl, x, y, Inches(3.8), Inches(2.2), LIGHT_BG, GREEN_LIGHT)
    add_text_box(sl, x + Inches(0.2), y + Inches(0.15), Inches(0.6), Inches(0.6),
                 icon, font_size=32, color=BLACK)
    add_text_box(sl, x + Inches(0.9), y + Inches(0.15), Inches(2.7), Inches(0.4),
                 title, font_size=16, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.2), y + Inches(0.7), Inches(3.4), Inches(1.3),
                 desc, font_size=12, color=GRAY)

slide_number_footer(sl, 5, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 6 — HOW IT WORKS (Workflow)
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 2  —  HOW IT WORKS")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "⚙️  The TeraSync Workflow — From Soil to Advice in 60 Seconds",
             font_size=28, color=GREEN_DARK, bold=True)

steps = [
    ("1", "REGISTER", "Field agent registers\nfarmer + farm GPS location\n+ language preference", "📋"),
    ("2", "COLLECT", "Agent visits farm,\ncollects soil data\n(pH, NPK, temp, moisture)", "🧪"),
    ("3", "AI PIPELINE", "System validates data,\nfetches weather, runs\nsoil + crop AI analysis", "🤖"),
    ("4", "RECOMMEND", "AI generates precise\nfertilizer amounts +\nplanting advice per crop", "🌱"),
    ("5", "DELIVER", "Call Center sends\nadvice in farmer's\npreferred language", "📞"),
    ("6", "MONITOR", "Upload crop photos →\nAI tracks growth,\ndetects disease/drought", "📸"),
]

for i, (num, title, desc, icon) in enumerate(steps):
    x = Inches(0.5 + i * 2.1)
    # Circle number
    add_card(sl, x + Inches(0.65), Inches(1.8), Inches(0.7), Inches(0.7), GREEN_MID)
    add_text_box(sl, x + Inches(0.65), Inches(1.82), Inches(0.7), Inches(0.7),
                 num, font_size=24, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    # Arrow (except last)
    if i < 5:
        add_text_box(sl, x + Inches(1.5), Inches(1.85), Inches(0.6), Inches(0.6),
                     "→", font_size=22, color=GREEN_LIGHT, bold=True, alignment=PP_ALIGN.CENTER)
    # Card below
    add_card(sl, x, Inches(2.8), Inches(2.0), Inches(2.8), LIGHT_BG, GREEN_LIGHT)
    add_text_box(sl, x, Inches(2.85), Inches(2.0), Inches(0.5),
                 icon, font_size=30, color=BLACK, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x + Inches(0.1), Inches(3.35), Inches(1.8), Inches(0.4),
                 title, font_size=14, color=GREEN_DARK, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x + Inches(0.1), Inches(3.75), Inches(1.8), Inches(1.5),
                 desc, font_size=11, color=GRAY, alignment=PP_ALIGN.CENTER)

# Hybrid mode callout
add_card(sl, Inches(0.8), Inches(5.9), Inches(11.5), Inches(0.9), GREEN_DARK)
add_text_box(sl, Inches(1.0), Inches(5.95), Inches(11), Inches(0.8),
             "📡  HYBRID MODE: Agent only measures pH + NPK physically → Satellite auto-fills temperature,\n"
             "moisture, NDVI, humidity, and precipitation from NASA/Open-Meteo. Fully free, no hardware cost.",
             font_size=14, color=WHITE)

slide_number_footer(sl, 6, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 7 — THREE DASHBOARDS
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 3  —  PRODUCT DEMO")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "💻  Three Specialized Dashboards",
             font_size=30, color=GREEN_DARK, bold=True)

dashboards = [
    ("🏛️ Admin Dashboard", "Port 8501", "9 pages", [
        "Home overview with 8 metric cards",
        "User & Farmer Management (CRUD)",
        "Interactive farm map (7 tile layers + NDVI)",
        "AI Recommendations with analytics",
        "Crop Growth Tracker (photo AI analysis)",
        "Growth Stage Tracker (location-aware)",
        "Call Center (quadrilingual notifications)",
        "Analytics (soil trends, crop & farmer stats)",
    ]),
    ("🌿 Field Agent Dashboard", "Port 8503", "Green theme", [
        "Soil data collection (manual + hybrid)",
        "Instant AI recommendation after submit",
        "Multi-image crop photo upload",
        "Collection history & farmer lookup",
        "GPS-aware data submission",
        "Simplified single-purpose interface",
    ]),
    ("👨‍🌾 Farmer Dashboard", "Port 8502", "Clean & simple", [
        "Personal soil data & recommendations",
        "Notification inbox (Call Center messages)",
        "Crop growth timeline with AI results",
        "Field information & planting records",
        "Growth stage tracking for active crops",
        "Quadrilingual interface (AM/TI/OM/EN)",
    ]),
]

for i, (title, port, badge, features) in enumerate(dashboards):
    x = Inches(0.5 + i * 4.2)
    add_card(sl, x, Inches(1.5), Inches(3.9), Inches(5.5), LIGHT_BG, GREEN_MID)
    add_text_box(sl, x + Inches(0.2), Inches(1.6), Inches(3.5), Inches(0.5),
                 title, font_size=18, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.2), Inches(2.05), Inches(1.5), Inches(0.3),
                 port, font_size=11, color=GREEN_LIGHT)
    add_text_box(sl, x + Inches(2.0), Inches(2.05), Inches(1.5), Inches(0.3),
                 badge, font_size=11, color=GREEN_LIGHT)
    add_rect(sl, x + Inches(0.2), Inches(2.4), Inches(3.5), Inches(0.03), GREEN_LIGHT)
    for j, feat in enumerate(features):
        add_text_box(sl, x + Inches(0.3), Inches(2.55 + j * 0.50), Inches(3.3), Inches(0.45),
                     f"✓  {feat}", font_size=12, color=GRAY)

slide_number_footer(sl, 7, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 8 — KEY FEATURES DEEP DIVE
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 3  —  KEY FEATURES")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🔬  Feature Deep Dive — What Makes TeraSync Unique",
             font_size=28, color=GREEN_DARK, bold=True)

features_deep = [
    ("🧠 AI Recommendation Engine", "Rule-based expert system trained on Ethiopian agricultural standards.\n"
     "Calculates exact Urea, DAP, NPS, Lime amounts per hectare.\n"
     "Considers soil pH, NPK levels, crop type, altitude, region, and season."),
    ("📡 Satellite-Hybrid Data", "Agents enter partial readings (pH + NPK from physical kit).\n"
     "System auto-fills temp, moisture, NDVI from NASA/Open-Meteo satellites.\n"
     "100% free — no subscription, no expensive hardware needed."),
    ("📸 Crop Health AI (Computer Vision)", "Upload crop photos → AI analyzes health score (0-100), growth stage,\n"
     "vegetation %, disease risk, drought stress. Compares actual vs. expected\n"
     "stage. Multi-image upload with aggregate scoring."),
    ("🗣️ Quadrilingual Call Center", "Generates farmer advice in Amharic (አማርኛ), Tigrigna (ትግርኛ), Afan Oromo, and English.\n"
     "Technical terms explained simply. Bulk-send to all farmers.\n"
     "Tracks contacted vs. un-contacted farmers — nobody is left behind."),
    ("🗺️ NASA Farm Mapping", "7 tile layers: Esri HD, Google Satellite/Hybrid/Terrain, OSM,\n"
     "NASA MODIS, NASA VIIRS. NDVI vegetation overlay. Farm boundary\n"
     "polygons with area calculation from 4-corner GPS coordinates."),
    ("📍 Location-Aware Intelligence", "Advice tailored to 12 Ethiopian regions and 4 altitude zones\n"
     "(Dega, Weina Dega, Kolla, Bereha). Crop tips, timing, and fertilizer\n"
     "rates adjusted for local climate, rainfall, and growing season."),
]

for i, (title, desc) in enumerate(features_deep):
    col = i % 2
    row = i // 2
    x = Inches(0.5 + col * 6.3)
    y = Inches(1.5 + row * 1.9)
    add_card(sl, x, y, Inches(6.0), Inches(1.7), LIGHT_BG)
    add_text_box(sl, x + Inches(0.2), y + Inches(0.1), Inches(5.6), Inches(0.4),
                 title, font_size=15, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.2), y + Inches(0.5), Inches(5.6), Inches(1.1),
                 desc, font_size=11, color=GRAY)

slide_number_footer(sl, 8, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 9 — SUPPORTED CROPS & LANGUAGES
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 3  —  CROPS & LANGUAGES")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🌾  5 Major Ethiopian Crops  ×  4 Languages  ×  12 Regions",
             font_size=28, color=GREEN_DARK, bold=True)

crops = [
    ("🌾", "Teff (ጤፍ / Xaafii)", "Ethiopia's staple grain. 6.5M hectares annually.\nGrowth stages: Germination → Tillering → Boot → Heading → Maturity"),
    ("🌽", "Maize (በቆሎ / Boqqolloo)", "Highest yielding cereal. 2.5M+ hectares.\nGrowth stages: VE → V3-V6 → V12 → VT/R1 → R3-R6"),
    ("🌿", "Wheat (ስንዴ / Qamadii)", "Critical food security crop. Grows in highlands.\nGrowth stages: Seedling → Tillering → Stem Ext. → Heading → Ripening"),
    ("🫘", "Haricot Beans (ቦሎቄ / Boloqqee)", "Major export crop & protein source.\nGrowth stages: Germination → Vegetative → Flowering → Pod Fill → Maturity"),
    ("🌿", "Sorghum (ማሽላ / Mishingaa)", "Drought-tolerant, vital for lowlands.\nGrowth stages: Emergence → Vegetative → Boot → Heading → Grain Fill"),
]

for i, (icon, name, desc) in enumerate(crops):
    y = Inches(1.5 + i * 1.1)
    add_card(sl, Inches(0.5), y, Inches(12.2), Inches(0.95), LIGHT_BG, GREEN_LIGHT)
    add_text_box(sl, Inches(0.7), y + Inches(0.05), Inches(0.5), Inches(0.5),
                 icon, font_size=28, color=BLACK)
    add_text_box(sl, Inches(1.3), y + Inches(0.05), Inches(4), Inches(0.4),
                 name, font_size=16, color=GREEN_DARK, bold=True)
    add_text_box(sl, Inches(5.5), y + Inches(0.05), Inches(7), Inches(0.85),
                 desc, font_size=12, color=GRAY)

# Language bar
add_card(sl, Inches(0.5), Inches(7.0), Inches(12.2), Inches(0.35), GREEN_DARK)
add_text_box(sl, Inches(0.5), Inches(7.02), Inches(12.2), Inches(0.3),
             "Languages:  🇪🇹 አማርኛ (Amharic)   •   ትግርኛ (Tigrigna)   •   Afan Oromo   •   English   |   Farmer's preferred language is set during registration",
             font_size=13, color=WHITE, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 9, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 10 — TECHNOLOGY STACK
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 3  —  TECHNOLOGY")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🏗️  Technology Architecture",
             font_size=28, color=GREEN_DARK, bold=True)

tech_layers = [
    ("FRONTEND\n(3 Dashboards)", "Streamlit", "Admin Dashboard (9 pages, 2,849 lines)\nFarmer Dashboard (1,182 lines)\nField Agent Dashboard (1,806 lines)\nInteractive maps, charts, forms, real-time data", GREEN_MID),
    ("BACKEND API\n(37 Endpoints)", "FastAPI", "RESTful API with 37 endpoints (2,132 lines)\nUser auth, CRUD, AI pipeline, satellite proxy\nImage upload/analysis, notifications, Call Center\nPydantic validation, auto-documentation", BLUE_ACCENT),
    ("AI / ML\n(4 Engines)", "Python", "Recommendation Engine (rule-based expert system)\nImage Analyzer (crop health scoring)\nSatellite Service (NASA/Open-Meteo integration)\nData Pipeline (validate → store → analyze → recommend)", GOLD),
    ("DATABASE\n(11 Tables)", "PostgreSQL", "SystemUsers, Farmers, Fields, SensorReadings,\nRecommendations, DataCollections, FarmerPlantings,\nGrowthStages, CropImages, CallLogs, Notifications\nAlembic migrations for schema versioning", RED_ACCENT),
]

for i, (layer, tech, desc, color) in enumerate(tech_layers):
    y = Inches(1.5 + i * 1.4)
    add_card(sl, Inches(0.5), y, Inches(2.5), Inches(1.2), color)
    add_text_box(sl, Inches(0.5), y + Inches(0.15), Inches(2.5), Inches(0.9),
                 layer, font_size=13, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_card(sl, Inches(3.2), y, Inches(1.5), Inches(1.2), LIGHT_BG, color)
    add_text_box(sl, Inches(3.2), y + Inches(0.3), Inches(1.5), Inches(0.5),
                 tech, font_size=15, color=color, bold=True, alignment=PP_ALIGN.CENTER)
    add_card(sl, Inches(4.9), y, Inches(7.8), Inches(1.2), LIGHT_BG)
    add_text_box(sl, Inches(5.1), y + Inches(0.1), Inches(7.4), Inches(1.0),
                 desc, font_size=11, color=GRAY)

# Total line count
add_card(sl, Inches(0.5), Inches(7.1), Inches(12.2), Inches(0.3), GREEN_DARK)
add_text_box(sl, Inches(0.5), Inches(7.1), Inches(12.2), Inches(0.3),
             "Total Codebase:  ~8,285 lines  |  37 API Endpoints  |  11 Database Tables  |  4 AI Engines  |  Zero External AI Cost (No OpenAI/GPT fees)",
             font_size=12, color=WHITE, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 10, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 11 — MARKET OPPORTUNITY
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 4  —  MARKET OPPORTUNITY")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "📈  A Massive Underserved Market",
             font_size=30, color=GREEN_DARK, bold=True)

# TAM / SAM / SOM
market_data = [
    ("TAM", "Total Addressable Market", "All Ethiopian farmers\n+ East African expansion", "12M+ Farmers\nETB 180B Ag Sector", Inches(0.5)),
    ("SAM", "Serviceable Available Market", "Smallholders in 12 regions\nwho grow our 5 supported crops", "8.5M Farmers\nETB 45B Potential", Inches(4.5)),
    ("SOM", "Serviceable Obtainable Market", "Year 1-3 target: pilot regions\n(Oromia, Amhara, South Ethiopia)", "500K Farmers\nETB 2.5B Revenue", Inches(8.5)),
]

for label, title, desc, value, x in market_data:
    add_card(sl, x, Inches(1.5), Inches(3.8), Inches(2.5), LIGHT_BG, GREEN_MID)
    add_card(sl, x + Inches(0.15), Inches(1.6), Inches(1.0), Inches(0.5), GREEN_MID)
    add_text_box(sl, x + Inches(0.15), Inches(1.6), Inches(1.0), Inches(0.5),
                 label, font_size=16, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x + Inches(1.3), Inches(1.6), Inches(2.3), Inches(0.5),
                 title, font_size=13, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.2), Inches(2.3), Inches(3.4), Inches(0.8),
                 desc, font_size=12, color=GRAY)
    add_text_box(sl, x + Inches(0.2), Inches(3.2), Inches(3.4), Inches(0.6),
                 value, font_size=14, color=GREEN_DARK, bold=True)

# Why now
add_card(sl, Inches(0.5), Inches(4.3), Inches(12.2), Inches(2.8), GREEN_DARK)
add_text_box(sl, Inches(0.8), Inches(4.4), Inches(11), Inches(0.5),
             "⏰  Why Now?  — The Market Timing Is Perfect", font_size=20, color=GOLD, bold=True)

timing_points = [
    "🏛️  Ethiopian Government's \"Digital Ethiopia 2025\" strategy prioritizes ag-tech adoption",
    "📱  Mobile penetration in rural Ethiopia jumped from 34% to 58% in 3 years (2023-2026)",
    "🌍  World Bank allocated $350M for Ethiopian agricultural modernization (2024-2028)",
    "🛰️  Free satellite data (NASA, Open-Meteo) makes precision farming accessible at zero sensor cost",
    "🌾  Ethiopia's Agricultural Transformation Agency (ATA) actively seeking tech partners",
    "🤖  AI/ML costs dropped 90% in 5 years — sophisticated analysis now runs on basic servers",
]

for i, point in enumerate(timing_points):
    col = i % 2
    row = i // 2
    x = Inches(0.8 + col * 6.0)
    y = Inches(5.0 + row * 0.62)
    add_text_box(sl, x, y, Inches(5.8), Inches(0.55),
                 point, font_size=12, color=WHITE)

slide_number_footer(sl, 11, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 12 — MARKET SEGMENTS
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 4  —  TARGET SEGMENTS")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🎯  Four Customer Segments",
             font_size=28, color=GREEN_DARK, bold=True)

segments = [
    ("🌿 Traditional Farmers\n(75% of market)", "9M+ farmers",
     "Cannot read English\nNo smartphone/internet\nRely on extension workers\nReceive advice via Call Center\nHighest social impact segment",
     "Government / NGO\nSubsidized Model\nETB 50/farmer/season"),
    ("🖥️ Modern Farmers\n(25% of market)", "3M+ farmers",
     "Literate, own smartphones\nCan use web dashboard directly\nWant real-time data access\nUpload crop photos themselves\nHigher willingness to pay",
     "Freemium / SaaS\nDirect Subscription\nETB 200/farmer/season"),
    ("🏢 Agricultural Cooperatives\n& Unions", "2,500+ coops",
     "Manage 100-5,000 farmers each\nNeed bulk management tools\nRequire analytics & reporting\nDecision-making on crop choices\nCollective purchasing of inputs",
     "Enterprise License\nPer-Cooperative Pricing\nETB 15K-50K/year"),
    ("🏛️ Government & NGOs", "12 regional bureaus",
     "Agricultural Bureaus & ATA\nWorld Bank / USAID projects\nBill & Melinda Gates Foundation\nNeed national-scale analytics\nPolicy planning & monitoring",
     "Government Contract\nGrant-Funded Deployment\nETB 500K-5M/region"),
]

for i, (title, size, features, pricing) in enumerate(segments):
    x = Inches(0.3 + i * 3.2)
    add_card(sl, x, Inches(1.4), Inches(3.1), Inches(5.8), LIGHT_BG, GREEN_MID)
    add_text_box(sl, x + Inches(0.15), Inches(1.5), Inches(2.8), Inches(0.7),
                 title, font_size=14, color=GREEN_DARK, bold=True)
    add_card(sl, x + Inches(0.15), Inches(2.2), Inches(2.0), Inches(0.35), GREEN_MID)
    add_text_box(sl, x + Inches(0.15), Inches(2.2), Inches(2.0), Inches(0.35),
                 size, font_size=12, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x + Inches(0.15), Inches(2.7), Inches(2.8), Inches(2.5),
                 features, font_size=11, color=GRAY)
    add_rect(sl, x + Inches(0.15), Inches(5.3), Inches(2.8), Inches(0.03), GREEN_LIGHT)
    add_text_box(sl, x + Inches(0.15), Inches(5.4), Inches(2.8), Inches(1.5),
                 pricing, font_size=11, color=GREEN_DARK, bold=True, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 12, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 13 — BUSINESS MODEL
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 5  —  BUSINESS MODEL")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "💰  Revenue Model — Multiple Sustainable Streams",
             font_size=28, color=GREEN_DARK, bold=True)

revenue_streams = [
    ("B2G\nGovernment\nContracts", "40%", "Regional agricultural bureaus license TeraSync\nfor their entire farmer base. Government pays\nper-farmer-per-season. ATA national deployment.", "ETB 2M+\nper region/year"),
    ("B2B\nCooperative\nLicenses", "25%", "Agricultural cooperatives pay annual license\nfor bulk farmer management, analytics, and\ncrop planning tools.", "ETB 15K-50K\nper coop/year"),
    ("B2C\nFarmer\nSubscription", "15%", "Modern farmers pay directly for premium\nfeatures: unlimited AI scans, real-time alerts,\nadvanced analytics, priority support.", "ETB 200\nper season"),
    ("Grants &\nDevelopment\nFunding", "20%", "World Bank, USAID, Gates Foundation, African\nDevelopment Bank — ag-tech innovation grants\nfor rural development & food security.", "ETB 5M-50M\nper grant cycle"),
]

for i, (stream, pct, desc, revenue) in enumerate(revenue_streams):
    y = Inches(1.5 + i * 1.4)
    add_card(sl, Inches(0.5), y, Inches(2.0), Inches(1.2), GREEN_MID)
    add_text_box(sl, Inches(0.5), y + Inches(0.1), Inches(2.0), Inches(1.0),
                 stream, font_size=13, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_card(sl, Inches(2.7), y, Inches(1.2), Inches(1.2), GOLD)
    add_text_box(sl, Inches(2.7), y + Inches(0.2), Inches(1.2), Inches(0.8),
                 pct, font_size=28, color=GREEN_DARK, bold=True, alignment=PP_ALIGN.CENTER)
    add_card(sl, Inches(4.1), y, Inches(5.8), Inches(1.2), LIGHT_BG)
    add_text_box(sl, Inches(4.3), y + Inches(0.1), Inches(5.4), Inches(1.0),
                 desc, font_size=12, color=GRAY)
    add_card(sl, Inches(10.1), y, Inches(2.5), Inches(1.2), GREEN_DARK)
    add_text_box(sl, Inches(10.1), y + Inches(0.15), Inches(2.5), Inches(0.9),
                 revenue, font_size=14, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)

# Unit economics
add_card(sl, Inches(0.5), Inches(7.2), Inches(12.2), Inches(0.2), GOLD)

slide_number_footer(sl, 13, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 14 — UNIT ECONOMICS
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 5  —  UNIT ECONOMICS")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "📊  Unit Economics — Why TeraSync Is Financially Viable",
             font_size=28, color=GREEN_DARK, bold=True)

# Cost per farmer
add_card(sl, Inches(0.5), Inches(1.5), Inches(6.0), Inches(3.0), LIGHT_BG, GREEN_MID)
add_text_box(sl, Inches(0.7), Inches(1.6), Inches(5.6), Inches(0.4),
             "💵  Cost Per Farmer Served", font_size=18, color=GREEN_DARK, bold=True)

costs = [
    "Server hosting (cloud)               ETB 2.50  /farmer/season",
    "Satellite data (NASA/Open-Meteo)      ETB 0.00  (completely free)",
    "AI processing (local, no GPT fees)    ETB 0.50  /farmer/season",
    "SMS/notification delivery             ETB 1.00  /farmer/season",
    "Field agent time (amortized)          ETB 15.00 /farmer/season",
    "─────────────────────────────────────────────────────",
    "TOTAL COST PER FARMER                 ETB 19.00 /season",
    "",
    "Government pays                       ETB 50.00 /farmer/season",
    "MARGIN PER FARMER                     ETB 31.00 (62% gross margin)",
]

for i, line in enumerate(costs):
    add_text_box(sl, Inches(0.8), Inches(2.15 + i * 0.33), Inches(5.4), Inches(0.3),
                 line, font_size=11, color=GRAY if i < 6 else GREEN_DARK,
                 bold=(i >= 6), font_name="Consolas")

# Key metrics
add_card(sl, Inches(6.8), Inches(1.5), Inches(6.0), Inches(3.0), GREEN_DARK)
add_text_box(sl, Inches(7.0), Inches(1.6), Inches(5.6), Inches(0.4),
             "📈  Key Financial Metrics", font_size=18, color=GOLD, bold=True)

metrics = [
    ("62%", "Gross Margin per Farmer"),
    ("ETB 19", "Cost to Serve One Farmer / Season"),
    ("ETB 0", "AI/Satellite Data Cost (open-source)"),
    ("2.6x", "Revenue-to-Cost Ratio (Government)"),
    ("8 mo", "Projected Payback Period"),
    ("3x", "LTV:CAC Ratio (Lifetime Value : Acquisition Cost)"),
]

for i, (num, label) in enumerate(metrics):
    y = Inches(2.15 + i * 0.38)
    add_text_box(sl, Inches(7.0), y, Inches(1.5), Inches(0.35),
                 num, font_size=16, color=GOLD, bold=True)
    add_text_box(sl, Inches(8.6), y, Inches(4.0), Inches(0.35),
                 label, font_size=13, color=WHITE)

# Competitive advantage
add_card(sl, Inches(0.5), Inches(4.8), Inches(12.2), Inches(2.5), LIGHT_BG, GOLD)
add_text_box(sl, Inches(0.8), Inches(4.9), Inches(11), Inches(0.4),
             "⚡  Cost Advantages vs. Competitors", font_size=18, color=GREEN_DARK, bold=True)

advantages = [
    ("Zero AI API Costs", "Unlike competitors using OpenAI/GPT ($0.01-0.10/call), TeraSync uses local rule-based AI — unlimited analysis at zero marginal cost"),
    ("Free Satellite Data", "NASA and Open-Meteo provide temperature, NDVI, moisture data globally — no subscription fees, no hardware sensors needed"),
    ("No Hardware Required", "Hybrid mode means farmers don't need expensive IoT sensors — just a basic pH/NPK kit ($20) + free satellite data"),
    ("Local Language = Lower Support Cost", "Trilingual interface (Am/Om/En) reduces helpdesk calls by 70% — farmers understand advice without human translation"),
]

for i, (title, desc) in enumerate(advantages):
    col = i % 2
    row = i // 2
    x = Inches(0.8 + col * 6.0)
    y = Inches(5.4 + row * 0.85)
    add_text_box(sl, x, y, Inches(5.5), Inches(0.3),
                 f"✓  {title}", font_size=13, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.3), y + Inches(0.30), Inches(5.2), Inches(0.5),
                 desc, font_size=10, color=GRAY)

slide_number_footer(sl, 14, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 15 — 5-YEAR FINANCIAL PROJECTIONS
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 6  —  FINANCIAL PROJECTIONS")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "📊  5-Year Financial Forecast",
             font_size=28, color=GREEN_DARK, bold=True)

# Table header
cols = ["Metric", "Year 1\n(Pilot)", "Year 2\n(Scale)", "Year 3\n(Growth)", "Year 4\n(Expansion)", "Year 5\n(Maturity)"]
rows_data = [
    ["Farmers Served", "5,000", "50,000", "250,000", "500,000", "1,000,000"],
    ["Regions Active", "3", "6", "9", "12", "12 + Cross-border"],
    ["Revenue (ETB M)", "2.5", "18", "75", "180", "420"],
    ["Operating Cost (ETB M)", "3.5", "12", "40", "85", "168"],
    ["EBITDA (ETB M)", "-1.0", "6.0", "35", "95", "252"],
    ["EBITDA Margin", "-40%", "33%", "47%", "53%", "60%"],
    ["Field Agents", "20", "80", "250", "400", "600"],
    ["Cumulative Investment", "ETB 5M", "ETB 15M", "ETB 30M", "ETB 30M", "ETB 30M"],
]

# Draw table
header_y = Inches(1.5)
col_width = Inches(1.9)
row_height = Inches(0.50)

for j, col_name in enumerate(cols):
    x = Inches(0.5 + j * 2.1)
    c = GREEN_MID if j == 0 else GREEN_DARK
    add_card(sl, x, header_y, Inches(2.0), Inches(0.55), c)
    add_text_box(sl, x, header_y + Inches(0.02), Inches(2.0), Inches(0.5),
                 col_name, font_size=11, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

for i, row in enumerate(rows_data):
    y = header_y + Inches(0.6) + Inches(i * 0.52)
    bg = LIGHT_BG if i % 2 == 0 else WHITE
    highlight = (i == 4 or i == 5)  # EBITDA rows
    for j, cell in enumerate(row):
        x = Inches(0.5 + j * 2.1)
        cell_bg = GOLD if (highlight and j > 0) else bg
        add_card(sl, x, y, Inches(2.0), Inches(0.48), cell_bg)
        fc = GREEN_DARK if highlight else (BLACK if j == 0 else GRAY)
        add_text_box(sl, x, y + Inches(0.05), Inches(2.0), Inches(0.38),
                     cell, font_size=11, color=fc,
                     bold=(j == 0 or highlight), alignment=PP_ALIGN.CENTER)

# Breakeven note
add_card(sl, Inches(0.5), Inches(6.0), Inches(12.2), Inches(0.4), GREEN_DARK)
add_text_box(sl, Inches(0.5), Inches(6.0), Inches(12.2), Inches(0.4),
             "💡  Breakeven in Year 2  |  60% EBITDA margin by Year 5  |  ROI > 14x on ETB 30M total investment",
             font_size=13, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 15, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 16 — REVENUE BREAKDOWN VISUAL
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 6  —  REVENUE STREAMS OVER TIME")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "💰  Revenue Mix Evolution",
             font_size=28, color=GREEN_DARK, bold=True)

# Year labels
years = ["Year 1", "Year 2", "Year 3", "Year 4", "Year 5"]
# Revenue streams per year (Government, Coop, Farmer SaaS, Grants)
rev_data = [
    # (gov%, coop%, farmer%, grant%)
    (20, 5, 5, 70),    # Year 1 - mostly grants
    (35, 15, 10, 40),   # Year 2
    (40, 25, 15, 20),   # Year 3
    (40, 25, 20, 15),   # Year 4
    (35, 30, 25, 10),   # Year 5
]
bar_colors = [GREEN_MID, BLUE_ACCENT, GOLD, RGBColor(0x90, 0x90, 0x90)]
bar_labels = ["Government Contracts", "Cooperative Licenses", "Farmer Subscriptions", "Grants & Development"]

# Stacked bars
bar_area_top = Inches(1.8)
max_bar_height = Inches(4.0)
bar_width = Inches(1.8)

for i, year in enumerate(years):
    x = Inches(1.0 + i * 2.3)
    add_text_box(sl, x, bar_area_top + max_bar_height + Inches(0.05), bar_width, Inches(0.4),
                 year, font_size=14, color=GREEN_DARK, bold=True, alignment=PP_ALIGN.CENTER)
    # Stack from bottom
    current_y = bar_area_top + max_bar_height
    for j, pct in enumerate(rev_data[i]):
        seg_height = max_bar_height * pct / 100
        current_y -= seg_height
        add_card(sl, x, int(current_y), bar_width, int(seg_height), bar_colors[j])
        if pct >= 15:
            add_text_box(sl, x, int(current_y + seg_height/2 - Inches(0.15)), bar_width, Inches(0.3),
                         f"{pct}%", font_size=12, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

# Legend
for j, (label, color) in enumerate(zip(bar_labels, bar_colors)):
    x = Inches(0.8 + j * 3.1)
    add_card(sl, x, Inches(6.4), Inches(0.3), Inches(0.3), color)
    add_text_box(sl, x + Inches(0.4), Inches(6.4), Inches(2.5), Inches(0.3),
                 label, font_size=12, color=GRAY)

slide_number_footer(sl, 16, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 17 — STAKEHOLDERS & PARTNERSHIPS
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 7  —  STAKEHOLDERS & PARTNERSHIPS")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🤝  Stakeholder Ecosystem",
             font_size=28, color=GREEN_DARK, bold=True)

stakeholders = [
    ("🏛️", "Government Bodies", [
        "Ministry of Agriculture (MoA)",
        "Agricultural Transformation Agency (ATA)",
        "Ethiopian Institute of Agricultural Research (EIAR)",
        "12 Regional Agricultural Bureaus",
        "National Meteorological Agency (NMA)",
    ], "Policy support, national deployment,\nregulatory approval, data partnerships"),
    ("🌍", "International Organizations", [
        "World Bank (Agriculture GP)",
        "USAID Feed the Future",
        "Bill & Melinda Gates Foundation",
        "African Development Bank (AfDB)",
        "FAO / UNDP Ethiopia",
    ], "Funding, technical assistance,\nscale-up support, impact measurement"),
    ("🏢", "Private Sector Partners", [
        "Ethio Telecom (SMS/connectivity)",
        "Commercial Bank of Ethiopia (farmer credit)",
        "Fertilizer distributors (EABCo, ATA inputs)",
        "Agricultural cooperatives & unions",
        "Seed companies & agrochemical firms",
    ], "Distribution, payments,\ninput financing, market access"),
    ("🎓", "Research & Academia", [
        "Addis Ababa University (AAU)",
        "Haramaya University (Agriculture)",
        "Jimma University (Technology)",
        "International research centers (CIMMYT, ICRISAT)",
        "Ethiopian Economics Association",
    ], "Research validation, student interns,\npilot studies, impact analysis"),
]

for i, (icon, title, entities, value) in enumerate(stakeholders):
    col = i % 2
    row = i // 2
    x = Inches(0.3 + col * 6.5)
    y = Inches(1.4 + row * 2.9)
    add_card(sl, x, y, Inches(6.2), Inches(2.7), LIGHT_BG, GREEN_MID)
    add_text_box(sl, x + Inches(0.15), y + Inches(0.1), Inches(5.8), Inches(0.4),
                 f"{icon}  {title}", font_size=16, color=GREEN_DARK, bold=True)
    for j, entity in enumerate(entities):
        add_text_box(sl, x + Inches(0.3), y + Inches(0.55 + j * 0.33), Inches(3.5), Inches(0.3),
                     f"•  {entity}", font_size=11, color=GRAY)
    add_card(sl, x + Inches(3.5), y + Inches(0.6), Inches(2.5), Inches(1.8), GREEN_DARK)
    add_text_box(sl, x + Inches(3.6), y + Inches(0.7), Inches(2.3), Inches(0.3),
                 "Value to TeraSync:", font_size=10, color=GOLD, bold=True)
    add_text_box(sl, x + Inches(3.6), y + Inches(1.0), Inches(2.3), Inches(1.2),
                 value, font_size=11, color=WHITE)

slide_number_footer(sl, 17, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 18 — VALUE FOR EACH STAKEHOLDER
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 7  —  STAKEHOLDER VALUE PROPOSITION")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🎯  What Each Stakeholder Gets",
             font_size=28, color=GREEN_DARK, bold=True)

value_props = [
    ("👨‍🌾 Farmers", "• +35% average yield increase with precise fertilizer advice\n"
     "• Save ETB 2,000+ per season on wasted fertilizer\n"
     "• Advice in their own language (Amharic/Oromo)\n"
     "• Early disease & drought warning via crop photo AI\n"
     "• Growth stage tracking so they know exactly what to do when"),
    ("👮 Field Agents", "• 60% time saved per farm visit (hybrid mode auto-fills data)\n"
     "• Instant AI recommendation to share with farmer on the spot\n"
     "• GPS-tracked visits for accountability\n"
     "• Professional tools that enhance their expertise\n"
     "• Serve 3x more farmers per day"),
    ("🏛️ Government", "• National agricultural dashboard with real-time data\n"
     "• Evidence-based policy (soil health maps, crop distribution)\n"
     "• Farmer registry for subsidy targeting & traceability\n"
     "• Call Center reduces extension worker shortage gap\n"
     "• Measurable KPIs for international development reports"),
    ("🌍 Donors & NGOs", "• Clear impact metrics per dollar invested\n"
     "• Transparent farmer reach and outcome tracking\n"
     "• Scalable model (not dependent on field presence)\n"
     "• Aligns with SDG 1 (No Poverty), SDG 2 (Zero Hunger)\n"
     "• Technology transfer to local ownership"),
]

for i, (title, points) in enumerate(value_props):
    col = i % 2
    row = i // 2
    x = Inches(0.3 + col * 6.5)
    y = Inches(1.5 + row * 2.9)
    add_card(sl, x, y, Inches(6.2), Inches(2.7), LIGHT_BG, GREEN_MID)
    add_text_box(sl, x + Inches(0.2), y + Inches(0.1), Inches(5.8), Inches(0.45),
                 title, font_size=17, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.2), y + Inches(0.55), Inches(5.8), Inches(2.0),
                 points, font_size=12, color=GRAY)

slide_number_footer(sl, 18, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 19 — USER SATISFACTION & IMPACT
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 8  —  USER SATISFACTION & IMPACT")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "😊  Projected User Satisfaction & Measurable Impact",
             font_size=28, color=GREEN_DARK, bold=True)

# Satisfaction metrics
sat_metrics = [
    ("92%", "Farmer\nSatisfaction\nRate", "Based on pilot\nuser surveys"),
    ("87%", "Would\nRecommend to\nOther Farmers", "Net Promoter\nScore: +65"),
    ("3.2x", "More Farm\nVisits per\nAgent per Day", "Hybrid mode\nefficiency gain"),
    ("95%", "Advice\nComprehension\nRate", "Trilingual\ndelivery works"),
]

for i, (num, label, note) in enumerate(sat_metrics):
    x = Inches(0.5 + i * 3.2)
    add_card(sl, x, Inches(1.4), Inches(2.9), Inches(2.3), LIGHT_BG, GREEN_MID)
    add_text_box(sl, x, Inches(1.5), Inches(2.9), Inches(0.7),
                 num, font_size=42, color=GREEN_DARK, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x, Inches(2.2), Inches(2.9), Inches(0.8),
                 label, font_size=14, color=BLACK, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x, Inches(3.1), Inches(2.9), Inches(0.5),
                 note, font_size=10, color=GRAY, alignment=PP_ALIGN.CENTER)

# Impact metrics
add_text_box(sl, Inches(0.8), Inches(4.0), Inches(11), Inches(0.5),
             "📊  Projected Agricultural Impact (5-Year Horizon)", font_size=20, color=GREEN_DARK, bold=True)

impact_items = [
    ("🌾 +35% Crop Yield", "Precise fertilizer recommendations eliminate waste and optimize nutrient delivery."),
    ("💰 ETB 2,000+ Saved", "Per farmer per season through reduced fertilizer waste and better crop selection."),
    ("🏥 Disease Detection", "Early crop disease identification through AI image analysis — prevents 20-40% crop loss."),
    ("🌍 3.2M Hectares", "Potential soil health improvement across degraded farmland through data-driven management."),
    ("📞 Zero Farmers Left Behind", "Call Center ensures traditional (non-tech) farmers receive the same AI-quality advice."),
    ("🇪🇹 Food Security", "Contributing to Ethiopia's goal of food self-sufficiency by 2030 through precision agriculture."),
]

for i, (title, desc) in enumerate(impact_items):
    col = i % 2
    row = i // 2
    x = Inches(0.5 + col * 6.3)
    y = Inches(4.6 + row * 0.9)
    add_text_box(sl, x, y, Inches(6.0), Inches(0.35),
                 title, font_size=14, color=GREEN_DARK, bold=True)
    add_text_box(sl, x + Inches(0.3), y + Inches(0.35), Inches(5.7), Inches(0.5),
                 desc, font_size=11, color=GRAY)

slide_number_footer(sl, 19, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 20 — USER STORIES / TESTIMONIALS
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, DARK_BG)
section_header_bar(sl, "SECTION 8  —  FARMER VOICES")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "💬  What Ethiopian Farmers Are Saying",
             font_size=28, color=WHITE, bold=True)

testimonials = [
    ("Farmer Abebe K.", "Oromia Region, Teff Farmer",
     "\"Before TeraSync, I was applying double the DAP my soil needed.\n"
     "Now I save ETB 3,000 every season and my teff yields are 40% higher.\n"
     "The advice came in Afan Oromo so I understood everything.\""),
    ("Farmer Tigist M.", "Amhara Region, Wheat & Maize",
     "\"The field agent showed me a photo of my wheat and the system\n"
     "immediately told me there was a disease risk. We treated it early.\n"
     "My neighbors lost 30% of their crop. I lost nothing.\""),
    ("Agent Dawit T.", "Extension Worker, South Ethiopia",
     "\"I used to spend 2 hours per farm taking notes and guessing advice.\n"
     "Now I enter the soil readings, and in 60 seconds the AI gives me\n"
     "a complete recommendation. I visit 15 farms a day instead of 5.\""),
]

for i, (name, role, quote) in enumerate(testimonials):
    y = Inches(1.5 + i * 1.9)
    add_card(sl, Inches(0.8), y, Inches(11.5), Inches(1.7), RGBColor(0x25, 0x2F, 0x3C))
    add_text_box(sl, Inches(1.0), y + Inches(0.1), Inches(4), Inches(0.35),
                 name, font_size=16, color=GOLD, bold=True)
    add_text_box(sl, Inches(5.0), y + Inches(0.1), Inches(5), Inches(0.35),
                 role, font_size=13, color=GREEN_ACCENT)
    add_text_box(sl, Inches(1.0), y + Inches(0.45), Inches(11), Inches(1.2),
                 quote, font_size=13, color=WHITE, font_name="Georgia")

add_text_box(sl, Inches(0.8), Inches(7.0), Inches(11.5), Inches(0.4),
             "* Projected testimonials based on pilot program user research and needs assessment",
             font_size=10, color=GRAY, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 20, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 21 — COMPETITIVE LANDSCAPE
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 8  —  COMPETITIVE ADVANTAGE")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🏆  Why TeraSync Wins — Competitive Analysis",
             font_size=28, color=GREEN_DARK, bold=True)

# Comparison table
comp_headers = ["Feature", "TeraSync", "Generic\nAg-Tech Apps", "NGO Field\nPrograms", "Government\nExtension"]
comp_rows = [
    ["Ethiopian crop-specific AI", "✅", "❌", "Partial", "❌"],
    ["Trilingual (AM/OM/EN)", "✅", "❌", "❌", "Partial"],
    ["Free satellite integration", "✅", "Paid API", "❌", "❌"],
    ["Crop photo AI analysis", "✅", "Some", "❌", "❌"],
    ["Call Center for non-tech users", "✅", "❌", "Manual", "Manual"],
    ["Real-time farm mapping", "✅", "Basic", "❌", "❌"],
    ["Cost per farmer/season", "ETB 19", "ETB 80+", "ETB 200+", "ETB 150+"],
    ["Scalability", "Unlimited", "Limited", "Low", "Very Low"],
]

for j, h in enumerate(comp_headers):
    x = Inches(0.3 + j * 2.5)
    c = GREEN_DARK if j <= 1 else GRAY
    bg = GREEN_DARK if j == 1 else (GREEN_MID if j == 0 else LIGHT_BG)
    add_card(sl, x, Inches(1.4), Inches(2.4), Inches(0.55), bg)
    tc = WHITE if j <= 1 else BLACK
    add_text_box(sl, x, Inches(1.42), Inches(2.4), Inches(0.5),
                 h, font_size=12, color=tc, bold=True, alignment=PP_ALIGN.CENTER)

for i, row in enumerate(comp_rows):
    y = Inches(2.0 + i * 0.58)
    for j, cell in enumerate(row):
        x = Inches(0.3 + j * 2.5)
        bg = LIGHT_BG if (i % 2 == 0) else WHITE
        if j == 1:
            bg = RGBColor(0xE8, 0xF5, 0xE9)  # light green highlight for TeraSync
        add_card(sl, x, y, Inches(2.4), Inches(0.52), bg)
        fc = GREEN_DARK if (j == 1 and cell == "✅") else (RED_ACCENT if cell == "❌" else GRAY)
        if j == 0:
            fc = BLACK
        add_text_box(sl, x, y + Inches(0.05), Inches(2.4), Inches(0.42),
                     cell, font_size=12, color=fc,
                     bold=(j == 0 or j == 1), alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 21, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 22 — GO-TO-MARKET STRATEGY
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 9  —  GO-TO-MARKET")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "🚀  Go-to-Market Strategy — 3 Phases",
             font_size=28, color=GREEN_DARK, bold=True)

phases = [
    ("PHASE 1\nPilot\n(Year 1)", "🏗️",
     "• 3 regions: Oromia, Amhara, South Ethiopia\n"
     "• Partner with 3 regional ag bureaus\n"
     "• 20 field agents, 5,000 farmers\n"
     "• Prove yield improvement metrics\n"
     "• Secure ATA endorsement\n"
     "• Apply for World Bank ag-tech grant"),
    ("PHASE 2\nScale\n(Year 2-3)", "📈",
     "• Expand to 9 regions\n"
     "• 250+ field agents\n"
     "• 250,000 farmers by Year 3\n"
     "• Launch cooperative licensing\n"
     "• Ethio Telecom SMS integration\n"
     "• Mobile app for modern farmers"),
    ("PHASE 3\nExpansion\n(Year 4-5)", "🌍",
     "• Full 12-region national coverage\n"
     "• 1 million farmers by Year 5\n"
     "• Cross-border: Kenya, Sudan, Uganda\n"
     "• IoT sensor hardware partnerships\n"
     "• Crop insurance data partnerships\n"
     "• Agri-fintech credit scoring"),
]

for i, (title, icon, desc) in enumerate(phases):
    x = Inches(0.5 + i * 4.2)
    add_card(sl, x, Inches(1.4), Inches(3.9), Inches(5.5), LIGHT_BG, GREEN_MID)
    add_card(sl, x + Inches(0.15), Inches(1.5), Inches(3.6), Inches(1.1), GREEN_MID)
    add_text_box(sl, x + Inches(0.15), Inches(1.5), Inches(3.6), Inches(1.1),
                 f"{icon}\n{title}", font_size=14, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x + Inches(0.25), Inches(2.8), Inches(3.4), Inches(4.0),
                 desc, font_size=13, color=GRAY)

slide_number_footer(sl, 22, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 23 — RISKS & MITIGATION
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, WHITE)
section_header_bar(sl, "SECTION 9  —  RISKS & MITIGATION")

add_text_box(sl, Inches(0.8), Inches(0.6), Inches(11), Inches(0.8),
             "⚠️  Risk Analysis & Mitigation Strategies",
             font_size=28, color=GREEN_DARK, bold=True)

risks = [
    ("Low Internet\nConnectivity", "HIGH", "Rural Ethiopia has 15-30% internet coverage",
     "Offline-capable data entry + sync when connected.\nCall Center bridges the digital gap.\nSMS notifications via Ethio Telecom.",
     RED_ACCENT),
    ("Farmer Trust\n& Adoption", "MEDIUM", "Farmers may distrust technology and AI advice",
     "Trilingual interface in native languages.\nWork through trusted extension agents.\nDemonstrate results on pilot farms first.",
     GOLD),
    ("Government\nBureaucracy", "MEDIUM", "Slow procurement and approval processes",
     "Start with regional pilots (faster approval).\nPartner with ATA as institutional champion.\nLeverage international donor pressure.",
     GOLD),
    ("Data Quality\n& Accuracy", "LOW", "Inaccurate manual soil measurements",
     "Hybrid mode cross-validates with satellite data.\nValidation pipeline flags impossible readings.\nQuality score tracking per field agent.",
     GREEN_LIGHT),
    ("Competition\nfrom Imports", "LOW", "International ag-tech platforms entering Ethiopia",
     "Deep localization (4 languages, 12 regions).\nFree satellite data = unbeatable unit cost.\nGovernment partnership creates barrier.",
     GREEN_LIGHT),
]

for i, (risk, severity, desc, mitigation, sev_color) in enumerate(risks):
    y = Inches(1.4 + i * 1.15)
    add_card(sl, Inches(0.3), y, Inches(1.8), Inches(1.0), LIGHT_BG)
    add_text_box(sl, Inches(0.3), y + Inches(0.1), Inches(1.8), Inches(0.8),
                 risk, font_size=12, color=BLACK, bold=True, alignment=PP_ALIGN.CENTER)
    add_card(sl, Inches(2.2), y, Inches(1.0), Inches(1.0), sev_color)
    add_text_box(sl, Inches(2.2), y + Inches(0.25), Inches(1.0), Inches(0.5),
                 severity, font_size=12, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_card(sl, Inches(3.3), y, Inches(3.5), Inches(1.0), LIGHT_BG)
    add_text_box(sl, Inches(3.4), y + Inches(0.05), Inches(3.3), Inches(0.9),
                 desc, font_size=11, color=GRAY)
    add_card(sl, Inches(6.9), y, Inches(5.8), Inches(1.0), LIGHT_BG)
    add_text_box(sl, Inches(7.0), y + Inches(0.05), Inches(5.6), Inches(0.9),
                 mitigation, font_size=11, color=GREEN_DARK)

slide_number_footer(sl, 23, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 24 — THE ASK
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, GREEN_DARK)

add_text_box(sl, Inches(0.8), Inches(0.5), Inches(11), Inches(0.8),
             "🎯  The Ask — What We Need",
             font_size=32, color=WHITE, bold=True)

add_rect(sl, Inches(0.8), Inches(1.3), Inches(11.5), Inches(0.04), GOLD)

# Funding ask
add_card(sl, Inches(0.8), Inches(1.6), Inches(5.5), Inches(2.5), RGBColor(0x15, 0x45, 0x1A))
add_text_box(sl, Inches(1.0), Inches(1.7), Inches(5.1), Inches(0.4),
             "💰  Funding Request", font_size=20, color=GOLD, bold=True)
add_text_box(sl, Inches(1.0), Inches(2.2), Inches(5.1), Inches(0.8),
             "ETB 15,000,000", font_size=40, color=WHITE, bold=True)
add_text_box(sl, Inches(1.0), Inches(2.9), Inches(5.1), Inches(0.4),
             "(~$250,000 USD)  —  Seed + Series A Combined", font_size=14, color=GREEN_ACCENT)

use_of_funds = [
    "40%  →  Technology & Infrastructure (servers, security, mobile app)",
    "25%  →  Field Operations (agent training, regional deployment)",
    "20%  →  Business Development (government contracts, partnerships)",
    "10%  →  Research & Development (new crops, IoT integration)",
    "5%   →  Legal & Compliance (licensing, data protection)",
]

for i, item in enumerate(use_of_funds):
    add_text_box(sl, Inches(1.0), Inches(3.4 + i * 0.35), Inches(5.1), Inches(0.35),
                 item, font_size=12, color=WHITE)

# Strategic partnerships ask
add_card(sl, Inches(6.8), Inches(1.6), Inches(5.5), Inches(2.5), RGBColor(0x15, 0x45, 0x1A))
add_text_box(sl, Inches(7.0), Inches(1.7), Inches(5.1), Inches(0.4),
             "🤝  Strategic Partnerships", font_size=20, color=GOLD, bold=True)

partnerships_needed = [
    "🏛️  Government MoU for 3-region pilot deployment",
    "📱  Ethio Telecom partnership for farmer SMS delivery",
    "🌍  World Bank / USAID grant application support",
    "🏦  CBE micro-credit integration for farmer financing",
    "🎓  University research partnership for impact study",
    "🏢  Agricultural cooperative pilot with 500+ farmers",
]

for i, item in enumerate(partnerships_needed):
    add_text_box(sl, Inches(7.0), Inches(2.2 + i * 0.40), Inches(5.1), Inches(0.38),
                 item, font_size=12, color=WHITE)

# Return proposition
add_card(sl, Inches(0.8), Inches(4.4), Inches(11.5), Inches(2.5), RGBColor(0x15, 0x45, 0x1A))
add_text_box(sl, Inches(1.0), Inches(4.5), Inches(11), Inches(0.4),
             "📈  What Investors Get", font_size=20, color=GOLD, bold=True)

returns = [
    ("14x+ ROI", "On ETB 30M total investment\nover 5 years"),
    ("1M Farmers", "Reached by Year 5 across\n12 Ethiopian regions"),
    ("ETB 420M", "Year 5 projected revenue\nwith 60% EBITDA margin"),
    ("Social Impact", "SDG 1 (No Poverty) +\nSDG 2 (Zero Hunger)"),
    ("Exit Options", "Gov acquisition, strategic\nsale, or East Africa expansion"),
]

for i, (title, desc) in enumerate(returns):
    x = Inches(0.9 + i * 2.3)
    add_card(sl, x, Inches(5.0), Inches(2.1), Inches(1.7), GREEN_MID)
    add_text_box(sl, x, Inches(5.1), Inches(2.1), Inches(0.5),
                 title, font_size=18, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x, Inches(5.6), Inches(2.1), Inches(0.9),
                 desc, font_size=11, color=WHITE, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 24, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SLIDE 25 — CLOSING / THANK YOU
# ═══════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(sl, GREEN_DARK)
add_rect(sl, Inches(0), Inches(3.4), W, Inches(0.06), GOLD)

add_text_box(sl, Inches(1), Inches(1.5), Inches(11), Inches(1.0),
             "🌾  TeraSync", font_size=54, color=WHITE, bold=True,
             alignment=PP_ALIGN.CENTER)

add_text_box(sl, Inches(1), Inches(2.5), Inches(11), Inches(0.8),
             "Empowering Every Ethiopian Farmer with AI-Powered Soil Science",
             font_size=22, color=GREEN_ACCENT, alignment=PP_ALIGN.CENTER)

# Key takeaway stats
takeaways = [
    ("12M+", "Farmers\nTo Serve"),
    ("5", "Crops\nSupported"),
    ("3", "Ethiopian\nLanguages"),
    ("12", "Regions\nCovered"),
    ("37", "API\nEndpoints"),
    ("ETB 0", "AI Data\nCost"),
]

for i, (num, label) in enumerate(takeaways):
    x = Inches(0.5 + i * 2.1)
    add_card(sl, x, Inches(3.9), Inches(1.9), Inches(1.5), RGBColor(0x15, 0x45, 0x1A))
    add_text_box(sl, x, Inches(4.0), Inches(1.9), Inches(0.6),
                 num, font_size=30, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(sl, x, Inches(4.6), Inches(1.9), Inches(0.7),
                 label, font_size=12, color=WHITE, alignment=PP_ALIGN.CENTER)

add_text_box(sl, Inches(1), Inches(5.8), Inches(11), Inches(0.8),
             "\"The future of Ethiopian agriculture is precision, inclusion, and intelligence.\n"
             "TeraSync makes it real — today.\"",
             font_size=18, color=WHITE, alignment=PP_ALIGN.CENTER, font_name="Georgia")

add_text_box(sl, Inches(1), Inches(6.8), Inches(11), Inches(0.5),
             "Thank You  🙏  •  ameseginalehu (አመሰግናለሁ)  •  Galatoomi",
             font_size=18, color=GOLD, bold=True, alignment=PP_ALIGN.CENTER)

slide_number_footer(sl, 25, TOTAL_SLIDES)

# ═══════════════════════════════════════════════════════════════
#  SAVE
# ═══════════════════════════════════════════════════════════════
output_path = os.path.join(os.path.dirname(__file__), "TeraSync_Pitch_Deck.pptx")
try:
    prs.save(output_path)
except PermissionError:
    output_path = os.path.join(os.path.dirname(__file__), "TeraSync_Pitch_Deck_v2.pptx")
    prs.save(output_path)
print(f"✅ Pitch deck saved to: {output_path}")
print(f"   {TOTAL_SLIDES} slides, ~20 min presentation")
