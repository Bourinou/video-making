"""Smooth Roblox plastic: every material of the character (clothes, skin, hair, shoes, extras) gets a thin clear coat and a
livelier specular, so the blocks catch the light like moulded plastic. The colours and patterns stay; shared materials are
copied, the head material (faces) is changed in place. Add "ty_plastic" LAST in the look's extras."""
import bpy

_done = {}


def _coat(m, w=0.35, r=0.2):
    if not m or not m.use_nodes:
        return
    b = m.node_tree.nodes.get("Principled BSDF")
    if b is None:
        return
    for k, v in (("Coat Weight", w), ("Coat Roughness", r), ("Specular IOR Level", 0.6)):
        try:
            b.inputs[k].default_value = v
        except Exception:
            pass
    try:
        b.inputs["Roughness"].default_value = min(b.inputs["Roughness"].default_value, 0.5)
    except Exception:
        pass


def _walk(ob):
    yield ob
    for c in ob.children:
        yield from _walk(c)


def _apply(ch):
    for ob in _walk(ch.root):
        if ob.type != "MESH":
            continue
        for slot in ob.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name.endswith("_pl"):
                continue
            if m.name.startswith("head_"):
                _coat(m, 0.25, 0.25); continue
            if m.name not in _done:
                c = m.copy(); c.name = m.name + "_pl"; _coat(c); _done[m.name] = c
            slot.link = "OBJECT"; slot.material = _done[m.name]


def build(ch, look):
    orig = ch.props

    def wrapped(hold):
        orig(hold); _apply(ch)
    ch.props = wrapped
