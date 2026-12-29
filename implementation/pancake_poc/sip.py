# implementation/pancake_poc/sip.py

from __future__ import annotations

import json

from datetime import datetime, UTC
from typing import Any, Dict, Optional


class SIP:
    """
    Sensor Index Pointer
    Lightweight protocol for high-frequency time-series data
    """

    @staticmethod
    def create(
            sensor_id: str,
            value: float,
            timestamp: Optional[str] = None,
            unit: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a SIP (minimal structure)"""
        sip = {
            "sensor_id": sensor_id,
            "time": timestamp or datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "value": value
        }

        if unit:
            sip["unit"] = unit

        return sip

    @staticmethod
    def validate(sip: Dict[str, Any]) -> bool:
        """Validate SIP structure (minimal)"""
        required = {"sensor_id", "time", "value"}
        if not required.issubset(sip.keys()):
            return False

        # value should be numeric
        try:
            float(sip["value"])
        except (TypeError, ValueError):
            return False

        # time should be a valid ISO8601-ish string (we accept Z-UTC)
        try:
            datetime.fromisoformat(str(sip["time"]).replace("Z", "+00:00"))
        except Exception:
            return False

        return True


if __name__ == "__main__":
    # Example SIPs / manual sanity check
    sip_examples = {
        "soil_moisture": SIP.create("SM-A1-3", 23.5, unit="percent"),
        "temperature": SIP.create("TEMP-B2-1", 28.3, unit="celsius"),
        "soil_ph": SIP.create("PH-A1-1", 6.8, unit="pH"),
    }

    print("✓ SIP class defined")
    print("\n📦 Example SIP (Soil Moisture):")
    print(json.dumps(sip_examples["soil_moisture"], indent=2))
    print(f"\n💾 Size: {len(json.dumps(sip_examples['soil_moisture']))} bytes (vs ~500 bytes for BITE)")

# # Example SIPs
# sip_examples = {
#     "soil_moisture": SIP.create("SM-A1-3", 23.5, unit="percent"),
#     "temperature": SIP.create("TEMP-B2-1", 28.3, unit="celsius"),
#     "soil_ph": SIP.create("PH-A1-1", 6.8, unit="pH")
# }
#
# print("✓ SIP class defined")
# print(f"\n📦 Example SIP (Soil Moisture):")
# print(json.dumps(sip_examples["soil_moisture"], indent=2))
# print(f"\n💾 Size: {len(json.dumps(sip_examples['soil_moisture']))} bytes (vs ~500 bytes for BITE)")

