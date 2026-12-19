# clawdlib/packs/face_filter.py — phone face-filter stickers

Plain Python + Pillow (no bpy) for the post step, plus one Blender helper. Born from a filter reel (front-camera selfie with a Christmas filter).

- In a `post.py`, load it by path (importing `clawdlib` pulls bpy):
  `_f = importlib.util.spec_from_file_location("face_filter", ".../clawdlib/packs/face_filter.py"); FF = importlib.util.module_from_spec(_f); _f.loader.exec_module(FF)`.
- In a `scene.py`: `from clawdlib.packs.face_filter import screen_track` (Pillow is absent in Blender's Python; the module still imports).

## Stickers (RGBA images, drawn at 2× then shrunk, with a thin dark cut-out outline)
- `hat_sticker(w)` → `(im, band_centre)`: Santa hat like a phone filter's, its fur band `w` px wide: soft shaded red cap humped to the right, its tail hanging past the band's right end to a fluffy pompom, thin outline. The pompom sticks out ~0.16 × `w` on the right: scale the hat to ~0.9 × the head's width and shift it ~0.065 × that width to the left so the frame edge does not crop it; paste the band centre a little above the head's top front edge, rotated like that edge.
- `holly(w)`: holly sprig, 3 leaves, 5 berries. `tree(w, lit)`: cartoon tree with a gold star and string lights; `lit` 0..1 shifts which bulbs glow (pass a value that loops). `bauble(w)`: hanging green bauble on a gold string, hang it by its top centre and swing it.
- `paste_rot(base, sticker, anchor, at, ang)`: paste with the sticker's `anchor` point on `at`, rotated `ang` radians (clockwise on screen).
- `snow(im, t, END)`: 90 falling flakes over an RGBA frame; whole falls and sways per `END`, so it loops.

## Tracking
- `screen_track(obj, cam, pts, nframes, path)`: Blender only. Writes `{frame: {name: (x, y)}}` (pixels, top left origin) of `obj`'s local points per frame to a JSON, so a sticker follows a character. For Clawd's head top corners: `{"L": (-0.6, -0.4, 1.0), "R": (0.6, -0.4, 1.0)}` when he faces the camera on −Y (call it after the animation is keyed; write it next to the frames folder so `--post-only` finds it).

## Gotchas
- A sticker pasted on the head must be drawn after the 3D render: it is always on top (no occlusion). Keep arms and props away from the head.
- Caption bars (black, like a phone edit) cover the bottom of the picture: frame the character in the upper ~70 %.
