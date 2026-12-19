# clawdlib/render.py — Eevee setup and frame rendering

Import: `from clawdlib import *`

- `render.setup(fps, size=(1080, 1920), exposure=-1.8)`: the project's fixed render settings (Eevee, 8 samples: never another engine or sample count; a better picture comes from the scene's assets, lights and shaders). Eevee with ray-traced screen-space reflections and fast GI (ambient occlusion + bounce) at half resolution, soft shadows (1 ray × 6 steps, 2048 shadow pool), overscan, jittered depth of field; Standard view transform + "Medium High Contrast" look (true colours). Env `EXPO`, `VIEW` for tests; `PREVIEW=1` renders half size (what `tools/build.py --preview` uses).
- `render.render(out, nframes, sel)`: a range (all frames or `a-b`) renders as one animation job (≈ 0.2 s/frame faster, cameras switch on their markers, pixel-identical to frame by frame); a list `f1,f2` (ranges allowed: `5,20-30`) renders frame by frame. `render.run()` (reads `-- <outdir> [frames]`).
- Motion blur + camera cuts: whatever jumps at a cut (a character placed elsewhere in the next shot) is smeared between its two places on the
  frames each side of the cut (a visible "teleport" streak). Key `SC.render.motion_blur_shutter` to 0 on those two frames.
- One Eevee render of a heavy scene (a big castle scene takes ~10 GB of video memory) at a time: two in parallel overflow the video memory and run ~20× slower;
  Vulkan allocation failures (`EXCEPTION_ACCESS_VIOLATION` in `VmaAllocator`) happen when another GPU app (Unity) is open: re-run the
  missing frames.
