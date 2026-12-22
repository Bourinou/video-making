# clawdlib/packs/cosmos.py — space, photoreal: planets, sun, stars, a galaxy to fly over, thousands of galaxies, words written with them

Import: `from clawdlib.packs.cosmos import *`. Everything is light made in the shader (exact night line, shadow of the rings), so no lamp is needed and nothing casts shadows. Works with the fixed render settings. Tone curve: AgX, `AgX - Medium High Contrast`.

**Pictures** (`assets/space/`, not in git): `planets/` (Solar System Scope maps, CC BY 4.0: credit them), `milkyway/eso1339g.tif` (NASA/JPL-Caltech/ESO/R. Hurt: credit them), `galaxies/` and `words/` (made by `python tools/make_world.py galaxies | galaxy <name> | milkyway | words "TEXT|LINE 2" <name>`).

**Planets**
- `planet(kind, r, loc, sun, axis, side, lit)` → `dict(ball, air, rings)`; kinds: mercury venus earth moon mars jupiter saturn uranus neptune. Earth has drifting clouds and their shadow, sun on the sea, city lights on the night side. `turn(axis, angle)` = rotation to key.
- Material values, set and keyed with `value(object, name, v, frame)`: `T` time (clouds, eddies), `AMB` light of the dark side (0.006 space, 0.06 to 0.3 in a room), `FLASH` glow of birth, `SIDE` 0..1 light coming a little from `side` (a planet lit from behind the camera is flat), `RING`; rings: `SHOW`, `GLOW`, node `SAT` = place of the ball if it moves.
- `sun(r, loc)` → `dict(ball, corona)`: call `face(corona, camera, f)` every frame; values `T`, `V`, `HALO`.
- `orbit(name, r, loc, colour, width, axis)`: the line a planet draws, bright just behind it; turn it with the planet.

**Stars and galaxies**
- `stars(name, X, colour, R, strength, wave)`: several 100,000 round soft points; sockets `V` strength, `S` size, `W` = a wave that lights them in order.
- `small_beside(X, R, path)`: stars beside the camera's path stay points.
- `galaxy(R, loc)`: the Milky Way seen from outside: picture in 4 sheets + 230,000 stars + golden heart (`face` it). `light(k, f)` fades the picture; under 0.15 R from it only the stars are sharp enough.
- `spiral_points(n)`: a spiral as places, colours, brightness, without any picture (dust above a hand).
- `many_galaxies(name, X, R, rot, kind, tint, bright, look)` + `facing(n, look, tilt)`: thousands of tilted galaxies in one object (16 pictures).
- `words(name)`: places and sizes of the galaxies that write a text, and the light behind the letters. To hide a text until the last camera, put each galaxy on that camera's line of sight at its own distance and scale it by it.
- `soft_light`, `glow_picture`, `quad`, `annulus`, `ball`, `black_sky`.

**Gotchas**
- Lengths are free but keep them under 1e6 and set the camera's clips.
- A zoom out over many sizes: animate the logarithm of the distance, never the distance.
- Galaxies passing close beside the camera jump into the frame: hide those that enter it at more than 0.6 % of the distance.
- Additive things are drawn over each other: keep solid planets in front of the galaxy's sheets, not inside them.
