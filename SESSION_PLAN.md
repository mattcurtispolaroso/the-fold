# Session Plan: Lock-in + HD frame (2026-12-31)

Source: Matt, "Lock Glide. Implement the next steps." Plan approved in `DECISIONS_NEEDED.md` ("HD frame: approach 2"). One commit per task; full suite after every change; each task ends playable. Refactor tasks carry no features.

| Task | Done when |
|---|---|
| 0. Lock-in | Glide's numbers are the plain movement constants; the J switch, the other presets and the HUD preset label are gone; the V switch is gone and the room always turns; `CLAUDE.md` Core Mechanic 2 says so; every room's solve test passes; suite green |
| a. World ×2 (refactor) | Golden trajectories recorded first. Every world-space size, speed, acceleration and tolerance ×2; 15 level files converted by `tools/scale_levels.py`; the camera shows the same world (1600×1200 units) drawn into the same 800×600 frame. Golden test: every room's solve run matches the recording with every position ×2. Suite green |
| b. 16:9 frame | UI frame 1920×1080: menus, HUD, node map, fonts laid out at that size. Camera shows 2133×1200 world units. Display letterboxes 16:9. Node map rebuilt toward the mockup (wider chart, glows, smooth curves). Screens checked in both renderers |
| c. Native resolution | GPU buffers sized to the window's letterbox; software path draws the 1920×1080 frame. Fullscreen sharp; both renderers checked in the real game |
| d. Rooms for the wider view | Puzzle rooms widened or framed so nothing past their walls shows; combat rooms checked; solve tests green (human timing); app rebuilt |
| Close | CHANGELOG, ROADMAP (proposed diff for anything beyond status), ARCHITECTURE, qa_checklist, SUMMARY |

Decision points needing Matt go to `DECISIONS_NEEDED.md`; the most conservative option is taken meanwhile.

Not in scope: star chart route tuning, Two Clocks feedback (unanswered), art, audio, content.
