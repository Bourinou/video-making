# clawdlib/packs/cine.py — film-look rendering (Cycles, motion blur, depth of field, surface imperfections)

Import: `from clawdlib.packs.cine import *` (for a reel whose flat Eevee look read as cheap).

- `cycles(fps, size, samples, blur, exposure, view, bounces, noise)`: use instead of `render.setup()`. Cycles on the GPU (OptiX, else CUDA, else CPU),
  adaptive sampling + denoiser, motion blur (`blur` = shutter in frames, 0 = off; 0.25 keeps moving text readable), `Khronos PBR Neutral` view
  (keeps my orange true and rolls the highlights off). Env overrides: `SAMPLES`, `EXPO`, `VIEW`, `BLUR`.
- `imperfect(m, scale, bump, rough, smudge, seed)`: fine grain bump + drifting roughness + optional smudges on any Principled material, in object space.
- `softbox(name, pos, target, power, size, col)`: rectangular area light aimed at a target. `studio_world(top, horizon, strength)`: gradient dome.
- `lit_room(o)`: turns a `lyric.grid_room` (flat emission) into a lit painted room whose grid lines are grooves; its colour is still keyed with `key_rgb`.
- `key_const(idblock, path, value, f)`: a keyed value that holds until its next key.
- `linear_keys(objs)` / `hold_cuts(objs, frames)`: for objects keyed every frame; `hold_cuts` stops motion blur from smearing an object across a
  camera cut (give it the camera, the hero's root, lights that follow him, and the first frame of every shot).
- Depth of field is the camera's own: `lyric.look_key(cam, f, pos, target, roll, lens, fstop, focus)`.

Lessons:
- One 1080×1920 frame of a toy-sized set takes about 2 s at 72 samples on a recent GPU: a 61 s reel renders in about an hour.
- Motion blur at 0.5 frame makes kinetic text unreadable; 0.25 is enough to feel the speed.
- f/2 blurs text half a metre behind the hero; f/4 keeps the words sharp and still softens the far walls.
- A room that casts no shadow (`visible_shadow = False`) lets a sun and the world light in through its walls and still bounces their colour.
- A softbox keyed to follow the hero (above and beside the camera axis) gives every set a readable key light and a soft contact shadow.
