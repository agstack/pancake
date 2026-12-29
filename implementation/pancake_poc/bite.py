# implementation/pancake_poc/bite.py

from __future__ import annotations

import hashlib
import json
from datetime import datetime, UTC
from typing import Any, Dict, Optional, List

from ulid import ULID

from .config import settings


class BITE:
    """
    Bidirectional Interchange Transport Envelope
    A universal format for spatio-temporal data interchange
    """

    @staticmethod
    def create(
            bite_type: str,
            geoid: str,
            body: Dict[str, Any],
            source: Optional[Dict[str, Any]] = None,
            tags: Optional[List[str]] = None,
            references: Optional[List[str]] = None,
            timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a BITE with proper structure"""

        bite_id = str(ULID())
        ts = timestamp or datetime.now(UTC).isoformat().replace("+00:00", "Z")

        header: Dict[str, Any] = {"id": bite_id, "geoid": geoid, "timestamp": ts, "type": bite_type}

        if source:
            header["source"] = source

        # Compute hash for integrity
        header_str = json.dumps(header, sort_keys=True)
        body_str = json.dumps(body, sort_keys=True)
        hash_val = hashlib.sha256((header_str + body_str).encode()).hexdigest()

        footer: Dict[str, Any] = {
            "hash": hash_val,
            "schema_version": settings.bite_schema_version,
        }

        if tags is not None:
            footer["tags"] = tags
        if references is not None:
            footer["references"] = references

        return {
            "Header": header,
            "Body": body,
            "Footer": footer
        }

    @staticmethod
    def validate(bite: Dict[str, Any]) -> bool:
        """Validate BITE structure and integrity"""
        required_keys = {"Header", "Body", "Footer"}

        # if set(bite.keys()) != required_keys:
        if not required_keys.issubset(bite.keys()):
            return False

        header = bite["Header"]
        required_header = {"id", "geoid", "timestamp", "type"}
        if not required_header.issubset(set(header.keys())):
            return False

        # Validate hash
        header_str = json.dumps(header, sort_keys=True)
        body_str = json.dumps(bite["Body"], sort_keys=True)
        computed_hash = hashlib.sha256((header_str + body_str).encode()).hexdigest()

        return bite["Footer"]["hash"] == computed_hash
