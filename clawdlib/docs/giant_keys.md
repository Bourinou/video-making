# clawdlib/packs/giant_keys.py — a synth as big as a stage played by jumping on it, and a bric-a-brac Christmas band

Import: `from clawdlib.packs.giant_keys import *`. The jumpers are Clawds at `s=0.55` (keys 0.8 m wide), the band on the deck too.

**One list for the sound and the picture.** Write the tune once, `MELODY = [(time in eighths, key index, who)]`, in `timeline.py`: `make_audio.py` plays it with `tools/synth.py`, the scene gives each player their notes through a `Hopper`. What is heard is then where they land, by construction. Measure it anyway: `synth.pitch_of` on the lead's stem for the sound, and the animated positions against the keys for the picture.

**The synth**
- `GiantSynth(name, names, kw, parent, label, col, names_on=DO)`: `names` = the keys from left to right, one semitone apart (`["E", "F", "F#", ...]`, starting and ending on a white key). White keys are lettered in `names_on` (Do Ré Mi...). Audience at −Y, flat deck behind the keys at z `syn.deck` (1.024) for the band.
- `syn.spot(k)`: where to stand on key k (sharps are further back). `syn.top(k, y, a)`: height of its surface at y when pressed by `a` radians. `syn.press(f, k, a, lit)` every frame: tilts it (~0.05) and lights it 0..1, each note always in its own colour (`hue`).
- `CandySynth(name, names)`: the same keyboard baked: gingerbread body, white icing that runs, marshmallow keys, chocolate-bar sharps, candy-cane rails, gumdrops, mints. Same size and same methods as `GiantSynth`, so players and cameras do not change. Its pieces alone: `icing_drip(name, x0, x1, y, z, r, m)`, `gumdrop(name, r, loc, m)`, `peppermint(name, r, h, loc)`. `treats(name, [(x, y)...], z, parent)`: gumdrops, mints and iced cookies lying about, to fill an empty foreground.
- `lit_mat(name, col, glow)` + `set_lit(m, f, k)`: any material that lights up on the beat.

**The jumpers**: `Hopper(syn, [(t, key)], start, dx=...)`, then `h.at(t, press)` every frame → `pos`, `air` (0 = on the ground), `sq` (squash: 1 = none, 0.8 = pressed flat; the body gets wider by as much), `vz`, `dx` (which side he is going to), `k` (key under him). `press` = the angle of the key now, so his feet follow it. `h.held(k)` = when he stands on key k, to know when to release it. Two of them on neighbouring white keys: `dx=-0.09` and `0.09`, or their arms cross.

**The band**
- `Rack(name, [(note, octave)...], loc)`: baubles in a row on a long gift box; `hit(f, i, k, t)` every frame (k = 1 at the hit, then dying), `top(i)` = where the stick lands.
- `horn(name, parent)` → its bell (scale it to blow): a candy cane held like a saxophone, for an `s=1` Clawd. `cane(name, P, r)`: a candy cane along any points (drumsticks: two points).
- `tuba(name, parent)` → its bell: the same cane bent round his right side, the gold bell above his shoulder. Use it when he faces the camera: `horn` hides his mouth and its bell from the front.
- `shaker(name, parent, loc, s)`: sleigh bells on a candy cane, for an arm stub.
- `Tunes(name, [(t0, point, colour index, drift)], cols)`, then `key(t, f)`: small notes that fly out of an instrument each time it sounds, so the eye finds who is playing.
- Drums = `xmas_stage.present(..., bow_s=0)`; bells = `xmas_stage.harness`.

**Smoke**: `Smoke(name, [(t0, p, v, r, life)...], haze(name, col, a))`, then `key(t, f)` every frame. Keep `a` low (0.4 dust, 0.6 soot): opaque lumps read as popcorn.

**Showing who plays**: feed the band from the lists the sound is made from, bring the instruments in one at a time as the camera shows them, and give each a bar alone in close-up. The body leans into a hit before it (`coming`) and only the instrument reacts on it.

Two sticks on a row of small things: give each stick its own list of notes and let it travel over its whole gap, up in between; one shared path makes it jump. Lit white icing burns out: keep its base colour near (212, 217, 226).

Gotchas: gold balls in a warm set turn brown: give them some emission. a squash of more than ~25 % in one frame snaps the hats (the check calls it a teleport): reach it in 0.045 s. A hat's tip driven by the body's acceleration needs a clamp, tighter in z than in x/y. A set that tilts on an impact must also rise by `tilt × W / 2`, or its edge goes into the floor, and everybody standing on it rises with it.
