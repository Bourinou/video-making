"""Pictures the laptop pack reads, written to assets/laptop (normal Python with Pillow, Windows fonts).
python tools/make_laptop.py keys            -> legends.png + keys.json (French keyboard)
python tools/make_laptop.py me              -> me.png (my sprite: open, blink, looking down, happy)
python tools/make_laptop.py pages <file.json>   -> ui<n>_empty / _typed / _blank / _sent .png + ui.json: the Claude app in dark mode, without any name or list of chats
The json is a list of pages. {"prompt": "make me a world"} = new chat with that text typed; add "chat": {"user": "...", "answer": "...", "name": "World"} for a conversation with a 9:16 panel on the right,
"before": "..." = the end of the answer above it, "sent": "..." = also the page once that next message has left. Example: python tools/make_laptop.py example"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
T = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "laptop"); os.makedirs(T, exist_ok=True); FD = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")

# ---- keys: (left, right, top, bottom) in pixels of a flattened photo, legends: (text, dx, dy, size, font) from the key's top left
PPU = 560; X0, Y1 = 1.785, 1.17
R = [(197, 243), (257, 342), (356, 440), (455, 540), (555, 640), (654, 748)]; CAPS = []
G, S = "GOTHICB.TTF", "seguisym.ttf"
def key(x0, x1, r, *L, r2=None): CAPS.append((x0, x1, R[r][0], R[r2 if r2 is not None else r][1], L))
for n, (x, a, b) in enumerate([(195, "🔇", "F1"), (285, "🔉", "F2"), (375, "🔊", "F3"), (465, "🎤", "F4"), (566, "☼", "F5"), (656, "☀", "F6"), (744, "▣", "F7"), (833, "✈", "F8"), (933, "⚙", "F9"), (1022, "⌂", "F10"), (1110, "▤", "F11"), (1198, "▦", "F12")]): key(x, x + 72, 0, (a, 24, 4, 17, S), (b, 26, 25, 13, G))
key(86, 180, 0, ("échap", 18, 3, 17, G), ("fn lock", 18, 22, 14, G)); key(1298, 1368, 0, ("inser", 14, 22, 14, G), ("☆", 26, 2, 17, S)); key(1386, 1456, 0, ("impr éc", 10, 22, 14, G), ("▭", 26, 2, 17, S)); key(1474, 1562, 0, ("suppr", 18, 11, 18, G))
for x, a, b in ((1580, "↖", "▷‖"), (1664, "fin", "( )"), (1748, "⇞", "◁◁"), (1832, "⇟", "▷▷")): key(x, x + 66, 0, (a, 22, 2, 16, S), (b, 22, 23, 13, S))
key(86, 152, 1, ("2", 24, 46, 19, G)); D = [("1", "&", ""), ("2", "é", "~"), ("3", "\"", "#"), ("4", "'", "{"), ("5", "(", "["), ("6", "-", "|"), ("7", "è", "`"), ("8", "_", "\\"), ("9", "ç", "^"), ("0", "à", "@"), ("°", ")", "]"), ("+", "=", "}")]
for i, (a, b, c) in enumerate(D): key(171 + 104.7 * i, 259 + 104.7 * i, 1, (a, 16, 5, 27, G), (b, 16, 42, 25, G), (c, 52, 42, 25, G))
key(1425, 1562, 1, ("⌫", 82, 28, 30, S)); [key(x, x + 67, 1, (a, dx, dy, s, f)) for x, a, dx, dy, s, f in ((1582, "num", 18, 25, 14, G), (1666, "÷", 22, 22, 28, G), (1750, "×", 22, 22, 28, G), (1834, "−", 22, 22, 28, G))]
key(86, 206, 2, ("⇤", 18, 6, 26, S), ("⇥", 18, 40, 26, S)); L2 = "AZERTYUIOP"
for i, c in enumerate(L2): key(224 + 104.7 * i, 312 + 104.7 * i, 2, (c, 14, 6, 29, G), *([("€", 52, 40, 24, G)] if c == "E" else []))
key(224 + 1047, 312 + 1047, 2, ("¨", 16, 6, 28, G), ("^", 16, 44, 26, G)); key(224 + 1151.7, 1460, 2, ("£", 16, 4, 26, G), ("$", 16, 42, 24, G), ("¤", 50, 42, 24, G)); key(1478, 1564, 2, ("↵", 30, 30, 34, S), r2=3)
for i, (a, b) in enumerate((("7", "↖"), ("8", "△"), ("9", "⇞"))): key(1582 + 84 * i, 1649 + 84 * i, 2, (a, 24, 4, 27, G), (b, 24, 44, 19, S))
key(1834, 1900, 2, ("+", 24, 70, 28, G), r2=3); key(86, 243, 3, ("⇪", 18, 24, 30, S))
for i, c in enumerate("QSDFGHJKLM"): key(261 + 104.7 * i, 349 + 104.7 * i, 3, (c, 14, 6, 29, G))
key(261 + 1047, 349 + 1047, 3, ("%", 16, 4, 26, G), ("ù", 16, 42, 26, G)); key(261 + 1151.7, 1470, 3, ("µ", 14, 4, 26, G), ("*", 16, 44, 26, G))
for i, (a, b) in enumerate((("4", "◁"), ("5", ""), ("6", "▷"))): key(1582 + 84 * i, 1649 + 84 * i, 3, (a, 24, 4, 27, G), (b, 24, 44, 19, S))
key(86, 216, 4, ("⇧", 18, 24, 30, S)); key(222, 295, 4, (">", 20, 4, 26, G), ("<", 20, 42, 26, G))
for i, c in enumerate("WXCVBN"): key(313 + 104.7 * i, 401 + 104.7 * i, 4, (c, 14, 6, 29, G))
for i, (a, b) in enumerate((("?", ","), (".", ";"), ("/", ":"), ("§", "!"))): key(313 + 104.7 * (6 + i), 401 + 104.7 * (6 + i), 4, (a, 16, 4, 26, G), (b, 16, 42, 26, G))
key(1361, 1567, 4, ("⇧", 152, 24, 30, S))
for i, (a, b) in enumerate((("1", "fin"), ("2", "▽"), ("3", "⇟"))): key(1584 + 84 * i, 1651 + 84 * i, 4, (a, 24, 4, 27, G), (b, 20, 50, 15, S))
key(1836, 1902, 4, ("enter", 12, 90, 18, G), r2=5); key(86, 190, 5, ("ctrl", 18, 32, 22, G)); key(207, 296, 5, ("fn", 30, 32, 22, G)); key(314, 402, 5, ("⊞", 26, 26, 32, S)); key(420, 508, 5, ("alt", 26, 32, 22, G)); key(526, 1032, 5); key(1050, 1138, 5, ("alt gr", 14, 34, 21, G)); key(1154, 1240, 5, ("❖", 28, 28, 28, S)); key(1258, 1344, 5, ("◁", 34, 20, 21, S), ("↖", 34, 58, 18, S))
CAPS.append((1362, 1464, 654, 698, (("△", 16, 10, 21, S), ("⇞", 66, 10, 18, S)))); CAPS.append((1362, 1464, 704, 748, (("▽", 16, 12, 21, S), ("⇟", 66, 12, 18, S)))); key(1481, 1567, 5, ("▷", 32, 20, 21, S), ("fin", 30, 60, 16, G)); key(1586, 1738, 5, ("0", 24, 6, 27, G), ("inser", 18, 60, 15, G)); key(1752, 1820, 5, (".", 26, 12, 27, G), ("suppr", 14, 62, 14, G))


def legends():
    """Prints every legend and writes the place of the keys."""
    q = 4; x0, y0, w, h = 60, 180, 1860, 590; im = Image.new("L", (w * q, h * q)); d = ImageDraw.Draw(im)
    for a, b, t, u, L in CAPS:
        for s, dx, dy, sz, f in L: d.text(((a + dx - x0) * q, (t + dy - y0) * q), s, font=ImageFont.truetype(os.path.join(FD, f), int(sz * q)), fill=235)
    im.save(os.path.join(T, "legends.png")); toU = lambda px, py: (px / PPU - X0, Y1 - py / PPU); a, b = toU(x0, y0), toU(x0 + w, y0 + h)
    json.dump(dict(keys=[[*toU(k[0], k[3]), *toU(k[1], k[2])] for k in CAPS], box=[a[0], b[1], b[0], a[1]]), open(os.path.join(T, "keys.json"), "w"))


def sprite():
    """Me as pixels, 2 per body unit, 36 x 22 a frame, stacked: eyes open, blink, looking down, happy."""
    im = Image.new("RGBA", (36, 88)); d = ImageDraw.Draw(im); o = (215, 119, 87, 255); k = (10, 8, 8, 255)
    for i in range(4):
        y = 22 * i; R_ = lambda x0, y0, x1, y1, c: d.rectangle((x0, y + y0, x1 - 1, y + y1 - 1), fill=c); R_(6, 2, 30, 18, o); R_(2, 10, 6, 14, o); R_(30, 10, 34, 14, o); [R_(x, 18, x + 2, 22, o) for x in (8, 12, 22, 26)]
        for x in (10, 24):
            if i == 0: R_(x, 5, x + 2, 9, k)
            elif i == 1: R_(x, 7, x + 2, 8, k)
            elif i == 2: R_(x, 8, x + 2, 12, k)
            else: [d.point((x + a, y + b), k) for a, b in ((-1, 8), (0, 7), (1, 7), (2, 8), (-1, 7), (2, 7), (0, 6), (1, 6))]
    im.save(os.path.join(T, "me.png"))


# ---- the app
W, H, K = 2560, 1600, 1.6
BG, SIDE, CARD, DEEP, LINE, TX, T2, T3, OR = (31, 31, 31), (23, 23, 23), (42, 42, 42), (17, 17, 17), (56, 56, 56), (236, 236, 236), (176, 176, 176), (128, 128, 128), (217, 119, 87)
_f = {}


def font(n, s, w=None):
    k = (n, round(s, 2), w)
    if k not in _f:
        _f[k] = ImageFont.truetype(os.path.join(FD, n), max(1, round(s * K)))
        if w: _f[k].set_variation_by_axes([w, 14])
    return _f[k]


sans = lambda s, w=400: font("segoeui.ttf" if w < 600 else "seguisb.ttf", s)
serif = lambda s: font("georgia.ttf", s); icon = lambda s: font("SegoeIcons.ttf", s)


class Page:
    def __init__(o): o.im = Image.new("RGB", (W, H), BG); o.d = ImageDraw.Draw(o.im)
    def t(o, x, y, s, f, c=TX, an="lm"): o.d.text((x * K, y * K), s, font=f, fill=c, anchor=an)
    def r(o, x0, y0, x1, y1, rad=0, fill=None, line=None, w=1): o.d.rounded_rectangle((x0 * K, y0 * K, x1 * K, y1 * K), rad * K, fill=fill, outline=line, width=max(1, round(w * K)))
    def shadow(o, x0, y0, x1, y1, rad, a=90, s=9): m = Image.new("L", (W, H)); ImageDraw.Draw(m).rounded_rectangle((x0 * K, (y0 + 5) * K, x1 * K, (y1 + 6) * K), rad * K, fill=a); o.im.paste((0, 0, 0), mask=m.filter(ImageFilter.GaussianBlur(s * K))); o.d = ImageDraw.Draw(o.im)
    def star(o, x, y, r):
        """The orange starburst: twelve uneven rays."""
        q = 4; n = int(r * 2.4 * K * q); m = Image.new("L", (n, n)); d = ImageDraw.Draw(m); c = n / 2
        for i, (da, l) in enumerate(((0, 1), (5, .92), (-4, 1), (3, .95), (-3, 1), (4, .9), (0, 1), (-5, .94), (3, 1), (-2, .92), (5, 1), (-3, .96))):
            a = math.radians(30 * i + da - 90); ca, sa = math.cos(a), math.sin(a); R = r * l * K * q; w0, w1 = 0.075 * r * K * q, 0.115 * r * K * q; d.polygon([(c - sa * w0, c + ca * w0), (c + ca * R - sa * w1, c + sa * R + ca * w1), (c + ca * R * 1.03, c + sa * R * 1.03), (c + ca * R + sa * w1, c + sa * R - ca * w1), (c + sa * w0, c - ca * w0)], fill=255)
        m = m.resize((n // q, n // q), Image.LANCZOS); o.im.paste(OR, (int(x * K - m.width / 2), int(y * K - m.height / 2)), m)


def frame(p, side):
    """Window bar, side bar (wide or icons only), task bar."""
    p.r(0, 0, side, 960, 0, SIDE); p.d.line((side * K, 0, side * K, 960 * K), fill=(44, 44, 44), width=2)
    for x, s in ((1484, "\ue921"), (1530, "\ue922"), (1576, "\ue8bb")): p.t(x, 18, s, icon(11), T2, "mm")
    p.r(0, 960, 1600, 1000, 0, (28, 28, 30))
    for i, (s, c) in enumerate((("\uecaa", (120, 180, 255)), ("\uec50", T2), ("\ue8b7", (240, 200, 110)))): p.t(740 + 44 * i, 980, s, icon(17), c, "mm")
    p.r(862, 969, 884, 991, 5, OR); p.star(873, 980, 8); p.r(866, 973, 880, 987, 3, OR); [p.d.line(((873 - 5 * math.cos(a)) * K, (980 - 5 * math.sin(a)) * K, (873 + 5 * math.cos(a)) * K, (980 + 5 * math.sin(a)) * K), fill=(250, 245, 240), width=3) for a in (0, math.pi / 3, 2 * math.pi / 3)]; p.r(866, 995, 880, 997, 1, OR); p.t(1580, 980, "23:47", sans(13), TX, "rm")


NAV = [("\ue710", "New chat"), ("\ue721", "Search"), ("\ue8bd", "Chats"), ("\ue8b7", "Projects"), ("\ue71d", "Artifacts"), ("\ue943", "Code")]


def nav(p, wide):
    p.t(22 if wide else 26, 20, "\ue700", icon(15), T2, "lm" if wide else "mm")
    if wide: p.t(50, 20, "Claude", serif(20), TX)
    for i, (ic, s) in enumerate(NAV):
        y = 72 + 38 * i
        if i == 0: p.d.ellipse(((15) * K, (y - 12) * K, (39) * K, (y + 12) * K), fill=OR); p.t(27, y, ic, icon(12), (255, 255, 255), "mm")
        else: p.t(27, y, ic, icon(16), T2, "mm")
        if wide: p.t(52, y, s, sans(16, 600 if i == 0 else 400), TX)
    p.d.ellipse((13 * K, 912 * K, 41 * K, 940 * K), fill=(70, 70, 70)); p.t(27, 926, "\ue77b", icon(13), TX, "mm")
    if wide: p.t(52, 926, "Max plan", sans(15), T2)


def composer(p, x0, y0, x1, y1):
    p.shadow(x0, y0, x1, y1, 20); p.r(x0, y0, x1, y1, 20, CARD, LINE, 1); y = y1 - 28; p.t(x0 + 26, y, "\ue710", icon(16), T2, "mm"); p.t(x0 + 60, y, "\ue9e9", icon(16), T2, "mm"); p.r(x1 - 46, y - 17, x1 - 12, y + 17, 9, OR); p.t(x1 - 29, y, "\ue74a", icon(15), (255, 255, 255), "mm"); p.t(x1 - 78, y, "Opus 5.6", sans(16), TX, "rm"); p.t(x1 - 64, y, "\ue70d", icon(9), T2, "mm")


def new_chat():
    p = Page(); frame(p, 272); nav(p, True); cx = 936; f = serif(42); w = f.getlength("Good evening") / K; p.star(cx - w / 2 - 14, 352, 21); p.t(cx + 22, 352, "Good evening", f, (226, 226, 226), "mm"); B = (cx - 344, 408, cx + 344, 530); composer(p, *B); x = cx - 292
    for s, ic in (("Write", "\ue70f"), ("Learn", "\ue7be"), ("Code", "\ue943"), ("Life stuff", "\ue76e"), ("Claude's choice", "\uea80")): w = sans(15).getlength(s) / K + 50; p.r(x, 550, x + w, 586, 10, None, LINE, 1); p.t(x + 20, 568, ic, icon(14), T2, "mm"); p.t(x + 36, 568, s, sans(15), T2); x += w + 9
    return p, B


PAN = (1106.5, 92, 1588, 948)                                             # the picture: 481.5 x 856 = 9:16


def chat(user, answer, name, before=None, sent=None):
    p = Page(); frame(p, 54); nav(p, False); p.t(78, 34, user[0].upper() + user[1:], sans(16, 600), TX); p.t(78 + sans(16, 600).getlength(user) / K + 18, 35, "\ue70d", icon(9), T2, "mm"); x0, x1 = 236, 912; y = 118
    def bubble(s, y): f = sans(24); w = f.getlength(s) / K; p.r(x1 - w - 44, y, x1, y + 56, 16, DEEP); p.t(x1 - 22, y + 28, s, f, TX, "rm"); return y + 56
    def reply(s, y):
        f = serif(28)
        for ln in s.split("\n"): p.t(x0, y, ln, f, (232, 230, 226)); y += 42
        return y
    if before: y = reply(before, 104) + 6; [p.t(x0 + 8 + 34 * i, y, s, icon(15), T3, "mm") for i, s in enumerate(("\ue8c8", "\ue8e1", "\ue8e0", "\ue72c"))]; y += 44
    y = bubble(user, y) + 54; y = reply(answer, y) + 10; p.r(x0, y, x0 + 420, y + 84, 14, (36, 36, 36), LINE, 1); p.r(x0 + 14, y + 14, x0 + 70, y + 70, 9, DEEP); p.t(x0 + 42, y + 42, "\ue774", icon(24), OR, "mm"); p.t(x0 + 88, y + 31, name, sans(19, 600), TX); p.t(x0 + 88, y + 56, "Artifact", sans(15), T2); y += 116
    [p.t(x0 + 8 + 34 * i, y, s, icon(15), T3, "mm") for i, s in enumerate(("\ue8c8", "\ue8e1", "\ue8e0", "\ue72c"))]; y = bubble(sent, y + 36) - 4 if sent else y; p.star(x0 + 14, y + 52, 15)
    B = (x0 - 20, 796, x1 + 20, 914); composer(p, *B); p.t((x0 + x1) / 2, 934, "Claude is AI and can make mistakes. Please double-check responses.", sans(12.5), T3, "mm")
    a, b, c, e = PAN; p.r(a - 14, 40, 1600, 960, 0, DEEP); p.d.line(((a - 14) * K, 40 * K, (a - 14) * K, 960 * K), fill=LINE, width=2); p.t(a + 4, 66, name, sans(18, 600), TX); [p.t(c - 12 - 36 * i, 66, s, icon(14), T2, "mm") for i, s in enumerate(("\ue8bb", "\ue896", "\ue8c8"))]; p.r(a, b, c, e, 0, (0, 0, 0)); return p, B


def pages(P):
    J = []
    for i, q in enumerate(P):
        c = q.get("chat"); p, B = chat(c["user"], c["answer"], c["name"], c.get("before")) if c else new_chat(); f = sans(26); x, y = B[0] + 24, B[1] + 38; s = q["prompt"]
        for k, t, col in (("blank", "", TX), ("empty", "Reply\u2026" if c else "How can I help you today?", T3), ("typed", s, TX)): im = p.im.copy(); ImageDraw.Draw(im).text((x * K, y * K), t, font=f, fill=col, anchor="lm"); im.save(os.path.join(T, f"ui{i}_{k}.png"))
        out = os.path.join(T, f"ui{i}_sent.png")
        if c and c.get("sent"): p2, _ = chat(c["user"], c["answer"], c["name"], c.get("before"), c["sent"]); ImageDraw.Draw(p2.im).text((x * K, y * K), "Reply\u2026", font=f, fill=T3, anchor="lm"); p2.im.save(out)
        elif os.path.exists(out): os.remove(out)
        J.append(dict(text=s, edges=[(x * K + f.getlength(s[:j])) / W for j in range(len(s) + 1)], row=[1 - (y + 24) * K / H, 1 - (y - 24) * K / H], box=[B[0] * K / W, 1 - B[3] * K / H, B[2] * K / W, 1 - B[1] * K / H], panel=[PAN[0] * K / W, 1 - PAN[3] * K / H, PAN[2] * K / W, 1 - PAN[1] * K / H] if c else [2, 2, 3, 3]))
    json.dump(J, open(os.path.join(T, "ui.json"), "w")); print("pages", len(J))


EXAMPLE = [{"prompt": "make me a world"}, {"prompt": "now make me a galaxy", "chat": {"user": "make me a world", "answer": "Here it is. I used your desk.", "name": "World", "sent": "now make me a galaxy"}}]
if __name__ == "__main__":
    a = sys.argv[1:] or ["?"]
    if a[0] == "keys": legends()
    elif a[0] == "me": sprite()
    elif a[0] == "pages": pages(json.load(open(a[1], encoding="utf8")))
    elif a[0] == "example": legends(); sprite(); pages(EXAMPLE)
    else: sys.exit(__doc__)
