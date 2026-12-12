"""Me as the lava town's bus: the usual clawd prop (every clawd option works) whose root gets a name, so riders can sit on it
(look "ride": <name> with the lw_ride extra). spec: name (required), plus the clawd fields (at, rot, scale, to/start/end, eyes...)."""
import __main__


def build(spec):
    root = __main__.EXT_PROPS["clawd"](spec)
    root.name = spec["name"]; root["base_scale"] = spec.get("scale", 1.0)   # riders read it (the root may be hidden = scale 0 now)
    return root
