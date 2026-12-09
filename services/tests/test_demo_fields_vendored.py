"""The demo fields are readable from this repository alone.

The open-science notebook is the artefact an outside reviewer is asked to read,
so anything it needs before it can reach a service has to live here. Until
2026-09-02 the four demo fields were resolved out of a private repository,
which meant a reviewer without access to it could not get past the notebook's
opening section -- the one part that needs no services at all.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

PANCAKE = Path(__file__).resolve().parents[2]
DEMO = PANCAKE / "dpi-demo"
VENDORED = DEMO / "honduras_demo_fields.geojson"


@pytest.fixture(scope="module")
def vendored() -> dict:
    return json.loads(VENDORED.read_text(encoding="utf-8"))


def test_the_fields_are_in_this_repository() -> None:
    assert VENDORED.is_file(), (
        "the demo fields are not in this repository, so the notebook cannot list them"
    )


def test_there_are_four_fields_and_each_says_it_is_synthetic(vendored) -> None:
    """The boundaries are S2 cells. A reader must not take them for surveyed farms."""
    features = vendored["features"]

    assert len(features) == 4
    for feature in features:
        properties = feature["properties"]
        assert properties["name"]
        assert properties["s2_token"], "the cover shortcut depends on each field being an S2 cell"
        assert "synthetic" in properties["boundary"].lower()


def test_the_placement_records_what_it_was_computed_from(vendored) -> None:
    """Where the fields are is not synthetic, and the file has to show why."""
    provenance = vendored["properties"]

    assert provenance["placed_from"], "no record of which stores these were chosen against"
    assert provenance["candidates_examined"] > 0
    assert provenance["cutoff_year"] == 2020


def test_the_expected_values_came_from_the_stores_rather_than_being_asserted(vendored) -> None:
    """These are what the notebook compares a live screen against.

    If they were hand-written, the comparison would be checking the demo against
    its own author rather than against the public data.
    """
    assert "computed from the stores" in vendored["properties"]["note"]
    for feature in vendored["features"]:
        assert "expected" in feature["properties"]


def test_the_notebook_reads_the_copy_in_this_repository(monkeypatch) -> None:
    """Otherwise the demo behaves differently depending on what else is checked out."""
    import importlib.util  # noqa: PLC0415
    import sys  # noqa: PLC0415

    monkeypatch.delenv("DEMO_FIELDS", raising=False)
    spec = importlib.util.spec_from_file_location("_fields_probe", DEMO / "openscience_demo.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)

    assert module.DEMO_FIELDS.resolve() == VENDORED.resolve()
