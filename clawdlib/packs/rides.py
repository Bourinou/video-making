"""clawdlib.packs.rides: small vehicles Clawd rides: skateboard, pogo stick, jetpack with flames, circus ball,
mini trampoline. The rigid parts are Sculta models (clawdlib/models/<name>.sculta -> <name>.glb), sized for a Clawd of s=0.34.
Import: from clawdlib.packs.rides import *"""
import math, os
import bpy
from mathutils import Vector, Matrix, Quaternion
from ..core import *
from .doorbell import glb

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
SKATE_H = 0.054          # feet above the wheels' contact point (grip top 0.05 + a hair)
SKATE_DECK = 0.034       # deck underside above the wheels' contact point (grinds rest on it)
POGO_H = 0.145           # feet above the pogo tip (foot plate top 0.142)
POGO_Y = -0.19           # the pogo shaft stands this far in front of Clawd's centre (he faces -Y)
BALL_R = 0.15            # circus ball radius
TRAMP_H = 0.124          # trampoline mat top above its feet
_M = {}


def _mats():
    if not _M:
        st = metal("ride_steel", (215, 218, 225), 0.22)
        _M.update(deck=coat(mat("ride_deck", (240, 195, 45), 0.35), 0.5), grip=mat("ride_grip", (14, 14, 16), 0.9), truck=st, steel=st, tank=st,
                  wheel=mat("ride_wheel", (245, 245, 245), 0.4), rubber=mat("ride_rubber", (16, 16, 18), 0.8),
                  paint=coat(mat("ride_paint", (222, 28, 42), 0.3), 0.6), dark=mat("ride_dark", (26, 26, 30), 0.5),
                  stripe=mat("ride_stripe", (230, 40, 40), 0.4), ball=coat(mat("ride_ball", (40, 105, 232), 0.3), 0.6),
                  band=mat("ride_band", (250, 250, 250), 0.3), band2=mat("ride_band2", (245, 205, 30), 0.3),
                  pad=mat("ride_pad", (30, 115, 232), 0.5))
    return _M


def ride(model, parent=None, k=1.0, loc=(0, 0, 0), name=None):
    """Import clawdlib/models/<model>.glb (skateboard, pogo, jetpack, ball, trampoline) under one empty, kit materials on; k scales it.
    skateboard: long axis X, wheels touch z=0. pogo: tip at the origin, foot plate toward +Y. jetpack: origin at Clawd's feet.
    ball: centred. Parent skateboard/pogo/jetpack to the empty that carries Clawd; scale the root to 0 to put a ride away."""
    return glb(os.path.join(MODELS, model + ".glb"), loc, 0.0, k, _mats(), parent, name or model)


def jetpack(parent=None, k=1.0):
    """Jetpack + two flame cones -> (root, flames). Parent it where Clawd's root is; drive the flames with flame_key."""
    root = ride("jetpack", parent, k); fm = mat("ride_flame", (255, 150, 30), 0.5, (255, 140, 20), 9.0); fl = []
    for sx in (-1, 1):
        c = cone("jet_flame", 0.03, 0.0, 0.2, (sx * 0.06, 0.22, -0.03), fm, root, 10); c.rotation_euler = (math.pi, 0, 0); fl.append(c)
    return root, fl


def flame_key(flames, th, f):
    """Flame length th (0 = off, 1 = full) at frame f; the flames hang from the nozzles (z=0.07), 0.2 long at full."""
    for c in flames:
        c.scale = (0, 0, 0) if th <= 0.01 else (0.7 + 0.3 * th, 0.7 + 0.3 * th, th); c.location.z = 0.07 - 0.1 * th
        key(c, "scale", f); key(c, "location", f)


def trampoline(name, loc, k=1.0, parent=None):
    """Mini trampoline (0.64 m across) -> (root, mat disc). Feet at loc; the dark mat is its own object: move its z to make it give."""
    root = ride("trampoline", parent, k, loc, name)
    m = cyl(name + "_mat", 0.275, 0.008, (0, 0, TRAMP_H - 0.004), _mats()["dark"], root, seg=40); return root, m


def roll(q, d, r=BALL_R):
    """New orientation of a ball of radius r that had orientation q and rolled by the displacement d without slipping."""
    d = Vector(d); h = Vector((d.x, d.y, 0))
    if h.length < 1e-7: return q
    return Quaternion(Vector((0, 0, 1)).cross(h.normalized()), d.length / r) @ q


def lean(toward, ang):
    """3x3 rotation that tips +Z by ang toward the horizontal direction `toward` (bank into a bowl, lean a pogo into its jump)."""
    h = Vector((toward[0], toward[1], 0))
    if h.length < 1e-7 or abs(ang) < 1e-7: return Matrix.Identity(3)
    return Matrix.Rotation(ang, 3, Vector((0, 0, 1)).cross(h.normalized()))
