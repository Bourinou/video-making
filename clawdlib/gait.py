"""clawdlib.gait: a planted-feet walk for the Clawd rig (made for the big stone golem). The 4 legs step in two pairs (left pair, right pair,
like a heavy biped); a foot stays on the ground until its pair swings, the body follows the feet (it sits at the mean of their progress
along the path), dips when the legs spread, leans forward and rolls toward the planted side; the arm stubs swing against the legs.
Usage, per frame:  g = gait(t, path, sw, M, s=G["s"]); pose(G, f, g["loc"], rz=g["rz"], rx=g["rx"], ...); legs_apply(G, f, g)
(legs_apply(G, f, None) keys the neutral stance: call it on every frame where the rig is posed, so leg keys never go stale)."""
from .core import *

LEG_X = (-4.5, -2.5, 2.5, 4.5)       # clawd() leg pivots: x in U, z = 2.2 U; a leg hangs 2.2 U below its pivot
LEG_L, LEG_Z = 2.2, 2.2
ARM_R = 2.2                          # arm stub length (U)


def plan_steps(lands, dur):
    """Swings landing at the times `lands` (the pairs alternate, left pair first), each lasting `dur` seconds. Progress is counted in units
    (one unit = path length / (N - 1)): swing j lands at unit min(j + 1, N - 1), so both pairs start and end under the body and a planted
    foot is never more than half a unit from its hip. Returns (swings, units)."""
    N = len(lands); M = max(1, N - 1); at = [0, 0]; sw = []
    for j, tl in enumerate(lands):
        g = j % 2; u1 = min(j + 1, M); sw.append((g, tl - dur, tl, at[g], u1)); at[g] = u1
    return sw, M


def _progress(t, sw):
    u = [0.0, 0.0]; w = [None, None]
    for g in (0, 1):
        for gg, a, b, u0, u1 in sw:
            if gg != g: continue
            if t >= b: u[g] = u1; continue
            if t > a: k = (t - a) / (b - a); u[g] = u0 + (u1 - u0) * ease(k); w[g] = (k, min(1.0, u1 - u0))
            else: u[g] = u0
            break
    return u, w


def _rot(v, rz): c, s_ = math.cos(rz), math.sin(rz); return Vector((c * v.x - s_ * v.y, s_ * v.x + c * v.y, 0.0))


def gait(t, path, sw, M, s=1.0, lift=0.06, lean=0.03, roll=0.025, arm=0.55, land=None):
    """Body and legs at time t. path(p) -> (Vector position on the ground, heading rz) for p = 0..1; sw, M from plan_steps.
    s = the rig's size; lift = swing foot height (fraction of s); lean / roll in radians. Returns a dict: loc, rz, rx (lean), ry (roll),
    legs [(rx, ry, pivot z in U)], arms (left, right) yaw, imp = 0..1 impact of the last footfall (for a squash or a shake)."""
    u, w = _progress(t, sw); pb = (u[0] + u[1]) / (2 * M); P, rz = path(pb); P = Vector(P)
    L = LEG_L * U * s; legs = []; ang = []
    for i, x in enumerate(LEG_X):
        g = 0 if x < 0 else 1; ph, hz = path(u[g] / M); off = Vector((x * U * s, 0.0, 0.0))
        foot = Vector(ph) + _rot(off, hz); d = _rot(foot - (P + _rot(off, rz)), -rz)
        a = math.asin(max(-0.95, min(0.95, d.y / L))); b = -math.asin(max(-0.95, min(0.95, d.x / (L * math.cos(a)))))
        h = lift * s * math.sin(PI * w[g][0]) * w[g][1] if w[g] else 0.0; ang.append((a, b, h, g))
    dip = max([L * (1 - math.cos(a) * math.cos(b)) for a, b, h, g in ang if h == 0.0] or [0.0])
    k = [math.sin(PI * w[g][0]) * w[g][1] if w[g] else 0.0 for g in (0, 1)]
    ry = roll * (k[0] - k[1])                      # left pair swinging: lean onto the right pair (and the other way round)
    for (a, b, h, g), x in zip(ang, LEG_X):          # pivot height (U) that puts the foot at h with the body dipped and rolled
        legs.append((a, b, (h + dip) / s + LEG_L * U * math.cos(a) * math.cos(b) + x * U * math.sin(ry)))
    dy = [_rot(Vector(path(u[g] / M)[0]) - P, -rz).y for g in (0, 1)]   # each pair's feet ahead (-) or behind (+) the body
    arms = (arm * dy[0] / L, -arm * dy[1] / L)    # each arm stub swings against the legs of its side
    imp = 0.0
    for gg, a_, b_, u0, u1 in sw:
        if b_ <= t < b_ + 0.3: imp = max(imp, (1 - (t - b_) / 0.3) ** 2 * min(1.0, u1 - u0))
    return {"loc": (P.x, P.y, -dip), "rz": rz, "rx": lean * max(0.0, min(1.0, 2 * M * pb, 2 * M * (1 - pb))), "ry": ry, "legs": legs, "arms": arms, "imp": imp, "p": pb}


def legs_apply(ch, f, g):
    """Key the legs (rotation + pivot height), the body roll and the arm swing from gait(); g = None: neutral stance."""
    r = ch["root"]
    r.rotation_euler.y = g["ry"] if g else 0.0; key(r, "rotation_euler", f)
    for i, p in enumerate(ch["legs"]):
        a, b, z = g["legs"][i] if g else (0.0, 0.0, LEG_Z * U)
        p.rotation_euler = (a, b, 0.0); p.location.z = z; key(p, "rotation_euler", f); key(p, "location", f)
    for i, p in enumerate(ch["arms"]):
        p.rotation_euler.z += g["arms"][i] if g else 0.0; key(p, "rotation_euler", f)
