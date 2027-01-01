# M4 playtest: run guide and decision

**The question:** is the core loop fun enough to keep building on?
**Testers:** 3 people outside the project, one at a time. At least 2 should already play platformers.
**A full run** means start to finish, whether that's a win or "RUN OVER". Testers don't have to win.

## 1. Before you invite anyone

**Fix in the build (these can ruin a session).** All covered by `PLAYTEST_BUILD_BRIEF.md`:
- [x] **Tab skips to another level** at any time during play. Disabled in the built app (2026-12-31).
- [x] **F grants free items.** Off in the built app; `DEBUG_ITEMS` is gone, replaced by the developer-keys switch (2026-12-31).
- [x] **F3, J, V and the number-key toggles** (debug overlay, jump presets, effects). Off in the built app (2026-12-31). To test the tester version from source: `FOLD_DEV_KEYS=0 python main.py`.
- [x] **Esc quits instantly** with no confirmation. The built app now needs two presses within 2 seconds (2026-12-31); during play and on the star chart Esc opens the in-game menu instead (2027-01-01).

**Finish first:**
- [ ] Movement session done and jump preset chosen
- [x] Two-column node map built (decided 2026-11-07; built 2026-12-31 with the star chart on the left). Testers need to be able to read their items.

**Check:**
- [x] Rebuild the app. Rebuilt 2026-12-31 (`./build/build_mac.sh`); rebuild again after the jump preset is locked in.
- [ ] Launch the rebuilt app and play a full run in it, not from the terminal
- [ ] Win at least one run yourself. If you can't, the difficulty will drown out every other result.
- [ ] Run the session once with a friend whose results you won't count

**Easiest setup:** testers play on your Mac, with you beside them. The app isn't signed, so macOS will warn anyone who opens it on their own machine. It's also an Intel build, so newer Macs need Rosetta.

## 2. Running a session (45 minutes)

| Minutes | Do |
|---|---|
| 0–5 | Give them `tester-brief.md`. Ask about recording. Start the recording. |
| 5–35 | They play. You fill in `observation-sheet.md` and stay quiet. |
| 35–45 | Interview. Ask the questions in order. |

**Hint ladder.** Only start after 3 minutes stuck in the same spot:
1. "What have you tried?"
2. "What can your character do that you haven't used here?"
3. Show the solution, and mark the room as unsolved.

**Don't** explain a mechanic before they meet it, say "that's a known bug", or tell them how to win.

At minute 30, if they're between runs, say "You can stop or keep going, up to you" and write down what they choose. That choice is your best evidence.

## 3. Scoring

Fill this in after the last tester. The bars are set for 3 testers and were written before any testing. Change them now if you disagree, not after you've seen results.

| # | Signal | Passes if | T1 | T2 | T3 | Pass? |
|---|---|---|---|---|---|---|
| 1 | Wants another run (starts one, or picks "keep going") | 2 of 3 | | | | |
| 2 | Uses gravity rotation on purpose without a hint | 3 of 3 | | | | |
| 3 | Uses Time Dilation on purpose without a hint | 2 of 3 | | | | |
| 4 | Gives a reason for at least 2 item picks | 2 of 3 | | | | |
| 5 | Has a clear "oh, nice" moment about gravity or time | 2 of 3 | | | | |
| 6 | Blames themselves, not the controls, for most deaths | 2 of 3 | | | | |

## 4. Decision

Signals 1 and 5 matter most. They show whether the idea is fun. The others mostly show whether it's clear.

| Result | Decision | Next |
|---|---|---|
| 1 and 5 pass, and at least 2 of the others | **Go** | Start "After the M4 gate" in `ROADMAP.md` |
| 5 passes but 1 fails | **Redesign** the run: length, rewards, difficulty | Fix the top 2 problems, retest with new people |
| 1 and 5 pass, but fewer than 2 of the others | **Redesign** the teaching and controls | Same |
| 5 fails | **Cut back.** The core mechanics aren't landing. | Stop adding. Prototype one room that makes gravity or time delightful, and test only that. |

Three people can show you big problems, but they can't prove the game is good. If a result is close, test two more people before deciding.

**Log it:** save completed sheets here as `notes-t1.md`, `notes-t2.md` and `notes-t3.md`, without testers' full names. Then record the decision and the reason in the `ROADMAP.md` decisions log.
