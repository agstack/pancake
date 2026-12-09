"""The demo stack's wiring, checked without needing Docker.

``docker compose up`` is the only thing that truly proves this file, and it is
not available in every environment this suite runs in. What can be checked
anywhere is the wiring: that a build context exists, that a service publishes
the variable another service is gated on, and that every ``${VAR}`` the TAP
config demands is supplied with a default so the stack starts without a
``.env`` full of values nobody has yet.

Those are the failures that actually happen to this file. A wrong image tag
announces itself the first time anyone runs it; a variable named ``DPI_URL`` in
one service and ``DPIURL`` in another starts cleanly, skips the vendor it was
supposed to enable, and looks exactly like a working demo with no
deforestation data.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

DEMO = Path(__file__).resolve().parents[2] / "dpi-demo"
COMPOSE = DEMO / "docker-compose.yml"
VENDORS = DEMO / "tap_vendors.yaml"

# The gate in tap_vendors.yaml that turns the DPI vendors on.
GATE = "DPI_URL"


@pytest.fixture(scope="module")
def compose() -> dict:
    return yaml.safe_load(COMPOSE.read_text())


def _environment(service: dict) -> dict:
    """Compose allows a mapping or a list of KEY=VALUE; normalise to a mapping."""
    env = service.get("environment") or {}
    if isinstance(env, list):
        return dict(item.split("=", 1) for item in env if "=" in item)
    return {str(k): "" if v is None else str(v) for k, v in env.items()}


def test_the_stack_builds_only_from_the_repositories_it_names(compose):
    """The DPI is a hosted service; the stack neither builds nor runs it.

    Every build context must be one of the four repositories the README names,
    so a service built from some other checkout cannot ride along unnoticed.
    """
    allowed = {"ar2", "ar2-hub", "services", "opensource-pestmodels"}
    contexts = {
        name: Path(service["build"]["context"]).name
        for name, service in compose["services"].items()
        if "build" in service
    }

    assert contexts, "no service builds anything; this test is checking nothing"
    stray = {name: ctx for name, ctx in contexts.items() if ctx not in allowed}
    assert not stray, f"built from a repository the demo does not name: {stray}"


def test_the_worker_is_handed_the_variable_the_vendor_file_is_gated_on(compose):
    """The typo class this test exists for: two spellings of one variable.

    A gate may name one variable or several; a vendor is enabled only when all
    of them are set, so all of them have to reach the worker.
    """
    worker_env = _environment(compose["services"]["pancake-tap"])
    vendors = yaml.safe_load(VENDORS.read_text())["vendors"]

    gated = {}
    for vendor in vendors:
        gate = vendor.get("enabled_if_env")
        if not gate:
            continue
        names = [gate] if isinstance(gate, str) else list(gate)
        if GATE in names:
            gated[vendor["vendor_name"]] = names
    assert gated, f"no vendor is gated on {GATE}; this test is checking nothing"

    for name, names in gated.items():
        missing = [n for n in names if n not in worker_env]
        assert not missing, f"{name} is gated on {missing}, which the worker never receives"


def test_every_variable_the_vendor_file_needs_is_supplied_by_the_worker(compose):
    """Interpolation raises on an unset ${VAR}, so a gap here stops the worker dead."""
    worker_env = _environment(compose["services"]["pancake-tap"])
    referenced = set(re.findall(r"\$\{([A-Z0-9_]+)\}", VENDORS.read_text()))

    missing = referenced - set(worker_env)
    assert not missing, f"tap_vendors.yaml needs {sorted(missing)}, which the worker never receives"


def test_the_stack_starts_without_a_dotenv_full_of_secrets(compose):
    """Every optional variable defaults, so `up` works before any credential exists.

    ``${VAR:?...}`` is compose's "refuse to start" form and is reserved for
    things with no safe default. Only the issuer key qualifies: a demo that
    minted grants under a default key would be issuing real-looking
    credentials signed by a key everybody has.
    """
    required = []
    for name, service in compose["services"].items():
        for key, value in _environment(service).items():
            if ":?" in value:
                required.append((name, key))

    assert required == [("pancake-grants", "PANCAKE_ISSUER_KEY")], required


def test_the_dpi_vendors_stay_off_until_the_dpi_is_named(compose):
    """`--profile core` alone must still be a working demo."""
    worker_env = _environment(compose["services"]["pancake-tap"])

    assert worker_env[GATE] == "${" + GATE + ":-}", (
        "the gate must default to empty, or the core-only demo tries to reach a DPI "
        "nobody named"
    )
