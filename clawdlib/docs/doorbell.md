# clawdlib/packs/doorbell.py — doorbell / security-camera fisheye for Eevee, glTF (Sculta) import

Import: `from clawdlib.packs.doorbell import glb, wide_camera, fisheye_frames`

- `glb(path, loc, rz, scale, mats, parent, name, worn=False)` → root empty: imports a `.glb` (a Sculta model: `npx -y sculta-3d eval --scene --out x.glb x.sculta`)
  under one empty; `mats = {glTF material name: Blender material}` swaps materials by their Sculta `mat("name")`. `scale` number or (x, y, z).
  `worn=True` for something a character wears (hat, bag): its meshes get `o["worn"] = True` and the probe (`tools/check.py`) then fails when it goes into the body it is parented to, which it otherwise takes as built that way. Rest a hat on top of the block head (top at local z = 1.0, 1.2 × 0.8), never around it: a round shell cannot enclose the corners.
- `wide_camera(name, pos, target, tan_v=2.5, size=(1620, 2160))`: Eevee has no fisheye camera, so render a wide perspective frame (vertical half-extent
  `tan_v` = tan of the half angle; adds the camera marker and sets the render size; pass the same size to `render.setup`).
- `fisheye_frames(raw, out, frames, tan_v, radius=720, theta_max=68°, blur, tint, rim)`: remaps `raw/NNNN.png` to `out/NNNN.png` 1080×1920:
  equidistant fisheye circle of `radius` px centred in the frame (cut by the frame sides), black bars above and below (12.5 % each with 720),
  dark lens rim. `blur(f)` → px radius (lens out of focus when something touches it), `tint(f)` → ((r, g, b) 0..1, weight) blend toward a flat
  colour (covered lens). numpy inside Blender, ~0.5 s a frame.
- Pattern (scene.py): `render.render(OUT + "_raw", ...)` then `fisheye_frames(OUT + "_raw", OUT, frames, ...)`, skipped when `PROBE` is set
  (tools/check.py then still sees 1080×1920 final frames). Resolution: 1620×2160 with `tan_v` 2.5 gives the centre ~1.4× upscaled: soft, like a real doorbell cam.
- Loop seam for a "face covers the lens" ending: tint the last frames toward the covered-lens colour and the first ~0.2 s back from it.
- Setup that works (camera 1.28 m high, gate 3.2 m away).
- `fisheye_frames(..., lens=dict(ca=0.0035, soft=2.2, glare=0.05, sharp=0.6, grain=0.013))`: the look of a real cheap doorbell camera (colour fringes and
  softness at the rim, sky glare, in-camera sharpening, sensor noise, an out-of-focus lens barrel instead of a hard ring). Without `lens` the remap stays clean.
- Follows `PREVIEW=1` (`build.py --preview`): the output is 540x960 and every size in pixels is halved; keep giving sizes for 1080x1920.
- In frame at a distance y in front of the camera: about |x| < 1.2 y. Plants and props meant to be seen on the sides of a path must stand inside that.
