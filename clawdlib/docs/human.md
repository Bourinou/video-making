# clawdlib/packs/human.py — realistic people from MPFB

Import: `from clawdlib.packs.human import ...`

**Not a proven route**: these MPFB people still look uncanny and cheap in Eevee after a full quality pass (textured eyes, strand hair, stubble, face targets), and the one reel made with them was abandoned. For human characters, prefer stylized ones (Clawd-like figures, simple toon people) or ask the user first.

- Needs Blender's MPFB extension (`blender --online-mode -c extension install -s -e blender_org.mpfb`) and, loaded once with
  `bpy.ops.mpfb.load_pack(filepath=zip)`, the CC0 `makehuman_system_assets_cc0.zip` (skins, hair, clothes, eyes) and `faceunits01.zip` (ARKit
  face shapes) from static.makehumancommunity.org/assets/assetpacks.
- `human(name, gender, age, muscle, weight, height, proportions, race, skin, hair, brows, outfit, eyes, subdiv, faces, targets)` → `{"rig", "body", "parts"}`:
  a ~1.75 m person standing at the origin facing −Y, default rig, face units loaded as shape keys. age 0.5 = 25 y, 0.62 ≈ 38 y. Hair: `short02`
  (tint it brown), `short04` (slicked black), `long01`, `ponytail01`, `bob01/02`; outfits `male_casualsuit01..06`, `male_elegantsuit01`,
  `female_casualsuit01/02`, add `shoes0N` (barefoot otherwise). `eyes=EYES_BLUE / EYES_BROWN` or any eye texture name (`green`, `grey`, `ice`...);
  MPFB's procedural eyes are broken in Blender 5.3 (black blobs), human() always uses the textured ones. `targets={"chin-prominent-incr": 0.3, ...}`
  = MPFB face/body targets (files in `mpfb/data/targets/*`). Skins: `young_/middleage_/old_` + `caucasian/african/asian` + `_male/_female`,
  `young_caucasian_male2`. Handsome adult men: proportions 1.0, muscle 0.65, weight 0.4, + cheek-bones-incr 0.5, chin-prominent 0.3,
  chin-width 0.2, cheek-volume-decr 0.3.
- `hair_strands(h, col, style, length, count, lift, messy, clump, under)`: real hair, ~80k Eevee curve strands grown on the scalp the MPFB hair
  mesh covers and combed along the skin (`back` slicked, `down` from the crown with a fringe, `side` combed), clumped around guide strands;
  the MPFB hair mesh stays as a hair-coloured underlayer shrunk by `under` (0.012 hides `short02`'s fringe card under the forehead). Call right
  after `human()` (rest pose). Tested: Vernon `short04` + back, Eddie `short02` + down. Long hair (`long01`) not tested: keep the mesh.
- `stubble(h, k)`: three-day beard (jaw/mouth vertex groups minus the lips, noise dots) multiplied into the skin colour.
  - MPFB purges orphan data while building: `human()` sets a fake user on every material first (clawdlib's shared `M`, `WHITE`...).
- `tint(h, key, col, k)` multiplies a part's colour (navy shirt → black); `flat(h, key, col)` replaces it with a plain colour (removes the
  "MakeHuman" logos printed on `male_casualsuit02/04/06` and `female_casualsuit01`; one material = shirt and trousers together).
- Per frame: `place(h, f, loc, rz)` (sink a standing rig ~0.42 m into a bench to seat it: legs never seen), `bone(h, f, name, rot)` (local XYZ
  euler), `face(h, f, **units)` (FACE_UNITS 0..1, the rest keyed to 0), `smile(k, side)` weights. Bone axes (rig faces −Y): `head`/`neck02`/
  `spine01` X + = bow forward, Y = turn, Z = tilt; `eye.L/R` X + = look up; `upperarm01` Z lowers (L −, R +) and X swings forward;
  `upperleg01` X + = leg forward, `lowerleg01` X + = knee bends; `wrist.R` Y −1.6 (L +1.6) turns an IK hand palm down.
- `ik(h, side, target, pole)`: arm IK (key `influence` to 0 when the person teleports to another set). `arms_rest(h, f, k=0.85)` hangs the
  A-pose arms by the sides; `walk(h, f, phase)` leg/arm swing; `legs_rest`.
- Lighting: never put an area light at face height between two people facing each other (its plane edge draws a dark band across both faces);
  alpha-card hair shadows: `visible_shadow = False` on hair/brows/lashes. A small warm area light low in front gives the eyes catchlights.
