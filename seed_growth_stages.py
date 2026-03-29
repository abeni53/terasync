"""
Seed the growth_stages table with Ethiopian crop growth stage data.
Run once: python seed_growth_stages.py
"""
from database import SessionLocal
from models import GrowthStage

STAGES = [
    # ==================== TEFF ====================
    {
        "crop": "Teff",
        "stage_name": "Germination / Seedling",
        "stage_order": 1,
        "days_min": 0,
        "days_max": 10,
        "description": "Seeds absorb water and sprout. Tiny green shoots appear above soil.",
        "healthy_signs": "Uniform green shoots 2-5 cm tall. No yellowing or gaps.",
        "image_url": "images/teff_germination.jpg",
    },
    {
        "crop": "Teff",
        "stage_name": "Tillering",
        "stage_order": 2,
        "days_min": 11,
        "days_max": 35,
        "description": "Plants develop multiple tillers (side stems) from base. Root system expands.",
        "healthy_signs": "3-5 tillers per plant. Dark green color. Dense stand.",
        "image_url": "images/teff_tillering.jpg",
    },
    {
        "crop": "Teff",
        "stage_name": "Stem Elongation",
        "stage_order": 3,
        "days_min": 36,
        "days_max": 55,
        "description": "Stems grow taller rapidly. Internodes lengthen. Flag leaf emerging.",
        "healthy_signs": "Plants 40-80 cm tall. Stems firm and upright. Leaves green.",
        "image_url": "images/teff_tillering.jpg",
    },
    {
        "crop": "Teff",
        "stage_name": "Heading / Flowering",
        "stage_order": 4,
        "days_min": 56,
        "days_max": 75,
        "description": "Panicle (seed head) emerges and flowers open for pollination.",
        "healthy_signs": "Open panicle with tiny white/cream flowers. No lodging.",
        "image_url": "images/teff_heading.jpg",
    },
    {
        "crop": "Teff",
        "stage_name": "Grain Filling / Maturity",
        "stage_order": 5,
        "days_min": 76,
        "days_max": 120,
        "description": "Grains develop and fill. Plant turns from green to golden-brown.",
        "healthy_signs": "Seeds hard when pressed. Panicle droops slightly. Golden color.",
        "image_url": "images/teff_heading.jpg",
    },

    # ==================== MAIZE / CORN ====================
    {
        "crop": "Maize",
        "stage_name": "VE - Emergence",
        "stage_order": 1,
        "days_min": 0,
        "days_max": 10,
        "description": "Seed germinates, coleoptile pushes through soil. First leaf unfurls.",
        "healthy_signs": "Green spike emerging uniformly. Strong, straight seedlings.",
        "image_url": "images/maize_stages.jpg",
    },
    {
        "crop": "Maize",
        "stage_name": "V3-V6 - Early Vegetative",
        "stage_order": 2,
        "days_min": 11,
        "days_max": 30,
        "description": "Rapid leaf development. Growing point still below soil. Root system developing.",
        "healthy_signs": "3-6 visible leaves. Deep green color. Uniform height across field.",
        "image_url": "images/maize_stages.jpg",
    },
    {
        "crop": "Maize",
        "stage_name": "V8-V12 - Mid Vegetative",
        "stage_order": 3,
        "days_min": 31,
        "days_max": 50,
        "description": "Rapid growth period. Ear shoots begin forming. High nutrient demand.",
        "healthy_signs": "Plants 60-100 cm. Thick stems. No nutrient deficiency colors.",
        "image_url": "images/maize_healthy.jpg",
    },
    {
        "crop": "Maize",
        "stage_name": "VT - Tasseling",
        "stage_order": 4,
        "days_min": 51,
        "days_max": 65,
        "description": "Tassel fully emerged. Pollen sheds. Critical water need period.",
        "healthy_signs": "Full tassel visible. Pollen dusting evident. Silks emerging from ear.",
        "image_url": "images/maize_healthy.jpg",
    },
    {
        "crop": "Maize",
        "stage_name": "R1-R2 - Silking / Blister",
        "stage_order": 5,
        "days_min": 66,
        "days_max": 80,
        "description": "Silks catch pollen, kernels form. Ears start filling.",
        "healthy_signs": "Green silks turning brown. Small kernels with clear fluid inside.",
        "image_url": "images/maize_healthy.jpg",
    },
    {
        "crop": "Maize",
        "stage_name": "R3-R4 - Milk / Dough",
        "stage_order": 6,
        "days_min": 81,
        "days_max": 100,
        "description": "Kernels filling with starchy material. Ears heavy. Still needs water.",
        "healthy_signs": "Kernels milky white turning to dough. Outer husks green.",
        "image_url": "images/maize_healthy.jpg",
    },
    {
        "crop": "Maize",
        "stage_name": "R5-R6 - Dent / Maturity",
        "stage_order": 7,
        "days_min": 101,
        "days_max": 140,
        "description": "Kernels dent on top, then form black layer (physiological maturity).",
        "healthy_signs": "Kernel tops dented. Husks drying. Black layer visible at kernel base.",
        "image_url": "images/maize_healthy.jpg",
    },

    # ==================== HARICOT BEANS ====================
    {
        "crop": "Haricot Beans",
        "stage_name": "Germination / Emergence",
        "stage_order": 1,
        "days_min": 0,
        "days_max": 8,
        "description": "Seed swells, radical emerges, hypocotyl pulls cotyledons above soil.",
        "healthy_signs": "Strong, uniform emergence. Cotyledons (seed leaves) green and open.",
        "image_url": "images/beans_germination.jpg",
    },
    {
        "crop": "Haricot Beans",
        "stage_name": "Seedling / Vegetative",
        "stage_order": 2,
        "days_min": 9,
        "days_max": 25,
        "description": "True trifoliate leaves develop. Plant grows bushy. Root nodules forming.",
        "healthy_signs": "3-4 trifoliate leaves. Compact bushy growth. Dark green leaves.",
        "image_url": "images/beans_germination.jpg",
    },
    {
        "crop": "Haricot Beans",
        "stage_name": "Flowering",
        "stage_order": 3,
        "days_min": 26,
        "days_max": 45,
        "description": "White or purple flowers appear. Pollination occurs. Critical water period.",
        "healthy_signs": "Abundant flowers. No flower drop. Healthy leaf canopy.",
        "image_url": "images/beans_flowering.jpg",
    },
    {
        "crop": "Haricot Beans",
        "stage_name": "Pod Development",
        "stage_order": 4,
        "days_min": 46,
        "days_max": 65,
        "description": "Pods elongate and seeds begin forming inside. Plant still green.",
        "healthy_signs": "Long green pods (8-12 cm). Seeds visible inside when held to light.",
        "image_url": "images/beans_pods.jpg",
    },
    {
        "crop": "Haricot Beans",
        "stage_name": "Pod Filling / Maturity",
        "stage_order": 5,
        "days_min": 66,
        "days_max": 90,
        "description": "Seeds swell and fill pods. Pods turn yellow/brown. Leaves drop.",
        "healthy_signs": "Pods dry and rattle when shaken. Seeds hard. Plant mostly defoliated.",
        "image_url": "images/beans_pods.jpg",
    },
]


def seed():
    db = SessionLocal()
    try:
        # Clear existing growth stages
        existing = db.query(GrowthStage).count()
        if existing > 0:
            print(f"Found {existing} existing growth stages. Clearing...")
            db.query(GrowthStage).delete()
            db.commit()

        # Insert all stages
        for s in STAGES:
            db.add(GrowthStage(**s))
        db.commit()
        print(f"✅ Successfully seeded {len(STAGES)} growth stages!")
        print("   - Teff: 5 stages")
        print("   - Maize: 7 stages")
        print("   - Haricot Beans: 5 stages")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
