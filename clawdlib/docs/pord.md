# clawdlib/packs/pord.py — peeking and suspicious faces

Import: `from clawdlib.packs.pord import ...`

- `curtain(name, edge_x, y, col, width, h, side, folds, depth, hem, fuzz)` → object: hanging fuzzy fabric curtain (terry-cloth noise bump + sheen), faces −Y; free vertical edge at `x=edge_x`, extends `width` towards `side` (−1 = −X), sine folds of amplitude `depth`, the last `hem` metres roll back into a dark edge. Light it raking from the side so the folds read (lit from the camera it looks like a pillar).
- After `pose()` each frame: `squint(ch, f, k, wide)` narrows both eyes the same (k 0.24–0.34 reads as a squint; keep both eyes identical); `sus_brows(ch, f, low, high, lift, side)` = 🤨 (one brow frowning, the other raised; pass `brow=0.0` to `pose`); `roll(ch, f, a)` tips the body around its feet (a > 0 = top to +X) for a sideways peek or a head tilt.
- `link_lights(lamps, objs, name)`: light linking in one call (lamps light only `objs` and their children). Use it both ways in a strongly coloured room: room lights → set objects only, white key → Clawd only.
- Framing that works in portrait for a peek: Clawd `s=1` sliding from x −0.92 (hidden) to 0.45 behind a curtain at y −0.62 (edge x 0); selfie camera (−0.33 → 0.43, −1.95, 0.42) → target (cam x, 0, 0.70), lens 22, following the lean with a lag; the room's green key 520 W from the front left. Clawd's key 200 W white + 2 green rims ≈ true orange; a pure-green key 620 W (0.02, 1, 0.04) turns him green (pord only, the user's call).
- Faces: a cute suspicious look = `squint(ch, f, 0.5, 1.0, 0.0)` with no brows and no mouth; the 🤨 `sus_brows` + a crooked mouth read as ugly (pord v1).
