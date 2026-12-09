# PnD DPI OpenScience Demo

> **Looking for the open-science notebook?** Everything needed to run
> [`openscience_dpi_demo.ipynb`](openscience_dpi_demo.ipynb) — the EUDR
> deforestation walkthrough — is in
> **[README-openscience.md](README-openscience.md)**. It needs a virtualenv and
> four addresses, not Docker, and none of the stack below.
>
> The rest of this page is the pest-and-disease demo, which does run locally.


A one-command local stack that shows the AgStack DPI end to end for pest & disease:

```
register a field -> GeoID -> owner grant -> weather ingested as BITEs
   -> agstack-pnd runs a disease forecast off those BITEs -> publishes risk BITEs
   -> aggregate across distinct fields -> call it all from an MCP tool
```

This directory is the **orchestration glue**. The moving parts live in their own repos:

| Service | Repo | Port | Role |
|---|---|---|---|
| AR2 Hub | `agstack/ar2-hub` | 8000 | Identity anchor (RS256 JWT + JWKS), gateway |
| AR2 Node | `agstack/ar2` | 8001 | Holds geometry, verifies grants, register-field |
| Pancake Grants | `agstack/pancake` (this repo) | 8100 | FieldLists, grants, BITE store, `/bites` |
| Pancake TAP worker | `agstack/pancake` (this repo) | - | Ingests weather and DPI screens -> BITE store |
| agstack-pnd | `agstack/opensource-pestmodels` | 8080 | Disease forecast off BITEs; publishes risk BITEs; MCP |

## Design decisions (locked)

- **BITE-native weather**: PnD never calls a weather API directly. Pancake's TAP runtime
  ingests weather into the BITE store; PnD reads weather BITEs by GeoID. This is the
  DPI data-plane in miniature.
- **Local reproducible**: docker-compose + an executable notebook. No public hosting.
- **Always runnable**: if `DPI_URL` is not set, the TAP worker uses the built-in `seed`
  adapter to write canned-but-realistic weather BITEs, so the demo runs offline. See
  [tap_vendors.yaml](tap_vendors.yaml).

## Quick start

```bash
# from this directory
make demo
```

`make demo` will:
1. Clone/checkout `ar2` and `ar2-hub` at tag `v0.9-review` as siblings of this repo (if missing).
2. Generate a Pancake issuer keypair and write `.env` from `.env.example` (if missing).
3. `docker compose up --build`.

Then run the walkthrough:

```bash
make notebook     # executes pnd_dpi_demo.ipynb headless
# or open pnd_dpi_demo.ipynb interactively
```

## Profiles

The registry services (hub, node) are external repos. If you only want the parts that
live in the Pancake + PnD repos (grants, TAP -> BITE, PnD forecast off seeded weather),
bring up just the `core` profile:

```bash
docker compose --profile core up --build
```

Bring up everything (requires the `ar2` / `ar2-hub` clones):

```bash
docker compose --profile core --profile registry up --build
```

### The DPI layer service

The DPI answers a deforestation screen and a GFS forecast for a GeoID from
public data. It is a hosted service and is not part of this stack: set
`DPI_URL`, `DPI_CLIENT_ID` and `DPI_CLIENT_SECRET` on the TAP worker and its two
vendors light up. This is the EUDR path, and it needs no Earth Engine account
and no FAO credentials.

**The screen is field-scoped only with a grant.** Pancake issues those. Without
one the DPI answers about the neighbourhood cell rather than the field, and
every BITE records which it was, so the demo is meaningful before any grant
exists and sharper once one does. Set `PANCAKE_GRANT_<geoid>` on the TAP worker
to hand it a grant for a specific field.

### The notebook

[`openscience_dpi_demo.ipynb`](openscience_dpi_demo.ipynb) walks the EUDR path
end to end for four Honduran fields: boundary to GeoID, consent, screen, BITE,
and a DDS-ready GeoJSON out the other side. It is meant to be *read* as much as
run.

Two files rather than one, deliberately:

- `build_openscience_notebook.py` is the source. Prose and code sit together in
  one reviewable Python file, instead of a JSON diff full of escaped newlines.
- `openscience_dpi_demo.ipynb` is generated from it, with
  `python build_openscience_notebook.py --run`.

Edit the builder, not the notebook. **Never hand-edit the committed output** —
its whole value is that it records what actually happened.

#### Running it

```bash
cp demo.env.example demo.env     # then fill in the four URLs and an account
jupyter lab openscience_dpi_demo.ipynb
```

That is the whole setup. `demo.env` is read on import and is gitignored, since
it names a deployment and can hold a password; a real environment variable
overrides it, so a single run can be pointed elsewhere without editing anything.
The hub account is registered on first use if it does not exist, and every token
is fetched fresh, so there is nothing to rotate by hand.

The notebook finds `openscience_demo.py` by searching outward from the kernel's
working directory, so it also runs from an archived copy elsewhere on disk. If
it cannot, it says where it looked; if the services are unreachable it
distinguishes "no deployment was named" from "the deployment is down", because
those need different fixes and used to look identical.

#### Every reading comes from the DPI

The screens, the DDS export, the publication gate and the MCP tool listing are
all asked of the hosted DPI over HTTP. Nothing computes a reading in the
kernel, so an outage reads as an outage rather than as a green run.

The steps that legitimately report `LOCAL` are file writes, re-display of a
reading already fetched, and Pancake's own TAP adapter reshaping a screen the
DPI returned. None of them touches a raster.

Every step prints `LIVE` (ran against the stack), `LOCAL`, `EMPTY` (the DPI
answered and holds nothing), `SKIPPED` or `FAILED`, and the last cell prints a
ledger of all of them. Nothing invents a reading to keep the narrative moving,
so the unticked lines are an honest list of what a given run did not
demonstrate.

To execute it headless: `make notebook-openscience`, which regenerates it from
the builder first so a committed notebook that has drifted cannot be what gets
run. It passes `--allow-errors` on purpose — a cell that cannot reach a service
marks itself `SKIPPED` and the run continues, because aborting on the first
unreachable service would leave the ledger unwritten, and the ledger is the only
honest summary of what a run demonstrated.

A note on how the calls are checked. Three of the notebook's calls were wrong
until 2026-09-02 — a GeoJSON geometry posted where AR2 takes WKT, a GeoID read
from `geo_id` where AR2 returns `Geo Id`, and a `POST /grants` that Pancake does
not serve. None of them raised visibly: the step recorder caught each failure
and printed `SKIPPED`, which reads as "the stack was not up". So
`services/tests/test_notebook_routes.py` now extracts every URL the notebook
builds and checks it against the routes those services actually declare.

## Version pinning (important)

The demo was validated against AR hub/node tag **`v0.9-review`** (RS256 hub tokens +
`/.well-known/jwks.json`). Older local checkouts of `ar2-hub` used HS256 and lacked JWKS;
grant verification will fail against those. `make clone-deps` checks out the right tag.

## What is real vs. synthesized

- Field registration, GeoID, owner grant, BITE store, `/bites`, TAP runtime: **real code**.
- Hourly weather: the demo uses the DPI's GFS forecast when `DPI_URL` is set, or the
  offline `seed` adapter. The synthesis is marked in every BITE's `metadata.resolution`.

See [WHATS_MISSING.md](WHATS_MISSING.md) for the honest gap list and roadmap.
