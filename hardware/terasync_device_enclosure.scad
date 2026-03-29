// ═══════════════════════════════════════════════════════════════════════
//  TeraSync — Soil pH + NPK Sensor Device  |  3D Model v3.1
//  Open in OpenSCAD (https://openscad.org/)  |  F5 Preview  |  F6 Render
// ═══════════════════════════════════════════════════════════════════════
//  Version: 3.1  |  March 2026  |  PITCH DEMO ENHANCED
//  DESIGN: Stake-mounted black sensor box — like the reference image
//     - Solar panel on top for self-charging (powers device for recording)
//     - 2 NPK metal prongs going through bottom into soil (15cm)
//     - pH probe bulb on cable, hangs beside the prongs
//     - Small OLED screen on front face (agent reads values)
//     - USB-C for data download to agent's phone/laptop
//     - IP68 waterproof rating
//     - NO WiFi — rural Ethiopia has no coverage; manual data transfer
//  Dimensions: 60 × 60 × 45 mm enclosure + 150mm soil prongs
// ═══════════════════════════════════════════════════════════════════════

// ┌──────────────────────────────────────────────────────────────┐
// │  DISPLAY MODE — Change this to see different views!          │
// │  1 = Assembled (planted in soil)                             │
// │  2 = Exploded (all parts separated + labels)                 │
// │  3 = Transparent X-ray (see internals)                       │
// │  4 = Enclosure only (for 3D printing)                        │
// │  5 = Internal components only                                │
// │  6 = Side view (matching reference photo)                    │
// │  7 = PITCH DEMO  (assembled + callout labels, no soil)       │
// │  8 = PITCH HERO  (angled beauty shot with gradient base)     │
// └──────────────────────────────────────────────────────────────┘
DISPLAY_MODE = 7;   // ← CHANGE THIS (1-8)  — Mode 7 for pitch!
EXPLODE_GAP  = 30;  // mm gap in exploded view

// ── GLOBAL QUALITY ─────────────────────────────────────────────
$fn = 60;

// ═══════════════════════════════════════════════════════════════
//  DIMENSIONS (matching reference image)
// ═══════════════════════════════════════════════════════════════

// Main enclosure box (compact, sits on top of prongs)
box_l    = 60;      // X - length
box_w    = 60;      // Y - width  
box_h    = 45;      // Z - height (body only, excludes solar lid)
wall     = 2.5;     // shell thickness
corner_r = 4;       // corner rounding

// Solar lid (sits on top of box)
solar_h  = 6;       // solar panel lid height
solar_inset = 2;    // inset from box edge

// NPK Soil prongs (stainless steel, go through bottom)
prong_d    = 5;     // diameter (5mm stainless rod)
prong_len  = 150;   // 15cm soil penetration depth
prong_sep  = 30;    // separation between 2 prongs
prong_top  = 10;    // how far prong extends above box bottom

// pH probe (hanging on cable from side)
ph_cable_len = 80;  // cable length
ph_bulb_d   = 18;   // silver bulb diameter
ph_bulb_len = 40;   // bulb length (oval shape)
ph_tip_d   = 5;     // pointed tip diameter
ph_tip_len = 15;    // pointed glass tip

// OLED screen (on front face of box)
oled_w   = 25;      // display window width
oled_h   = 13;      // display window height

// USB-C (backup charging, side of box)
usbc_w   = 9;
usbc_h   = 3.5;

// Status LED
led_d    = 3;

// Button (single READ/SEND button on side)
btn_d    = 6;


// ═══════════════════════════════════════════════════════════════
//  HELPER MODULES
// ═══════════════════════════════════════════════════════════════

// Rounded rectangle on XY plane
module rrect(l, w, h, r) {
    hull() {
        for (x = [r, l-r], y = [r, w-r])
            translate([x, y, 0])
                cylinder(h=h, r=r);
    }
}

// Rounded cube (minkowski)
module rcube(l, w, h, r) {
    translate([r, r, r])
        minkowski() {
            cube([max(l-2*r, 0.1), max(w-2*r, 0.1), max(h-2*r, 0.1)]);
            sphere(r=r);
        }
}


// ═══════════════════════════════════════════════════════════════
//  SOIL PRONGS (2 stainless steel NPK electrodes)
//  These go from inside the box, through the bottom, into soil
// ═══════════════════════════════════════════════════════════════
module npk_prongs() {
    color("Silver", 0.9) {
        for (dx = [-prong_sep/2, prong_sep/2]) {
            translate([box_l/2 + dx, box_w/2, -prong_len]) {
                // Main shaft
                cylinder(h=prong_len + prong_top, d=prong_d);
                // Pointed tip (cone at bottom)
                translate([0, 0, -8])
                    cylinder(h=8, d1=0.5, d2=prong_d);
                // Collar ring where prong enters box
                translate([0, 0, prong_len - 1])
                    cylinder(h=3, d=prong_d + 3);
            }
        }
    }
}


// ═══════════════════════════════════════════════════════════════
//  pH PROBE (Silver bulb on cable, hangs from side)
//  Oval-shaped electrode with glass tip
// ═══════════════════════════════════════════════════════════════
module ph_probe() {
    // Cable exit point: left side of box, middle height
    cable_start_x = 5;
    cable_start_y = box_w/2;
    cable_start_z = box_h * 0.5;

    // Cable (bent pipe going down)
    color("DimGray", 0.8) {
        // Horizontal segment from box
        translate([cable_start_x, cable_start_y, cable_start_z])
            rotate([0, -90, 0])
                cylinder(h=15, d=4);
        // Curved bend (approximated with angled cylinder)
        translate([cable_start_x - 15, cable_start_y, cable_start_z])
            rotate([0, -45, 0])
                cylinder(h=12, d=4);
        // Vertical drop
        translate([cable_start_x - 23, cable_start_y, cable_start_z - 20])
            cylinder(h=30, d=4);
    }

    // Silver bulb body (oval/egg shape)
    translate([cable_start_x - 23, cable_start_y, cable_start_z - 40]) {
        color("Silver", 0.85) {
            // Main bulb (ellipsoid)
            scale([1, 1, 2.2])
                sphere(d=ph_bulb_d);
        }
        // Glass tip (pointed, goes into soil)
        color("DarkGray", 0.7) {
            translate([0, 0, -ph_bulb_len/2 - 5])
                cylinder(h=ph_tip_len, d1=1, d2=ph_tip_d);
        }
    }
}


// ═══════════════════════════════════════════════════════════════
//  MAIN ENCLOSURE BOX (black, IP68)
//  Compact box that sits on top of the prongs
// ═══════════════════════════════════════════════════════════════
module enclosure_box() {
    difference() {
        union() {
            // ── Main box body (slightly tapered for style) ──
            hull() {
                // Bottom (slightly wider)
                translate([0, 0, 0])
                    rrect(box_l, box_w, 1, corner_r);
                // Mid section
                translate([1, 1, 10])
                    rrect(box_l - 2, box_w - 2, 1, corner_r - 1);
                // Top (slightly narrower — tapered look)
                translate([2, 2, box_h - 1])
                    rrect(box_l - 4, box_w - 4, 1, corner_r - 1);
            }

            // ── Collar/grip ring around middle ──
            translate([0, 0, box_h * 0.45])
                difference() {
                    rrect(box_l + 2, box_w + 2, 5, corner_r + 1);
                    translate([2, 2, -0.1])
                        rrect(box_l - 2, box_w - 2, 5.2, corner_r - 1);
                }

            // ── Prong guide tubes (reinforce where prongs exit bottom) ──
            for (dx = [-prong_sep/2, prong_sep/2])
                translate([box_l/2 + dx, box_w/2, -8])
                    cylinder(h=12, d=prong_d + 5);
        }

        // ── Hollow interior ──
        translate([wall, wall, wall])
            rrect(box_l - 2*wall, box_w - 2*wall, box_h - wall + 1, corner_r - wall);

        // ── Prong through-holes ──
        for (dx = [-prong_sep/2, prong_sep/2])
            translate([box_l/2 + dx, box_w/2, -10])
                cylinder(h=box_h + 20, d=prong_d + 0.5);

        // ── pH cable exit hole (left side) ──
        translate([-1, box_w/2 - 3, box_h * 0.4])
            rotate([0, 90, 0])
                cylinder(h=wall + 2, d=6);

        // ── OLED screen window (front face, Y=0) ──
        translate([box_l/2 - oled_w/2, -1, box_h * 0.55])
            cube([oled_w, wall + 2, oled_h]);
        // Screen bezel recess
        translate([box_l/2 - oled_w/2 - 1.5, -0.5, box_h * 0.55 - 1.5])
            cube([oled_w + 3, 1.5, oled_h + 3]);

        // ── USB-C port (right side) ──
        translate([box_l - wall - 0.5, box_w/2 - usbc_w/2, box_h * 0.25])
            cube([wall + 1, usbc_w, usbc_h]);

        // ── Button hole (left side, below pH cable) ──
        translate([-1, box_w/2, box_h * 0.25])
            rotate([0, 90, 0])
                cylinder(h=wall + 2, d=btn_d);

        // ── Status LED hole (front face, above screen) ──
        translate([box_l/2, -1, box_h * 0.75])
            rotate([-90, 0, 0])
                cylinder(h=wall + 2, d=led_d);

        // ── Sealing groove (gasket channel around top edge) ──
        translate([wall + 1, wall + 1, box_h - 2])
            difference() {
                rrect(box_l - 2*wall - 2, box_w - 2*wall - 2, 2.5, corner_r - wall - 1);
                translate([1, 1, -0.1])
                    rrect(box_l - 2*wall - 4, box_w - 2*wall - 4, 2.7, corner_r - wall - 2);
            }
    }

    // ── Label plate (front, below screen) ──
    translate([box_l/2 - 22, -0.2, box_h * 0.3])
        rotate([90, 0, 0]) {
            // White label background
            color("White", 0.95)
                cube([44, 10, 0.4]);
            // TeraSync text
            color("Black")
            translate([2, 5, 0.3])
                linear_extrude(0.3)
                    text("TeraSync", size=4.5, font="Arial:style=Bold");
            // Subtitle
            color("DimGray")
            translate([2, 1.5, 0.3])
                linear_extrude(0.2)
                    text("pH + NPK Sensor", size=3, font="Arial");
        }

    // ── IP68 marking (side) ──
    translate([box_l + 0.1, box_w/2 - 8, box_h * 0.6])
        rotate([0, 0, 90])
            rotate([90, 0, 0])
                color("White")
                    linear_extrude(0.3)
                        text("IP68", size=3.5, font="Arial:style=Bold");
}


// ═══════════════════════════════════════════════════════════════
//  SOLAR PANEL LID (sits on top of enclosure)
//  Small 5V solar panel for trickle charging
// ═══════════════════════════════════════════════════════════════
module solar_lid() {
    translate([2, 2, box_h]) {
        // ── Lid frame (dark plastic) ──
        difference() {
            // Outer frame
            rrect(box_l - 4, box_w - 4, solar_h, corner_r - 1);
            // Recess for solar cells
            translate([3, 3, 2])
                rrect(box_l - 10, box_w - 10, solar_h, 2);
        }

        // ── Solar cells (dark blue/black photovoltaic) ──
        translate([3.5, 3.5, solar_h - 1.5]) {
            color("MidnightBlue", 0.9)
                rrect(box_l - 11, box_w - 11, 1.5, 1.5);

            // Cell grid lines (silver)
            color("Silver", 0.5) {
                // Horizontal grid lines
                for (i = [0:4]) {
                    translate([1, 5 + i * 10, 1.4])
                        cube([box_l - 13, 0.3, 0.2]);
                }
                // Vertical bus bars
                for (i = [0:2]) {
                    translate([8 + i * 17, 1, 1.4])
                        cube([0.5, box_w - 13, 0.2]);
                }
            }
        }

    }
}


// ═══════════════════════════════════════════════════════════════
//  INTERNAL COMPONENTS (visible in exploded/x-ray views)
// ═══════════════════════════════════════════════════════════════

// ── ESP32 WROOM module (compact, soldered to custom PCB) ──
module comp_esp32() {
    translate([wall + 3, wall + 3, wall + 2]) {
        // Custom PCB (main board)
        color("DarkGreen", 0.9)
            rcube(box_l - 2*wall - 6, box_w - 2*wall - 6, 1.6, 0.5);
        // ESP32 WROOM module (metal can)
        translate([5, 5, 1.6])
            color("Silver", 0.9)
                rcube(18, 16, 3.2, 0.5);
        // ADS1115 ADC chip (for pH)
        translate([28, 5, 1.6])
            color("DimGray", 0.95)
                rcube(5, 5, 1.5, 0.3);
        // MAX485 chip (for RS485 NPK)
        translate([28, 14, 1.6])
            color("DimGray", 0.95)
                rcube(8, 4, 1.5, 0.3);
        // TP4056 charge IC
        translate([38, 5, 1.6])
            color("DimGray")
                rcube(4, 4, 1, 0.2);
        // Voltage regulator
        translate([38, 12, 1.6])
            color("Black", 0.9)
                rcube(6, 5, 2, 0.3);
        // Capacitors & resistors (small dots)
        for (i = [0:5])
            translate([8 + i * 6, 28, 1.6])
                color("Tan", 0.8)
                    rcube(2, 1, 1, 0.2);
        // Screw terminals (for prong connections)
        translate([2, box_w - 2*wall - 18, 1.6])
            color("DodgerBlue", 0.9)
                rcube(10, 7, 5, 0.5);
        // USB-C connector (edge)
        translate([box_l - 2*wall - 12, 15, 1.6])
            color("Silver", 0.8)
                rcube(6, 9, 3, 0.5);
    }
}

// ── LiPo Battery (flat pouch, under the PCB) ──
module comp_battery() {
    // Small flat battery: 40 × 40 × 5 mm (fits in box)
    translate([wall + 8, wall + 8, wall + 8]) {
        color("WhiteSmoke", 0.85)
            rcube(40, 40, 5, 1);
        // Label
        translate([5, 15, 5])
            color("Orange", 0.9)
                linear_extrude(0.2)
                    text("3.7V 1500mAh", size=3, font="Arial:style=Bold");
        // Wires
        translate([1, 20, 5])
            color("Red") cube([4, 1, 1]);
        translate([1, 23, 5])
            color("Black") cube([4, 1, 1]);
    }
}

// ── OLED Display (mounted behind front window) ──
module comp_oled() {
    translate([box_l/2 - 14, wall - 1, box_h * 0.55 - 2]) {
        // PCB
        color("DarkBlue", 0.9)
            rcube(28, 5, oled_h + 4, 0.3);
        // Display glass
        translate([1, -0.5, 2])
            color("Black", 0.95)
                cube([oled_w, 1.5, oled_h]);
        // Active screen area (cyan glow)
        translate([2, -1, 3])
            color("Cyan", 0.5)
                cube([oled_w - 2, 0.5, oled_h - 2]);
    }
}


// ── All internal components ──
module internals() {
    comp_battery();
    comp_esp32();
    comp_oled();
}


// ═══════════════════════════════════════════════════════════════
//  SOIL BLOCK (for assembled view — shows device planted)
// ═══════════════════════════════════════════════════════════════
module soil_block() {
    color("SaddleBrown", 0.6)
        translate([-30, -20, -prong_len - 10])
            cube([box_l + 80, box_w + 40, prong_len - 5]);
    // Soil surface texture (rough top)
    color("Sienna", 0.5)
        translate([-30, -20, -16])
            cube([box_l + 80, box_w + 40, 2]);
}


// ═══════════════════════════════════════════════════════════════
//  COMPONENT LABELS (floating text for exploded view)
// ═══════════════════════════════════════════════════════════════
module component_labels() {
    // Solar panel label
    color("Yellow")
    translate([box_l/2 - 15, box_w + 10, box_h + solar_h + 5])
        linear_extrude(0.5)
            text("Solar Panel (5V)", size=4, font="Arial:style=Bold");

    // Enclosure label
    color("Yellow")
    translate([box_l + 8, box_w/2 - 5, box_h/2])
        linear_extrude(0.5)
            text("IP68 Enclosure", size=3.5, font="Arial:style=Bold");

    // OLED label
    color("Yellow")
    translate([box_l/2 - 15, -15, box_h * 0.6])
        linear_extrude(0.5)
            text("OLED Screen", size=3.5, font="Arial:style=Bold");

    // NPK prongs label
    color("Yellow")
    translate([box_l/2 + 20, box_w/2, -prong_len/2])
        linear_extrude(0.5)
            text("NPK Prongs (15cm)", size=3.5, font="Arial:style=Bold");

    // pH probe label
    color("Yellow")
    translate([-50, box_w/2 + 10, -20])
        linear_extrude(0.5)
            text("pH Probe", size=3.5, font="Arial:style=Bold");

    // Battery label
    color("Yellow")
    translate([box_l/2 - 15, box_w + 5, wall + 10])
        linear_extrude(0.5)
            text("LiPo Battery", size=3, font="Arial:style=Bold");

    // PCB label
    color("Yellow")
    translate([box_l/2 - 10, box_w + 5, wall + 18])
        linear_extrude(0.5)
            text("ESP32 + ADS1115 + MAX485", size=2.8, font="Arial:style=Bold");

    // USB-C label
    color("Yellow")
    translate([box_l + 5, box_w/2 - 3, box_h * 0.25])
        linear_extrude(0.5)
            text("USB-C", size=3, font="Arial:style=Bold");
}


// ═══════════════════════════════════════════════════════════════
//  DISPLAY MODES
// ═══════════════════════════════════════════════════════════════

if (DISPLAY_MODE == 1) {
    // ── ASSEMBLED — Device planted in soil ──
    color("DimGray", 0.92) enclosure_box();
    color("DimGray", 0.88) solar_lid();
    npk_prongs();
    ph_probe();
    soil_block();
}

if (DISPLAY_MODE == 2) {
    // ── EXPLODED — All parts separated with labels ──
    e = EXPLODE_GAP;

    // NPK prongs (below, at original position)
    translate([0, 0, -e])
        npk_prongs();

    // Enclosure box (at origin)
    color("DimGray", 0.7) enclosure_box();

    // Internal components (raised up through box)
    translate([0, 0, e * 0.8])
        internals();

    // Solar lid (floated above)
    color("DimGray", 0.65)
        translate([0, 0, e * 1.5])
            solar_lid();

    // pH probe (to the side)
    translate([-20, 0, 0])
        ph_probe();

    // Labels
    component_labels();
}

if (DISPLAY_MODE == 3) {
    // ── TRANSPARENT X-RAY — See through enclosure ──
    color("DimGray", 0.12) enclosure_box();
    color("DimGray", 0.08) solar_lid();
    npk_prongs();
    ph_probe();
    internals();
    component_labels();
}

if (DISPLAY_MODE == 4) {
    // ── ENCLOSURE ONLY — For 3D printing ──
    enclosure_box();
    solar_lid();
}

if (DISPLAY_MODE == 5) {
    // ── INTERNAL COMPONENTS ONLY ──
    internals();
    component_labels();
}

if (DISPLAY_MODE == 6) {
    // ── SIDE VIEW (matching reference photo) ──
    // Front + slight angle
    rotate([0, 0, -15]) {
        color("DimGray", 0.92) enclosure_box();
        color("DimGray", 0.88) solar_lid();
        npk_prongs();
        ph_probe();
    }
}

if (DISPLAY_MODE == 7) {
    // ── PITCH DEMO — Assembled device with clean callout labels ──
    // Best for showing during ATI BYS pitch presentation
    // No soil block — clean white background focus on device

    // Main device
    color("DimGray", 0.92) enclosure_box();
    color("DimGray", 0.88) solar_lid();
    npk_prongs();
    ph_probe();

    // ── Pitch-optimized callout labels with leader lines ──
    // Solar Panel callout (top right)
    color("#00C853") {
        translate([box_l + 15, box_w/2, box_h + solar_h/2])
            linear_extrude(0.5)
                text("☀ Solar Powered", size=4.5, font="Arial:style=Bold");
        // Leader line
        translate([box_l, box_w/2, box_h + solar_h/2])
            cube([15, 0.5, 0.5]);
    }

    // OLED Display callout (front)
    color("#00B0FF") {
        translate([box_l/2 - 20, -20, box_h * 0.6])
            linear_extrude(0.5)
                text("OLED Display", size=4, font="Arial:style=Bold");
        translate([box_l/2, -15, box_h * 0.55])
            cube([0.5, 15, 0.5]);
    }

    // NPK Sensor callout (right of prongs)
    color("#FF6D00") {
        translate([box_l/2 + 25, box_w/2, -prong_len * 0.4])
            linear_extrude(0.5)
                text("NPK Prongs", size=4, font="Arial:style=Bold");
        translate([box_l/2 + 22, box_w/2, -prong_len * 0.4])
            cube([0.5, 0.5, prong_len * 0.3]);
    }

    // pH Probe callout (left)
    color("#AA00FF") {
        translate([-55, box_w/2 + 5, -15])
            linear_extrude(0.5)
                text("pH Probe", size=4, font="Arial:style=Bold");
    }

    // USB-C callout (right side)
    color("#FFD600") {
        translate([box_l + 12, box_w * 0.3, box_h * 0.25])
            linear_extrude(0.5)
                text("USB-C Data", size=3.5, font="Arial:style=Bold");
        translate([box_l, box_w * 0.35, box_h * 0.25])
            cube([12, 0.5, 0.5]);
    }

    // IP68 badge (bottom right)
    color("#E0E0E0") {
        translate([box_l + 5, -5, 5])
            linear_extrude(0.5)
                text("IP68 Rated", size=3.5, font="Arial:style=Bold");
    }

    // Title banner (floating above device)
    color("#1B5E20") {
        translate([box_l/2 - 35, box_w/2 - 5, box_h + solar_h + 18])
            linear_extrude(0.8)
                text("TeraSync Soil Sensor", size=6, font="Arial:style=Bold");
    }
    color("#388E3C") {
        translate([box_l/2 - 25, box_w/2 - 5, box_h + solar_h + 12])
            linear_extrude(0.5)
                text("pH + NPK | Solar | IP68", size=3.5, font="Arial");
    }
}

if (DISPLAY_MODE == 8) {
    // ── PITCH HERO — Angled beauty shot with display platform ──
    // Professional-looking render for pitch deck slides

    // Display platform / base
    color("#263238", 0.9)
        translate([-20, -15, -8])
            linear_extrude(3)
                offset(r=5) square([box_l + 40, box_w + 30]);

    // Soft shadow ring
    color("#37474F", 0.3)
        translate([-25, -20, -9])
            linear_extrude(1)
                offset(r=8) square([box_l + 50, box_w + 40]);

    // Device at a slight presentation angle
    rotate([5, -10, 20]) {
        // Main device
        color("#424242", 0.95) enclosure_box();
        color("#424242", 0.90) solar_lid();
        npk_prongs();
        ph_probe();

        // Subtle x-ray glow showing internals
        color("Cyan", 0.08) enclosure_box();
    }

    // Brand label on base
    color("#4CAF50") {
        translate([box_l/2 - 18, -8, -4])
            linear_extrude(0.5)
                text("TeraSync", size=7, font="Arial:style=Bold");
    }
    color("#81C784") {
        translate([box_l/2 - 22, -8, -7])
            linear_extrude(0.5)
                text("Smart Soil Monitoring", size=3.5, font="Arial");
    }
}

// ═══════════════════════════════════════════════════════════════
//  INSTRUCTIONS:
//  1. Change DISPLAY_MODE at top (1-8)
//  2. F5 = Preview  |  F6 = Full Render
//  3. Mode 7 (Pitch Demo) — BEST for ATI BYS pitch presentation!
//  4. Mode 8 (Pitch Hero) — Beauty shot for slides
//  5. Mode 2 (Exploded) — Technical deep-dive / Q&A
//  6. Mode 1 (Assembled) — Shows device planted in soil
//  7. For 3D printing: use Mode 4 → F6 → Export STL
//
//  RENDERING FOR PITCH:
//  - Set DISPLAY_MODE = 7 → F6 → File → Export → PNG (1920x1080)
//  - Set DISPLAY_MODE = 8 → F6 → Export PNG for slide background
//  - Set DISPLAY_MODE = 2 → Export for technical backup slide
//
//  HARDWARE:
//  - 2 NPK prongs (stainless steel, 15cm into soil)
//  - pH bulb probe on cable (silver electrode)
//  - Solar panel on top (5V, trickle charges LiPo)
//  - OLED screen (shows pH, N, P, K values)
//  - USB-C for charging + data download to agent
//  - Temperature & Moisture → from TeraSync API (satellite)
//  - IP68 waterproof enclosure — NO WiFi (rural Ethiopia)
//
//  DATA FLOW:
//  Device reads pH + NPK → stores locally (SPIFFS)
//  Agent reads OLED or downloads CSV via USB-C
//  Agent enters data into TeraSync dashboard
//  Server adds temp & moisture from satellite → Hybrid merge
// ═══════════════════════════════════════════════════════════════
