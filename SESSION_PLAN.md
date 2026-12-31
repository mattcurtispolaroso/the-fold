# Session Plan: G1 Star chart routes (2026-12-31)

Plan and the conservative design choices are in `DECISIONS_NEEDED.md` → "G1 Star chart routes". One commit per task.

| Task | Done when |
|---|---|
| 0. Health carries over | Integrity survives room loads; new run / death respawn gives 3; black hole floor 1 |
| 1. Run map data | Seeded 8 × 3 chart; every node reachable; real choice at every depth after the first |
| 2. Run state on the map | Type, level, hole outcome, anomaly room come from the chosen path; pressure unchanged; determinism kept |
| 3. Star chart screen | Left/Right/A/D select, ENTER commits, description shows the risk; drawn in a rect |
| 4. Rest points | Rest heals (3, or +1 from depth 6), shows a screen, advances |
| 5. Verify and close | Full run driven through real `main()`; docs updated |

Not in scope: merchant, hole hints, chart art.
