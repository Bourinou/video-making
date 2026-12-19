# clawdlib/packs/physics.py — real mechanics for a character that jumps, rolls, bounces and glides

Pure Python + numpy (no Blender): `import physics` from a course module, run it alone to check the motion before any render.
Rule: every hop lands on a sung word, and nothing may slide, hover or teleport to get there.

A course is a list of segments, each with `t0`, `t1` and `state(t)` → (position, velocity) of the centre of mass:

- `Flight(p0, v0, t0, t1)`: free flight under gravity `G`. `hop(p0, p1, t0, t1)` → the one Flight that leaves p0 at t0 and reaches p1 at t1
  (the beat gives the time, the arc follows: a short gap is a low hop, never a slow one).
- `Coast(p0, v, t0, t1)`: constant velocity on a support (standing on a kerb, a held pose).
- `Contact(p0, v_in, v_out, t0, Tc)`: a landing and take-off on something that gives (pogo spring, trampoline mat) lasting `Tc`: the vertical
  push is one smooth pulse that only ever pushes up, solved so the body comes back to the touch height with `v_out`. `.depth(t)` (how far the
  spring or mat is pressed: key it on the prop), `.max_depth` (must fit the prop's travel), `.peak_g`.
- `Track(pts, o, d)`: a ground profile [(u, z)...] along the horizontal direction `d` from `o`; `arc(u0, z0, a0, a1, R)` adds a circular
  transition; `.offset(h)` → the path of a centre of mass riding `h` above it. Build the ramp mesh from the same points.
- `Roll(track, s0, v0, t0, t1, k)`: rolling along a track by gravity alone (`k` = share of the slope's pull that speeds it up: 1 for a
  skateboard, less for a ball that also has to spin). `.s(t)`, `.speed(t)`, `.state(t)`, `.time_at_s(s)`.
- `Glide(p0, heading, speed, ratio, bank, t0, t1)`: a steady glide (sink = speed / ratio) that turns only by banking (`bank(t)` in radians).

Checks (lists of strings, empty = fine):
- `check(segs, cuts, impacts)`: gaps in time, position jumps, velocity jumps not listed in `impacts` (a wheel hitting the ground, a jump),
  flights that do not obey gravity, contacts that pull down or exceed 12 g, rolls that gain energy. `cuts` = camera cuts where the place changes.
- `check_frames(pos, air, fps, cuts)`: the same proof on what the scene will show: positions sampled at the frame rate, second differences in
  the air must equal gravity, no frame-to-frame speed above `vmax`.

To place a landing on a beat: fix the times first, then solve the layout (distances, ramp radius, track length) so the motion fits; if a
jump has too little time, move the things, never the physics.
