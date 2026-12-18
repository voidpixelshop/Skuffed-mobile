"""The Skuffed look: one call that sets render quality, color and a lighting rig, tuned for a GTX 1070 Ti (8 GB).

In Blender's Scripting tab (or blender -b file.blend -P skuffed_look.py -- --mode eevee):

    import skuffed_look as L
    L.apply(mode="eevee")          # every shot: Eevee with ray tracing, ~3-10 s a frame at 1080x1920
    L.apply(mode="cycles")         # hero close-ups only: Cycles on the GPU, ~30-90 s a frame
    L.light_rig(target=bpy.data.objects["Gavin"], mood="day")   # key, fill, rim and bounce, aimed at the target
    L.camera_feel(cam, focus=bpy.data.objects["Gavin"])          # shallow depth of field, 1/50 motion blur

Works on Blender 4.2 and later (Eevee Next). Every setting is checked before it is set, so a version that lacks
one just skips it and prints what it skipped.

Why these choices on a 1070 Ti: it has no RT cores, so Cycles is slow there; Eevee Next's screen-space ray
tracing, virtual shadow maps and volumetrics give most of the look in a few seconds a frame. Cycles is kept for
the 1-3 shots per video where faces fill the frame. 8 GB VRAM: keep textures at 2K, and render Cycles with
persistent data off if it runs out of memory.
"""
import math
import sys

import bpy

SKIPPED = []
MOODS = {  # key colour, key strength (W), fill, rim colour, rim strength, world colour, world strength, fog density
    "day": ((1.0, 0.95, 0.88), 320, 0.3, (0.85, 0.92, 1.0), 380, (0.55, 0.65, 0.85), 0.25, 0.0),
    "golden": ((1.0, 0.72, 0.42), 380, 0.22, (1.0, 0.82, 0.55), 520, (0.30, 0.32, 0.45), 0.12, 0.004),
    "night": ((0.62, 0.72, 1.0), 220, 0.12, (1.0, 0.55, 0.35), 600, (0.02, 0.03, 0.06), 0.08, 0.008),
    "office": ((1.0, 0.97, 0.92), 260, 0.45, (0.9, 0.95, 1.0), 260, (0.6, 0.62, 0.66), 0.3, 0.0),
    "drama": ((1.0, 0.9, 0.8), 480, 0.06, (0.6, 0.8, 1.0), 700, (0.01, 0.01, 0.015), 0.05, 0.01),
}


def _set(obj, name, value):
    if obj is not None and hasattr(obj, name):
        try:
            setattr(obj, name, value)
            return True
        except (TypeError, ValueError, AttributeError):
            pass
    SKIPPED.append(name)
    return False


def apply(mode="eevee", scene=None, fps=30, preview=False):
    """Output, color management and engine settings. preview=True renders fast drafts with the same look."""
    sc = scene or bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, (50 if preview else 100)
    r.fps, r.fps_base = fps, 1
    _set(r, "use_motion_blur", True)
    _set(r, "motion_blur_shutter", 0.5)          # a 180-degree shutter, like a real camera at 1/60
    _set(r, "film_transparent", False)
    _set(r, "use_persistent_data", mode == "cycles")
    # AgX keeps bright lights and skin from clipping; "Punchy" adds the contrast meme content needs
    _set(sc.view_settings, "view_transform", "AgX")
    _set(sc.view_settings, "look", "AgX - Punchy") or _set(sc.view_settings, "look", "Punchy")
    _set(sc.view_settings, "exposure", 0.0)
    _set(sc.view_settings, "gamma", 1.0)
    if mode == "eevee":
        r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in
                                                                    r.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
        e = sc.eevee
        _set(e, "taa_render_samples", 32 if preview else 96)
        _set(e, "use_raytracing", True)
        _set(e, "ray_tracing_method", "SCREEN")
        opts = getattr(e, "ray_tracing_options", None)
        _set(opts, "resolution_scale", "2" if preview else "1")
        _set(opts, "trace_max_roughness", 0.5)
        _set(opts, "use_denoise", True)
        _set(e, "use_fast_gi", True)
        _set(e, "fast_gi_method", "GLOBAL_ILLUMINATION")
        _set(e, "fast_gi_resolution", "2")
        _set(e, "fast_gi_ray_count", 4)
        _set(e, "use_shadows", True)
        _set(e, "shadow_ray_count", 2)
        _set(e, "shadow_step_count", 8)
        _set(e, "shadow_resolution_scale", 1.0)
        _set(e, "use_volumetric_shadows", True)
        _set(e, "volumetric_tile_size", "4")
        _set(e, "volumetric_samples", 64)
        _set(e, "volumetric_ray_depth", 8)
        _set(e, "clamp_surface_indirect", 10.0)
        _set(e, "gi_diffuse_bounces", 3)
        _set(e, "motion_blur_steps", 2)
    else:
        r.engine = "CYCLES"
        c = sc.cycles
        _set(c, "device", "GPU")
        prefs = bpy.context.preferences.addons.get("cycles")
        if prefs:
            cp = prefs.preferences
            for backend in ("OPTIX", "CUDA"):  # OptiX runs on GTX 10-series too (no RT cores, still faster denoise)
                try:
                    cp.compute_device_type = backend
                    cp.get_devices()
                    for d in cp.devices:
                        d.use = d.type != "CPU"
                    break
                except TypeError:
                    continue
        _set(c, "samples", 64 if preview else 192)
        _set(c, "use_adaptive_sampling", True)
        _set(c, "adaptive_threshold", 0.03 if preview else 0.015)
        _set(c, "use_denoising", True)
        _set(c, "denoiser", "OPENIMAGEDENOISE")
        _set(c, "denoising_input_passes", "RGB_ALBEDO_NORMAL")
        _set(c, "max_bounces", 8)
        _set(c, "diffuse_bounces", 3)
        _set(c, "glossy_bounces", 3)
        _set(c, "transmission_bounces", 8)
        _set(c, "volume_bounces", 1)
        _set(c, "sample_clamp_indirect", 8.0)   # kills fireflies
        _set(c, "blur_glossy", 1.0)
        _set(c, "caustics_reflective", False)
        _set(c, "caustics_refractive", False)
        _set(c, "use_light_tree", True)
    _compositor(sc)
    if SKIPPED:
        print("skuffed_look: this Blender has no", ", ".join(sorted(set(SKIPPED))), "- skipped")
    return sc


def _compositor(sc):
    """Soft bloom on highlights and a light vignette: the 'expensive' finish, cheap to render."""
    try:
        sc.use_nodes = True
        tree = sc.node_tree if hasattr(sc, "node_tree") and sc.node_tree else None
    except AttributeError:
        tree = None
    if tree is None:
        SKIPPED.append("compositor bloom (set it up in the Compositor: Glare > Bloom, then Lens Distortion)")
        return
    n = tree.nodes
    rl = next((x for x in n if x.type == "R_LAYERS"), None) or n.new("CompositorNodeRLayers")
    out = next((x for x in n if x.type == "COMPOSITE"), None) or n.new("CompositorNodeComposite")
    glare = n.new("CompositorNodeGlare")
    for name, val in (("glare_type", "BLOOM"), ("quality", "HIGH"), ("threshold", 1.0), ("mix", -0.8), ("size", 7)):
        _set(glare, name, val)
    lens = n.new("CompositorNodeLensdist")
    for inp, val in (("Distortion", -0.01), ("Dispersion", 0.006)):
        if inp in lens.inputs:
            lens.inputs[inp].default_value = val
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], lens.inputs["Image"])
    tree.links.new(lens.outputs["Image"], out.inputs["Image"])


def _area(name, loc, target, energy, color, size):
    ld = bpy.data.lights.get(name) or bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    _set(ld, "use_shadow", True)
    _set(ld, "shadow_soft_size", size / 2)
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, ld)
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    con = ob.constraints.get("aim") or ob.constraints.new("TRACK_TO")
    con.name, con.target, con.track_axis, con.up_axis = "aim", target, "TRACK_NEGATIVE_Z", "UP_Y"
    return ob


def light_rig(target, mood="day", distance=4.0, height=1.7):
    """Three-point lighting plus a floor bounce, aimed at `target` (an object, usually the speaking character).

    Key 45 degrees to the side and above, fill opposite at a fraction of the key, rim behind for the edge light
    that separates characters from the background (the biggest single step up from 'flat 3D'), and a weak warm
    bounce from below so faces never go muddy. Optional fog makes light shafts visible in Eevee.
    """
    key_c, key_w, fill_k, rim_c, rim_w, world_c, world_s, fog = MOODS[mood]
    key_ang = {"day": 40, "office": 35, "golden": 55, "night": 65, "drama": 80}[mood]  # wider = moodier
    t = target.matrix_world.translation
    at = lambda ang, d, z: (t.x + d * math.sin(ang), t.y - d * math.cos(ang), t.z + z)
    rig = [
        _area("SK_key", at(math.radians(-key_ang), distance, height), target, key_w, key_c, 1.5 if key_ang > 60 else 2.0),
        _area("SK_fill", at(math.radians(50), distance * 1.3, height * 0.6), target, key_w * fill_k, (0.9, 0.95, 1.0), 3.0),
        _area("SK_rim", at(math.radians(160), distance * 0.9, height * 1.3), target, rim_w, rim_c, 1.0),
        _area("SK_bounce", at(0, distance * 0.6, -height * 0.4), target, key_w * 0.04 * (1 if key_ang < 60 else 0.3), (1.0, 0.85, 0.7), 2.5),
    ]
    w = bpy.context.scene.world or bpy.data.worlds.new("SK_world")
    bpy.context.scene.world = w
    _set(w, "use_nodes", True)
    bg = w.node_tree.nodes.get("Background") if w.node_tree else None
    if bg:
        bg.inputs[0].default_value = (*world_c, 1)
        bg.inputs[1].default_value = world_s
    if fog:
        vol = w.node_tree.nodes.get("SK_fog") or w.node_tree.nodes.new("ShaderNodeVolumeScatter")
        vol.name = "SK_fog"
        vol.inputs["Density"].default_value = fog
        out = next(x for x in w.node_tree.nodes if x.type == "OUTPUT_WORLD")
        w.node_tree.links.new(vol.outputs[0], out.inputs["Volume"])
    return rig


def camera_feel(cam, focus=None, fstop=2.8, lens=50):
    """Real-camera depth of field focused on the speaker: the cheapest way to look 'cinematic, not game footage'."""
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.aperture_blades = 7
    if focus:
        cam.data.dof.focus_object = focus
    return cam


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    apply(mode=args[args.index("--mode") + 1] if "--mode" in args else "eevee", preview="--preview" in args)
