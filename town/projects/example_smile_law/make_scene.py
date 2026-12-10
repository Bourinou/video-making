"""Example: writes scene.json for "In this town, smiling is against the law" (a full 1:25 Short, 36 lines, 9 sets).
Kept as code so shots/characters are easy to tweak: edit, run `python make_scene.py`, then `run.py example_smile_law build`."""
import json
from pathlib import Path

def L(n, t=0.0): return {"line": f"L{n}", "t": t}
def span(a, b=None): return {"from": a, **({"to": b} if b else {})}
SW = 0.16  # sidewalk height

looks = {
 "me":     {"skin": "#f2c48d", "hair": "messy", "hairColor": "#4a2c1a", "top": {"pattern": "plain", "color": "#eceae4"}, "bottom": {"pattern": "denim", "color": "#4a6fa5"}, "shoes": "#ffffff", "extras": ["pocket"]},
 "mia":    {"skin": "#f7d2b0", "hair": "pigtails", "hairColor": "#f2c230", "freckles": True, "dress": True, "top": {"pattern": "dots", "color": "#ff9ec4"}, "bottom": {"skin": True}, "shoes": "#e63946", "scale": 0.78},
 "cop":    {"skin": "#e0a878", "hair": "buzz", "hairColor": "#2b1a10", "hat": "police", "top": {"pattern": "plain", "color": "#2541b2", "sleeves": "long"}, "bottom": {"pattern": "plain", "color": "#1d2d6b"}, "shoes": "#111111", "extras": ["badge"]},
 "cop2":   {"skin": "#8d5524", "hair": "buzz", "hairColor": "#111111", "hat": "police", "top": {"pattern": "plain", "color": "#2541b2", "sleeves": "long"}, "bottom": {"pattern": "plain", "color": "#1d2d6b"}, "shoes": "#111111", "extras": ["badge"]},
 "mayor":  {"skin": "#f2c48d", "hair": "bald", "hairColor": "#9a9a9a", "hat": "tophat", "top": {"pattern": "plain", "color": "#2b2b33", "sleeves": "long"}, "bottom": {"pattern": "plain", "color": "#2b2b33"}, "shoes": "#111111", "extras": ["lapels", "tie"]},
 "granny": {"skin": "#f0c8a0", "hair": "bun", "hairColor": "#f2f2f2", "dress": True, "top": {"pattern": "floral", "color": "#ffffff", "sleeves": "long"}, "bottom": {"skin": True}, "shoes": "#6b3f2a"},
 "dad":    {"skin": "#c68642", "hair": "spiky", "hairColor": "#5a3a22", "top": {"pattern": "plaid", "color": "#ffffff", "sleeves": "long"}, "bottom": {"pattern": "plain", "color": "#2f6b3a"}, "extras": ["suspenders"]},
 "girl":   {"skin": "#8d5524", "hair": "ponytail", "hairColor": "#ff7a1a", "top": {"pattern": "stripes", "color": "#3a86ff"}, "bottom": {"pattern": "denim", "color": "#3a3a4a"}},
 "lady":   {"skin": "#f2c48d", "hair": "long", "hairColor": "#1b1b1b", "top": {"pattern": "plain", "color": "#d62828"}, "bottom": {"pattern": "plain", "color": "#2b2d42"}, "shoes": "#111111", "freckles": True},
 "guy":    {"skin": "#e0ac69", "hair": "messy", "hairColor": "#c9a227", "top": {"pattern": "stripes", "color": "#2a9d8f"}, "bottom": {"pattern": "plain", "color": "#3d405b"}},
 "worker": {"skin": "#d8b08c", "hair": "buzz", "hairColor": "#555555", "top": {"pattern": "plain", "color": "#7d7d85", "sleeves": "long"}, "bottom": {"pattern": "plain", "color": "#55555c"}, "extras": ["apron"]},
 "comic":  {"skin": "#f2c48d", "hair": "spiky", "hairColor": "#8338ec", "top": {"pattern": "dots", "color": "#ffbe0b"}, "bottom": {"pattern": "plain", "color": "#22223b"}},
 "kidA":   {"skin": "#f2c48d", "hair": "messy", "hairColor": "#6b4226", "hat": "partyhat", "hatColor": "#ffbe0b", "top": {"pattern": "stripes", "color": "#ff006e"}, "bottom": {"pattern": "denim", "color": "#3a3a4a"}, "scale": 0.72},
 "kidB":   {"skin": "#e0ac69", "hair": "bangs", "hairColor": "#111111", "hat": "partyhat", "hatColor": "#06d6a0", "top": {"pattern": "dots", "color": "#3a86ff"}, "bottom": {"pattern": "plain", "color": "#3a3a4a"}, "scale": 0.7, "freckles": True},
 "kidC":   {"skin": "#8d5524", "hair": "buzz", "hairColor": "#111111", "hat": "partyhat", "hatColor": "#8338ec", "top": {"pattern": "plain", "color": "#fb5607"}, "bottom": {"pattern": "plain", "color": "#3a3a4a"}, "scale": 0.7},
}

C = []
def ch(id, like, at, **kw): C.append({"id": id, "like": like, "at": at, **kw}); return C[-1]

# ---- Main street (x -40..40): walkers (L1-L3), police stop (L2), dog (L6), home (L7-L12), night sign (L23-L25), party in streets (L32)
hide_after_L3 = [span(L(1, 0), L(4, 0))]
ch("w_granny", "granny", [-2, 5.6], z=SW, rot=90, show=hide_after_L3, walk=[{"from": {"at": 0}, "to": L(3, 1), "start": [-2, 5.6], "end": [5.2, 5.6], "step": 9, "amp": 22}])
ch("w_dad", "dad", [0, 4.5], z=SW, rot=90, phase=1, show=hide_after_L3, walk=[{"from": {"at": 0}, "to": L(3, 1), "start": [0.5, 4.5], "end": [9.0, 4.5]}])
ch("w_girl", "girl", [-3, 3.7], z=SW, rot=90, show=hide_after_L3, walk=[{"from": {"at": 0}, "to": L(3, 1), "start": [-3.5, 3.7], "end": [6.0, 3.7]}])
ch("w_guy", "guy", [-6, 5.0], z=SW, rot=90, phase=1, show=hide_after_L3, walk=[{"from": {"at": 0}, "to": L(3, 1), "start": [-6, 5.0], "end": [3.5, 5.0]}])
ch("w_far", "lady", [8, -4.5], z=SW, rot=-90, show=hide_after_L3, walk=[{"from": {"at": 0}, "to": L(3, 1), "start": [9, -4.5], "end": [-2, -4.5]}])
ch("victim", "lady", [-13.3, 4.8], z=SW, rot=-90, face="grin", faces=[{"at": L(2, 0.6), "face": "flat"}])
ch("cop_grab", "cop2", [-15.1, 4.8], z=SW, rot=90, face="angry", hold="emptyjar", armRaise=[{"at": L(2, 0.25), "angle": -78}])
ch("dogowner", "dad", [-24.2, 5.1], z=SW, rot=10)
C.append({"id": "dog_sad", "kind": "dog", "at": [-23.2, 4.5], "z": SW, "rot": -30, "look": {"color": "#d9a066"}})
# home
ch("me_home", "me", [8.75, 6.8], rot=25, show=[span(L(6, 0), L(14, 0))], faces=[{"at": L(10, 0.1), "face": "shock"}, {"at": L(12, 0.5), "face": "worried"}])
ch("mia_home", "mia", [10.25, 6.8], rot=-25, show=[span(L(6, 0), L(14, 0))], faces=[{"at": L(9, 0.62), "face": "smile"}, {"at": L(12, 0.55), "face": "scared"}], hops=[{"from": L(9, 0.65), "to": L(10, 0.2)}])
ch("cop_street", "cop", [12.4, 5.0], z=SW, rot=90, face="angry", show=[span(L(6, 0), L(11, 0))], turns=[{"at": L(10, 0.25), "rot": 238, "dur": 0.3}])
ch("cop_mag", "cop", [12.3, 6.8], rot=-90, face="angry", hold="magnifier", show=[span(L(11, 0), L(13, 0))],
   faces=[{"at": L(12, 0.0), "face": "talk"}, {"at": L(12, 0.45), "face": "angry"}], armRaise=[{"at": L(11, 0.2), "angle": -76}],
   head=[{"at": L(11, 0.5), "x": 8, "dur": 0.3}])
# party in the street (L32)
day_end = [span(L(32, 0))]
for i, (lk, x, y, f) in enumerate([("granny", 0.5, 4.6, "grin"), ("dad", 1.8, 5.2, "smile"), ("girl", 3.0, 4.4, "grin"), ("guy", 4.3, 5.1, "smile"),
                                     ("lady", 5.5, 4.5, "grin"), ("worker", 7.3, 5.1, "smile"), ("comic", 8.7, 4.6, "grin")]):
    ch(f"crowd{i}", lk, [x, y], z=SW, rot=(-15 + i * 5), face=f, show=day_end,
       wave=[{"from": L(32, 0.05), "to": L(33, 0)}] if i % 2 == 0 else [], hops=[{"from": L(32, 0.1), "to": L(33, 0)}] if i % 2 else [])
C.append({"id": "dog_happy", "kind": "dog", "at": [10.3, 4.4], "z": SW, "rot": -20, "look": {"color": "#d9a066"}, "show": day_end,
          "wag": [{"from": L(32, 0.0), "to": L(33, 0)}]})
# night: dig up the town limits sign (west end of main street)
ch("me_night", "me", [-35.2, 5.9], rot=-35, face="sly", hold="shovel",
   armRaise=[{"at": L(25, 0.1), "angle": -40}, {"at": L(25, 0.3), "fromAngle": -40, "angle": -5}, {"at": L(25, 0.5), "fromAngle": -5, "angle": -45},
             {"at": L(25, 0.7), "fromAngle": -45, "angle": -5}])

# ---- Party (L4)
ch("kidA", "kidA", [69.95, 4.95]); ch("kidB", "kidB", [68.8, 4.95]); ch("kidC", "kidC", [71.1, 4.95])
ch("partymom", "lady", [72.7, 4.3], rot=-25)
# ---- Comedy club (L5)
ch("comic", "comic", [110, 3.0], z=0.8, face="talk", faces=[{"at": L(5, 0.5), "face": "sad"}], armRaise=[{"at": L(5, 0.05), "arm": 0, "angle": -40}])
# ---- Frown Factory (L13 day, L28-31 dawn)
ch("worker", "worker", [160, 9.2], rot=0, show=[span(L(13, 0), L(14, 0))], walk=[{"from": L(13, 0.0), "to": L(13, 1.0), "start": [160, 9.2], "end": [160, 6.4], "step": 10, "amp": 18}])
ch("mia_dawn", "mia", [159.3, 7.4], rot=35, face="grin", show=[span(L(28, 0))], hops=[{"from": L(28, 0.5), "to": L(28, 0.95)}, {"from": L(31, 0.6), "to": L(32, 0)}])
ch("cop_dawn", "cop", [160.7, 7.6], rot=-60, face="angry", show=[span(L(28, 0))], hold="paper", armRaise=[{"at": L(29, 0.0), "angle": -60}],
   faces=[{"at": L(30, 0.0), "face": "talk"}, {"at": L(31, 0.12), "face": "smile"}], head=[{"at": L(29, 0.5), "z": -40, "dur": 0.3}])
# ---- Library (L14-L18)
ch("me_libwalk", "me", [207, -3.6], rot=-140, show=[span(L(14, 0), L(15, 0))], walk=[{"from": L(14, 0.0), "to": L(14, 1.0), "start": [207, -3.6], "end": [209.2, -1.0]}])
ch("me_lib", "me", [210, 1.6], rot=0, show=[span(L(15, 0))], faces=[{"at": L(16, 0.0), "face": "sly"}, {"at": L(18, 0.0), "face": "shock"}, {"at": L(18, 0.5), "face": "worried"}],
   head=[{"at": L(15, 0.0), "x": -14, "dur": 0.3}, {"at": L(18, 0.0), "x": 0, "dur": 0.2}])
# ---- Town Hall at night (L19)
ch("me_sneak", "me", [253.5, 19.6], rot=90, face="sly", sneak=True, walk=[{"from": L(19, 0.3), "to": L(19, 1.0), "start": [253.5, 19.6], "end": [257.0, 19.6]}])
# ---- Jar room (L20-L22)
ch("me_peek", "me", [296.3, -2.6], rot=120, face="shock")
ch("mayor_jars", "mayor", [301.2, 1.7], rot=-15, face="mayor_smile", hold="jar", armRaise=[{"at": L(21, 0.0), "angle": -45}])
# ---- Mayor's house (night L26-27, day L33-36)
ch("me_porch", "me", [349.0, 3.4], rot=25, face="sly", hold="shovel", show=[span(L(26, 0), L(28, 0))])
ch("mayor_home", "mayor", [350, 6.0], z=0.3, rot=0, face="mayor_smile", show=[span(L(33, 0))],
   faces=[{"at": L(34, 0.7), "face": "mayor_shock"}, {"at": L(35, 0.35), "face": "mayor_flat"}])
ch("copA", "cop", [349.4, -1.5], rot=180, face="angry", hold="emptyjar", show=[span(L(34, 0))],
   walk=[{"from": L(34, 0.0), "to": L(34, 0.95), "start": [349.4, -1.5], "end": [349.5, 4.0]}], turns=[], armRaise=[{"at": L(35, 0.05), "angle": -78}])
ch("copB", "cop2", [351.1, -2.0], rot=180, face="angry", show=[span(L(34, 0))], phase=1,
   walk=[{"from": L(34, 0.0), "to": L(34, 0.95), "start": [351.1, -2.0], "end": [351.3, 3.7]}])

props = [
 # me (Clawd), the family's little AI: a straight face at home, happy eyes and hops once smiling is legal
 {"type": "clawd", "at": [9.5, 5.9], "scale": 0.5, "show": [span(L(6, 0), L(14, 0))]},
 {"type": "clawd", "at": [4.4, 3.75, SW], "scale": 0.55, "eyes": "happy", "show": day_end, "hops": [{"from": L(32, 0.1), "to": L(33, 0)}]},
 {"type": "sign", "at": [6, 3.7], "text": "NO\nSMILING"},
 {"type": "sign", "at": [-37, 6.3], "text": "TOWN\nLIMITS", "style": "limit", "show": [span(L(1, 0), L(25, 0.75))]},
 {"type": "sign", "at": [352.3, 5.6], "text": "TOWN\nLIMITS", "style": "limit", "rot": -10, "show": [span(L(26, 0.3))]},
 {"type": "car", "at": [-30, 2.0], "color": "#c0392b"}, {"type": "car", "at": [-13, -2.2], "color": "#2e86de", "rot": 180},
 {"type": "car", "at": [30, 2.0], "color": "#f5f6fa"}, {"type": "car", "at": [26, -2.2], "color": "#27ae60", "rot": 180},
 {"type": "lamp", "at": [344, 3.0]}, {"type": "lamp", "at": [356, 3.0]}, {"type": "lamp", "at": [252, 4.0]}, {"type": "lamp", "at": [268, 4.0]},
 {"type": "lamp", "at": [-33, 5.7]},
 {"type": "book", "at": [210, 0.55, 0.92], "pages": [
     {"left": "THE LAW\nof Smileville", "right": "Rule 1:\nNo smiling.\nEver.", "show": [span(L(1, 0), L(16, 0))]},
     {"left": "PAGE 1\nNo smiling\ninside the\nTOWN LIMITS.", "right": "", "show": [span(L(16, 0), L(17, 0))]},
     {"left": "PAGE 2\nEvery smile\ntaken belongs\nto the MAYOR.", "right": "", "show": [span(L(17, 0))]}]},
 {"type": "flyface", "face": "grin_fr", "from": [-13.55, 4.8, 2.03], "to": [-14.15, 4.8, 1.72], "start": L(2, 0.58), "end": L(2, 0.8), "size": 0.42},
 {"type": "flyface", "face": "mayor_smile", "from": [350, 5.72, 2.17], "to": [349.5, 5.25, 1.62], "start": L(35, 0.32), "end": L(35, 0.6), "size": 0.42},
]

sets = [
 {"type": "street", "at": [0, 0], "length": 84, "cars": False},
 {"type": "party", "at": [70, 4], "cake": 0.65},
 {"type": "stage", "at": [110, 0]},
 {"type": "factory", "at": [160, 10]},
 {"type": "library", "at": [210, 0]},
 {"type": "townhall", "at": [260, 10]},
 {"type": "forest", "at": [260, 24]},
 {"type": "jarroom", "at": [300, 0]},
 {"type": "mayorhouse", "at": [350, 10]},
]

def S(line, frm, cam, look, lens, push=0.08, time="day", **kw):
    return {"line": f"L{line}", "from": frm, "cam": cam, "look": look, "lens": lens, "push": push, "time": time, **kw}

shots = [
 S(1, 0.0, [1.5, -4.0, 2.6], [3.5, 5, 1.6], 22, 0.12),
 S(1, 0.5, [6, 1.4, 2.4], [6, 3.7, 2.5], 36, 0.12),
 S(2, 0.0, [-14.2, 1.0, 2.0], [-14.2, 4.8, 1.8], 32),
 S(2, 0.52, [-13.75, 3.1, 1.95], [-13.95, 4.8, 1.85], 48, 0.15),
 S(2, 0.85, [-14.25, 3.55, 2.1], [-13.3, 4.8, 2.03], 46, 0.2),
 S(3, 0.0, [14, 4.7, 1.95], [6, 4.7, 1.6], 30, 0.1),
 S(4, 0.0, [70, -0.6, 2.1], [70, 4.6, 1.35], 30, 0.1),
 S(4, 0.5, [69.75, 2.4, 1.9], [70, 4.95, 1.38], 42, 0.15),
 S(5, 0.0, [110, -6.5, 2.6], [110, 3, 1.9], 24, 0.1, "indoor"),
 S(5, 0.5, [110, 0.9, 2.75], [110, 3.0, 2.65], 40, 0.15, "indoor"),
 S(6, 0.0, [-23.6, 1.0, 1.6], [-23.6, 4.8, 1.0], 30),
 S(6, 0.55, [-24.2, 2.75, 1.0], [-23.47, 4.02, 0.98], 35, 0.15),
 S(7, 0.0, [9.75, 5.15, 1.95], [9, 6.8, 1.87], 40, 0.12),
 S(7, 0.55, [9.65, 3.2, 1.7], [9.5, 6.8, 1.3], 30),
 S(8, 0.0, [9.6, 5.3, 1.5], [10.3, 6.8, 1.46], 40, 0.12),
 S(8, 0.55, [9.65, 3.3, 1.6], [9.65, 6.8, 1.3], 30),
 S(9, 0.0, [9.65, 5.45, 1.5], [10.3, 6.8, 1.46], 46, 0.22),
 S(10, 0.0, [10.4, 0.9, 2.3], [10.8, 6.2, 1.5], 26, 0.1),
 S(10, 0.5, [9.75, 5.15, 1.95], [9, 6.8, 1.87], 48, 0.15),
 S(11, 0.0, [11.1, 2.4, 1.75], [11.1, 6.8, 1.5], 24, 0.1),
 S(12, 0.0, [10.6, 6.2, 1.98], [11.95, 6.8, 1.95], 40, 0.12),
 S(12, 0.5, [9.6, 5.35, 1.5], [10.3, 6.8, 1.46], 44, 0.15),
 S(13, 0.0, [157, -2.5, 1.4], [160, 8, 4.8], 20, 0.12),
 S(13, 0.55, [160.5, 3.4, 1.9], [160, 7.0, 1.8], 32, 0.1),
 S(14, 0.0, [210, -4.8, 2.4], [209.5, 1.5, 1.3], 24, 0.1, "indoor"),
 S(15, 0.0, [210, -2.0, 2.1], [210, 1.4, 1.4], 30, 0.1, "indoor"),
 S(16, 0.0, [209.63, 0.1, 1.85], [209.63, 0.55, 0.93], 20, 0.04, "indoor"),
 S(17, 0.0, [209.64, 0.1, 1.85], [209.63, 0.55, 0.93], 20, 0.06, "indoor"),
 S(18, 0.0, [210, 0.0, 2.0], [210, 1.6, 1.87], 42, 0.15, "indoor"),
 S(19, 0.0, [253, -6, 3.0], [260, 6, 4.0], 24, 0.1, "night"),
 S(19, 0.45, [261.0, 24.6, 1.9], [255.8, 19.6, 1.4], 30, 0.08, "night"),
 S(20, 0.0, [300, -3.6, 2.0], [300, 3.5, 2.0], 22, 0.12, "dim"),
 S(20, 0.55, [299.2, 1.9, 1.55], [299.6, 3.45, 1.6], 40, 0.12, "dim"),
 S(21, 0.0, [300.85, -0.3, 2.1], [301.2, 1.7, 1.95], 40, 0.12, "dim"),
 S(22, 0.0, [301.5, -1.8, 1.9], [301.0, 2.6, 1.7], 26, 0.08, "dim"),
 S(22, 0.5, [297.7, -1.75, 1.95], [296.3, -2.6, 1.87], 42, 0.15, "dim"),
 S(23, 0.0, [-36.07, 4.67, 1.95], [-35.2, 5.9, 1.87], 42, 0.15, "night"),
 S(24, 0.0, [-37, 1.4, 2.0], [-37, 6.3, 2.0], 28, 0.15, "night"),
 S(24, 0.55, [-37, 4.3, 2.2], [-37, 6.3, 2.2], 36, 0.12, "night"),
 S(25, 0.0, [-35.6, 1.8, 2.0], [-36.0, 6.0, 1.4], 26, 0.08, "night"),
 S(26, 0.0, [350, -3.2, 2.6], [350.5, 5.5, 2.4], 26, 0.1, "night"),
 S(26, 0.6, [351.6, 2.3, 2.3], [352.3, 5.6, 2.2], 34, 0.12, "night"),
 S(27, 0.0, [342, -11, 9], [350, 6, 3], 24, 0.2, "night"),
 S(28, 0.0, [160, 4.1, 1.8], [160, 7.5, 1.4], 30, 0.1, "dawn"),
 S(28, 0.5, [160.05, 6.25, 1.45], [159.3, 7.4, 1.46], 40, 0.15, "dawn"),
 S(29, 0.0, [159.45, 6.9, 1.95], [160.7, 7.6, 1.9], 40, 0.12, "dawn"),
 S(29, 0.55, [352.3, 2.0, 2.3], [352.3, 5.6, 2.2], 30, 0.12, "dawn"),
 S(30, 0.0, [159.45, 6.9, 1.95], [160.7, 7.6, 1.95], 46, 0.15, "dawn"),
 S(31, 0.0, [159.45, 6.9, 1.95], [160.7, 7.6, 1.95], 46, 0.2, "dawn"),
 S(31, 0.55, [160, 3.9, 1.8], [160, 7.5, 1.4], 30, 0.1, "dawn"),
 S(32, 0.0, [4.3, -0.6, 2.2], [4.5, 4.8, 1.6], 24, 0.12),
 S(32, 0.7, [9.63, 2.56, 1.05], [10.11, 3.88, 0.98], 35, 0.15),
 S(33, 0.0, [350, 0.4, 2.4], [350.6, 5.8, 2.1], 30, 0.1),
 S(34, 0.0, [350, -6.5, 2.3], [350, 4.5, 2.0], 28, 0.1),
 S(34, 0.62, [350, 3.0, 2.35], [350, 6.0, 2.25], 40, 0.15),
 S(35, 0.0, [348.0, 3.3, 2.95], [349.7, 5.4, 1.8], 26, 0.08),
 S(35, 0.75, [350, 3.0, 2.35], [350, 6.0, 2.25], 40, 0.12),
 S(36, 0.0, [350, 3.4, 2.3], [350, 6.0, 2.25], 46, 0.3),
]

sounds = [
 {"line": "L2", "t": 0.56, "name": "cartoon_pop"}, {"line": "L2", "t": 0.8, "name": "clink"}, {"line": "L2", "t": 0.93, "name": "thud"},
 {"line": "L9", "t": 0.62, "name": "sparkle"},
 {"line": "L10", "t": 0.25, "name": "whoosh"},
 {"line": "L12", "t": 0.5, "name": "stamp"},
 {"line": "L13", "t": 0.0, "name": "thud"},
 {"line": "L16", "t": 0.0, "name": "slide"}, {"line": "L17", "t": 0.0, "name": "slide"},
 {"line": "L18", "t": 0.0, "name": "boing"},
 {"line": "L19", "t": 0.4, "name": "riser"}, {"line": "L20", "t": 0.02, "name": "boom"}, {"line": "L20", "t": 0.55, "name": "clink"},
 {"line": "L21", "t": 0.1, "name": "clink"},
 {"line": "L25", "t": 0.1, "name": "dig"}, {"line": "L25", "t": 0.35, "name": "dig"}, {"line": "L25", "t": 0.6, "name": "dig"},
 {"line": "L26", "t": 0.55, "name": "thud"},
 {"line": "L28", "t": 0.5, "name": "sparkle"},
 {"line": "L30", "t": 0.45, "name": "stamp"},
 {"line": "L31", "t": 0.12, "name": "sparkle"},
 {"line": "L32", "t": 0.02, "name": "sparkle"},
 {"line": "L34", "t": 0.65, "name": "boing"},
 {"line": "L35", "t": 0.33, "name": "cartoon_pop"}, {"line": "L35", "t": 0.62, "name": "clink"}, {"line": "L35", "t": 0.92, "name": "thud"},
]

ambience = [
 {"from": {"at": 0}, "to": L(5, 0), "type": "birds", "db": -26},
 {"from": L(6, 0), "to": L(13, 1), "type": "birds", "db": -26},
 {"from": L(19, 0), "to": L(28, 0), "type": "crickets", "db": -30},
 {"from": L(28, 0), "to": L(32, 0), "type": "birds", "db": -28},
 {"from": L(32, 0), "to": L(33, 0), "type": "crowd", "db": -22},
 {"from": L(33, 0), "to": L(36, 1), "type": "birds", "db": -28},
]

scene = {"fps": 30, "looks": looks, "sets": sets, "props": props, "characters": C, "shots": shots, "sounds": sounds,
         "ambience": ambience,
         "musicDuck": [{"from": L(19, 0), "to": L(27, 1), "gain": 0.7}, {"from": L(20, 0), "to": L(20, 0.35), "gain": 0.15},
                       {"from": L(35, 0.85), "to": L(36, 0.2), "gain": 0.25}]}
Path(__file__).with_name("scene.json").write_text(json.dumps(scene, indent=1))
print(f"scene.json: {len(C)} characters, {len(shots)} shots, {len(sets)} sets")
