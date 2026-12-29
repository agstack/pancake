# implementation/pancake_poc/tap_client.py

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import requests

from .bite import BITE
from .config import settings


class TAPClient:
    """
    TAP: Third-party Agentic-Pipeline
    Manifold for connecting SIRUP vendors to GeoIDs
    """

    def __init__(self):
        self.terrapipe_url: str = "https://appserver.terrapipe.io"
        self.headers: Dict[str, str] = {
            "secretkey": settings.terrapipe_secret,
            "client": settings.terrapipe_client,
        }

    def get_sirup_dates(self, geoid: str, start_date: str, end_date: str) -> List[str]:
        """Get available SIRUP dates for a GeoID"""
        url = f"{self.terrapipe_url}/getNDVIDatesForGeoid"
        params = {
            "geoid": geoid,
            "start_date": start_date,
            "end_date": end_date
        }

        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=settings.tap_http_timeout)
            if response.status_code == 200:
                data = response.json()
                dates = data.get("dates", [])
                # The API ignores the range and returns every date it has
                if isinstance(dates, list):
                    return [str(d) for d in dates if start_date <= str(d) <= end_date]
                return []
            else:
                print(f"Error fetching SIRUP dates: HTTP {response.status_code} - {response.text}")
        except Exception as e:
            print(f"Error fetching SIRUP dates: {e}")
        return []

    def get_sirup_ndvi(self, geoid: str, date: str) -> Optional[Dict[str, Any]]:
        """
        Fetch SIRUP (Spatio-temporal Intelligence for Reasoning and Unified Perception)
        from terrapipe.io for a specific GeoID and date
        """
        url = f"{self.terrapipe_url}/getNDVIImg"
        params = {
            "geoid": geoid,
            "date": date
        }

        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=settings.tap_http_timeout)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, dict):
                    return data
                else:
                    print("Error: unexpected SIRUP NDVI response format (not a dict)")
                    return None
            else:
                print(f"Error fetching SIRUP data: HTTP {response.status_code} - {response.text}")
        except requests.RequestException as e:
            print(f"Error fetching SIRUP data: {e}")
        return None

    def sirup_to_bite(self, geoid: str, date: str) -> Optional[Dict[str, Any]]:
        """
        Transform SIRUP data into BITE format
        This is the core TAP functionality: vendor data → BITE
        """
        sirup_data = self.get_sirup_ndvi(geoid, date)

        if not sirup_data:
            return None

        # Extract key metrics
        ndvi_img = sirup_data.get("ndvi_img") if isinstance(sirup_data, dict) else None
        if isinstance(ndvi_img, dict):
            ndvi_features = ndvi_img.get("features", []) or []
        else:
            ndvi_features = []

        ndvi_values: List[float] = []
        for f in ndvi_features:
            props = f.get("properties", {}) if isinstance(f, dict) else {}
            if isinstance(props, dict) and "NDVI" in props:
                try:
                    ndvi_values.append(float(props["NDVI"]))
                except (TypeError, ValueError):
                    continue

        # Create SIRUP body
        body = {
            "sirup_type": "satellite_ndvi",
            "vendor": "terrapipe.io",
            "date": date,
            "boundary": sirup_data.get("boundary_geoDataFrameDict"),
            "ndvi_stats": {
                "mean": float(np.mean(ndvi_values)) if ndvi_values else None,
                "min": float(np.min(ndvi_values)) if ndvi_values else None,
                "max": float(np.max(ndvi_values)) if ndvi_values else None,
                "std": float(np.std(ndvi_values)) if ndvi_values else None,
                "count": len(ndvi_values)
            },
            "ndvi_image": sirup_data.get("ndvi_img"),
            "metadata": sirup_data.get("metadata")
        }

        bite = BITE.create(
            bite_type="imagery_sirup",
            geoid=geoid,
            body=body,
            source={
                "pipeline": "TAP-terrapipe-v1",
                "vendor": "terrapipe.io",
                "auto_generated": True
            },
            tags=["satellite", "ndvi", "vegetation", "automated", "polygon"],
            timestamp=f"{date}T00:00:00Z"
        )

        return bite
