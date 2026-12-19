"""clawdlib.packs.physics: real-world motion for a character that jumps, bounces, rolls and glides.
Plain Python + numpy, no bpy: load it anywhere (inside Blender: from clawdlib.packs.physics import *; outside: by file path).
Every piece is a segment with .t0, .t1, .kind and .state(t) -> (position, velocity) of the centre of mass (or of the contact point
for a Roll), in metres and seconds, Z up. check() then proves a list of segments obeys gravity and continuity, and
check_frames() does the same on the baked per-frame positions (the frame-to-frame test)."""
import math
import numpy as np

G = 9.81


def V(*a): return np.array(a, float)


class Flight:
    """Free fall: a true parabola from p0 with velocity v0 at t0 (nothing but gravity acts until t1)."""
    kind = "flight"

    def __init__(self, p0, v0, t0, t1): self.p0, self.v0, self.t0, self.t1 = V(*p0), V(*v0), t0, t1

    def state(self, t):
        d = t - self.t0; return self.p0 + self.v0 * d + V(0, 0, -0.5 * G * d * d), self.v0 + V(0, 0, -G * d)


class Coast:
    """Carried at a steady velocity by a flat support (rolling on level ground), or standing still (v = 0)."""
    kind = "coast"

    def __init__(self, p0, v, t0, t1): self.p0, self.v, self.t0, self.t1 = V(*p0), V(*v), t0, t1

    def state(self, t): return self.p0 + self.v * (t - self.t0), self.v


def hop(p0, p1, t0, t1):
    """The one parabola that leaves p0 at t0 and reaches p1 at t1."""
    T = t1 - t0; p0, p1 = V(*p0), V(*p1); v0 = (p1 - p0) / T; v0[2] += 0.5 * G * T; return Flight(p0, v0, t0, t1)


class Contact:
    """A bounce on something springy (pogo spring, trampoline mat): touches at t0 with velocity v_in, leaves at t0+Tc with v_out, at
    the height it touched. The spring only pushes (force >= 0, never pulls): the push is p*sin(pi*tau)*exp(-lam*tau), p set by the change of
    vertical speed, lam (early or late push) solved so the body is back at the touch height when it leaves. Horizontal speed
    changes evenly (friction). .depth(t) = how far below the touch height the body is (what the spring or the mat must show)."""
    kind = "contact"

    def __init__(self, p0, v_in, v_out, t0, Tc, n=200):
        self.p0, self.vi, self.vo, self.t0, self.t1, self.Tc = V(*p0), V(*v_in), V(*v_out), t0, t0 + Tc, Tc
        vin, vout = -self.vi[2], self.vo[2]; tau = (np.arange(n) + 0.5) / n; dt = Tc / n

        def run(gam):
            f = np.sin(np.pi * tau) * np.exp(-gam * tau); a = (vin + vout + G * Tc) / (Tc * f.mean()) * f - G
            v = np.concatenate([[-vin], -vin + np.cumsum(a) * dt]); z = np.concatenate([[0], np.cumsum((v[:-1] + v[1:]) / 2) * dt]); return z, v, a
        lo, hi = 80.0, -40.0          # early push (soaks up a hard landing) ... late push (pumps a higher hop)
        if not (run(lo)[0][-1] > 0 > run(hi)[0][-1]): raise ValueError(f"no spring push takes {vin:.2f} m/s down to {vout:.2f} m/s up in {Tc:.3f} s")
        for _ in range(60):
            mid = (lo + hi) / 2
            if run(mid)[0][-1] > 0: lo = mid
            else: hi = mid
        self.z, self.v, a = run((lo + hi) / 2); self.z[-1] = 0.0; self.tt = np.linspace(0, Tc, n + 1); self.peak_g = float(a.max() / G + 1); self.max_depth = float(-self.z.min())

    def state(self, t):
        d = min(max(t - self.t0, 0.0), self.Tc); u = d / self.Tc; h = self.vi[:2] * d + (self.vo[:2] - self.vi[:2]) * d * u / 2
        return V(self.p0[0] + h[0], self.p0[1] + h[1], self.p0[2] + np.interp(d, self.tt, self.z)), V(*(self.vi[:2] + (self.vo[:2] - self.vi[:2]) * u), np.interp(d, self.tt, self.v))

    def depth(self, t): return float(-np.interp(min(max(t - self.t0, 0.0), self.Tc), self.tt, self.z))


class Track:
    """A rolling surface in a vertical plane: profile points (u, z), u along the unit horizontal direction d from the origin o.
    arc() and line() build profiles. point(s) -> world position at arc length s; tangent(s) -> (du, dz) unit."""
    def __init__(self, pts, o=(0, 0, 0), d=(1, 0, 0)):
        p = np.array(pts, float); seg = np.hypot(*np.diff(p, axis=0).T); S = np.concatenate([[0], np.cumsum(seg)]); n = max(2, int(S[-1] / 0.002))
        self.s = np.linspace(0, S[-1], n); self.u = np.interp(self.s, S, p[:, 0]); self.z = np.interp(self.s, S, p[:, 1]); self.S = S[-1]
        self.o = V(*o); self.d = V(*d) / np.linalg.norm(d)

    def uz(self, s): return float(np.interp(s, self.s, self.u)), float(np.interp(s, self.s, self.z))

    def point(self, s): u, z = self.uz(s); return self.o + self.d * u + V(0, 0, z)

    def tangent(self, s):
        a, b = self.uz(max(0.0, s - 0.004)), self.uz(min(self.S, s + 0.004)); du, dz = b[0] - a[0], b[1] - a[1]; n = math.hypot(du, dz); return du / n, dz / n

    def s_at_u(self, u): return float(np.interp(u, self.u, self.s))

    def offset(self, h):
        """The parallel profile h above the surface: the path of a rider's centre of mass (roll THAT one: on a curved ramp the
        centre of mass turns on a smaller radius than the wheels, which changes the speeds and the timing)."""
        w = 0.012; a = np.clip(self.s - w, 0, self.S); b = np.clip(self.s + w, 0, self.S)        # normals from a 2.4 cm chord: no saw teeth at the profile's vertices
        du = np.interp(b, self.s, self.u) - np.interp(a, self.s, self.u); dz = np.interp(b, self.s, self.z) - np.interp(a, self.s, self.z); n = np.hypot(du, dz)
        return Track(list(zip(self.u - h * dz / n, self.z + h * du / n)), self.o, self.d)


def arc(u0, z0, a0, a1, R, n=240):
    """Profile points of a circular arc that starts at (u0, z0) with slope angle a0 and turns to slope angle a1 (radians, radius R)."""
    sg = 1 if a1 > a0 else -1; cu, cz = u0 - sg * R * math.sin(a0), z0 + sg * R * math.cos(a0)
    return [(cu + sg * R * math.sin(a), cz - sg * R * math.cos(a)) for a in np.linspace(a0, a1, n)]


class Roll:
    """Rolling along a Track under gravity with nothing lost (wheels, or a ball with k < 1 for its spin): starts at arc length s0 with
    speed v0 (signed, along the track) at t0, integrated until t1 or until it runs off an end (then .t1 is that moment: launch).
    state(t) -> the contact point and its velocity; .s(t), .speed(t) too."""
    kind = "roll"

    def __init__(self, track, s0, v0, t0, t1, k=1.0, dt=1 / 1920):
        self.tr, self.t0, self.k = track, t0, k; ts, ss, vs = [t0], [s0], [v0]; s, v, t = s0, v0, t0
        slope = lambda s_: track.tangent(s_)[1]
        while t < t1 - 1e-12:
            h = min(dt, t1 - t); a0 = -k * G * slope(s); s2 = s + v * h + 0.5 * a0 * h * h
            if s2 < 0 or s2 > track.S:
                tgt = 0.0 if s2 < 0 else track.S; h = (tgt - s) / v if abs(v) > 1e-9 else h; s, v, t = tgt, v + a0 * h, t + h; ts.append(t); ss.append(s); vs.append(v); break
            v = v + 0.5 * (a0 - k * G * slope(s2)) * h; s = s2; t += h; ts.append(t); ss.append(s); vs.append(v)
        self.ts, self.ss, self.vs = np.array(ts), np.array(ss), np.array(vs); self.t1 = float(ts[-1])

    def s(self, t): return float(np.interp(t, self.ts, self.ss))

    def speed(self, t): return float(np.interp(t, self.ts, self.vs))

    def state(self, t):
        s = self.s(t); du, dz = self.tr.tangent(s); v = self.speed(t); return self.tr.point(s), self.tr.d * (du * v) + V(0, 0, dz * v)

    def time_at_s(self, s, after=None):
        """First time the roller passes arc length s (after a given time)."""
        i0 = 0 if after is None else int(np.searchsorted(self.ts, after))
        for i in range(i0, len(self.ss) - 1):
            a, b = self.ss[i], self.ss[i + 1]
            if (a - s) * (b - s) <= 0 and a != b: return float(self.ts[i] + (self.ts[i + 1] - self.ts[i]) * (s - a) / (b - a))
        return None


class Glide:
    """Unpowered gliding at a steady airspeed: bank(t) (radians, + = left turn) is the only control. The turn rate follows from the
    bank (g*tan(bank)/speed), the sink from the glide ratio and the load of the turn (speed/ratio/cos(bank)^1.5), so the path is one a
    real glider of that speed and glide ratio flies. state(t) -> (position, velocity); .heading(t), .bank(t)."""
    kind = "glide"

    def __init__(self, p0, heading, speed, ratio, bank, t0, t1, dt=1 / 480):
        n = int(round((t1 - t0) / dt)); self.ts = np.linspace(t0, t1, n + 1); self.t0, self.t1, self.V, self.ratio, self.bank_f = t0, t1, speed, ratio, bank
        P = np.zeros((n + 1, 3)); H = np.zeros(n + 1); P[0] = p0; H[0] = heading; h = (t1 - t0) / n
        for i in range(n):
            b = bank(self.ts[i] + h / 2); w = G * math.tan(b) / speed; hm = H[i] + w * h / 2; sink = speed / ratio / math.cos(b) ** 1.5
            vh = math.sqrt(speed * speed - sink * sink); P[i + 1] = P[i] + V(vh * math.cos(hm), vh * math.sin(hm), -sink) * h; H[i + 1] = H[i] + w * h
        self.P, self.H = P, H

    def heading(self, t): return float(np.interp(t, self.ts, self.H))

    def bank(self, t): return self.bank_f(t)

    def state(self, t):
        p = np.array([np.interp(t, self.ts, self.P[:, i]) for i in range(3)]); b = self.bank_f(t); hd = self.heading(t)
        sink = self.V / self.ratio / math.cos(b) ** 1.5; vh = math.sqrt(self.V ** 2 - sink ** 2); return p, V(vh * math.cos(hd), vh * math.sin(hd), -sink)


def check(segs, cuts=(), impacts=(), tol=0.02):
    """Prove a list of segments (in time order) is physical. cuts = times where the film cuts to another place (position may jump);
    impacts = times of a hard landing that soaks up speed (a drop onto wheels, a ball against a stop). Returns a list of problems
    (empty = fine): a gap in time, a jump in position, a jump in velocity that is not a declared impact, a flight whose
    acceleration is not gravity, a contact that pulls down or pushes harder than 12 g, a roll that gains energy."""
    bad = []; near = lambda t, ts: any(abs(t - c) < 1e-3 for c in ts)
    for a, b in zip(segs, segs[1:]):
        if abs(a.t1 - b.t0) > 1e-6: bad.append(f"time gap {a.t1:.3f} -> {b.t0:.3f}"); continue
        if near(b.t0, cuts): continue
        (pa, va), (pb, vb) = a.state(a.t1), b.state(b.t0); pa = pa + getattr(a, "off", 0.0); pb = pb + getattr(b, "off", 0.0)   # .off: from the tracked point to the centre of mass
        if np.linalg.norm(pa - pb) > 5e-3: bad.append(f"position jumps {np.linalg.norm(pa - pb):.3f} m at {b.t0:.3f} s ({a.kind} -> {b.kind})")
        if np.linalg.norm(va - vb) > tol * max(1.0, np.linalg.norm(va)) and not near(b.t0, impacts):
            bad.append(f"velocity jumps {np.linalg.norm(va - vb):.2f} m/s at {b.t0:.3f} s ({a.kind} -> {b.kind})")
    for s in segs:
        n = max(4, int((s.t1 - s.t0) * 240)); ts = np.linspace(s.t0, s.t1, n + 1); h = ts[1] - ts[0]
        if h <= 0: continue
        vv = np.array([s.state(t)[1] for t in ts]); acc = np.diff(vv, axis=0) / h
        if s.kind == "flight":
            e = np.abs(acc - V(0, 0, -G)).max()
            if e > 0.05: bad.append(f"flight {s.t0:.2f}-{s.t1:.2f}: acceleration off gravity by {e:.2f} m/s2")
        elif s.kind == "contact":
            if acc[:, 2].min() < -G - 0.6: bad.append(f"contact {s.t0:.2f}: pulled down ({acc[:, 2].min():.1f} m/s2)")
            if s.peak_g > 12: bad.append(f"contact {s.t0:.2f}: {s.peak_g:.1f} g")
        elif s.kind == "roll":
            pp = np.array([s.state(t)[0] for t in ts]); E = 0.5 * (vv ** 2).sum(1) / s.k + G * pp[:, 2]
            if E.max() - E.min() > 0.02 * max(1.0, abs(E).max()): bad.append(f"roll {s.t0:.2f}-{s.t1:.2f}: energy drifts {E.max() - E.min():.3f}")
    return bad


def check_frames(pos, air, fps=30, cuts=(), tol=0.6, vmax=12.0):
    """The frame-to-frame test on what was really keyed. pos: one world position of the centre of mass per frame; air: per frame, True
    when nothing touches him (free fall); cuts: frame indexes that open a new shot. Returns problems: three free-fall frames in a
    row whose second difference is not gravity (hovering, sliding through the air, a pop), or a move faster than vmax m/s between
    two frames of one shot (a teleport)."""
    bad = []; P = np.array(pos, float); cuts = set(cuts); dt = 1.0 / fps
    for i in range(1, len(P)):
        if i in cuts: continue
        sp = np.linalg.norm(P[i] - P[i - 1]) / dt
        if sp > vmax: bad.append(f"frame {i + 1}: moves at {sp:.1f} m/s (teleport)")
        if i + 1 < len(P) and (i + 1) not in cuts and air[i - 1] and air[i] and air[i + 1]:
            a = (P[i + 1] - 2 * P[i] + P[i - 1]) / dt ** 2; e = np.linalg.norm(a - V(0, 0, -G))
            if e > tol: bad.append(f"frame {i + 1}: free-fall acceleration {a.round(2).tolist()} is not gravity")
    return bad
