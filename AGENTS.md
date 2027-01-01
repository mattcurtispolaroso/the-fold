# The Fold: Agent Guide

This guide is for any AI agent (Claude Code or another) working in this repo. It covers what the project is, what to read, what you may and may not do, and when a task counts as done.

**The owner** is Matt Curtis, a solo developer with about 3 hours a week. Agents do most of the implementation; Matt makes the design calls and plays the builds. Every session must leave the game playable.

## 1. The project in five lines

- **The Fold** is a 2D roguelite platformer (Python 3.9, pygame-ce 2.5, ModernGL) shipping on Steam for Mac and Windows.
- **Tone:** retrofuturistic 1962, optimistic technology meeting cosmic indifference. Sleek, strange, alive; not post-apocalyptic.
- **Core mechanics:**
  1. Bend time and gravity with abilities.
  2. Rotate the whole world's gravity 90° at a time.
  3. Gamble on black/white holes that look identical.
- **Pressure curve:** powers weaken as the run nears the singularity.
- **Physics rule:** the physics never changes or randomizes, so players can master it. This rule is non-negotiable.

## 2. Read before you start

Read these in this order. Each one owns a different question.

| File | Answers | Precedence |
|---|---|---|
| `ROADMAP.md` | What to build now, what's blocked, open decisions | Wins on scope and status |
| `CLAUDE.md` | Design bible, resource systems, coding standards, stability rules, module map | Wins on design and code standards |
| `docs/art/ART_BIBLE.md` | Look, palette, the Agent, shape language, juice, signature moments | Wins on art direction, except where `ROADMAP.md` lists an open art conflict |
| `ARCHITECTURE.md` | How the code actually fits together; extension points | Describes reality; update it when you change structure |
| `AGENTS.md` (this file) | How to work | Procedure |
| `CHANGELOG.md` | What was built and decided, and why | History |

**If two files disagree:**
- Follow the precedence column.
- Trust the code over any document.
- Note the conflict in `DECISIONS_NEEDED.md`.

**Read on demand:**

| Topic | Where |
|---|---|
| Mechanics and resources (no separate mechanics doc) | `CLAUDE.md` → "Game Design Bible", "Resource Systems" |
| Per-feature plans and specs; open design questions | `DECISIONS_NEEDED.md` |
| Briefs for planned sessions | `PLAYTEST_BUILD_BRIEF.md`, `MOVEMENT_SESSION_BRIEF.md`, `M5_BUILD_BRIEF.md` (run-based power-ups, domains, reward flow; done, kept for rationale) |
| Last session's result | `SUMMARY.md`, `SESSION_LOG.md` |
| Engine audit (2026-11-05) | `docs/engine-audit-2026-11-05.md` |
| Tech art (lighting, shaders, parallax, feel) | `docs/tech-art-plan.md` |
| Item data | `assets/data/items/` (modifiers, artifacts, resonances) |
| Manual QA | `qa_checklist.md` |
| Playtest kit | `docs/playtest/` |
| Art prompts (asset list, frame prompts, sound prompts) | `docs/art/the_fold_art_prompts.xlsx` |
| Older prompts (April, predate the art bible) | `PROMPT_LIBRARY.md` |
| Art images | `assets/sprites/`, `assets/source/` (rig base image), `assets/nano-banana-outputs/` (Gemini originals), `assets/backgrounds/` |
| Art Bible (style, palette, the Agent, juice, signature moments) | `docs/art/ART_BIBLE.md` (a copy; the link to Matt's master is at the top). Read it before any art-direction decision. |

## 3. Environment

- **Python:** use the Conda base environment: `python`, never `python3` or `/usr/bin/python3`. A `ModuleNotFoundError` almost always means the wrong interpreter, not a missing package.
- **Fonts:** Jost (display) and Courier Prime (typewriter data and key hints), both OFL, in `assets/fonts/`. Neither has → ◄ ►; check any new symbol renders before using it.
- **pygame-ce, not pygame** (since 2026-12-31): the GPU window needs high-DPI for Retina screens. Both install as `import pygame` and can't coexist; never `pip install pygame`.
- **Tests:** `python test_game.py` runs the full suite headless (1019 tests on 2027-01-01). GPU tests skip without OpenGL.
- **Running the game:** `python main.py`.
- **Player keys:** A/D move, Space jump, R rotate gravity, E Time Dilation, Esc in-game menu (during play and on the star chart), F11 or Alt+Enter fullscreen.
- **Developer keys** (dev builds):
  - F3: debug overlay (Fn+F3 on a Mac).
  - Tab: next level.
  - F: grant items.
- **macOS intercepts some F keys** (F3 needs Fn; F4 and F5 never arrive). Prefer letter keys for new developer toggles.

## 4. Hard rules

These come from `CLAUDE.md` and Matt's standing instructions. Don't break them, and don't ask whether to.

**Scope**
1. **Stay inside the current milestone.**
   - Build only what's under "This sprint" or "Up next" in `ROADMAP.md`.
   - Items "After the M4 gate" wait for a logged go decision.
   - Don't suggest features beyond that unless asked.
2. **Vertical slices.** Build the smallest playable thing, not a finished subsystem. Never build what isn't needed yet.
3. **Never refactor and add features in the same session.**

**Design**
4. **Physics is fixed.** Never randomize or vary spacetime rules per run. Authored per-object time rules (like time-immune platforms) must be consistent everywhere and visibly marked.
5. **Puzzle rooms are authored.**
   - Seeds choose which anomaly rooms appear and in what order; they never generate a layout.
   - Each room has one idea and one intended solution, proven by a scripted `World.step` test.
   - No repeats within a run while unused rooms remain.
   - No random enemies in puzzle rooms.
6. **Movement changes are expensive.** The movement tuning (Glide) and the room turn are locked (2026-12-31). Any change to the jump arc or run speed means rechecking every room; the solve tests do this (human timing, not frame-perfect) and must stay green.

**Process**
7. **More than 3 files.** If a task changes more than 3 files, write the plan to `DECISIONS_NEEDED.md` first. A brief that lists the files counts as approval, but still copy the plan there.
8. **Read before you modify.** Never edit code you haven't read in this session.
9. **Ask before anything hard to reverse.** Deleting working systems, rewriting levels, changing balance numbers Matt has decided, or anything outward-facing.

**Git**
10. **Commit messages:**
    - Never add `Co-Authored-By`, "Generated with", or any AI attribution line to commits or PRs.
    - Write descriptive messages in plain English.
11. **Never commit these untracked local files:** `save.json`, `.claude/settings.json`, `assets/nano-banana-outputs/*.jpeg`, Office lock files (`~$*`).
12. **Push only when Matt asks.** Commit after each completed, tested task.

## 5. Coding standards (short form)

The full list is in `CLAUDE.md` → "Coding Standards" and "Stability, Performance and Crash Prevention".

- **Constants:** every gameplay number is a named constant in `constants.py`. No magic numbers.
- **Python style:**
  - Type hints on every signature.
  - A one-sentence docstring on every new class and function.
  - Dataclasses for game data; enums for states.
- **Size limits:**
  - Functions at most 40 lines.
  - Logic files at most 300 lines.
  - `main.py` may run longer, but must hold no business logic.
- **Simulation and presentation:**
  - Simulation changes go through `World.step`; presentation reacts to `StepEvents`.
  - Update and draw stay separate.
- **Physics safety:**
  - Fixed 60 Hz physics, delta time capped at 0.05 s.
  - Clamp every physics value.
  - Compare floats with `EPSILON`, never `==`.
  - Swept collision only.
  - Validate the player after every step.
  - Never rotate into geometry.
- **Dependencies:** respect the dependency rules in `ARCHITECTURE.md` §7. Screens and HUD are pure draws that never import systems.
- **Both renderers:** keep the GPU and software paths working. The software path must pass tests.
- **Errors:** fail loudly in logs and degrade gracefully in play. The game must never crash to desktop.

## 6. How a session runs

1. **Orient.**
   - Read `ROADMAP.md` (current milestone, this sprint) and the latest `SUMMARY.md`/`SESSION_LOG.md` entries.
   - Run `git status`, `git log --oneline -10`, and `python test_game.py` to record the baseline.
2. **Plan.**
   - For multi-part or overnight work, write `SESSION_PLAN.md`: tasks, acceptance criteria and order.
   - For more than 3 files, also write the plan to `DECISIONS_NEEDED.md`.
3. **Build one task at a time.** After each change:
   - Run `python test_game.py`.
   - Fix failures before moving on, without asking.
   - Add tests for any new mechanic or changed logic.
   - Give every bug fix a regression test that fails on the old code.
4. **Verify in the real game when it's visual or feel-related.** Tests prove logic, not feel.
   - Drive `main()` headless, or render a preview.
   - For any visual or UI work, run the design review in "Design fidelity and self-review" below before calling it done.
   - Say plainly what you could not check, such as "measured, not played".
5. **Log.** Add a one-line timestamped status per completed task to `SESSION_LOG.md`.
6. **Commit** each completed, tested task.
7. **Close out.**
   - Write `SUMMARY.md`: what was done, what was skipped and why, what Matt must do or decide, and the next session.
   - Add edge cases found to `qa_checklist.md`.
   - Add a dated entry to `CHANGELOG.md`.
   - Keep the core docs current as part of every task, without asking (Matt, 2027-01-01): `AGENTS.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `CHANGELOG.md`. Fix any fact the work changed (versions, keys, test counts, status, structure, decisions) and commit it with the task.

**Creative decisions are Matt's.** When you hit one, write the question to `DECISIONS_NEEDED.md`, take the most conservative option, and keep going. Don't stall.

### Design fidelity and self-review (Matt, 2027-01-01)

Matt wants high fidelity. When he approves a mockup, example or reference (a design page, an artifact, a screenshot), the shipped screen must look as clean and polished as it, in the game, at the game's resolution. A looser approximation is not done. (Why this rule exists: the first node map build and the first pause screen both shipped denser and rougher than the mockups Matt picked.)

**The approved reference is the spec.** Before building, write down what defines it, and build to that list:
- layout and proportions: column widths, margins, where each block sits, how much empty space there is;
- type: faces, sizes, weights, letter-spacing, the scale between levels, line length;
- colour: palette roles, contrast, what is bright and what recedes;
- density: how many elements, how much text per element, what the mockup leaves out;
- details: rules, bars, borders, icons, the small touches that make it read as designed.

**If the real content doesn't fit the mockup** (more items, longer text), redesign to keep the mockup's feel: cut, paginate, summarise or ask. Don't cram. Say in the report what changed and why.

**Self design review, before every "done" on visual work.** Do at least one full pass, more until nothing on the list fails:
1. Render the final screen at the game's frame size (1920×1080) in the real game or the real draw code, with realistic content: empty, typical and full states.
2. Put it side by side with the approved reference. Crop and enlarge key areas at full resolution.
3. Check each point and write down every gap:
   - **Fidelity:** does each item on the spec list match? Same proportions, same type scale, same amount of air?
   - **Hierarchy:** one clear focal point; the eye reads in the intended order.
   - **Alignment and spacing:** everything on a shared grid; consistent gaps; nothing crowded against an edge.
   - **Type:** sizes readable at a glance from playing distance; no text smaller than the reference; no awkward wraps, orphans or clipped lines.
   - **Colour:** Art Bible palette and roles (amber only for threats, Fold cyan only for Fold or selection); enough contrast; nothing muddy.
   - **Density:** nothing the reference doesn't have unless it's needed; remove anything that isn't.
   - **Craft:** crisp edges, no ghosting or bleed-through, no overlap, consistent stroke widths; fonts actually loaded.
   - **Art Bible signatures:** does it read as The Fold (1962, cold, mechanical, still)?
4. Fix every gap, re-render, and compare again.
5. In the report to Matt: show the final next to the reference, and list any deviation that remains, with the reason.

Feel, art and fun are still signed off by Matt in play; the self-review makes sure he's judging a finished design, not a rough pass.

## 7. Definition of done

A task is done when all of these hold:

- [ ] The full test suite passes, and the count is reported.
- [ ] Every room's solve test still passes (if movement, levels or physics changed).
- [ ] The code review checklist in `CLAUDE.md` is met: constants, type hints, docstrings, size limits, update/draw split, delta time, no new globals.
- [ ] The change is visible or playable, or is explicitly infrastructure for the next playable step.
- [ ] `SESSION_LOG.md` is updated and the work is committed.
- [ ] Anything unverified is stated as unverified.
- [ ] Visual or UI work passed the self design review (section 6) against its approved reference, and the report shows them side by side with any remaining deviation listed.

**Feel, art and fun are signed off by Matt in play, not by tests.** Leave those items open in `ROADMAP.md` until he confirms.

## 8. Which documents to update

| When you… | Update |
|---|---|
| finish a visual or UI task | the self design review first (section 6); then as below |
| finish a task | `SESSION_LOG.md` (one line), plus any core doc (`AGENTS.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `CHANGELOG.md`) whose facts changed; commit |
| finish a session | `SUMMARY.md`, `CHANGELOG.md`, `qa_checklist.md`, `ROADMAP.md` (status, last session) |
| make or record a decision | `CHANGELOG.md` → "Decided"; `ROADMAP.md` → "Standing decisions" if it binds future work |
| need Matt to decide | `DECISIONS_NEEDED.md` and `ROADMAP.md` → "Decisions needed from Matt" |
| add or move modules, or change a data format | `ARCHITECTURE.md` |
| find a bug you won't fix now | `ROADMAP.md` → "Known bugs and open items" |
| change how agents should work | `AGENTS.md` (factual upkeep any time; ask Matt before changing the rules themselves) |

## 9. Writing for Matt

- **Be brief and lead with the answer.** What changed, whether it works, and what he must do.
- **Use plain English.** Name files by path.
- **Make questions easy to answer:** recommend an option and give the trade-off in one line.
- **Report outcomes faithfully.** Failed tests are shown with their output, and skipped steps are called skipped.
