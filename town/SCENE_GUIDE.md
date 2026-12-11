# Scene guide (scene.json, written by projects/<slug>/make_scene.py)

Times anywhere in the scene: `{"line": "L7", "t": 0.5}` = halfway through line L7 (t 0..1), or `{"at": 12.3}` seconds.
In make_scene.py use `L(7, 0.5)` and `span(L(1), L(4))` from shotkit.

```python
import json, sys
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(KIT / "tools"))
from shotkit import *                                   # L, span, char, closeup, medium, two_shot, over_shoulder, wide, insert
set_look_scales(json.loads((KIT / "config" / "looks.json").read_text()))
C, shots = [], []
me  = char("me_home", "hero", (9.0, 6.8), rot=25, show=[span(L(6), L(14))]); C.append(me)
mia = char("mia_home", "sister", (10.3, 6.8), rot=-25, faces=[{"at": L(9, 0.62), "face": "smile"}]); C.append(mia)
shots += [closeup(me, 7), medium(me, 7, 0.55), closeup(mia, 9, push=0.22)]
scene = {"fps": 30, "sets": [...], "props": [...], "characters": C, "shots": shots,
         "sounds": [...], "ambience": [...], "musicDuck": [...]}
Path(__file__).with_name("scene.json").write_text(json.dumps(scene, indent=1))
```

## characters
| field | meaning |
|---|---|
| id | unique name (one per instance: "me_home", "me_night") |
| like | preset from config/looks.json; `look: {...}` overrides fields (hairColor, top.color, ...) |
| at, z, rot, scale | position (m), height (0, sidewalk 0.16, stage 0.8, porch 0.3), facing in degrees (0 = towards -Y), size |
| face / faces | start face; `[{"at": time, "face": "smile"}]` swaps. Faces: flat smile grin talk shock scared worried angry sly sad mayor_smile mayor_flat mayor_shock (+ any added) |
| show | `[{"from": t, "to": t}]` visible only then (use for the same person in two places / appearing) |
| walk | `[{"from": t, "to": t, "start": [x,y], "end": [x,y]}]` (about 1.3 m/s looks natural). `sneak: true` = slow crouchy steps |
| turns | `[{"at": t, "rot": deg, "dur": 0.3}]` |
| head | `[{"at": t, "x": nod, "z": turn, "dur": 0.25}]` |
| armRaise | `[{"at": t, "arm": 0 or 1, "angle": -80, "fromAngle": 0}]` (-80 = arm straight forward) |
| wave / hops | celebrate: `[{"from": t, "to": t}]` |
| hold | magnifier, jar, emptyjar, shovel, paper, book, sandwich, phone (in the right hand; raise the arm to show it) |
| kind: "dog" | dog; `look.color`, `wag: [{"from","to"}]` |

## shots
`{"line": "L5", "from": 0.5, "cam": [x,y,z], "look": [x,y,z], "lens": 35, "push": 0.1, "time": "day"}`. Each shot lasts
until the next one starts. Order them by time. time: day, night, dawn, indoor, dim. Use shotkit helpers instead of typing
numbers. `"whoosh": true` adds a whoosh (max 1-2 per Short).

## sound
- `sounds`: `[{"line": "L9", "t": 0.62, "name": "sparkle"}]`. Names: sparkle, cartoon_pop, clink, thud, stamp, knock, dig,
  step, tick, boing, pop, ding, crash, splash, squeak, creak, hammer, zap, buzz, slide, click, snap, mower, riser (1 s, ends on the hit), boom, whoosh
- `ambience`: `[{"from": t, "to": t, "type": "birds"|"crickets"|"crowd"|"rain"|"wind", "db": -26}]`
- `music`: leave it out for the default track; another one = the name of an mp3 in `assets/town/music/`; `musicDuck`: `[{"from": t, "to": t, "gain": 0.15}]`

## sets and props
See config/sets_catalog.md (built-in + added). Anything missing: build it as step 4 of the `town-story` skill says.
