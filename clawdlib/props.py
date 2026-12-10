"""clawdlib.props: reusable props (food, signs, menu boards)."""
from .core import *


def burger(name, double=False):
    """Returns (root, spin): root = position/scale/tilt, spin = turn around its own axis."""
    root = empty(name); spin = empty(name + "_spin", parent=root)
    bun = bump(vary(coat(mat("bun", (232, 150, 62), 0.4, sss=0.2), 0.25, 0.2), (176, 92, 34), 3.0, 0.7), 70, 0.08); bunin = mat("bunin", (245, 214, 150), 0.7)
    patty = bump(mat("patty", (86, 46, 28), 0.75), 55, 0.6); cheese = coat(mat("cheese", (255, 186, 26), 0.3, sss=0.35), 0.3)
    tomato = coat(mat("tomato", (222, 44, 36), 0.2, sss=0.2), 0.5); lettuce = vary(mat("lettuce", (118, 196, 58), 0.4, sss=0.3), (60, 140, 40), 14, 0.6); seed = mat("seed", (255, 240, 200), 0.5)
    parts = []; z = 0.0
    parts.append(cyl("bunb", 0.3, 0.09, (0, 0, z + 0.045), bun, spin, bev=0.03)); z += 0.09
    for k in range(2 if double else 1):
        parts.append(cyl("patty", 0.315, 0.075, (0, 0, z + 0.0375), patty, spin, bev=0.025)); z += 0.075
        c = box("cheese", (0.57, 0.57, 0.02), (0, 0, z + 0.009), cheese, spin, 0.008); c.rotation_euler = (0, 0, 0.6 + k * 0.7); parts.append(c); z += 0.018
    parts.append(cyl("tomato", 0.285, 0.03, (0, 0, z + 0.015), tomato, spin, bev=0.01)); z += 0.03
    vs, fs, S = [], [], 64
    for j in range(S):
        a = 2 * PI * j / S; ro = 0.345 + 0.02 * math.sin(5 * a)
        vs += [(0.15 * math.cos(a), 0.15 * math.sin(a), 0), (ro * math.cos(a), ro * math.sin(a), 0.02 * math.sin(9 * a) - 0.012)]
    for j in range(S): a = 2 * j; b = 2 * ((j + 1) % S); fs.append((a, a + 1, b + 1, b))
    lt = fixn(mesh("lettuce", vs, fs, lettuce, spin, (0, 0, z + 0.012), True)); md = lt.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.014
    parts.append(lt); z += 0.025
    parts.append(cyl("bunin", 0.29, 0.02, (0, 0, z + 0.008), bunin, spin)); z += 0.015
    parts.append(dome("bunt", 0.3, 0.2, (0, 0, z), bun, spin))
    for k in range(18):
        ph = 0.2 + 0.95 * math.sqrt((k + 0.5) / 18); a = k * 2.4
        s = sphere("seed", 0.017, (0.3 * math.sin(ph) * math.cos(a), 0.3 * math.sin(ph) * math.sin(a), z + 0.2 * math.cos(ph)), seed, spin, (1.4, 0.8, 0.5))
        s.rotation_euler = (0, 0, a); parts.append(s)
    H = z + 0.2
    for p in parts: p.location.z -= H / 2
    return root, spin


def soda(name):
    root = empty(name); cupm = coat(mat("cup", (214, 36, 36), 0.3), 0.6)
    cyl("cup", 0.15, 0.5, (0, 0, 0), cupm, root, r2=0.21, seg=40)
    cyl("band", 0.1734, 0.18, (0, 0, 0.01), WHITE, root, r2=0.195, seg=40)
    box("logo", (0.13, 0.02, 0.085), (0, 0.182, 0.01), M["or"], root, 0.006)
    for sx in (-1, 1): box("logoeye", (0.012, 0.02, 0.028), (sx * 0.034, 0.186, 0.02), BLACK, root, 0)
    cyl("lid", 0.222, 0.035, (0, 0, 0.265), WHITE, root, bev=0.01, seg=40)
    cyl("lidtop", 0.16, 0.02, (0, 0, 0.29), WHITE, root, bev=0.006, seg=40)
    st = cyl("straw", 0.017, 0.36, (0.04, 0, 0.44), mat("straw", (255, 214, 60), 0.4), root, seg=12); st.rotation_euler = (0, 0.2, 0)
    return root


def noserve(parent, loc, w, rot=(0, 0, 0)):
    """'DO NOT SERVE' notice with a crossed-out mini Clawd (body, 2 arm stubs, 4 legs); faces local -Y."""
    g = empty("noserve", loc, parent); g.rotation_euler = rot; k = w / 0.27
    box("paper", (w, 0.01, 1.3 * w), (0, 0, 0), WHITE, g, 0.003)
    OR = M["or"]; y1 = -0.008 * k; t1 = 0.01 * k
    box("mc", (0.36 * w, t1, 0.22 * w), (0, y1, 0.04 * w), OR, g, 0)
    for sx in (-1, 1):
        box("mcarm", (0.05 * w, t1, 0.07 * w), (sx * 0.205 * w, y1, 0.035 * w), OR, g, 0)
        for lx in (0.05, 0.14): box("mcleg", (0.035 * w, t1, 0.075 * w), (sx * lx * w, y1, -0.105 * w), OR, g, 0)
        box("mceye", (0.032 * w, 0.006 * k, 0.075 * w), (sx * 0.09 * w, -0.014 * k, 0.065 * w), BLACK, g, 0)
    rg = torus("ring", 0.34 * w, 0.035 * w, 1, 1, (0, -0.022 * k, 0), RED, g); rg.rotation_euler = (PI / 2, 0, 0); rg.scale = (1, 1, 0.4)
    b = box("bar", (0.66 * w, 0.006 * k, 0.06 * w), (0, -0.022 * k, 0), RED, g, 0); b.rotation_euler = (0, 0.785, 0)
    text("t1", "DO NOT", 0.17 * w, (0, -0.008, 0.5 * w), RED, g); text("t2", "SERVE", 0.17 * w, (0, -0.008, -0.5 * w), RED, g)
    return g


def menu_board(loc, title, hc, rows, chrome):
    """Back-lit menu board (1.48 x 0.7 m, faces -Y): coloured header, three rows (kind, name, price), kind = burger | fries | drink."""
    g = empty("menu", loc); glow = lambda n, c, e=2.0: mat(n, c, 0.5, c, e)
    box("menuframe", (1.48, 0.05, 0.7), (0, 0.015, 0), chrome, g, 0.01); box("menubg", (1.4, 0.05, 0.62), (0, 0, 0), mat("board", (26, 22, 28), 0.35), g, 0.006)
    box("head", (1.32, 0.01, 0.11), (0, -0.028, 0.235), glow("head", hc, 1.6), g, 0.003)
    txt = glow("mtxt", (255, 246, 226), 2.4); price = glow("mprice", (255, 200, 60), 2.6)
    text("title", title, 0.075, (0, -0.036, 0.235), txt, g)
    bunm, patm, redm, yelm, whm = glow("ib", (236, 160, 70)), glow("ip", (110, 60, 36), 0.8), glow("ir", (226, 50, 44)), glow("iy", (255, 206, 60)), glow("iw", (250, 246, 236))
    for i, (kind, name, pr) in enumerate(rows):
        z = 0.1 - 0.15 * i; x = -0.56; y = -0.03
        if kind == "burger":
            for dz, c, wd in ((0.03, bunm, 0.085), (0.008, yelm, 0.1), (-0.008, patm, 0.095), (-0.03, bunm, 0.085)): box("ic", (wd, 0.01, 0.02), (x, y, z + dz), c, g, 0.004)
        elif kind == "fries":
            box("ic", (0.07, 0.012, 0.055), (x, y - 0.002, z - 0.02), redm, g, 0.004)
            for dx in (-0.024, -0.008, 0.008, 0.024): box("ic", (0.011, 0.008, 0.06), (x + dx, y, z + 0.02), yelm, g, 0)
        else:
            box("ic", (0.06, 0.01, 0.08), (x, y, z - 0.008), redm, g, 0.004); box("ic", (0.07, 0.012, 0.014), (x, y - 0.001, z + 0.036), whm, g, 0.002)
            st = box("ic", (0.009, 0.008, 0.05), (x + 0.012, y, z + 0.062), yelm, g, 0); st.rotation_euler = (0, 0.25, 0)
        text("name", name, 0.056, (-0.46, -0.03, z), txt, g, "LEFT"); text("price", pr, 0.056, (0.64, -0.03, z), price, g, "RIGHT")
        if i < 2: box("sep", (1.28, 0.006, 0.004), (0, -0.027, z - 0.075), mat("sep", (90, 84, 92), 0.6), g, 0)



def puff(name):
    """Small white huff cloud (0.36 m wide) for a 'hmph' / sigh / dust pop. Scale it with `pop`."""
    root = empty(name); m = mat("puffm", (255, 255, 255), 0.6, (255, 255, 255), 1.5)
    for x, z, r in ((0, 0, 0.11), (-0.12, -0.02, 0.08), (0.12, -0.03, 0.075), (0.04, 0.08, 0.07)):
        sphere("puffb", r, (x, 0, z), m, root).visible_shadow = False
    return root


def anger(name):
    """Red manga anger vein (4 corner brackets, 0.3 m), faces -Y. Scale it with `pop`, pulse it."""
    root = empty(name); m = mat("angerm", (232, 30, 52), 0.5, (232, 30, 52), 1.2)
    for a in range(4):
        p = empty("av", (0, 0, 0), root); p.rotation_euler = (0, a * PI / 2, 0)
        for size, loc in (((0.11, 0.03, 0.036), (0.09, 0, 0.036)), ((0.036, 0.03, 0.11), (0.036, 0, 0.09))): box("ab", size, loc, m, p, 0.008).visible_shadow = False
    return root


def nokia(name):
    """Old candybar brick phone (0.28 x 0.6 m, toy-sized next to Clawd), faces -Y, centred: navy shell, grey-blue faceplate, green screen, 12 keys."""
    root = empty(name); navy = mat("nk_navy", (44, 58, 84), 0.45); face = mat("nk_face", (126, 146, 172), 0.45)
    scr = mat("nk_screen", (150, 186, 140), 0.3, (150, 186, 140), 0.6); keym = mat("nk_key", (206, 216, 230), 0.4); dark = mat("nk_dark", (24, 30, 44), 0.5)
    box("nk_body", (0.28, 0.07, 0.6), (0, 0, 0), navy, root, 0.1, 5)
    box("nk_face", (0.215, 0.02, 0.25), (0, -0.032, 0.125), face, root, 0.06, 4)
    box("nk_bezel", (0.17, 0.02, 0.13), (0, -0.038, 0.115), dark, root, 0.012)
    box("nk_screen", (0.14, 0.02, 0.1), (0, -0.042, 0.115), scr, root, 0.006)
    box("nk_ear", (0.07, 0.02, 0.012), (0, -0.04, 0.225), dark, root, 0.004)
    box("nk_nav", (0.1, 0.02, 0.032), (0, -0.036, -0.03), keym, root, 0.012)
    for r in range(4):
        for c in (-1, 0, 1):
            k = box("nk_k", (0.052, 0.02, 0.03), (c * 0.07, -0.036, -0.085 - r * 0.048 + 0.008 * abs(c)), keym, root, 0.012); k.rotation_euler = (0, -c * 0.18, 0)
    return root
