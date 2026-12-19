"""clawdlib.render: Eevee quality settings (soft shadows, fast GI / AO, screen-space reflections) and the frame render loop."""
import os
from .core import *


SAMPLES = 8      # fixed for every reel, like the engine (Eevee): a better picture comes from the scene (assets, lights, shaders, camera), never from here


def setup(fps=30, size=(1080, 1920), samples=None, exposure=-1.8):
    """Portrait Instagram by default. Standard view transform + exposure -1.8 keeps colours true (Clawd orange); AgX washes them out.
    The engine and the sample count are fixed (Eevee, SAMPLES): the `samples` argument of older scenes and a SAMPLES variable are ignored.
    PREVIEW=1 in the environment: half size (540x960), for a version the user only has to say yes or no to (tools/build.py --preview).
    Env overrides for quick tests: EXPO, VIEW."""
    r = SC.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = size; r.resolution_percentage = 50 if os.environ.get("PREVIEW") else 100
    r.fps = fps; r.film_transparent = False; r.image_settings.file_format = "PNG"
    E = SC.eevee; RT = E.ray_tracing_options
    for o, k, v in ((E, "taa_render_samples", SAMPLES), (E, "shadow_pool_size", "2048"), (E, "use_raytracing", True),
                    (E, "ray_tracing_method", "SCREEN"), (RT, "resolution_scale", "2"), (RT, "screen_trace_quality", 1.0), (RT, "trace_max_roughness", 0.5),
                    (RT, "screen_trace_thickness", 0.2), (RT, "use_denoise", True), (E, "use_fast_gi", True), (E, "fast_gi_method", "GLOBAL_ILLUMINATION"),
                    (E, "fast_gi_resolution", "2"), (E, "fast_gi_ray_count", 4), (E, "fast_gi_step_count", 16), (E, "fast_gi_quality", 1.0), (E, "use_shadows", True),
                    (E, "shadow_ray_count", 1), (E, "shadow_step_count", 6), (E, "use_overscan", True), (E, "overscan_size", 6.0), (E, "use_bokeh_jittered", True)):
        try: setattr(o, k, v)
        except Exception as ex: print("eevee setting skipped", k, ex)
    SC.view_settings.view_transform = os.environ.get("VIEW", "Standard")
    SC.view_settings.exposure = float(os.environ.get("EXPO", exposure))
    for lk in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):   # first look the view transform accepts (Standard: a contrast look)
        try: SC.view_settings.look = lk; break
        except Exception: pass
    print("view:", SC.view_settings.view_transform, "| look:", SC.view_settings.look)


def render(out, nframes, sel=None):
    """Render frames to <out>/NNNN.png. sel: None = all, else comma-separated frames and/or a-b ranges. Cameras switch on their timeline markers."""
    out = os.path.abspath(out); os.makedirs(out, exist_ok=True)       # Blender resolves relative output paths elsewhere
    if os.environ.get("PROBE"):                # tools/check.py: scan for clipping and teleports instead of rendering
        from . import probe; probe.run(out, nframes); return
    if sel:                                    # comma-separated frames and/or a-b ranges, e.g. '5,20-30,40'
        frames = []
        for x in sel.split(","):
            a, _, b = x.partition("-"); frames += list(range(int(a), int(b) + 1)) if b else [int(a)]
    else: frames = list(range(1, nframes + 1))
    MK = sorted(((m.frame, m.camera) for m in SC.timeline_markers if m.camera), key=lambda x: x[0])
    if len(frames) > 1 and frames == list(range(frames[0], frames[-1] + 1)):
        # one animation render for a range: ~0.2 s/frame faster (PNG saving overlaps); markers switch cameras natively
        SC.frame_start, SC.frame_end = frames[0], frames[-1]
        if MK: SC.camera = MK[0][1]                                  # before the first marker: first marker's camera, as below
        SC.render.filepath = os.path.join(out, "####"); bpy.ops.render.render(animation=True)
        print("DONE", len(frames)); return
    for f in frames:
        SC.frame_set(f); SC.camera = [c for fr, c in MK if fr <= f][-1] if any(fr <= f for fr, _ in MK) else MK[0][1]
        SC.render.filepath = os.path.join(out, f"{f:04d}.png"); bpy.ops.render.render(write_still=True)
    print("DONE", len(frames))


def run(out_default=None):
    """Standard entry point for a trend scene: `blender -b -P scene.py -- <outdir> [frames]`; returns (outdir, frames selection)."""
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return (argv[0] if argv else out_default), (argv[1] if len(argv) > 1 else None)
