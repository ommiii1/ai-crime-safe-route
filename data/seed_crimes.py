"""
Seed script to populate the database with realistic crime data around Pune, India.
Also creates an admin user and trains the ML model.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import random
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database import engine, SessionLocal, Base
from models import User, Crime
from auth import hash_password
from ml.model import predictor

# Create tables
Base.metadata.create_all(bind=engine)

# ─── Crime hotspots around Pune ───────────────────────────────
HOTSPOTS = [
    {"name": "Pune Station", "lat": 18.5285, "lon": 73.8745, "risk": 0.85},
    {"name": "Shivaji Nagar", "lat": 18.5308, "lon": 73.8474, "risk": 0.65},
    {"name": "Swargate", "lat": 18.5012, "lon": 73.8653, "risk": 0.75},
    {"name": "Camp (MG Road)", "lat": 18.5146, "lon": 73.8826, "risk": 0.80},
    {"name": "Hadapsar", "lat": 18.5089, "lon": 73.9260, "risk": 0.60},
    {"name": "Pimpri-Chinchwad", "lat": 18.6278, "lon": 73.8009, "risk": 0.55},
    {"name": "Yerawada", "lat": 18.5583, "lon": 73.8866, "risk": 0.50},
    {"name": "Kothrud", "lat": 18.5074, "lon": 73.8077, "risk": 0.35},
    {"name": "Koregaon Park", "lat": 18.5362, "lon": 73.8935, "risk": 0.45},
    {"name": "Katraj", "lat": 18.4575, "lon": 73.8605, "risk": 0.30},
    {"name": "Deccan Gymkhana", "lat": 18.5168, "lon": 73.8400, "risk": 0.55},
    {"name": "Aundh", "lat": 18.5590, "lon": 73.8075, "risk": 0.40},
    {"name": "Baner", "lat": 18.5600, "lon": 73.7800, "risk": 0.30},
    {"name": "Viman Nagar", "lat": 18.5679, "lon": 73.9143, "risk": 0.50},
    {"name": "Wakad", "lat": 18.5981, "lon": 73.7630, "risk": 0.35},
]

CRIME_TYPES = [
    {"type": "theft", "weight": 0.25, "severity_range": (1, 3)},
    {"type": "robbery", "weight": 0.12, "severity_range": (3, 5)},
    {"type": "assault", "weight": 0.10, "severity_range": (3, 5)},
    {"type": "burglary", "weight": 0.12, "severity_range": (2, 4)},
    {"type": "vandalism", "weight": 0.10, "severity_range": (1, 3)},
    {"type": "harassment", "weight": 0.08, "severity_range": (2, 4)},
    {"type": "vehicle_theft", "weight": 0.10, "severity_range": (2, 4)},
    {"type": "chain_snatching", "weight": 0.05, "severity_range": (3, 5)},
    {"type": "fraud", "weight": 0.05, "severity_range": (1, 3)},
    {"type": "drug_related", "weight": 0.03, "severity_range": (3, 5)},
]


def generate_crime_timestamp(days_back=365):
    """Generate a realistic crime timestamp with higher probability at night."""
    base_date = datetime.utcnow() - timedelta(days=random.randint(0, days_back))

    # Weight towards nighttime hours
    hour_weights = [
        0.5, 0.4, 0.3, 0.3, 0.4, 0.5,   # 0-5 AM (early morning)
        0.3, 0.2, 0.2, 0.3, 0.3, 0.4,     # 6-11 AM
        0.4, 0.3, 0.3, 0.4, 0.5, 0.6,     # 12-5 PM
        0.7, 0.8, 0.9, 1.0, 0.9, 0.7,     # 6-11 PM (peak)
    ]
    hour = random.choices(range(24), weights=hour_weights, k=1)[0]
    minute = random.randint(0, 59)

    return base_date.replace(hour=hour, minute=minute, second=0)


def pick_crime_type():
    """Pick a random crime type weighted by frequency."""
    weights = [c["weight"] for c in CRIME_TYPES]
    chosen = random.choices(CRIME_TYPES, weights=weights, k=1)[0]
    severity = random.randint(*chosen["severity_range"])
    return chosen["type"], severity


def generate_crimes(n_crimes=800):
    """Generate n_crimes realistic crime records around Pune hotspots."""
    crimes = []

    for _ in range(n_crimes):
        # Pick a hotspot (weighted by risk factor)
        weights = [h["risk"] for h in HOTSPOTS]
        hotspot = random.choices(HOTSPOTS, weights=weights, k=1)[0]

        # Add random offset (spread crimes around hotspot area)
        spread = 0.015 * hotspot["risk"]  # Higher risk = denser clustering
        lat = hotspot["lat"] + random.gauss(0, spread)
        lon = hotspot["lon"] + random.gauss(0, spread)

        crime_type, severity = pick_crime_type()
        timestamp = generate_crime_timestamp()

        # Increase severity for nighttime crimes
        if timestamp.hour >= 22 or timestamp.hour <= 4:
            severity = min(5, severity + 1)

        crimes.append(Crime(
            latitude=round(lat, 6),
            longitude=round(lon, 6),
            crime_type=crime_type,
            description=f"{crime_type.replace('_', ' ').title()} reported near {hotspot['name']}",
            severity=severity,
            timestamp=timestamp,
            reported_by="system_seed",
            status=random.choice(["reported", "verified", "resolved"])
        ))

    return crimes


def seed_database():
    """Seed the database with users and crime data."""
    # Drop and recreate all tables for a clean seed
    print("[...] Dropping existing tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("[OK] Tables recreated")

    db = SessionLocal()

    try:

        print("=" * 60)
        print("  Seeding Crime Prediction Database")
        print("=" * 60)

        # Create admin user
        admin = User(
            username="admin",
            email="admin@crimeprediction.com",
            hashed_password=hash_password("admin123"),
            full_name="System Administrator",
            phone="+91-9876543210",
            is_admin=True
        )
        db.add(admin)

        # Create test user
        test_user = User(
            username="testuser",
            email="test@example.com",
            hashed_password=hash_password("test123"),
            full_name="Test User",
            phone="+91-9876543211",
            is_admin=False
        )
        db.add(test_user)
        db.commit()
        print("[OK] Created admin user (admin / admin123)")
        print("[OK] Created test user (testuser / test123)")

        # Generate and insert crime data
        print("[...] Generating 800 crime records...")
        crimes = generate_crimes(800)
        db.add_all(crimes)
        db.commit()
        print(f"[OK] Inserted {len(crimes)} crime records")

        # Crime type distribution
        type_counts = {}
        for c in crimes:
            type_counts[c.crime_type] = type_counts.get(c.crime_type, 0) + 1
        print("\n  Crime Type Distribution:")
        for ct, count in sorted(type_counts.items(), key=lambda x: -x[1]):
            print(f"    {ct:<20} {count:>4} records")

        # Train ML model
        print("\n[...] Training ML model...")
        crime_data = [
            {
                "latitude": c.latitude,
                "longitude": c.longitude,
                "timestamp": c.timestamp,
                "severity": c.severity
            }
            for c in crimes
        ]
        success = predictor.train(crime_data)
        if success:
            print("[OK] ML model trained and saved")
        else:
            print("[FAIL] Model training failed")

        print("\n" + "=" * 60)
        print("  Seeding complete!")
        print("  Start the server with: uvicorn main:app --reload")
        print("=" * 60)

    except Exception as e:
        db.rollback()
        print(f"[Error] Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
