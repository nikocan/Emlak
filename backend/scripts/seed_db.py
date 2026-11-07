#!/usr/bin/env python3
"""
Seed script to populate database with sample property data
"""
import asyncio
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, init_db
from app.services.property_service import PropertyService
from app.schemas.property import PropertyCreate

# Sample data for Istanbul districts
ISTANBUL_DISTRICTS = {
    "kadikoy": {
        "neighborhoods": ["Moda", "Caddebostan", "Fenerbahce", "Goztepe"],
        "coords": [(40.9892, 29.0270), (40.9789, 29.0412), (40.9654, 29.0389)],
    },
    "besiktas": {
        "neighborhoods": ["Levent", "Etiler", "Bebek", "Ortakoy"],
        "coords": [(41.0826, 29.0086), (41.0778, 29.0247), (41.0873, 29.0345)],
    },
    "sisli": {
        "neighborhoods": ["Nisantasi", "Mecidiyekoy", "Gayrettepe", "Osmanbey"],
        "coords": [(41.0462, 28.9882), (41.0584, 28.9947), (41.0524, 29.0013)],
    },
}

PROPERTY_TYPES = ["apartment", "villa", "office"]
LISTING_TYPES = ["sale", "rent"]
SOURCES = ["sahibinden", "hurriyetemlak", "emlakjet"]

HEATING_TYPES = ["Doğalgaz", "Kombi", "Merkezi", "Klima"]

FEATURES = [
    {"otopark": True, "asansor": True, "guvenlik": True},
    {"otopark": False, "asansor": True, "guvenlik": False},
    {"otopark": True, "asansor": False, "guvenlik": True, "havuz": True},
]


def generate_sample_property(district: str, listing_type: str = "sale") -> PropertyCreate:
    """Generate a random property listing"""

    district_data = ISTANBUL_DISTRICTS[district]
    neighborhood = random.choice(district_data["neighborhoods"])
    coords = random.choice(district_data["coords"])

    property_type = random.choice(PROPERTY_TYPES)
    source = random.choice(SOURCES)

    # Generate realistic property details
    area_sqm = random.randint(50, 300)
    rooms = random.choice([1, 2, 3, 4, 5])
    bedrooms = rooms - 1 if rooms > 1 else 1
    bathrooms = random.randint(1, min(3, rooms))
    floor = random.randint(1, 20)
    total_floors = floor + random.randint(0, 10)
    building_age = random.randint(0, 30)

    # Generate price based on area and location
    base_price_per_sqm = {
        "kadikoy": 50000,
        "besiktas": 70000,
        "sisli": 60000,
    }

    price_per_sqm = base_price_per_sqm[district] + random.randint(-10000, 20000)
    price = area_sqm * price_per_sqm

    if listing_type == "rent":
        price = price * 0.005  # ~0.5% of sale price for monthly rent

    # Generate random ID
    external_id = f"{source}_{random.randint(100000, 999999)}"

    # Generate title
    titles = [
        f"{rooms}+1 Satılık Daire {neighborhood}/{district.title()}",
        f"Deniz Manzaralı {rooms} Oda Daire {neighborhood}",
        f"Lüks {area_sqm}m² Daire {district.title()}",
        f"{neighborhood}'da Yeni Daire",
    ]

    descriptions = [
        f"Site içerisinde {area_sqm} m² kullanım alanına sahip, {rooms}+1 daire. Yeni binada, güvenlik, otopark mevcut.",
        f"{neighborhood} merkezinde konumlu, {building_age} yaşında bina. Asansörlü, güvenlikli site.",
        f"Deniz manzaralı, geniş balkonlu {rooms} odalı daire. Yürüme mesafesinde metro.",
    ]

    return PropertyCreate(
        external_id=external_id,
        source=source,
        source_url=f"https://www.{source}.com/ilan/{external_id}",
        title=random.choice(titles),
        description=random.choice(descriptions),
        property_type=property_type,
        listing_type=listing_type,
        latitude=coords[0] + random.uniform(-0.01, 0.01),
        longitude=coords[1] + random.uniform(-0.01, 0.01),
        city="istanbul",
        district=district,
        neighborhood=neighborhood,
        price=price,
        currency="TRY",
        area_sqm=area_sqm,
        rooms=rooms,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        floor=floor,
        total_floors=total_floors,
        building_age=building_age,
        features=random.choice(FEATURES),
        heating_type=random.choice(HEATING_TYPES),
        furnished=random.choice([True, False]),
        images=[
            f"https://picsum.photos/800/600?random={i}" for i in range(random.randint(3, 8))
        ],
        thumbnail_url=f"https://picsum.photos/800/600?random={random.randint(1, 100)}",
        agent_name=f"Agent {random.randint(1, 100)}",
        agent_phone=f"0555 {random.randint(100, 999)} {random.randint(10, 99)} {random.randint(10, 99)}",
        published_at=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
    )


def seed_database(num_properties: int = 100):
    """Seed database with sample properties"""

    print(f"Initializing database...")
    init_db()

    print(f"Generating {num_properties} sample properties...")

    db = SessionLocal()

    try:
        created_count = 0
        for i in range(num_properties):
            district = random.choice(list(ISTANBUL_DISTRICTS.keys()))
            listing_type = random.choice(LISTING_TYPES)

            property_data = generate_sample_property(district, listing_type)

            try:
                _, is_new = PropertyService.get_or_create_property(db, property_data)
                if is_new:
                    created_count += 1

                if (i + 1) % 10 == 0:
                    print(f"  Progress: {i + 1}/{num_properties} properties processed...")

            except Exception as e:
                print(f"  Error creating property: {str(e)}")
                continue

        print(f"\n✅ Successfully created {created_count} new properties!")
        print(f"   (Skipped {num_properties - created_count} duplicates)")

    except Exception as e:
        print(f"❌ Error seeding database: {str(e)}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    import sys

    num_properties = int(sys.argv[1]) if len(sys.argv) > 1 else 100

    print(f"🌱 Starting database seed with {num_properties} properties...\n")
    seed_database(num_properties)
    print(f"\n✨ Database seeding complete!")
