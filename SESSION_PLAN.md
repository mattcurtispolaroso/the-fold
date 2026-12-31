# Session Plan: Playtest build (2026-12-31, Matt away ~3 h)

Source: `PLAYTEST_BUILD_BRIEF.md` (approved plan). One commit per task.

**Order deviation (logged):** the roadmap says the playtest build starts after the sprint. Every sprint item is waiting on Matt (jump preset, room turn, arm pose, G1 sign-off). Tasks 1, 2 and 4 don't depend on those choices. The later lock-in session only removes the J/V switches, which Task 1 already gates.

| Task | Done when |
|---|---|
| 1. Developer keys | One DEV_KEYS switch: on from source, off when frozen, FOLD_DEV_KEYS=1/0 overrides. Off: Tab, F, F3, J, V, number toggles do nothing. Reward keys still work. Esc needs two presses within 2 s when off, on every screen. DEBUG_ITEMS replaced. Tests for each key on/off. |
| 2. Two-column node map | Header: integrity, chrono (next room's start), fold stability. Left: star chart. Right: abilities with current chrono costs (shared cost function), modifiers n/6 with rank + wrapped description, artifacts. Small font for descriptions. 9 items fit 800×600. Screenshots in docs/playtest/screens/. |
| 4. Build and check | ./build/build_mac.sh succeeds; the app launches with GPU, puppet, dev keys off. Failures: fix small spec issues, else log. |
| 5. G1 balance measurement | Numbers only, no tuning: rewards/holes/rests per route, stability outcomes under simple play assumptions. In SUMMARY.md with the easiest knobs. |
| 6. Close | qa_checklist, run-guide ticks, CHANGELOG, SUMMARY, proposed ROADMAP diff (not applied). |

Not in scope: picking the preset, room-turn decision, difficulty changes, content, art, audio, signing, Windows build.
