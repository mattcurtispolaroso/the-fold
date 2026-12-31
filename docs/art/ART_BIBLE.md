<!--
Copy of Matt's Claude doc, exported 2026-12-31 (doc revision 29).
Master version: https://claude.ai/artifact/2Lqxb1K3H2BCReLMeF6Atm
Edit the master, then export it again. Don't edit this copy.
-->

# The Fold — Art Bible

Nov 5, 2026 · @Matt

## Vision and pillars

The Fold should look like a 1940s–60s pulp sci-fi cover painting that moves: cold, quiet, and lonely, with danger shown in the only warm color in the world.

1. **Painted, not pixelated.** Gouache illustration in the tradition of *Astounding Science Fiction* covers and Chesley Bonestell. Visible brushwork, soft edges inside forms, crisp silhouettes outside.
2. **Cold world, warm threat.** The world and the Agent are blue-grey. Warm color (amber) appears only on hostile or dangerous things. Players learn to read warmth as threat.
3. **Silhouette first.** Every character, enemy and interactive object must read as a solid black shape. Detail is a reward for looking closer, never required to read the game.
4. **Engineered, not magical.** Technology is bolted, riveted, strapped and hinged. 1962 industrial design: carbon, titanium, steel, rubber. No glowing tech on the player.
5. **Space bends; the art bends with it.** Fold mechanics distort the image itself (warps, ripples, chromatic splits). The world is calm until spacetime is touched.

## Rendering style

Every asset is matte gouache: opaque, flat-ish value planes with dry-brush texture, never glossy airbrush or photoreal 3D.

- **Brushwork:** visible, directional strokes that follow form. Texture is strongest in midtones and nearly absent in deep shadows.
- **Edges:** hard outer silhouette edge on characters and props; soft, lost edges inside forms (fabric folds, metal curvature).
- **Outlines:** no drawn black outline. Separation comes from value contrast and a cool rim light.
- **Detail density:** high on the Agent's hardware (struts, straps, buckles), low on cloth and skin. Backgrounds lower still.
- **Finish:** matte everywhere. Metal reads through value shape and a single soft highlight band, not specular sparkle.
- **Never:** pixel art, cel shading, anime line work, lens flare, photographic textures, heavy noise or grain baked into sprites (grain is added as a screen effect instead).

## Color script and palette

The palette is cold blue-grey and deep teal, with amber as the single reserved warm accent. Hex values are approximate, sampled by eye from the current references; lock exact values once the vertical slice is painted.

| Role | Hex | Used on |
| --- | --- | --- |
| Void black | #0A0F11 | Deepest background, foreground silhouettes |
| Deep space teal | #12201F | Sky base, far background |
| Nebula teal | #2F5A50 | Nebula clouds, atmospheric haze |
| Turtleneck navy | #1C2536 | Agent's turtleneck |
| Trouser charcoal | #3A4046 | Agent's trousers, cloth |
| Exo dark | #23282D | Exoskeleton struts, boots |
| Steel mid | #5E6B75 | Metal planes, enemy armor base |
| Steel highlight | #9AA8B2 | Highlight band on metal |
| Skin, cool-lit | #A9B3B8 | Agent's face and hands |
| Rim blue | #5C8FB8 | Rim light on characters and ship hulls |
| Star white | #D8E4E6 | Stars, brightest specks only |
| Threat amber | #E0902A | Hazards, danger telegraphs, enemy lights; Agent visor (pending) |

**The warm-color rule:** amber and any warm hue never appear on friendly props or neutral environment, and on the Agent only as the helmet visor if that option is chosen. Warmth always means "this can hurt you" or "this is hostile." Fold energy uses its own non-warm color (see Fold VFX).

**Saturation:** keep everything below roughly 35% saturation except threat amber and Fold VFX, so those two pop instantly.

## Value, lighting and silhouette

Gameplay readability comes from value, not color: the playfield sits in the midtones, backgrounds are darker, and foreground framing is near-black.

- **Value bands:** background 5–20% brightness; playfield and characters 25–60%; highlights and threats up to 85%. Test by converting a screenshot to greyscale: the Agent and enemies must still pop.
- **Key light on sprites:** soft, cool, from the upper front (the direction the character faces). Painted into the sprite and kept constant across every asset, so in-game lights add on top rather than fight it.
- **Rim light:** thin rim-blue edge on the back of characters and the top edges of hulls and machinery. This replaces outlines.
- **Sprites are lit neutrally on purpose:** dramatic lighting (lamps, Fold flashes, muzzle light) is added in-engine by tech art, not painted in.
- **Silhouette test:** fill any asset solid black. If you can't tell what it is and which way it faces, redesign it.
- **Foreground framing:** near-black silhouetted pipes and gantries (like the current ship-bay reference) frame the screen and add depth without competing with gameplay.

## Shape language

Each faction owns a shape family, so players can identify friend, foe and hazard from silhouette alone.

| Faction | Primary shapes | Feel | Example |
| --- | --- | --- | --- |
| The Agent | Long verticals, thin struts, sharp collar points | Precise, human, engineered | HANS collar, banded helmet, spinal brace, leg struts |
| Hostile forces | To be designed; no bands or visor slits | Heavy, faceless, armored | Not yet designed |
| Environment / industry | Pipes, lattice trusses, right angles | Built, functional, indifferent | Gantries, conduits, cargo frames |
| Retrofuturist tech | Teardrops, fins, ovals, streamlines | Googie optimism, Atomic Age | Ship hulls, consoles, doors |
| Fold phenomena | Curves that break the grid, spirals, tears | Wrong, unnatural | Rifts, warped geometry |

**Rule:** only Fold phenomena may use curves that bend straight architecture. Everything else respects gravity and right angles, so distortion always means the Fold.

## The Agent

The Agent is the canonical design every other asset is judged against. This spec is locked; any change is made here first, then to assets.

**Identity:** human male, early 30s, calm and focused. Short dark hair combed back, clean-shaven, strong jaw, straight nose. Never smiling in gameplay.

**Proportions:** 7.5 heads tall. Lean, athletic build. Hands slightly oversized for readability of gestures.

**Costume (locked part list):**

| Part | Spec | Count / side |
| --- | --- | --- |
| Turtleneck | Dark navy, ribbed, long-sleeved, tucked in | — |
| Trousers | Structured charcoal, slight taper | — |
| HANS collar yoke | Carbon, rises to a point on both sides of neck, open at front | 1 |
| Shoulder harness | Two straps over shoulders into the collar | 2 |
| Spinal brace | Segmented, flush to back, skull base to pelvis | 12 segments (lock this) |
| Belt / pelvic cradle | Wide utility belt with central buckle, hip pivot discs | 1 |
| Thigh struts | Outer thigh, from hip disc to knee hinge | 1 per leg |
| Knee brace | Hinged disc at the knee, padded cap in front | 1 per leg |
| Shin struts | From knee hinge to ankle, 2–3 strap bands | 1 per leg |
| Ankle stirrups | Mechanical hinge over the boot heel | 1 per leg |
| Boots | Heavy magnetic boots, black, thick sole | 2 |
| Control gauntlet | Forearm unit with buttons and dials | **Left forearm only** |
| Right forearm | Plain bracer, no controls | 1 |

**Helmet (deployable):** a banded steel helmet that stows in the HANS collar and deploys up and over the head, band by band, like a lobster-tail helmet extending. Domed top, overlapping horizontal bands with rivet lines, side hinge disc, horizontal visor slit. Two gameplay states: helmet stowed (face visible) and helmet deployed (fully enclosed). Visor color is an open decision (see the comment on this section).

**Exoskeleton rule:** dark, cold, unlit metal. No glow, no lights, no warm color on the Agent except, if chosen, the helmet visor.

**Facing:** source art always faces right. Left-facing is a horizontal flip in-engine, which also mirrors the gauntlet; accept this as standard platformer convention.

**Required reference sheet before production:** front, side, back and three-quarter turnaround at identical scale, plus a parts sheet (see Animation).

## Enemies

Hostile forces are not designed yet. These rules constrain the design so enemies never read like the Agent.

- **Contrast with the Agent:** the banded, riveted helmet belongs to the Agent, so enemies must not use stacked horizontal bands or visor slits. Pick a different shape family for them.
- **Threat color:** every hostile carries a warm light source (sensor, core, eyes) that also telegraphs attacks by brightening. Its exact hue depends on the visor decision under The Agent.
- **Rendering:** same matte gouache and value range as the Agent.
- **Tiers by silhouette:** grunts are human-sized and upright; heavies are wider and lower; elites add asymmetry (one oversized arm, a back-mounted unit).
- **Faceless rule:** no visible human faces on hostiles.

Open question: who are they in the fiction (state agents, a rival Fold program, something from the other side)? The answer should drive their shape family, insignia and tech.

## Environments

Every scene is built from five parallax layers, darkest at the edges and clearest at the playfield, as in the ship-bay reference.

| Layer | Content | Value | Detail | Scroll speed |
| --- | --- | --- | --- | --- |
| 0 Sky | Star field, nebula | Very dark | Soft, painterly | 0.05× |
| 1 Far | Ship hulls, planets, distant structures, rim-lit | Dark | Low | 0.2× |
| 2 Mid | Machinery, walls, background architecture | Dark–mid | Medium | 0.5× |
| 3 Playfield | Platforms, tiles, interactive props | Mid | Highest | 1.0× |
| 4 Foreground | Silhouetted pipes, trusses, cables | Near-black | Silhouette only | 1.3× |

- **Playfield clarity:** anything you can stand on gets a lighter top edge (rim highlight), so walkable surfaces read in every gravity orientation.
- **Gravity orientations:** tiles and platforms must read correctly rotated 90°, 180° and 270°. Avoid art that only makes sense "right side up" (hanging lamps, drips) on collidable tiles; keep those in background layers.
- **Biome list (to define):** ship bay / launch hangar, research station interior, 1962 Earth-side facility, Fold-damaged zones. Each biome gets one accent tint inside the core palette.
- **Architecture:** Googie and Atomic Age forms (fins, boomerangs, ovals) for the built world; industrial lattice and pipework for service areas.

## Fold VFX, UI and typography

The Fold is the only thing in the game allowed to break the palette and the grid, which makes every Fold moment unmistakable.

**Fold VFX**

- **Color:** a cold, electric cyan-white (around #BFF6FF core, #4FD1E0 edge), plus brief chromatic splits (red/cyan channel offset) at the moment of a fold. Never amber.
- **Behavior:** screen-space distortion (lens warp, ripple, swirl) rather than particles alone. Gravity flips briefly bend the whole frame toward the new "down."
- **Residue:** Fold-damaged areas show subtle wrongness: duplicated edges, offset silhouettes, geometry bent off the grid.

**UI**

- **Look:** 1962 instrument panels and mission control. Bakelite, brushed aluminum, enamel labels, analog dials and needle gauges, mechanical counters.
- **Diegetic where possible:** health and Fold charge can live on the Agent's gauntlet, mirrored as a minimal HUD.
- **Menus:** Saul Bass–style title cards. Flat shapes, bold type, two or three colors, hard cuts.

**Typography**

- **Display:** a geometric or condensed mid-century face (Futura-like or Eurostile-like, from an openly licensed source).
- **Body / HUD:** a clean grotesque or a typewriter face for "classified file" text.
- **Rule:** no modern sci-fi fonts (no Orbitron-style techno).

## Animation approach

Painted characters are animated as cutout rigs, not frame by frame: paint the Agent once as separate parts, rig them on a skeleton, and pose that rig for every animation. This is how many painted 2D games ship (Darkest Dungeon is a well-known example).

**Why:** image generators cannot keep a painted character identical across 8–12 frames of a run cycle. Your current walk, jump and idle images already differ in collar shape, spine segments and strut layout. A rig guarantees every frame is the same character.

**Pipeline**

1. Paint a **parts sheet** of the Agent in neutral pose: head, neck/collar, torso with harness and spine, pelvis/belt, upper arm ×2, forearm (gauntlet) + forearm (plain), hands (open, fist, pointing), thigh ×2, shin ×2, boot ×2. Each part with overlap at the joints.
2. Rig in **Spine** (paid, industry standard) or **DragonBones** (free). Bones at every joint; knee and elbow hinges line up with the exoskeleton's hinge discs, which hides the seams for free.
3. Animate with the 12 principles: anticipation, squash and stretch on landings, follow-through on the arms.
4. **Export as PNG frame sequences or sheets** at game resolution. Pygame just plays frames; no runtime rig needed.

**Core animation set (Agent)**

| Animation | Frames (at 12 fps unless noted) | Notes |
| --- | --- | --- |
| Idle | 8, looping | Subtle breathing, gauntlet arm shift |
| Run | 8, looping | Heavy boots: weight on contact frames |
| Jump: takeoff / rise / apex / fall / land | 2 / 2 / 2 / 2 / 3 | Land frame squashes |
| Gravity flip | 6 | Body rotates toward new down |
| Attack(s) | 5–7 each | Strong anticipation frame |
| Fold cast | 6–8 | Gauntlet raised, hand open |
| Hit react | 3 | — |
| Death | 10–12 | — |

Helmet deploy and retract (6–8 frames each) are built in the rig: each helmet band is its own part, rotating up out of the collar in sequence with a slight overshoot as each locks. Enemies use the same cutout method once designed.

## What makes The Fold ownable

The Fold owns one idea no other platformer does: **a heavy, quiet man in a cold 1962 world who bends space like paper.** Every signature moment below expresses weight, stillness or folding, and nothing else in the game should compete with them.

**The ownability test:** hide the UI and take a random screenshot or a 3-second clip. Someone who has seen the trailer must be able to say "that's The Fold." If not, the frame is missing a signature.

### Signature moments

| Signature | What it is | Why it's ours |
| --- | --- | --- |
| **The crease** | When the Agent folds space, the screen creases like paper along a line: a hard fold line with a shadow on one side and a highlight on the other, the two halves bending toward each other, then snapping flat. | It's the game's name made visible. Most games show portals or warps; nobody folds the image itself. |
| **The helmet** | The banded helmet rises out of the HANS collar band by band, each band clacking into place, before danger or a Fold. | A suiting-up ritual players see every run. The deployed silhouette is the game's icon. |
| **Magnetic boots** | On every gravity flip, the boots clamp to the new floor with a cold blue-white snap and a heavy mechanical thud. | Turns a common mechanic (gravity flip) into a physical, weighty event specific to this character. |
| **The echo** | After a fold, a faint translucent afterimage of the Agent lingers where he was for about a second, slightly offset in color. | Shows space-time residue. Gives combat a readable visual trail and a strong screenshot motif. |
| **Stillness** | The world is calm, cold and nearly silent between actions: slow haze, faint hum, distant stars. | Makes every action land harder. Restraint is the contrast that makes the juice work. |
| **1962 frame** | Film grain, faint gate weave, mission-control UI, Saul Bass title cards, redacted "classified file" screens for death and results. | Places the game in a specific year and medium, not generic sci-fi. |

### Rules that protect the signatures

- **The crease belongs to the Fold.** No other effect may use a straight fold line or paper-bend distortion.
- **The helmet is never decorative.** It deploys only for a reason (Fold use, danger, run start), so the moment stays meaningful.
- **Cold by default.** No warm color, bloom or particle burst outside threats and Fold moments.
- **Heavy, not floaty.** The Agent never feels light: fast fall, firm landings, no long hang time.
- **Mechanical, not magical.** Every feedback sound and effect has a machine source: servo, clamp, rivet, relay, film projector. The only "unnatural" thing in the game is the Fold.

### Moments to design around

- **Run start:** Saul Bass–style title card for the mission, then the helmet deploys as the run begins.
- **Death:** time slows, the screen creases shut along the Agent, and the frame cuts to a stamped, redacted mission file.
- **Power-ups:** presented as 1962 hardware modifications on a blueprint sheet, stamped "APPROVED" when taken.

## Juice

Juice in The Fold is heavy, mechanical and cold: every action lands with weight and a machine sound, against a world that is otherwise still. Timings below are starting values for tuning in-engine.

### Principles

1. **Weight over speed.** The Agent wears heavy hardware. Landings thud, turns have a frame of commitment, falls are fast.
2. **Contrast.** Calm baseline, sharp spikes. If everything shakes, nothing does.
3. **Every action gets three layers:** a visual, a camera or time response, and a sound. Missing one feels cheap.
4. **Feedback never steals control.** Hit-stop and slow-motion must not eat dodge or reaction windows.
5. **Big moments are rare.** The strongest effects (crease, long slow-motion, big shake) are reserved for Fold use, kills of elites and death.

### Per-action feel spec

| Action | Visual | Camera / time | Sound |
| --- | --- | --- | --- |
| Run | Boot dust every footfall, slight body bob | Camera leads 10–15% of screen in move direction | Heavy boot steps, faint servo whine |
| Jump | 2-frame stretch on takeoff, small dust ring | None | Servo hiss, strut extension |
| Land | 2-frame squash, dust burst, spark at boot stirrups | Shake only from high falls (trauma 0.1–0.2) | Boot clamp thud, scaled by fall height |
| Gravity flip | Body rotates to new down (6 frames), cyan-white clamp snap at boots | Full-frame bend toward new down, 150–250 ms, eased | Magnetic clamp, low bass hit |
| Helmet deploy | Bands rise and lock in sequence, visor lights last | Slight zoom-in, 300–400 ms | One clack per band, final seal hiss |
| Attack (hit lands) | 1-frame white flash on target, impact sparks | Hit-stop 50–80 ms; shake trauma 0.15 | Metal impact, layered with a short thump |
| Kill | Enemy threat light flickers out, debris burst | Hit-stop 100–120 ms; shake trauma 0.3 | Heavy impact, light dying with an electrical fade |
| Elite kill | As kill, plus echo afterimage of the blow | Slow-motion to 0.3× for 300 ms | Deeper impact, brief silence after |
| Take damage | Agent flashes, exo sparks, frame briefly desaturates | Hit-stop 80–100 ms; vignette pulse; shake trauma 0.25 | Metal clang, muffled ring for 200 ms |
| Fold cast | Crease effect, chromatic split for 6 frames, echo afterimage | Time 0.3× for 80–120 ms, then snap back | Paper-tear plus deep boom, then silence |
| Pickup / power-up | Blueprint stamp, cold shimmer on the Agent | UI slides in from screen edge | Relay click, stamp thunk |
| Death | Agent freezes, color drains | Time 0.2×, then the screen creases shut | All sound cuts to a single projector click |

### Tuning rules

- **One feel system.** All values live in a single config, triggered through one API, never hard-coded in gameplay.
- **Shake is trauma-based:** effects add trauma (0–1), shake scales with trauma squared and decays over about 0.5 s; cap at 0.6 outside death.
- **Hit-stop cap:** never over 150 ms except death; stacked hits extend, never multiply.
- **Global intensity slider** and an accessibility mode that removes shake, flashes and screen distortion.
- **A/B test:** a debug toggle disables all juice. If an action feels the same with it off, its juice is too weak or missing.
- **Review in motion:** judge feel from recorded gameplay clips at full speed, never from stills.

## Technical specs

The game renders at 1920×1080 internally; all art is painted at 2× that scale and downscaled once on export, so it stays crisp.

| Asset | In-game size | Source size |
| --- | --- | --- |
| Agent (standing height) | \~200 px | \~400 px tall parts/sheets |
| Grunt enemy | \~200–220 px | 2× |
| Heavy enemy | \~280–320 px | 2× |
| Playfield tile | 64×64 px | 128×128 px |
| Background layers | 1920×1080 min, wider for scrolling | 2× |
| UI icons | 48–64 px | 2× |

**Backgrounds for generation:** use pure **magenta (#FF00FF)**, not green. The palette is teal-heavy, so green keying spills into the character's edges (visible on the current sprites). Magenta has no overlap with the palette.

**Alpha cleanup:** after keying, defringe edges (1–2 px choke) and check against both black and white backgrounds.

**Watermarks:** generator watermarks (e.g. the sparkle mark in the corner of current images) must be removed or cropped before anything goes into the repo.

**Naming:** `category_subject_action_frame.png`, lowercase, zero-padded, e.g. `char_agent_run_03.png`, `enemy_grunt_attack_05.png`, `env_shipbay_layer2.png`.

**Folders:** `assets/source/` (layered masters, never shipped) and `assets/game/` (exported, game-ready). Exports always come from source, never edited by hand.

## Master prompt template

Every generation uses this fixed block structure; only the SUBJECT and POSE blocks change. Always attach the locked Agent reference sheet (and, once it exists, a style reference image) to the prompt.

```markdown
STYLE: painted gouache illustration, 1940s Astounding Science Fiction cover art, Chesley Bonestell influence, matte finish, visible directional brushwork, soft internal edges, hard clean silhouette edge, no outlines.

PALETTE: cold blue-grey and deep teal throughout, desaturated, low chroma. [For hostiles only: single amber light source.] NO warm colours elsewhere.

LIGHTING: soft cool key light from upper front, thin cool blue rim light on back edge, neutral even lighting, no dramatic shadows, no cast shadow on ground.

SUBJECT: [asset description, using exact part names from the Art Bible]

POSE / VIEW: [e.g. full body, strict side profile FACING RIGHT, standing neutral]

CONSTRAINTS: solid pure magenta #FF00FF background, no ground line, no shadow, no UI, no text, no labels, no watermark, no extra objects, entire subject in frame with margin.

NEGATIVE: pixel art, 3D render, photoreal, glossy, airbrush, anime, cel shading, lens flare, glow on exoskeleton, helmet on the Agent (except helmet-deployed assets).

SIZE: [e.g. 1024x1536]
```

**Your current prompt, kept:** the Agent's costume description is strong. Move it verbatim into SUBJECT, and add the locked part counts (12 spine segments, gauntlet on the left forearm only).

**Generation for parts sheets:** request one part per image ("isolated left forearm with control gauntlet, side view, same style"), not whole poses.

## QA checklist and known issues

No asset enters `assets/game/` until it passes every item below.

- [ ] Passes the black-silhouette test (readable, facing direction clear)
- [ ] Passes the greyscale test against its background layer
- [ ] Colors within palette; no warm hue unless hostile or hazard
- [ ] Matte gouache finish; matches the Agent's rendering
- [ ] Correct size and scale versus the Agent
- [ ] Clean alpha: no green or magenta fringe, no watermark
- [ ] Follows naming and folder rules
- [ ] Seen in-game, in motion, in every gravity orientation

**Known issues in current references (fix before production):**

| Issue | Where | Fix |
| --- | --- | --- |
| Green spill on edges | All keyed Agent sprites | Regenerate on magenta; defringe |
| Generator watermark | Bottom-right of several images | Remove or crop |
| Collar shape varies | Jump vs walk vs idle | Lock in turnaround sheet |
| Spine segment count varies | Idle has more segments than walk | Lock at 12 |
| Gauntlet on one arm vs both | Walk and jump show bracers on both | Left forearm only; plain bracer on right |
| Strut layout differs per pose | Thigh and shin struts | Solved by cutout rig |
| Ground line baked in | Walk and idle | Remove; no ground in sprites |
| Helmet glossier and more saturated | Agent's helmet | Repaint to Agent's matte, value range |

## Reference library

Gather these into one moodboard and attach the best five to every generation session.

| Category | Search for | Use for |
| --- | --- | --- |
| Pulp covers | *Astounding Science Fiction* covers, 1940s–50s | Rendering, mood, figure poses |
| Space painting | Chesley Bonestell | Skies, planets, scale, light |
| Film | *Forbidden Planet* (1956) production design | Sets, ships, tech, color |
| Architecture | Googie, Atomic Age, Eero Saarinen's TWA terminal | Environments, shapes |
| Industrial design | 1950s–60s NASA and aerospace hardware, Mercury-era capsules | Exoskeleton, props, UI panels |
| Graphic design | Saul Bass title sequences and posters | Menus, title cards, UI |
| Armor | European lobster-tail and sallet helmets | The Agent's helmet |
| Painted games | Darkest Dungeon, Hollow Knight, Ori, Cuphead | Production-quality 2D benchmarks |

Open question: one cohesive hero image (a key-art painting) would make a stronger style anchor than any document. Commission or generate it after the vertical slice.
