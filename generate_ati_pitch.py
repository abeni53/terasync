"""
TeraSync – ATI BYS Pitch Deck  (v6.1)
10 slides  ·  Research-backed  ·  Visual & human-made feel
Now with real 3D CAD prototype renders!
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os, math

# ── Paths ────────────────────────────────────────────────────────────
RENDER_DIR = os.path.join(os.path.dirname(__file__), "hardware", "renders")
IMG_DIR    = os.path.join(os.path.dirname(__file__), "images")
IMG_PITCH  = os.path.join(RENDER_DIR, "terasync_pitch_demo.png")
IMG_HERO   = os.path.join(RENDER_DIR, "terasync_pitch_hero.png")
IMG_EXPLOD = os.path.join(RENDER_DIR, "terasync_exploded.png")
IMG_XRAY   = os.path.join(RENDER_DIR, "terasync_xray.png")
IMG_ASSEMBLED = os.path.join(RENDER_DIR, "terasync_assembled.png")
# Photos from user
IMG_FARMER     = os.path.join(IMG_DIR, "farmer.jpg")
IMG_DASHBOARD  = os.path.join(IMG_DIR, "dashboard.jpg")
IMG_SENSOR     = os.path.join(IMG_DIR, "sensor_field.jpg")
IMG_AGENT      = os.path.join(IMG_DIR, "field_agent.jpg")

def add_img(sl, path, left, top, width=None, height=None):
    """Add image to slide if file exists"""
    if os.path.exists(path):
        sl.shapes.add_picture(path, left, top, width, height)
        return True
    return False

# ── Colors ───────────────────────────────────────────────────────────
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
BLACK   = RGBColor(0x00, 0x00, 0x00)
BG      = RGBColor(0x0E, 0x1F, 0x11)       # deep forest
CARD    = RGBColor(0x15, 0x2D, 0x19)       # card bg
G1      = RGBColor(0x1B, 0x5E, 0x20)
G2      = RGBColor(0x2E, 0x7D, 0x32)
G3      = RGBColor(0x4C, 0xAF, 0x50)
G4      = RGBColor(0x81, 0xC7, 0x84)
GOLD    = RGBColor(0xFF, 0xB3, 0x00)
BROWN   = RGBColor(0x6D, 0x4C, 0x41)
DBROWN  = RGBColor(0x4E, 0x34, 0x2E)
RED     = RGBColor(0xE5, 0x39, 0x35)
ORANGE  = RGBColor(0xFF, 0x8F, 0x00)
BLUE    = RGBColor(0x1E, 0x88, 0xE5)
CYAN    = RGBColor(0x00, 0xAC, 0xC1)
PURPLE  = RGBColor(0x7B, 0x1F, 0xA2)
GREY    = RGBColor(0x9E, 0x9E, 0x9E)
LGREY   = RGBColor(0xBD, 0xBD, 0xBD)
DGREY   = RGBColor(0x42, 0x42, 0x42)
DRED    = RGBColor(0x8B, 0x00, 0x00)
SOLAR   = RGBColor(0x0D, 0x47, 0x6E)
DEV_GR  = RGBColor(0x37, 0x47, 0x4F)
TEAL    = RGBColor(0x00, 0x96, 0x88)
SOFT_W  = RGBColor(0xF5, 0xF5, 0xF0)      # warm white for text areas

W = Inches(13.333)
H = Inches(7.5)

prs = Presentation()
prs.slide_width = W
prs.slide_height = H

# ── Drawing helpers ──────────────────────────────────────────────────
def bg(s, c):
    s.background.fill.solid(); s.background.fill.fore_color.rgb = c

def rect(s, l, t, w, h, c):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    sh.fill.solid(); sh.fill.fore_color.rgb = c; sh.line.fill.background()
    return sh

def rrect(s, l, t, w, h, c):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    sh.fill.solid(); sh.fill.fore_color.rgb = c; sh.line.fill.background()
    return sh

def circ(s, cx, cy, r, c):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL,int(cx-r),int(cy-r),int(2*r),int(2*r))
    sh.fill.solid(); sh.fill.fore_color.rgb = c; sh.line.fill.background()
    return sh

def ring(s, cx, cy, r, c, lw=Pt(3)):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL,int(cx-r),int(cy-r),int(2*r),int(2*r))
    sh.fill.background(); sh.line.color.rgb = c; sh.line.width = lw
    return sh

def txt(s, l, t, w, h, text, sz=18, c=WHITE, b=False,
        al=PP_ALIGN.LEFT, an=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = None
    p = tf.paragraphs[0]; p.text = text
    p.font.size = Pt(sz); p.font.color.rgb = c; p.font.bold = b
    p.alignment = al; tf.vertical_anchor = an
    return tb

def mtxt(s, l, t, w, h, lines):
    """lines = [(text, size, color, bold, align), ...]"""
    tb = s.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = None
    for i, (tx, sz, c, b, al) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = tx; p.font.size = Pt(sz); p.font.color.rgb = c
        p.font.bold = b; p.alignment = al; p.space_after = Pt(3)
    return tb

def notes(s, text):
    s.notes_slide.notes_text_frame.text = text

def soil(s, lh=Inches(0.3)):
    base = H - 3*lh
    for i, c in enumerate([RGBColor(0x8D,0x6E,0x63), BROWN, DBROWN]):
        rect(s, Inches(0), base + i*lh, W, lh, c)

def bar_shape(s, x, bot, bw, bh, color):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, int(bot-bh), bw, int(bh))
    sh.fill.solid(); sh.fill.fore_color.rgb = color; sh.line.fill.background()
    return sh

def footer(s, slide_num, total=10):
    """Subtle branding footer"""
    rect(s, Inches(0), H - Inches(0.35), W, Inches(0.35), RGBColor(0x08,0x14,0x0A))
    txt(s, Inches(0.5), H - Inches(0.33), Inches(3), Inches(0.3),
        "TeraSync  ·  Smart Soil Monitoring", 9, GREY, False, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
    txt(s, Inches(10), H - Inches(0.33), Inches(3), Inches(0.3),
        f"{slide_num} / {total}", 9, GREY, False, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)

def person(s, cx, cy, hr, bh, c):
    circ(s, cx, int(cy - bh/2 - hr), hr, c)
    bw = int(hr * 2.5)
    rrect(s, int(cx - bw/2), int(cy - bh/2 + hr*0.3), bw, int(bh*0.7), c)

def device_visual(s, cx, cy, sc=1.0):
    """Compact device illustration"""
    bw = int(Inches(1.6)*sc); bh = int(Inches(2.2)*sc)
    bx = int(cx - bw/2); by = int(cy - bh/2)
    sh = rrect(s, bx, by, bw, bh, DEV_GR)
    sh.line.color.rgb = G4; sh.line.width = Pt(2)
    # solar
    sw = int(bw*0.8); ssh = int(Inches(0.35)*sc)
    sx = int(cx - sw/2); sy = int(by + Inches(0.1)*sc)
    rrect(s, sx, sy, sw, ssh, SOLAR)
    txt(s, sx, sy, sw, ssh, "☀️", int(12*sc), WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    # oled
    ow = int(Inches(0.9)*sc); oh = int(Inches(0.45)*sc)
    ox = int(cx - ow/2); oy = int(sy + ssh + Inches(0.12)*sc)
    rrect(s, ox, oy, ow, oh, BLACK)
    txt(s, ox, oy, ow, oh, "pH 6.5 | NPK", int(8*sc), CYAN, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    # prongs
    pw2 = int(Inches(0.08)*sc); ph2 = int(Inches(1.0)*sc)
    pgap = int(Inches(0.4)*sc); py2 = int(by + bh)
    px1 = int(cx - pgap/2 - pw2/2); px2 = int(cx + pgap/2 - pw2/2)
    rect(s, px1, py2, pw2, ph2, GREY); rect(s, px2, py2, pw2, ph2, GREY)
    circ(s, int(px1+pw2/2), int(py2+ph2), int(pw2*0.5), ORANGE)
    circ(s, int(px2+pw2/2), int(py2+ph2), int(pw2*0.5), G3)


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 1 — THE PROBLEM
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)

# Branding + title
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "The Problem", 44, RED, True)

txt(sl, Inches(0.8), Inches(1.6), Inches(11), Inches(0.5),
    "Millions of Ethiopian farmers are losing crops — and they don't know why.", 18, LGREY)

# Background photo — farmer in field, or assembled device render
if not add_img(sl, IMG_FARMER, Inches(8.5), Inches(0.8), Inches(4.5), Inches(3.0)):
    add_img(sl, IMG_ASSEMBLED, Inches(8.5), Inches(0.8), Inches(4.5), Inches(2.5))

# --- 4 stat cards — data from our research (the 2 PDFs) ---
stats = [
    ("84%",  "of the population still\ndepends on agriculture,\nyet yields keep falling",    RED),
    ("25%",  "of crop fields suffer\npre-harvest damage from\ninsects & heavy rains",         ORANGE),
    ("57%",  "of farmers don't use\nimproved seed varieties —\nno one guides them",           GOLD),
    ("< 1%", "of farmland has ever\nbeen scientifically\nsoil-tested",                        PURPLE),
]
for i, (num, desc, clr) in enumerate(stats):
    cx = Inches(0.7) + i * Inches(3.15)
    cy = Inches(2.6)
    cw2 = Inches(2.85); ch2 = Inches(2.5)
    rrect(sl, cx, cy, cw2, ch2, CARD)
    rect(sl, cx, cy, cw2, Inches(0.08), clr)
    txt(sl, cx, int(cy + Inches(0.2)), cw2, Inches(0.8),
        num, 48, clr, True, PP_ALIGN.CENTER)
    txt(sl, int(cx + Inches(0.2)), int(cy + Inches(1.1)), int(cw2 - Inches(0.4)), Inches(1.2),
        desc, 13, LGREY, False, PP_ALIGN.CENTER)

# Bottom insight bar
rrect(sl, Inches(0.5), Inches(5.4), Inches(12.3), Inches(0.75), DRED)
mtxt(sl, Inches(0.7), Inches(5.45), Inches(11.9), Inches(0.65), [
    ("68% of farmers use fertilizer — but without any soil data. They're spending money blind.", 14, WHITE, True, PP_ALIGN.CENTER),
    ("Meanwhile grain production declined 3.86% year-over-year even on large commercial farms.", 12, LGREY, False, PP_ALIGN.CENTER),
])

soil(sl)
footer(sl, 1)

notes(sl, """SLIDE 1 — THE PROBLEM  (1 minute)

"Let me start with a question: What happens when 84% of a country's
population depends on agriculture — but less than 1% of the soil
has ever been tested?

That's Ethiopia right now.

Based on national agricultural survey data:
- 25% of crop fields suffered pre-harvest damage last year.
  Insects caused 30% of it, excess rain caused 24%.
- 57% of farmers still use traditional seed varieties — nobody
  guides them on what to plant based on their soil.
- 68% DO use fertilizer... but they're applying it blind, because
  no one has tested what the soil actually needs.

The result? Grain production is actually DECLINING — even on the
big commercial farms with over a million hectares.

This is not a knowledge gap. It's a DATA gap. And that's what we solve."

DATA SOURCES: Ethiopian Socioeconomic Panel Survey 2021/22 (ESPS 5);
Large & Medium Scale Commercial Farms Sample Survey 2021/22.
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 2 — THE SOLUTION
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "The Solution", 44, G3, True)

# Dashboard screenshot on the right, or exploded device render
if not add_img(sl, IMG_DASHBOARD, Inches(8.0), Inches(0.0), Inches(5.3), Inches(3.0)):
    add_img(sl, IMG_EXPLOD, Inches(8.0), Inches(0.0), Inches(5.3), Inches(3.0))

txt(sl, Inches(0.8), Inches(1.6), Inches(10), Inches(0.5),
    "One platform that turns raw soil into actionable farming intelligence.", 18, LGREY)

# Left: text explanation
mtxt(sl, Inches(0.8), Inches(2.3), Inches(5.5), Inches(3.5), [
    ("TeraSync is a complete precision agriculture platform", 18, WHITE, True, PP_ALIGN.LEFT),
    ("", 6, WHITE, False, PP_ALIGN.LEFT),
    ("🌡️  Affordable solar-powered soil sensor (pH + NPK)", 14, G4, False, PP_ALIGN.LEFT),
    ("🧠  AI engine that recommends crops & fertilizer amounts", 14, G4, False, PP_ALIGN.LEFT),
    ("📱  Three dashboards — Farmer, Admin, Field Agent", 14, G4, False, PP_ALIGN.LEFT),
    ("📞  Call center & field agents for farmers without phones", 14, G4, False, PP_ALIGN.LEFT),
    ("🛰️  Free satellite data (weather, moisture, temperature)", 14, G4, False, PP_ALIGN.LEFT),
    ("🌍  Quadrilingual: Amharic · Afaan Oromoo · Tigrinya · English", 14, G4, False, PP_ALIGN.LEFT),
    ("", 6, WHITE, False, PP_ALIGN.LEFT),
    ("We don't just sell a device. We deliver a complete system", 16, GOLD, True, PP_ALIGN.LEFT),
    ("that works for EVERY farmer — even those with no phone.", 16, GOLD, True, PP_ALIGN.LEFT),
])

# Right: visual — 3 access modes
rbox = Inches(7.0)
rbw = Inches(5.8)

# Smartphone farmer
rrect(sl, rbox, Inches(2.3), rbw, Inches(1.3), RGBColor(0x0A,0x2F,0x1A))
rect(sl, rbox, Inches(2.3), Inches(0.08), Inches(1.3), G3)
txt(sl, int(rbox+Inches(0.3)), Inches(2.4), Inches(1), Inches(1),
    "📱", 36, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
mtxt(sl, int(rbox+Inches(1.2)), Inches(2.4), Inches(4.2), Inches(1.1), [
    ("Smartphone farmers (~5%)", 16, G3, True, PP_ALIGN.LEFT),
    ("Use the Farmer Dashboard directly — full app access, real-time soil results", 12, LGREY, False, PP_ALIGN.LEFT),
])

# Basic phone farmer
rrect(sl, rbox, Inches(3.7), rbw, Inches(1.3), RGBColor(0x0D,0x1A,0x33))
rect(sl, rbox, Inches(3.7), Inches(0.08), Inches(1.3), BLUE)
txt(sl, int(rbox+Inches(0.3)), Inches(3.8), Inches(1), Inches(1),
    "📞", 36, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
mtxt(sl, int(rbox+Inches(1.2)), Inches(3.8), Inches(4.2), Inches(1.1), [
    ("Basic phone farmers (~40%)", 16, BLUE, True, PP_ALIGN.LEFT),
    ("Our call center contacts them with personalized advice in their language", 12, LGREY, False, PP_ALIGN.LEFT),
])

# No phone farmer
rrect(sl, rbox, Inches(5.1), rbw, Inches(1.3), RGBColor(0x2B,0x14,0x07))
rect(sl, rbox, Inches(5.1), Inches(0.08), Inches(1.3), ORANGE)
txt(sl, int(rbox+Inches(0.3)), Inches(5.2), Inches(1), Inches(1),
    "🚶", 36, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
mtxt(sl, int(rbox+Inches(1.2)), Inches(5.2), Inches(4.2), Inches(1.1), [
    ("No-phone farmers (~55%)", 16, ORANGE, True, PP_ALIGN.LEFT),
    ("Trained field agents visit in person, test soil, and explain results face-to-face", 12, LGREY, False, PP_ALIGN.LEFT),
])

footer(sl, 2)

notes(sl, """SLIDE 2 — THE SOLUTION  (1 minute)

"So what's TeraSync?

It's a complete precision agriculture platform. Not just a gadget.

We have an affordable soil sensor — solar-powered, measures pH 
and NPK nutrients. An AI engine that takes those readings plus 
satellite weather data and tells the farmer: plant THIS crop, 
apply THIS much fertilizer.

But here's what makes us different:

We reach ALL farmers, not just the 5% with smartphones.
- Smartphone users get a full dashboard.
- Basic phone owners get a phone call from our call center.
- The 55% with NO phone? Our trained field agents visit in person.

One platform. Three access points. Four Ethiopian languages.
No farmer left behind."
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 3 — PRODUCT / SERVICE
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "Product & Service", 44, GOLD, True)

# LEFT — Sensor in the field photo OR CAD render
if os.path.exists(IMG_SENSOR):
    sl.shapes.add_picture(IMG_SENSOR, Inches(0.3), Inches(1.6), Inches(5.5), Inches(3.1))
elif os.path.exists(IMG_PITCH):
    sl.shapes.add_picture(IMG_PITCH, Inches(0.3), Inches(1.6), Inches(5.5), Inches(3.1))
else:
    device_visual(sl, Inches(3.2), Inches(3.2), 1.4)

txt(sl, Inches(1.4), Inches(5.4), Inches(3.6), Inches(0.4),
    "TeraSync Sensor v3.1", 16, GOLD, True, PP_ALIGN.CENTER)
txt(sl, Inches(1.4), Inches(5.8), Inches(3.6), Inches(0.3),
    "Stake · Press · Read — that simple", 12, LGREY, False, PP_ALIGN.CENTER)

# RIGHT — Spec cards
sx = Inches(6.5); sw = Inches(6.3)
specs = [
    ("Hardware", "Solar-powered · pH + NPK sensors\nESP32 brain · OLED display\n14,000 ብር (~$87) per device", G2, "🌡️"),
    ("Software", "AI crop recommendation engine\n3 dashboards · FastAPI backend\n37 endpoints · 13,500+ lines of code", BLUE, "💻"),
    ("Service", "Per-test soil analysis: 90 – 199 ብር\nCall center in 3 languages\nField agent visits for remote areas", TEAL, "🤝"),
    ("Data", "Free NASA & Open-Meteo satellite data\nSoil moisture · Temperature · Weather\nNDVI vegetation index", PURPLE, "🛰️"),
]
for i, (title, desc, clr, icon) in enumerate(specs):
    sy = Inches(1.3) + i * Inches(1.35)
    rrect(sl, sx, sy, sw, Inches(1.25), CARD)
    rect(sl, sx, sy, Inches(0.1), Inches(1.25), clr)
    circ(sl, int(sx + Inches(0.55)), int(sy + Inches(0.63)), Inches(0.35), clr)
    txt(sl, int(sx + Inches(0.25)), int(sy + Inches(0.28)), Inches(0.6), Inches(0.7),
        icon, 22, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    txt(sl, int(sx + Inches(1.05)), int(sy + Inches(0.05)), Inches(2), Inches(0.35),
        title, 18, clr, True)
    txt(sl, int(sx + Inches(1.05)), int(sy + Inches(0.4)), int(sw - Inches(1.3)), Inches(0.8),
        desc, 11, LGREY, False)

# Bottom: differentiator
rrect(sl, Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.45), G1)
txt(sl, Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.45),
    "1 device serves 100 farmers  ·  Results in minutes, not weeks  ·  Works offline in remote areas",
    13, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

footer(sl, 3)

notes(sl, """SLIDE 3 — PRODUCT & SERVICE  (1 minute)

"Let me walk you through what we actually built.

HARDWARE: A solar-powered soil sensor. Stake it into soil, press a 
button, read pH and NPK on the OLED screen. 14,000 Birr per device. 
No WiFi needed — works completely offline.

SOFTWARE: Behind that sensor is a full platform. AI crop recommendation 
engine, 3 dashboards for different user types, 37 API endpoints. 
13,500 lines of production code. This is real — not a concept.

SERVICE: We sell soil tests at 90-199 Birr each. Our call center 
reaches basic-phone farmers. Field agents handle the rest.

DATA: We pull FREE satellite data from NASA and Open-Meteo: 
temperature, moisture, weather, vegetation health.

One device serves 100 farmers. Results in minutes — not the 
4 weeks it takes at a government lab."
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 4 — MARKET OPPORTUNITY
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "Market Opportunity", 44, G3, True)

# --- LEFT: Concentric TAM/SAM/SOM ---
ccx = Inches(3.6); ccy = Inches(3.8)
circ(sl, ccx, ccy, Inches(2.5), G1)
txt(sl, int(ccx - Inches(2.3)), int(ccy - Inches(2.4)), Inches(4.6), Inches(0.45),
    "TAM   5 billion Br  (Eth. Ag-Tech)", 16, G4, True, PP_ALIGN.CENTER)
circ(sl, ccx, ccy, Inches(1.7), G2)
txt(sl, int(ccx - Inches(1.5)), int(ccy - Inches(1.0)), Inches(3), Inches(0.45),
    "SAM   800M Br  (Soil Services)", 16, WHITE, True, PP_ALIGN.CENTER)
circ(sl, ccx, ccy, Inches(0.9), G3)
txt(sl, int(ccx - Inches(0.8)), int(ccy - Inches(0.2)), Inches(1.6), Inches(0.6),
    "SOM\n20M Br", 18, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

# --- RIGHT: Research-backed market data ---
fx = Inches(7.0); fw = Inches(6.0)
txt(sl, fx, Inches(1.2), fw, Inches(0.4),
    "What our research uncovered", 16, GOLD, True)

facts = [
    ("🌾", "15 million+ smallholder farmers",
     "88.7% of rural households actively grow crops", WHITE),
    ("🏭", "Over 1 million hectares of commercial farmland",
     "Producing 87.7 million quintals annually — and declining", G4),
    ("💊", "1.5 million quintals of fertilizer used",
     "Applied across 650,000+ Ha with zero soil analysis", ORANGE),
    ("📉", "Grain output fell 3.86% year-over-year",
     "Despite record spending on inputs — the blind approach isn't working", RED),
    ("🔬", "Less than 1% of soil scientifically tested",
     "This isn't a competitive market — it barely exists", GOLD),
]
for i, (icon, title, desc, clr) in enumerate(facts):
    fy = Inches(1.7) + i * Inches(0.95)
    rrect(sl, fx, fy, fw, Inches(0.85), CARD)
    rect(sl, fx, fy, Inches(0.08), Inches(0.85), clr)
    txt(sl, int(fx+Inches(0.2)), int(fy+Inches(0.12)), Inches(0.5), Inches(0.6),
        icon, 20, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    txt(sl, int(fx+Inches(0.7)), int(fy+Inches(0.05)), Inches(5), Inches(0.35),
        title, 14, clr, True)
    txt(sl, int(fx+Inches(0.7)), int(fy+Inches(0.4)), Inches(5), Inches(0.35),
        desc, 11, LGREY, False)

footer(sl, 4)

notes(sl, """SLIDE 4 — MARKET OPPORTUNITY  (1 minute)

"Now let me show you the size of this opportunity — in Birr.

TAM — Ethiopia's agricultural technology market: about 5 billion Birr.
That's a conservative slice of the 65 billion Birr ag-inputs market.

SAM — The soil testing and analytics segment: 800 million Birr.
About 2 million reachable farmers × 2 tests/year × 100 Birr per test,
plus hardware, SaaS contracts, and government deals.

SOM — What WE can realistically capture in 3 years: 20 million Birr.
That's based on 200 devices, 50,000 farmers tested, and 50 woreda
contracts. Conservative, achievable numbers.

But let me tell you WHY this market is real — with data.

Based on our research from national agricultural surveys:
- 88.7% of rural households grow crops — that's 15 million+ farmers
- Commercial farms alone cover over 1 MILLION hectares
- Farmers applied 1.5 million quintals of fertilizer — but with 
  ZERO soil analysis. They don't know what they're putting on.
- Despite all that spending, grain production actually DECLINED 
  3.86% year-over-year.

And here's the opportunity: less than 1% of soil has been tested.
We're not fighting for market share — we're CREATING a market."

DATA: Ethiopian Socioeconomic Panel Survey (ESPS 5), 2021/22;
Large & Medium Commercial Farms Sample Survey, 2021/22.
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 5 — BUSINESS MODEL
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "Business Model", 44, GOLD, True)

txt(sl, Inches(0.8), Inches(1.6), Inches(10), Inches(0.4),
    "Three revenue streams — recurring revenue at the core.", 18, LGREY)

# Three cards
pillars = [
    ("💰", "Hardware Sales", "30%",
     "14,000 ብር per device\n1 device serves 100 farmers\nSold to cooperatives & NGOs\nOne-time purchase", G2),
    ("🧪", "Per-Test Fees", "50%",
     "90 – 199 ብር per soil test\nRecurring — farmers test every season\nPay-per-use model\nAgent collects on the ground", G3),
    ("📊", "SaaS Dashboard", "20%",
     "Monthly subscription\nFor cooperatives & government\nBulk data analytics access\nRegional soil trend reports", BLUE),
]
pw = Inches(3.6); ph = Inches(3.8)
for i, (icon, title, pct, desc, clr) in enumerate(pillars):
    px = Inches(0.7) + i * Inches(4.1)
    rrect(sl, px, Inches(2.2), pw, ph, CARD)
    rect(sl, px, Inches(2.2), pw, Inches(0.1), clr)

    # Icon + pct badge
    circ(sl, int(px + pw/2), int(Inches(2.2) + Inches(0.8)), Inches(0.55), clr)
    txt(sl, int(px + pw/2 - Inches(0.4)), int(Inches(2.2) + Inches(0.45)),
        Inches(0.8), Inches(0.7), icon, 28, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    # Percentage badge
    rrect(sl, int(px + pw - Inches(0.8)), int(Inches(2.3)), Inches(0.7), Inches(0.35), clr)
    txt(sl, int(px + pw - Inches(0.8)), int(Inches(2.3)), Inches(0.7), Inches(0.35),
        pct, 14, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    txt(sl, px, int(Inches(3.2)), pw, Inches(0.45),
        title, 22, WHITE, True, PP_ALIGN.CENTER)
    # Divider line
    rect(sl, int(px + Inches(0.4)), int(Inches(3.7)), int(pw - Inches(0.8)), Inches(0.02), clr)
    txt(sl, int(px + Inches(0.3)), int(Inches(3.85)), int(pw - Inches(0.6)), Inches(1.5),
        desc, 13, LGREY, False, PP_ALIGN.CENTER)

# Unit economics callout
rrect(sl, Inches(0.7), Inches(6.2), Inches(12.0), Inches(0.45), G1)
txt(sl, Inches(0.7), Inches(6.2), Inches(12.0), Inches(0.45),
    "Unit economics:  14,000 ብር device ÷ 100 farmers = 140 ብር/farmer  ·  ~40% gross margin per test",
    13, GOLD, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

footer(sl, 5)

notes(sl, """SLIDE 5 — BUSINESS MODEL  (45 seconds)

"We have three revenue streams:

1. HARDWARE (30%) — We sell devices to cooperatives and NGOs at 
   14,000 Birr. Each device serves 100 farmers. This gets us in 
   the door.

2. PER-TEST FEES (50%) — The real business. Every soil test costs 
   90-199 Birr. Farmers test each season, so this is recurring 
   revenue. It's the core of our model.

3. SaaS DASHBOARD (20%) — Cooperatives and government agencies 
   pay a monthly subscription for data analytics and regional 
   soil trend reports.

Unit economics: 14,000 Birr per device, divided by 100 farmers, 
means 140 Birr per farmer to serve. With 40% margins on tests.

Hardware opens the door. Tests create recurring revenue. 
SaaS creates long-term sticky value."
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 6 — GO-TO-MARKET STRATEGY
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "Go-to-Market Strategy", 44, G3, True)

# Field agent photo, or pitch demo render
if not add_img(sl, IMG_AGENT, Inches(9.0), Inches(0.0), Inches(4.3), Inches(2.8)):
    add_img(sl, IMG_PITCH, Inches(9.0), Inches(0.0), Inches(4.3), Inches(2.4))

txt(sl, Inches(0.8), Inches(1.6), Inches(10), Inches(0.4),
    "Phased rollout — start small, prove it works, then scale.", 18, LGREY)

# Three phases as a timeline
phases = [
    ("Phase 1", "Months 1-6", "PILOT & PROVE",
     "50 devices across 14 regions\n5,000 farmers served\nPartner with 3-5 cooperatives\nCollect real-world soil data\nIterate based on feedback",
     G2, "🌱"),
    ("Phase 2", "Months 7-18", "GROW & CONTRACT",
     "250 devices deployed\n25,000 farmers served\nGovernment & NGO contracts\nCall center fully operational\n10+ cooperative partnerships",
     G3, "🌿"),
    ("Phase 3", "Months 19-36", "SCALE & EXPAND",
     "1,000+ devices deployed\n100,000+ farmers served\nEast Africa expansion\nSaaS platform for agri-orgs\nOEM partnerships",
     GOLD, "🌳"),
]
for i, (name, time, tag, desc, clr, icon) in enumerate(phases):
    px = Inches(0.6) + i * Inches(4.2)
    pw2 = Inches(3.9); ph2 = Inches(4.0)
    py = Inches(2.3)

    rrect(sl, px, py, pw2, ph2, CARD)
    rect(sl, px, py, pw2, Inches(0.1), clr)

    # Phase number + icon
    circ(sl, int(px + Inches(0.55)), int(py + Inches(0.65)), Inches(0.4), clr)
    txt(sl, int(px + Inches(0.2)), int(py + Inches(0.35)), Inches(0.7), Inches(0.6),
        icon, 24, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    txt(sl, int(px + Inches(1.1)), int(py + Inches(0.2)), Inches(2.5), Inches(0.35),
        name, 20, WHITE, True)
    txt(sl, int(px + Inches(1.1)), int(py + Inches(0.55)), Inches(2.5), Inches(0.25),
        time, 12, clr, True)
    rrect(sl, int(px + Inches(1.1)), int(py + Inches(0.85)), Inches(1.6), Inches(0.3), clr)
    txt(sl, int(px + Inches(1.1)), int(py + Inches(0.85)), Inches(1.6), Inches(0.3),
        tag, 10, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    txt(sl, int(px + Inches(0.3)), int(py + Inches(1.4)), int(pw2 - Inches(0.6)), Inches(2.2),
        desc, 13, LGREY, False)

    # Arrow between phases
    if i < 2:
        ax = int(px + pw2 + Inches(0.05))
        txt(sl, ax, int(py + Inches(1.5)), Inches(0.3), Inches(0.5),
            "→", 28, G4, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

# Key insight at bottom
rrect(sl, Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.45), G1)
mtxt(sl, Inches(0.7), Inches(6.52), Inches(11.9), Inches(0.4), [
    ("Target regions: Oromia (318K Ha), Amhara, SNNPR, Tigray — the four largest agricultural zones", 12, WHITE, True, PP_ALIGN.CENTER),
])

footer(sl, 6)

notes(sl, """SLIDE 6 — GO-TO-MARKET STRATEGY  (45 seconds)

"We're not trying to boil the ocean. Three clear phases:

PHASE 1 — Pilot & Prove (6 months):
50 devices, 14 regions, 5,000 farmers. Partner with cooperatives. 
Collect real soil data. Iterate.

PHASE 2 — Grow & Contract (months 7-18):
250 devices, 25,000 farmers. Government and NGO contracts. 
Call center fully running.

PHASE 3 — Scale & Expand (months 19-36):
1,000+ devices, 100,000+ farmers. Expand to Kenya, Uganda, Tanzania.

We start in the largest agricultural regions: Oromia — which has 
over 318,000 hectares of commercial farmland alone — then Amhara, 
SNNPR, and Tigray.

Small, prove it works, then scale aggressively."

DATA: Regional farm data from Commercial Farms Survey 2021/22
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 7 — FINANCIAL PROJECTIONS
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "Financial Projections", 44, G3, True)

txt(sl, Inches(0.8), Inches(1.6), Inches(6), Inches(0.4),
    "All figures in Ethiopian Birr (ብር)", 16, LGREY)

# === LEFT: Bar chart ===
bar_base_y = Inches(5.0)
bw3 = Inches(0.7)
bgap3 = Inches(0.25)
gg3 = Inches(1.0)
max_v = 18_800_000
max_ht = Inches(2.5)

years = [
    ("Year 1", 780_000, -424_000),
    ("Year 2", 4_100_000, 306_000),
    ("Year 3", 18_790_000, 7_190_000),
]
for i, (yr, rev, prof) in enumerate(years):
    gx = int(Inches(1.0) + i * (2*bw3 + bgap3 + gg3))
    rh = int(max_ht * rev / max_v)
    bar_shape(sl, gx, int(bar_base_y), int(bw3), rh, G3)
    txt(sl, gx, int(bar_base_y - rh - Inches(0.3)), int(bw3), Inches(0.25),
        f"{rev/1e6:.1f}M" if rev >= 1e6 else f"{rev/1e3:.0f}K",
        10, G4, True, PP_ALIGN.CENTER)

    px3 = int(gx + bw3 + bgap3)
    if prof > 0:
        ph3 = int(max_ht * prof / max_v)
        bar_shape(sl, px3, int(bar_base_y), int(bw3), ph3, GOLD)
        txt(sl, px3, int(bar_base_y - ph3 - Inches(0.3)), int(bw3), Inches(0.25),
            f"{prof/1e6:.1f}M", 10, GOLD, True, PP_ALIGN.CENTER)
    else:
        ph3 = int(max_ht * abs(prof) / max_v)
        bar_shape(sl, px3, int(bar_base_y), int(bw3), ph3, RED)
        txt(sl, px3, int(bar_base_y - ph3 - Inches(0.3)), int(bw3), Inches(0.25),
            f"-{abs(prof)/1e3:.0f}K", 10, RED, True, PP_ALIGN.CENTER)

    txt(sl, gx, int(bar_base_y + Inches(0.05)), int(2*bw3 + bgap3), Inches(0.25),
        yr, 11, LGREY, True, PP_ALIGN.CENTER)

# legend
rect(sl, Inches(1.0), Inches(1.5), Inches(0.15), Inches(0.15), G3)
txt(sl, Inches(1.2), Inches(1.5), Inches(1), Inches(0.2), "Revenue", 10, G4)
rect(sl, Inches(2.2), Inches(1.5), Inches(0.15), Inches(0.15), GOLD)
txt(sl, Inches(2.4), Inches(1.5), Inches(1), Inches(0.2), "Profit", 10, GOLD)

# === RIGHT: Table ===
tx2 = Inches(7.0); tw2 = Inches(6.0)

txt(sl, tx2, Inches(1.5), tw2, Inches(0.35),
    "Three-Year Summary", 16, GOLD, True)

hdr = ("", "Year 1", "Year 2", "Year 3")
rows2 = [
    ("Revenue",     "780K",    "4.1M",    "18.8M"),
    ("Expenses",    "1.2M",    "3.8M",    "11.6M"),
    ("Profit/Loss", "-424K",   "+306K",   "+7.2M"),
    ("Farmers",     "5,000",   "25,000",  "100,000"),
    ("Devices",     "50",      "250",     "1,000"),
    ("Agents",      "14",      "50",      "150"),
]
cws = [Inches(1.4), Inches(1.4), Inches(1.4), Inches(1.8)]
# Header row
for c, val in enumerate(hdr):
    rrect(sl, int(tx2 + sum(cws[:c])), Inches(1.9), int(cws[c]), Inches(0.35), G2)
    txt(sl, int(tx2 + sum(cws[:c])), Inches(1.9), int(cws[c]), Inches(0.35),
        val, 11, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
# Data rows
for r, row in enumerate(rows2):
    ry = Inches(2.25) + r * Inches(0.4)
    cc = CARD if r % 2 else RGBColor(0x10,0x25,0x13)
    for c, val in enumerate(row):
        rrect(sl, int(tx2 + sum(cws[:c])), int(ry), int(cws[c]), Inches(0.38), cc)
        fc = (GOLD if c == 0 else
              RED if val.startswith("-") else
              G4 if val.startswith("+") else WHITE)
        txt(sl, int(tx2 + sum(cws[:c])), int(ry), int(cws[c]), Inches(0.38),
            val, 11, fc, c == 0, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

# Key metrics
rrect(sl, tx2, Inches(4.7), tw2, Inches(1.5), G1)
mtxt(sl, int(tx2+Inches(0.3)), Inches(4.8), int(tw2-Inches(0.6)), Inches(1.3), [
    ("Key Metrics", 14, GOLD, True, PP_ALIGN.LEFT),
    ("📈  Break-even: Mid Year 2", 12, WHITE, False, PP_ALIGN.LEFT),
    ("💰  Year 3 ROI: 860%", 12, WHITE, False, PP_ALIGN.LEFT),
    ("📊  24x revenue growth from Y1 to Y3", 12, WHITE, False, PP_ALIGN.LEFT),
    ("🎯  100K farmers reached by month 36", 12, WHITE, False, PP_ALIGN.LEFT),
])

footer(sl, 7)

notes(sl, """SLIDE 7 — FINANCIAL PROJECTIONS  (1 minute)

"Let me show you the numbers. All in Ethiopian Birr.

Year 1: 780,000 Birr revenue. Net loss of 424,000 — expected.
We're building infrastructure with 50 devices, 14 field agents.

Year 2: Revenue jumps to 4.1 million. We break even mid-year.
250 devices, 25,000 farmers, government contracts kicking in.

Year 3: 18.8 million revenue. 7.2 million profit.
Over 1,000 devices, 100,000 farmers, East Africa expansion.

Key metrics: Break-even mid Year 2. ROI of 860% by Year 3. 
24 times revenue growth from Year 1 to Year 3.

These projections are grounded in real market data — 15 million+ 
farmers, less than 1% served, and we've done the unit economics."
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 8 — THE COMPETITION
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "The Competition", 44, G3, True)

txt(sl, Inches(0.8), Inches(1.5), Inches(10), Inches(0.4),
    "We respect the landscape — and we know exactly where we fit.", 16, LGREY)

# Comparison table
col_x = [Inches(0.4), Inches(3.0), Inches(5.8), Inches(8.6)]
col_w2 = [Inches(2.4), Inches(2.7), Inches(2.7), Inches(3.4)]
ry0 = Inches(2.2)
rh2 = Inches(0.78)

hdrs = ["Feature", "Omishtu-Joy\n(Jimma startup)", "Manual\nExtension", "TeraSync\n(Us)"]
hclrs = [DGREY, DGREY, DGREY, G2]
for j, (h, hc) in enumerate(zip(hdrs, hclrs)):
    rrect(sl, col_x[j], ry0, col_w2[j], rh2, hc)
    txt(sl, col_x[j], ry0, col_w2[j], rh2,
        h, 12, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

comp_rows = [
    ("Speed",        "Instant",       "Instant\n(inaccurate)",  "Minutes ✅"),
    ("Cost/farmer",  "17,000 ብር\n(device)",  "Free\n(guesswork)",  "~90 ብር ✅"),
    ("Phone needed", "Smartphone\nrequired",  "Agent only",   "Any / None ✅"),
    ("AI advice",    "Basic",          "None",                "Full AI ✅"),
    ("Languages",    "2",              "Verbal only",         "4 ✅"),
    ("Dashboards",   "Mobile app",     "None",                "3 dashboards ✅"),
]
alt_c = [RGBColor(0x10,0x25,0x13), CARD]
for r, (feat, *vals) in enumerate(comp_rows):
    ry2 = ry0 + (r+1) * rh2
    all_v = [feat] + list(vals)
    for j, v in enumerate(all_v):
        cc = G1 if j == 3 else alt_c[r%2]
        rrect(sl, col_x[j], ry2, col_w2[j], rh2, cc)
        fc = G4 if j == 3 else (WHITE if j == 0 else LGREY)
        txt(sl, col_x[j], ry2, col_w2[j], rh2,
            v, 11, fc, j == 0 or j == 3, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

footer(sl, 8)

notes(sl, """SLIDE 8 — THE COMPETITION  (1 minute)

"Let's be transparent about the landscape.

OMISHTU-JOY — A real startup from Jimma with 5,500 farmers. They 
proved the market EXISTS. But their device costs 17,000 Birr and 
REQUIRES a smartphone. That excludes 95% of our target farmers.

MANUAL EXTENSION — Government agents who guess based on experience. 
No data, no AI, no accountability.

TeraSync: Minutes-fast results. About 140 Birr per farmer. Works 
with any phone or NO phone. Full AI recommendations. 4 languages. 
3 dashboards.

We're not the first to think about soil testing. We're the first 
to make it ACCESSIBLE to every farmer."
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 9 — THE TEAM
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "The Team", 44, G3, True)

txt(sl, Inches(0.8), Inches(1.5), Inches(10), Inches(0.4),
    "What we have — and what we're looking for.", 16, LGREY)

# === Current team roles (brief, role-based) ===
txt(sl, Inches(0.8), Inches(2.1), Inches(5), Inches(0.35),
    "Our Current Team", 18, G3, True)

current_team = [
    ("👨‍💻", "Technical Lead / Full-Stack Developer",
     "Built the entire platform — backend, frontend, AI integration.\n13,500+ lines of code, 37 API endpoints, 3 dashboards.", G2),
    ("🤖", "AI & Machine Learning Engineers (×2)",
     "Designed crop recommendation models, soil analysis algorithms,\nand data pipeline. Trained on Ethiopian agricultural data.", BLUE),
    ("⚙️", "IoT / Hardware Engineer",
     "Designed the sensor device from scratch — PCB, firmware,\nsolar charging, waterproof enclosure.", ORANGE),
]
for i, (icon, role, desc, clr) in enumerate(current_team):
    cy2 = Inches(2.6) + i * Inches(1.3)
    rrect(sl, Inches(0.8), cy2, Inches(5.5), Inches(1.2), CARD)
    rect(sl, Inches(0.8), cy2, Inches(0.08), Inches(1.2), clr)
    circ(sl, int(Inches(1.35)), int(cy2 + Inches(0.6)), Inches(0.35), clr)
    txt(sl, Inches(1.0), int(cy2 + Inches(0.28)), Inches(0.7), Inches(0.65),
        icon, 22, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    txt(sl, Inches(1.8), int(cy2 + Inches(0.1)), Inches(4.3), Inches(0.35),
        role, 14, WHITE, True)
    txt(sl, Inches(1.8), int(cy2 + Inches(0.45)), Inches(4.3), Inches(0.7),
        desc, 11, LGREY, False)

# === Roles we're seeking ===
seek_x = Inches(7.0); seek_w = Inches(5.8)
txt(sl, seek_x, Inches(2.1), seek_w, Inches(0.35),
    "🔍  Roles We're Seeking", 18, ORANGE, True)

needed = [
    ("🌾", "Agricultural / Agronomy Expert",
     "Deep knowledge of Ethiopian crops, soil science,\nand farming practices. Validates our AI recommendations\nand strengthens the crop advisory engine.", ORANGE),
    ("📣", "Business Development Lead",
     "Connects us with cooperatives, NGOs, and government.\nBuilds partnerships. Manages field operations\nand go-to-market execution.", GOLD),
    ("🧑‍🌾", "Field Operations Manager",
     "Trains and manages field agents across regions.\nEnsures quality of soil testing and farmer\ncommunication on the ground.", TEAL),
]
for i, (icon, role, desc, clr) in enumerate(needed):
    cy3 = Inches(2.6) + i * Inches(1.3)
    rrect(sl, seek_x, cy3, seek_w, Inches(1.2), RGBColor(0x2B,0x1A,0x07))
    rect(sl, seek_x, cy3, Inches(0.08), Inches(1.2), clr)
    circ(sl, int(seek_x + Inches(0.55)), int(cy3 + Inches(0.6)), Inches(0.35), clr)
    txt(sl, int(seek_x + Inches(0.2)), int(cy3 + Inches(0.28)), Inches(0.7), Inches(0.65),
        icon, 22, WHITE, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    txt(sl, int(seek_x + Inches(1.0)), int(cy3 + Inches(0.1)), Inches(4.5), Inches(0.35),
        role, 14, WHITE, True)
    txt(sl, int(seek_x + Inches(1.0)), int(cy3 + Inches(0.45)), Inches(4.5), Inches(0.7),
        desc, 11, LGREY, False)

# Bottom message
rrect(sl, Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.45), G1)
txt(sl, Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.45),
    "We built the hardest part — the technology. Now we need domain expertise to maximize impact.",
    13, GOLD, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

footer(sl, 9)

notes(sl, """SLIDE 9 — THE TEAM  (45 seconds)

"Let me be honest about our team.

We are four AASTU engineering students. We're technical:
- A full-stack developer who built the entire platform solo.
- Two AI engineers who designed the crop recommendation models.
- An IoT engineer who designed the hardware from scratch.

We built a working product: 13,500 lines of code, 37 APIs, 
3 dashboards, a physical sensor prototype, 4 languages.

But we know what we're missing:
- An agricultural expert who understands Ethiopian crops 
  and soil science — to validate and improve our AI.
- A business development lead to build partnerships.
- A field operations manager for our agent network.

We're here at ATI BYS specifically to find these people. 
We have the technology — we need the domain expertise."

TIP: Honesty about gaps shows MATURITY. Judges appreciate teams 
that know what they don't know.
""")


# ─────────────────────────────────────────────────────────────────────
#  SLIDE 10 — FUNDING ASK & USE OF FUNDS
# ─────────────────────────────────────────────────────────────────────
sl = prs.slides.add_slide(prs.slide_layouts[6])
bg(sl, BG)
rect(sl, Inches(0), Inches(0), Inches(4.5), Inches(0.55), G1)
txt(sl, Inches(0.5), Inches(0.05), Inches(3.5), Inches(0.45),
    "TeraSync", 22, WHITE, True, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

txt(sl, Inches(0.8), Inches(0.9), Inches(8), Inches(0.7),
    "Funding Ask & Use of Funds", 44, GOLD, True)

# === Big ask circle ===
ax2 = Inches(3.5); ay2 = Inches(3.5)
ring(sl, ax2, ay2, Inches(2.2), GOLD, Pt(3))
circ(sl, ax2, ay2, Inches(1.9), GOLD)
txt(sl, int(ax2 - Inches(1.6)), int(ay2 - Inches(0.8)), Inches(3.2), Inches(0.8),
    "750,000 ብር", 48, BG, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
txt(sl, int(ax2 - Inches(1.6)), int(ay2 + Inches(0.05)), Inches(3.2), Inches(0.4),
    "Seed Funding (~$4,700)", 16, RGBColor(0x3E,0x2A,0x00), False, PP_ALIGN.CENTER)

# Allocation breakdown — visual bars
allocs = [
    ("50%  Hardware & Manufacturing", 50, "375,000 ብር", G3,
     "50 sensor devices · PCB manufacturing · Enclosure production"),
    ("25%  Software & AI", 25, "187,500 ብር", BLUE,
     "AI model refinement · Dashboard polish · Mobile optimization"),
    ("15%  Field Pilot", 15, "112,500 ብር", CYAN,
     "Agent training · 14-region deployment · Farmer onboarding"),
    ("10%  Operations", 10, "75,000 ብር", GOLD,
     "Marketing · Call center setup · Partnership development"),
]
bx2 = Inches(0.6); bmw = Inches(4.0)
for i, (label, pct, amt, clr, detail) in enumerate(allocs):
    by2 = Inches(5.8) + i * Inches(0.38)
    txt(sl, bx2, by2, Inches(2.8), Inches(0.22), label, 10, WHITE, False)
    bw4 = int(bmw * pct / 50)
    rrect(sl, int(bx2 + Inches(2.9)), int(by2), bw4, Inches(0.2), clr)
    txt(sl, int(bx2 + Inches(2.9) + bw4 + Inches(0.1)), by2,
        Inches(1.2), Inches(0.2), amt, 9, LGREY, False)

# === RIGHT: What you get ===
rx2 = Inches(7.0); rw2 = Inches(6.0)
txt(sl, rx2, Inches(1.5), rw2, Inches(0.4),
    "What This Funding Delivers", 18, WHITE, True)

deliverables = [
    ("50", "sensor devices manufactured", G3),
    ("5,000", "farmers served in Year 1", G4),
    ("14", "regions with active field agents", BLUE),
    ("3", "cooperative partnerships established", CYAN),
    ("4", "languages fully supported", PURPLE),
    ("1", "proof of product-market fit", GOLD),
]
for i, (num, desc, clr) in enumerate(deliverables):
    dy2 = Inches(2.1) + i * Inches(0.65)
    rrect(sl, rx2, dy2, rw2, Inches(0.55), CARD)
    circ(sl, int(rx2 + Inches(0.45)), int(dy2 + Inches(0.28)), Inches(0.28), clr)
    txt(sl, int(rx2 + Inches(0.15)), int(dy2 + Inches(0.05)), Inches(0.6), Inches(0.45),
        num, 22, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    txt(sl, int(rx2 + Inches(0.85)), int(dy2 + Inches(0.05)), Inches(4.8), Inches(0.45),
        desc, 14, LGREY, False, PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)

# Bottom closer
rrect(sl, Inches(7.0), Inches(6.2), Inches(6.0), Inches(0.8), G1)
mtxt(sl, Inches(7.2), Inches(6.25), Inches(5.6), Inches(0.7), [
    ("\"Every Ethiopian farmer deserves to know", 14, WHITE, True, PP_ALIGN.CENTER),
    ("what their soil needs. TeraSync makes that possible.\"", 14, WHITE, True, PP_ALIGN.CENTER),
    ("Thank you — we're ready for your questions. 🙏", 12, GOLD, True, PP_ALIGN.CENTER),
])

soil(sl)
footer(sl, 10)

notes(sl, """SLIDE 10 — FUNDING ASK & USE OF FUNDS  (1 minute)

"We are asking for 750,000 Birr. About $4,700 USD.

Here's exactly where it goes:

50% — HARDWARE: Manufacturing 50 sensor devices. PCB production,
enclosure manufacturing, component sourcing.

25% — SOFTWARE: Refining the AI models, polishing dashboards,
mobile optimization for low-bandwidth areas.

15% — FIELD PILOT: Training 14 field agents, deploying across
regions, onboarding the first 5,000 farmers.

10% — OPERATIONS: Marketing, call center setup, and building
cooperative partnerships.

What does that get you?
50 devices. 5,000 farmers. 14 regions. 4 languages.
And proof that this works.

[PAUSE — look at judges]

Every Ethiopian farmer deserves to know what their soil needs.
TeraSync makes that possible.

Thank you. We're ready for your questions."

CLOSING TIP: End strong. Don't rush. Make eye contact. Smile. Wait.

PREPARED Q&A:
1. "How do you compete with Omishtu-Joy?"
   → Platform vs device. 50x more affordable per farmer.
2. "Why should we fund a tech team for agriculture?"
   → We built the hardest part. ATI BYS gives us the domain.
3. "How accurate is the AI?"
   → pH within 0.5, NPK within 10%, plus satellite data.
4. "Where did you get your data?"
   → National agricultural surveys — ESPS 5 and Commercial
     Farms Survey 2021/22. All publicly available.
5. "Timeline to first revenue?"
   → Month 3 after funding.
6. "What about the 57% not using improved seeds?"
   → Our AI recommends WHAT to plant — seed varieties included.
7. "Why 750K? Isn't that low?"
   → By design. We prove with small, then scale with bigger.
""")


# ── Save ─────────────────────────────────────────────────────────────
out = os.path.join(os.path.dirname(__file__), "TeraSync_ATI_BYS_Pitch.pptx")
# If file is locked (open in PowerPoint), save with version suffix
try:
    prs.save(out)
except PermissionError:
    out = os.path.join(os.path.dirname(__file__), "TeraSync_ATI_BYS_Pitch_v2.pptx")
    prs.save(out)
print(f"\n✅  Saved → {out}")
print("   10 slides · Research-backed · 3D prototype renders included!")
print("   1. The Problem")
print("   2. The Solution")
print("   3. Product & Service  ← now with real 3D CAD render!")
print("   4. Market Opportunity")
print("   5. Business Model")
print("   6. Go-to-Market Strategy")
print("   7. Financial Projections")
print("   8. The Competition")
print("   9. The Team")
print("  10. Funding Ask & Use of Funds")
print("   Speaker notes on every slide!")
