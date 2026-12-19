"""clawdlib.packs.bed: reusable bedroom pieces: a crumpled duvet heightfield where characters sink in (puffy rim around them),
cables lying on it, and a phone-video bedroom corner. Import explicitly after `from clawdlib import *`: `from clawdlib.packs.bed import *`."""
import random
from ..core import *
from .office import tube


def _footprint(x, y, s):
    """signed distance (m) from one sink outline s = (cx, cy, rz, half_x, half_y) (negative = inside)"""
    cx, cy, rz, hx, hy = s; c, sn = math.cos(-rz), math.sin(-rz); dx, dy = x - cx, y - cy
    lx, ly = c * dx - sn * dy, sn * dx + c * dy; qx, qy = abs(lx) - hx, abs(ly) - hy
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0)


def duvet_height(sinks=(), seed=7, rim=0.15, base=0.04):
    """Height function h(x, y) of a crumpled duvet: soft sine folds + fine wrinkles + sharp crease ridges, and a puffy rim of height `rim`
    around each sink (cx, cy, rz, half_x, half_y), e.g. Clawd s=1 lying at (cx, cy) turned rz: half sizes (0.6, 0.4). Inside a sink the cloth
    stays at rim height (hidden inside the body: add "duvet" to CHECK_IGNORE)."""
    rnd = random.Random(seed)
    folds = [(rnd.uniform(0, PI), rnd.uniform(2.0, 5.0), rnd.uniform(0, 2 * PI), rnd.uniform(0.012, 0.03)) for _ in range(7)] + \
            [(rnd.uniform(0, PI), rnd.uniform(9.0, 16.0), rnd.uniform(0, 2 * PI), rnd.uniform(0.004, 0.008)) for _ in range(6)]
    creases = [(rnd.uniform(0, PI), rnd.uniform(1.5, 3.5), rnd.uniform(0, 2 * PI), rnd.uniform(0.025, 0.04)) for _ in range(5)]

    def h(x, y):
        z = base
        for a, k, ph, amp in folds: z += amp * math.sin(k * (x * math.cos(a) + y * math.sin(a)) + ph)
        for a, k, ph, amp in creases: z += amp * (1 - abs(math.sin(k * (x * math.cos(a) + y * math.sin(a)) + ph))) ** 4
        if not sinks: return z
        d = min(_footprint(x, y, s) for s in sinks)
        if d < 0: return z + rim + 0.03
        return z + rim * math.exp(-(d / 0.16) ** 2) + 0.03 * math.exp(-(d / 0.5) ** 2)
    return h


def duvet(name, h, x0=-2.2, x1=2.2, y0=-3.2, y1=1.2, n=180, col=(222, 220, 218), wall_y=0.95):
    """White duvet mesh over [x0, x1] x [y0, y1] following h(x, y) (from duvet_height), curling up a little past y = wall_y. Returns the object."""
    cloth = mat(name, col, 0.92, sheen=0.4); bump(cloth, 260, 0.08)
    vs = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n
            vs.append((x, y, h(x, y) + (2.8 * max(0, y - wall_y) ** 2 if y > wall_y else 0)))
    fs = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    return mesh(name, vs, fs, cloth, smooth=True)


def lying_cable(name, pts2, h, r=0.006, m=None):
    """Black cable lying on the duvet through the (x, y) points `pts2` (12 samples per segment, resting on h)."""
    m = m or mat("cable", (14, 14, 16), 0.35); pts = []
    for a, b in zip(pts2, pts2[1:]):
        for k in range(12):
            u = k / 12; x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u; pts.append((x, y, h(x, y) + r))
    x, y = pts2[-1]; pts.append((x, y, h(x, y) + r))
    return tube(name, pts, r, m, None, 3)


def bedroom_corner(h):
    """Phone-video bedroom: beige wall at y 1.2, dark wood headboard + nightstand at the left, the duvet, two cables,
    warm evening lamp light (raking key from the front left so the creases read, soft top, front-right fill, faint wall wash)."""
    W = mat("wall", (206, 194, 176), 0.85); vary(W, (190, 176, 158), 3.0, 0.25)
    box("wall", (6, 0.1, 4), (0, 1.25, 1.6), W, None, 0.0)
    wood = mat("wood", (58, 34, 24), 0.45); vary(wood, (40, 22, 16), 6, 0.5)
    box("headboard", (0.5, 0.12, 1.5), (-1.3, 1.12, 0.55), wood, None, 0.02)
    box("nightstand", (0.6, 0.5, 0.75), (-1.65, 0.8, -0.05), wood, None, 0.02)
    duvet("duvet", h)
    black = mat("cable", (14, 14, 16), 0.35)
    lying_cable("cable", [(1.4, -0.55), (1.0, -0.6), (0.7, -0.75), (0.45, -0.95), (0.25, -1.2), (0.05, -1.6), (-0.2, -2.3), (-0.4, -3.1)], h, m=black)
    lying_cable("cable", [(1.4, -1.3), (1.0, -1.05), (0.7, -0.82), (0.4, -0.68), (0.05, -0.62), (-0.35, -0.66), (-0.8, -0.8), (-1.4, -1.0)], h, m=black)
    light("key", "AREA", 170, (1.0, 0.82, 0.62), (-2.3, -1.3, 1.3), (0.0, 0.0, 0.3), 1.2)
    light("top", "AREA", 60, (1.0, 0.88, 0.74), (-0.6, -0.8, 2.8), (0.0, 0.2, 0.3), 2.0)
    light("fill", "AREA", 70, (1.0, 0.92, 0.82), (0.9, -2.2, 0.9), (0.0, 0.2, 0.5), 2.0)
    light("wallwash", "AREA", 35, (1.0, 0.86, 0.68), (0.6, 0.2, 2.6), (0.4, 1.2, 1.2), 1.5)
