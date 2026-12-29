# implementation/pancake_poc/synthetic_bites.py

from __future__ import annotations

import hashlib
from datetime import datetime, UTC, timedelta
from typing import Any, Dict, List

import numpy as np

from .bite import BITE
from .config import settings

rng = np.random.default_rng()


def generate_geoid_nearby(base_geoid: str, offset_km: float = 1.0) -> str:
    """
    Generate a nearby geoid by offsetting lat/lon
    For demo purposes - in production, use Asset Registry API
    """
    # Simplified for demo - real implementation would:
    # 1. GET /fetch-field/{geoid} from Asset Registry
    # 2. Parse WKT polygon
    # 3. Offset coordinates
    # 4. POST new polygon to Asset Registry
    # 5. Receive new geoid
    seed = f"{base_geoid}_{offset_km}_{rng.random()}"
    return hashlib.sha256(seed.encode()).hexdigest()


def generate_synthetic_bites(base_geoid: str = settings.test_geoid) -> List[Dict[str, Any]]:
    """Generate 100 synthetic BITEs for POC demo"""
    bites: List[Dict[str, Any]] = []
    base_time = datetime.now(UTC)

    # Distribution: 40 observations, 30 SIRUP, 20 soil, 10 pesticide
    distributions = [
        ("observation", 40),
        ("imagery_sirup", 30),
        ("soil_sample", 20),
        ("pesticide_recommendation", 10)
    ]

    for bite_type, count in distributions:
        for i in range(count):
            # Vary geoid for spatial diversity
            if i % 3 == 0:
                geoid = base_geoid
            else:
                geoid = generate_geoid_nearby(base_geoid, offset_km=i * 0.5)

            # Vary timestamp for temporal diversity (0-90 days ago)
            days_ago = int(rng.integers(0, 90))
            timestamp = (base_time - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")

            if bite_type == "observation":
                body = {
                    "observation_type": rng.choice(["disease", "pest", "growth", "harvest"]),
                    "crop": "coffee",
                    "disease": rng.choice(["coffee_rust", "coffee_borer", "leaf_miner", None]),
                    "severity": rng.choice(["low", "moderate", "high", "severe"]),
                    "affected_area_pct": float(rng.integers(5, 60)),
                    "notes": f"Field observation #{i + 1}"
                }
                tags = ["field-observation", "point"]

            elif bite_type == "imagery_sirup":
                body = {
                    "sirup_type": "satellite_ndvi",
                    "vendor": "terrapipe.io",
                    "date": (base_time - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
                    "ndvi_stats": {
                        "mean": float(rng.uniform(0.2, 0.8)),
                        "min": float(rng.uniform(0.0, 0.3)),
                        "max": float(rng.uniform(0.7, 1.0)),
                        "std": float(rng.uniform(0.05, 0.15)),
                        "count": int(rng.integers(100, 500)),
                    }
                }
                tags = ["satellite", "ndvi", "automated", "polygon"]

            elif bite_type == "soil_sample":
                body = {
                    "sample_type": "lab_analysis",
                    "ph": float(rng.uniform(5.5, 7.5)),
                    "nitrogen_ppm": float(rng.uniform(10, 50)),
                    "phosphorus_ppm": float(rng.uniform(5, 30)),
                    "potassium_ppm": float(rng.uniform(50, 200)),
                    "organic_matter_pct": float(rng.uniform(2, 8)),
                    "sample_depth_cm": float(rng.choice([15, 30, 45]))
                }
                tags = ["soil", "lab-result", "point"]

            else:  # pesticide_recommendation
                body = {
                    "recommendation_type": "pesticide_spray",
                    "target": rng.choice(["coffee_rust", "coffee_borer", "leaf_miner", "nematodes"]),
                    "product": f"Product-{rng.choice(['CopperOxychloride', 'Propiconazole', 'Cyproconazole'])}",
                    "dosage_per_hectare": float(rng.uniform(1.0, 5.0)),
                    "timing": rng.choice(["morning", "evening", "night"]),
                    "weather_conditions": "dry, no rain forecast 48h",
                    "application_method": rng.choice(["backpack_sprayer", "tractor_boom", "drone"])
                }
                tags = ["recommendation", "pesticide", "polygon"]

            bite = BITE.create(
                bite_type=bite_type,
                geoid=geoid,
                body=body,
                timestamp=timestamp,
                tags=tags
            )

            bites.append(bite)

    return bites
