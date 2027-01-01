# Game-wide fonts (2027-01-01)

Matt: switch everything to Jost and Courier Prime. `before.png` (pygame's default face) and `after.png` show start, reward, rest, death, win, hole, star chart and HUD.

- **Jost** (geometric, Futura-like; Art Bible display face): titles (Jost Bold 84, THE FOLD at 140), headings, item names, star chart caption and legend, main prompts.
- **Courier Prime** (typewriter; Art Bible "classified file" body): data and key hints: controls line, "Press ENTER", run stats, reward descriptions, star chart header and key prompt, HUD labels, dilation timer, toasts.

Design review, pass 1: reward names overlapped their descriptions (fixed spacing too tight for Jost); → ◄ ► missing in both fonts (now › and » «); titles no bigger than prompts; star chart header crowding its title. Pass 2: thin Courier lines too dim on black. All fixed; final colours keep small mono text at roughly 4:1 contrast or better.
