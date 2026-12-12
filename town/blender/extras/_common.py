"""Shared bits for the look extras (files starting with _ are not extras)."""
import math

from __main__ import H_HEAD, R_HEAD, U  # noqa: F401

EYE_Z = 0.054                     # head-local height of the drawn eyes (faces put them at 39 % from the top)
EYE_ANG = math.radians(19.6)      # eyes sit 19.6 degrees left/right of the face centre on the cylinder
