# clawdlib/packs/desk.py — things on a real desk: lamp, glass of water that tips over, small trees, leaf boat, books

Import: `from clawdlib.packs.desk import *`. 1 unit = 10 cm. Goes with `photo` (table: `slab` + `pbr`, light: `photo_world`) and `laptop`.

- `lamp(loc, rz, aim)` → `dict(root, head, bulb, dir, button, up)`; light it with a SPOT at `bulb + dir * 0.45` (about 5000 W, size 0.42).
- `tumbler(loc, water)` → `dict(root, glass, water)`; `water` holds sockets to key: `slope`, `rt`, `rh`, `deep` (0 clear .. 1 open sea, to dive in), `t`.
- The glass falls: `tip(t, hit, lean, push, wait)` = its lean, `about_foot(loc, a)` = its matrix, `slosh(t, lean, t0)` = slope of the water, late and swinging. Frame by frame: `root.matrix_world = about_foot(...)`, `slope = slosh(t, tip)`. The spill itself is a cut or a simulation (see `photo`).
- `small_trees()` three trees of height 1 made of scanned twigs; `leaf_boat(loc, rz, s, sail)`, `paper_sail(parent, q, glow)`; `books(loc, n)`; `reach(mesh)` makes a `slab` go on under the camera.

Poly Haven assets: desk_lamp_arm_01, pine_tree_01, shrub_03, bark_debris_01, book_encyclopedia_set_01.
