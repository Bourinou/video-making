"""clawdlib: reusable Clawd 3D kit for trend videos (see CATALOG.md). Import inside Blender only (post.py is the exception)."""
from .core import *
from .clawd import *
from .props import *
from .sets import *
from .packs.xmas import *      # kept in the default namespace: older reels use it through `from clawdlib import *`
from . import render
