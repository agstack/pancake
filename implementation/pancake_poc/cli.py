# implementation/pancake_poc/cli.py

from __future__ import annotations

import json

from openai import OpenAI

from .bite import BITE
from .config import settings
from .sip import SIP
from .synthetic_bites import generate_synthetic_bites
from .synthetic_sips import generate_sensor_metadata, generate_synthetic_sips
from .tap_client import TAPClient


def main() -> None:
    client = OpenAI(api_key=settings.openai_api_key)

    print("✓ Environment configured")
    print(f"✓ Test GeoID: {settings.test_geoid}")
    print("✓ OpenAI client initialized")

    print("✓ BITE class defined")
    print("✓ SIP class defined")

    sip_examples = {
        "soil_moisture": SIP.create("SM-A1-3", 23.5, unit="percent"),
        "temperature": SIP.create("TEMP-B2-1", 28.3, unit="celsius"),
        "soil_ph": SIP.create("PH-A1-1", 6.8, unit="pH"),
    }

    print("\n📦 Example SIP (Soil Moisture):")
    print(json.dumps(sip_examples["soil_moisture"], indent=2))
    print(f"\n💾 Size: {len(json.dumps(sip_examples['soil_moisture']))} bytes (vs ~500 bytes for BITE)")

    # Observation BITE example (same as notebook)
    observation_bite = BITE.create(
        bite_type="observation",
        geoid=settings.test_geoid,
        body={
            "observation_type": "disease",
            "crop": "coffee",
            "disease": "coffee_rust",
            "severity": "moderate",
            "affected_plants": 45,
            "location_detail": "western_section",
            "notes": "Orange pustules visible on leaf undersides",
        },
        source={
            "agent": "field-agent-maria",
            "device": "mobile-app-v2.1",
        },
        tags=["disease", "coffee", "urgent", "point"],
    )

    print("\n📍 Observation BITE (Point):")
    print(json.dumps(observation_bite, indent=2))
    print(f"\n✓ Valid: {BITE.validate(observation_bite)}")

    # --- TAP / SIRUP (Part 2) ---
    tap = TAPClient()
    print("✓ TAP Client initialized")

    print("🛰️ Fetching real SIRUP data from terrapipe.io...")

    # Same date range and flow as the original notebook
    dates = tap.get_sirup_dates(settings.test_geoid, "2024-10-01", "2024-10-31")
    print(f"\n✓ Available SIRUP dates for test GeoID: {len(dates)}")
    if dates:
        print(f"  Sample dates: {dates[:5]}")

        # Create SIRUP BITE from real data
        test_date = dates[0]
        print(f"\n📡 Creating SIRUP BITE for {test_date}...")
        sirup_bite = tap.sirup_to_bite(settings.test_geoid, test_date)

        if sirup_bite:
            print("\n✓ SIRUP BITE created successfully!")
            print(f"  BITE ID: {sirup_bite['Header']['id']}")
            print(f"  Type: {sirup_bite['Header']['type']}")
            print(f"  NDVI Stats: {sirup_bite['Body']['ndvi_stats']}")
            print(f"  Valid: {BITE.validate(sirup_bite)}")
        else:
            print("⚠️ Failed to create SIRUP BITE")
    else:
        print("⚠️ No SIRUP dates available for this period")

    # --- OPTIONAL: synthetic BITE/SIP dataset (your newer POC parts) ---
    synthetic_bites = generate_synthetic_bites(base_geoid=settings.test_geoid)
    print(f"\n✓ Generated {len(synthetic_bites)} synthetic BITEs")

    sensors = generate_sensor_metadata(settings.test_geoid)
    print(f"✓ Generated metadata for {len(sensors)} sensors")

    # --- Sample BITEs showcase (matches notebook output format) ---
    print("\n📋 Sample BITEs:\n")
    for bt in ["observation", "imagery_sirup", "soil_sample", "pesticide_recommendation"]:
        sample = next((b for b in synthetic_bites if b["Header"]["type"] == bt), None)
        if not sample:
            continue

        print(f"\n{bt.upper()}:")
        print(f"  ID: {sample['Header']['id']}")
        print(f"  GeoID: {sample['Header']['geoid'][:16]}...")
        print(f"  Timestamp: {sample['Header']['timestamp']}")
        print(f"  Body Preview: {json.dumps(sample['Body'], indent=4)[:200]}...")

    synthetic_sips = generate_synthetic_sips(sensors, days=1, interval_minutes=5)
    print(f"✓ Generated {len(synthetic_sips)} SIPs")


if __name__ == "__main__":
    main()

