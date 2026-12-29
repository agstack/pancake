# implementation/pancake_poc/synthetic_sips.py

from __future__ import annotations

from datetime import datetime, UTC, timedelta
from typing import Any, Dict, List

import numpy as np

from .config import settings
from .sip import SIP
from .synthetic_bites import generate_geoid_nearby


def generate_sensor_metadata(base_geoid: str = settings.test_geoid) -> List[Dict[str, Any]]:
    """Generate metadata for sensors (stored separately, not in SIPs)"""
    sensors = []

    sensor_types = [
        ("soil_moisture", "percent", 0, 100),
        ("soil_temperature", "celsius", 10, 35),
        ("air_temperature", "celsius", 15, 40),
        ("air_humidity", "percent", 30, 90),
        ("soil_ph", "pH", 5.0, 8.0),
        ("soil_ec", "dS/m", 0.5, 3.0),  # Electrical conductivity
        ("leaf_wetness", "percent", 0, 100),
        ("solar_radiation", "W/m2", 0, 1200),
        ("wind_speed", "m/s", 0, 15),
        ("rainfall", "mm", 0, 50)
    ]

    for i, (sensor_type, unit, min_val, max_val) in enumerate(sensor_types):
        sensor = {
            "sensor_id": f"{sensor_type.upper()}-{i + 1:02d}",
            "geoid": base_geoid if i < 5 else generate_geoid_nearby(base_geoid, i * 0.3),
            "sensor_type": sensor_type,
            "unit": unit,
            "min_value": min_val,
            "max_value": max_val,
            "install_date": "2024-01-01",
            "manufacturer": np.random.choice(["SensorCo", "AgTech Sensors", "FarmIoT", "CropX"]),
            "model": f"Model-{np.random.choice(['Pro', 'Plus', 'Elite'])}"
        }
        sensors.append(sensor)

    return sensors


def generate_synthetic_sips(sensors: List[Dict], days: int = 1, interval_minutes: int = 5) -> List[Dict[str, Any]]:
    """
    Generate time-series SIP data for sensors

    Args:
        sensors: List of sensor metadata
        days: Number of days to generate data for
        interval_minutes: Reading interval (e.g., 5 minutes)

    Returns:
        List of SIPs
    """
    sips = []
    readings_per_day = (24 * 60) // interval_minutes  # 288 for 5-min intervals

    print(f"🔄 Generating SIPs: {len(sensors)} sensors × {readings_per_day} readings/day × {days} days...")

    for sensor in sensors:
        sensor_id = sensor["sensor_id"]
        min_val = sensor["min_value"]
        max_val = sensor["max_value"]

        # Base value (sensor's "normal" reading)
        base_value = (min_val + max_val) / 2

        # Add daily cycle (for temp, solar, etc.)
        has_daily_cycle = sensor["sensor_type"] in ["air_temperature", "solar_radiation", "air_humidity"]

        # Generate readings
        for day in range(days):
            for reading in range(readings_per_day):
                # Calculate timestamp
                minutes_offset = (day * 24 * 60) + (reading * interval_minutes)
                timestamp = (datetime.utcnow() - timedelta(minutes=minutes_offset)).isoformat() + "Z"

                # Calculate value with noise and optional daily cycle
                noise = np.random.normal(0, (max_val - min_val) * 0.05)  # 5% noise

                if has_daily_cycle:
                    # Sinusoidal daily pattern (peak at hour 14, low at hour 2)
                    hour_of_day = (reading * interval_minutes) / 60
                    cycle = np.sin((hour_of_day - 2) * np.pi / 12) * (max_val - min_val) * 0.3
                    value = base_value + cycle + noise
                else:
                    # Random walk
                    if reading > 0:
                        prev_value = sips[-1]["value"]
                        value = prev_value + noise * 0.5
                    else:
                        value = base_value + noise

                # Clip to sensor range
                value = np.clip(value, min_val, max_val)

                # Create SIP
                sip = SIP.create(
                    sensor_id=sensor_id,
                    value=float(value),
                    timestamp=timestamp,
                    unit=sensor["unit"]
                )

                sips.append(sip)

    return sips


# Generate sensor metadata
sensors = generate_sensor_metadata(settings.test_geoid)
print(f"✓ Generated metadata for {len(sensors)} sensors")
print("\n📡 Sensor Types:")
for s in sensors[:5]:  # Show first 5
    print(f"  {s['sensor_id']}: {s['sensor_type']} ({s['unit']}) at GeoID {s['geoid'][:16]}...")

# Generate SIP time-series data
synthetic_sips = generate_synthetic_sips(sensors, days=1, interval_minutes=5)
print(f"\n✓ Generated {len(synthetic_sips)} SIPs")

# Summary
sips_by_sensor = {}
for sip in synthetic_sips:
    sid = sip["sensor_id"]
    sips_by_sensor[sid] = sips_by_sensor.get(sid, 0) + 1

print("\n📊 SIP Distribution (first 5 sensors):")
for sid, count in list(sips_by_sensor.items())[:5]:
    print(f"  {sid}: {count} readings")

