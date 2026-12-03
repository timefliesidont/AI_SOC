# M4 baseline investigation browser

2026-12-04 · Loopback Flask and Jinja view on the shared M2 engine. The baseline interface uses the registered `fox-later` smoke case. Its scope is inspection and replay. [Product requirements](../../docs/PRD.md) · [Browser adapter](../../src/ai_soc/web/app.py)

## Run and verify

```sh
uv run --locked python -m ai_soc serve --bind 127.0.0.1 --port 5000
```

Open `http://127.0.0.1:5000/` locally. Run the case with all archived detectors, then select **AMiner withheld** and run it again. Expect 20 of 20 slots and 3,445 eligible units after the mask. The supplied anchor has a distinct status and an inspection link. Click a selected entry and expand its group members to inspect a cited source. Export JSON to examine the same saved result used by the timeline. The real check compares it with the CLI engine's ranks, chronological order, candidate membership and source locators.

```sh
AI_SOC_AIT_INPUT_DIR=/private/tmp/ai-soc-feasibility.JIGvTJ \
AI_SOC_AIT_SNAPSHOT_DIR=data/snapshots/ait-ads-v1 uv run --locked pytest -q -s
```

## Design and verification

The interface uses a compact case, method and detector toolbar, a separate supplied-anchor region, and a chronological evidence list beside a source panel. It retains original rank at every list entry. The pale surface, high-contrast text and restrained green controls support scanning. The responsive layout puts an opened source panel before the timeline on narrow screens. Native forms, buttons, links and disclosure controls provide the same navigation by keyboard. Pagination keeps large review groups inspectable in groups of 24. The raw payload renders as text with Jinja escaping.

The browser was exercised at 1440 × 900 and 390 × 844. The AMiner-withheld replay ran from the keyboard, showed 20 slots, showed the supplied-anchor exception and resolved an original archive line. A 27-member group showed its final 3 records on page 2. The 390 px viewport had no horizontal overflow. Impeccable's static scan could not resolve the stylesheet URL in the Jinja template and computed all heading sizes as 16 px. The stylesheet uses a 2.75 rem heading on desktop and 2.1 rem on mobile with 1 rem base text. Both layouts were inspected in the live browser. The shared detector config scopes the type-hierarchy exception to this one template. [Detector exception](../../.impeccable/config.json)

The adapter accepts loopback clients and hosts and validates the origin of replay POSTs. Source endpoints resolve only the selected members and supplied anchor for the saved run. Missing and unauthorized sources produce explicit errors. Learned comparison and held-out performance are subsequent milestones.

The isolated M2 plus M4 commit tree passed all 48 tests in 70.27 s, including four real AIT checks. The saved browser replay matched the M2 CLI artifact directly. [Verification transcript](verification.txt)
