"""Example (14 s): 'In this town, every time someone laughs, it rains.' (needs a classroom, umbrellas, rain: built by the kit)."""
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(KIT / "tools"))
from shotkit import *  # noqa: E402,F401

set_look_scales(json.loads((KIT / "config" / "looks.json").read_text()))
SW = 0.16
C, shots = [], []

# street (0, 0): two neighbours laughing under their own rain cloud
a = char("laugher1", "lady", (2.0, 4.7), rot=-35, z=SW, face="laugh", hops=[{"from": L(1, 0.3), "to": L(2, 0)}]); C.append(a)
b = char("laugher2", "dad", (3.8, 4.7), rot=35, z=SW, face="laugh"); C.append(b)
# classroom (100, 0)
teacher = char("teacher", "teacher", (100.0, 4.4), face="talk",
               faces=[{"at": L(5, 0.1), "face": "grin"}, {"at": L(7, 0.1), "face": "shock"}], armRaise=[{"at": L(4, 0.3), "angle": -50}]); C.append(teacher)
me = char("me", "hero", (98.8, 1.95), face="flat", faces=[{"at": L(6, 0.8), "face": "shock"}, {"at": L(7, 0.5), "face": "worried"}]); C.append(me)
friend = char("friend", "teen_girl", (101.2, 1.95), face="flat", faces=[{"at": L(6, 0.55), "face": "laugh"}],
              hops=[{"from": L(6, 0.6), "to": L(7, 0.3)}]); C.append(friend)
for i, (look, x, y) in enumerate([("teen_boy", 96.4, 1.95), ("brother", 103.6, 1.95), ("kid_girl", 98.8, 0.15), ("lady", 101.2, 0.15)]):
    C.append(char(f"student{i}", look, (x, y), face="flat", faces=[{"at": L(7, 0.1), "face": "shock"}]))

umbrellas = [{"type": "umbrella", "at": [x + 0.75, y + 0.2], "color": c, "rot": 20, "tilt": 15}
             for (x, y), c in zip([(96.4, 1.4), (98.8, 1.4), (101.2, 1.4), (103.6, 1.4), (98.8, -0.4), (101.2, -0.4)],
                                  ["#e63946", "#ffbe0b", "#3a86ff", "#06d6a0", "#8338ec", "#fb5607"])]
# me (Clawd), the class AI, in the middle aisle, between the second and third rows: the only one without an umbrella, and my circuits do not like indoor rain
clawd = {"type": "clawd", "at": [100.0, -1.3], "scale": 0.8, "eyesAt": [{"at": L(7, 0.3), "eyes": "dizzy"}], "fall": {"at": L(7, 0.45)}}
umbrellas += [{"type": "umbrella", "at": [x, 8.0], "color": c, "rot": -10, "tilt": 18}
              for x, c in [(-8.3, "#3a86ff"), (0.7, "#e63946"), (2.4, "#06d6a0"), (9.7, "#ffbe0b")]]

shots += [
    wide((2.6, 4.7, 1.6), 1, back=7.5, height=2.4, lens=26),
    two_shot(a, b, 1, 0.55, dist=3.0, lens=30),
    wide((10.0, 8.2, 1.2), 2, back=5.5, height=1.7, lens=24),
    wide((100, 1.5, 1.4), 3, back=8.5, height=3.0, lens=22, time="indoor"),
    medium(teacher, 4, time="indoor"),
    closeup(teacher, 4, 0.55, time="indoor"),
    closeup(teacher, 5, 0.0, time="indoor"),
    wide((100, 1.5, 1.5), 5, 0.5, back=5.0, height=2.8, lens=24, time="indoor"),
    closeup(friend, 6, 0.0, time="indoor"),
    closeup(me, 6, 0.75, time="indoor"),
    wide((100, 1.8, 1.6), 7, back=7.0, height=2.6, lens=24, time="indoor"),
    closeup(me, 7, 0.5, push=0.25, time="indoor"),
]

scene = {"fps": 30,
         "sets": [{"type": "street", "at": [0, 0], "length": 60, "cars": False}, {"type": "classroom", "at": [100, 0]}],
         "props": umbrellas + [clawd,
             {"type": "raincloud", "at": [2.6, 4.7, 3.4], "width": 2.2, "show": [span(L(1, 0.4), L(3, 0))]},
             {"type": "raincloud", "at": [100, 1.2, 3.9], "width": 7.0, "show": [span(L(7, 0.0))]}],
         "characters": C, "shots": shots,
         "sounds": [{"line": "L1", "t": 0.4, "name": "boom"}, {"line": "L5", "t": 0.2, "name": "boing"},
                    {"line": "L6", "t": 0.55, "name": "cartoon_pop"}, {"line": "L7", "t": 0.0, "name": "boom"}],
         "ambience": [{"from": L(1, 0.4), "to": L(3, 0), "type": "rain", "db": -24}, {"from": L(3, 0), "to": L(7, 0), "type": "crowd", "db": -32},
                      {"from": L(7, 0), "to": L(7, 1), "type": "rain", "db": -20}],
         "musicDuck": [{"from": L(6, 0.2), "to": L(6, 0.55), "gain": 0.15}]}
Path(__file__).with_name("scene.json").write_text(json.dumps(scene, indent=1))
print(f"scene.json: {len(C)} characters, {len(shots)} shots")
