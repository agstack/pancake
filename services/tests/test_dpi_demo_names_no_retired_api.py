"""The DPI demo must not call or name NDVI or TerraPipe.

The NDVI API was removed at the owner's instruction ("I don't want it even
mentioned") and TerraPipe is retired from the DPI path. Every file git tracks
under dpi-demo -- application code, notebooks, builders, configuration, docs --
is scanned, so a mention reintroduced anywhere fails here rather than in a
meeting.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

DEMO = Path(__file__).resolve().parents[2] / "dpi-demo"
RETIRED = re.compile(r"ndvi|terrapipe", re.IGNORECASE)


def mentions(paths: list[Path]) -> list[str]:
    found = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if match := RETIRED.search(line):
                found.append(f"{path.relative_to(DEMO.parent)}:{number}: {match.group(0)!r}")
    return found


def tracked() -> list[Path]:
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "."],
        cwd=DEMO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [DEMO / name for name in listed.split("\0") if name]


def test_the_scan_covers_the_demo() -> None:
    """A scan that matched no files would pass for the wrong reason."""
    names = {path.name for path in tracked()}
    for expected in (
        "openscience_demo.py",
        "build_openscience_notebook.py",
        "openscience_dpi_demo.ipynb",
        "tap_vendors.yaml",
        "docker-compose.yml",
    ):
        assert expected in names, f"{expected} is not among the scanned files"


def test_no_tracked_demo_file_names_ndvi_or_terrapipe() -> None:
    found = mentions(tracked())
    assert not found, "retired API named in the DPI demo:\n" + "\n".join(found)


def test_the_adapters_the_demo_uses_tag_their_bites_as_the_dpi() -> None:
    """The tags are printed in the notebook's output, so they are the demo's words too."""
    from pancake_services.tap.adapters.dpi import (
        DeforestationAdapter,
        WeatherForecastAdapter,
    )

    for adapter in (DeforestationAdapter, WeatherForecastAdapter):
        tags = adapter.bite_tags(adapter.__new__(adapter))
        assert "dpi" in tags
        assert not [tag for tag in tags if RETIRED.search(tag)], tags


def test_the_scan_fires_on_either_name_in_any_case(tmp_path: Path) -> None:
    planted = DEMO / f"_retired_probe_{tmp_path.name}.py"
    planted.write_text("ok = 1\nURL = 'http://node/ndvi'\nNAME = 'TerraPipe-OS'\n")
    try:
        found = mentions([planted])
    finally:
        planted.unlink()
    assert len(found) == 2, found
    assert found[0].endswith(":2: 'ndvi'") and found[1].endswith(":3: 'TerraPipe'")
