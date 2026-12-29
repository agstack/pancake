"""Regression tests for the POC TAP adapters (implementation/tap_adapters.py). No network."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "implementation"))

import tap_adapters  # noqa: E402
from tap_adapter_base import SIRUPType, TAPAdapterFactory  # noqa: E402

GEOID = "field-1"


def _adapter(cls, sirup_types):
    return cls({"vendor_name": "v", "base_url": "https://vendor.test", "sirup_types": sirup_types})


def _hash_ok(bite):
    text = json.dumps(bite["Header"], sort_keys=True) + json.dumps(bite["Body"], sort_keys=True)
    return bite["Footer"]["hash"] == hashlib.sha256(text.encode()).hexdigest()


def _soil_data(value):
    layers = [{"name": "ocd", "depths": [{"label": "0-5cm", "values": {"mean": value}}]}]
    return {"_analysis_type": "profile", "properties": {"layers": layers}}


def test_ndvi_bite_has_image_date_and_valid_hash(monkeypatch):
    adapter = _adapter(tap_adapters.TerrapipeNDVIAdapter, ["satellite_imagery"])
    data = {"_query_date": "2024-10-07", "ndvi_img": {"features": [{"properties": {"NDVI": 0.5}}]}}
    monkeypatch.setattr(adapter, "get_vendor_data", lambda geoid, params: data)
    bite = adapter.fetch_and_transform(GEOID, SIRUPType.SATELLITE_IMAGERY, {})
    assert bite["Header"]["geoid"] == GEOID
    assert bite["Header"]["timestamp"] == "2024-10-07T00:00:00Z"
    assert _hash_ok(bite)


@pytest.mark.parametrize("raw, expected", [(130, 13.0), (0, 0.0), (None, None)])
def test_soil_bite_keeps_missing_values_and_valid_hash(monkeypatch, raw, expected):
    adapter = _adapter(tap_adapters.SoilGridsAdapter, ["soil_profile"])
    monkeypatch.setattr(adapter, "get_vendor_data", lambda geoid, params: _soil_data(raw))
    bite = adapter.fetch_and_transform(GEOID, SIRUPType.SOIL_PROFILE, {})
    row = bite["Body"]["sirup_data"]["profile"][0]
    assert row["mean"] == expected
    assert row["unit"] == "kg/m³"
    assert _hash_ok(bite)


def test_soil_accepts_the_equator(monkeypatch):
    adapter = _adapter(tap_adapters.SoilGridsAdapter, ["soil_profile"])
    monkeypatch.setattr(adapter, "_get_soil_profile", lambda lat, lon: (lat, lon))
    assert adapter.get_vendor_data(GEOID, {"lat": 0, "lon": 36.8}) == (0, 36.8)


def test_factory_reads_credentials_from_env_and_skips_unset(monkeypatch, tmp_path):
    vendor = """  - vendor_name: {0}
    adapter_class: tap_adapters.TerrapipeNDVIAdapter
    credentials:
      secretkey: ${{{1}}}
"""
    config = tmp_path / "vendors.yaml"
    config.write_text("vendors:\n" + vendor.format("ready", "TAP_TEST_SET") + vendor.format("unset", "TAP_TEST_UNSET"))
    monkeypatch.setenv("TAP_TEST_SET", "value-from-env")
    monkeypatch.delenv("TAP_TEST_UNSET", raising=False)
    factory = TAPAdapterFactory(str(config))
    assert factory.list_vendors() == ["ready"]
    assert factory.get_adapter("ready").headers["secretkey"] == "value-from-env"
