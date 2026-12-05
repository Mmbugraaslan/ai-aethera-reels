"""
PRO_REAL — Blender procedural photoreal toolkit.

Works with Blender 4.2 LTS → 5.x, either inside Blender
(`blender -b -P run_pipeline.py -- ...`) or with the `bpy` pip module.

Core idea: a scene is built in 8 cumulative LAYERS (stages). Every helper here
takes the current `stage` so the SAME geometry can be rendered at any layer:

    0 naive        flat toy colours (the "before" shot)
    1 model        real shapes, clay material, neutral daylight
    2 base colour  one flat albedo per surface
    3 texture      dirt, cracks, stains, bricks, bump
    4 shading      roughness / metal / wetness / puddles
    5 lighting     night: practical lights (lamp, windows) + dark sky
    6 fog          volumetric atmosphere so light becomes visible
    7 rain         streaks, splashes, puddle ripples
    8 post         glow, contrast, grade, grain (finish.py, no re-render)
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

BV = bpy.app.version

STAGE_NAMES = {
    0: "naive", 1: "model", 2: "base_colour", 3: "texture", 4: "shading",
    5: "lighting", 6: "fog", 7: "rain", 8: "post",
}

# --------------------------------------------------------------------------
# colour helpers
# --------------------------------------------------------------------------

def srgb_to_lin(c):
    """sRGB 0-1 float (or tuple) -> linear."""
    if isinstance(c, (tuple, list)):
        return tuple(srgb_to_lin(x) for x in c)
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, a=1.0):
    """'#aa3322' -> linear RGBA tuple (what Blender sockets expect)."""
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (*srgb_to_lin((r, g, b)), a)


def kelvin_rgb(k):
    """Colour temperature -> linear RGB (Tanner Helland fit). 2700K = tungsten."""
    t = k / 100.0
    if t <= 66:
        r = 255
        g = 99.4708025861 * math.log(t) - 161.1195681661
        b = 0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307
    else:
        r = 329.698727446 * ((t - 60) ** -0.1332047592)
        g = 288.1221695283 * ((t - 60) ** -0.0755148492)
        b = 255
    rgb = [max(0, min(255, v)) / 255.0 for v in (r, g, b)]
    return srgb_to_lin(tuple(rgb))


def jitter(col, amount, rng):
    """Small random variation of a linear RGBA colour (avoids CG uniformity)."""
    f = 1.0 + rng.uniform(-amount, amount)
    return (col[0] * f, col[1] * f, col[2] * f, col[3] if len(col) > 3 else 1.0)


# --------------------------------------------------------------------------
# scene / render setup
# --------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


def _set_first(obj, attr, candidates):
    for c in candidates:
        try:
            setattr(obj, attr, c)
            return c
        except (TypeError, ValueError):
            continue
    return None


def enable_gpu(prefer=("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI")):
    """Try to switch Cycles to the GPU. Returns backend name or None (CPU)."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return None
    for backend in prefer:
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        try:
            prefs.refresh_devices()
        except AttributeError:
            prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == backend
            bpy.context.scene.cycles.device = "GPU"
            return backend
    return None


def setup_render(scene, res=(1080, 1920), samples=128, engine="cycles",
                 device="CPU", denoise=True, exposure=0.0, look="base",
                 threads=0, preview=False):
    r = scene.render
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "16"
    r.image_settings.color_mode = "RGB"
    r.film_transparent = False
    if threads:
        r.threads_mode = "FIXED"
        r.threads = threads

    if engine == "eevee":
        _set_first(r, "engine", ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"])
        ee = scene.eevee
        for attr, val in (("taa_render_samples", samples),
                          ("use_shadows", True),
                          ("use_raytracing", True),
                          ("volumetric_tile_size", "4"),
                          ("volumetric_samples", 96),
                          ("use_volumetric_shadows", True),
                          ("use_gtao", True)):
            try:
                setattr(ee, attr, val)
            except (AttributeError, TypeError, ValueError):
                pass
    else:
        r.engine = "CYCLES"
        cy = scene.cycles
        if device == "GPU":
            if not enable_gpu():
                print("[PRO_REAL] GPU not found -> CPU")
                cy.device = "CPU"
        else:
            cy.device = "CPU"
        cy.samples = samples
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.02 if preview else 0.01
        cy.use_denoising = denoise
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
        except TypeError:
            pass
        for attr, val in (("denoising_input_passes", "RGB_ALBEDO_NORMAL"),
                          ("denoising_prefilter", "ACCURATE")):
            try:
                setattr(cy, attr, val)
            except (AttributeError, TypeError):
                pass
        cy.max_bounces = 6 if preview else 8
        cy.diffuse_bounces = 3
        cy.glossy_bounces = 3
        cy.transmission_bounces = 4
        cy.volume_bounces = 0 if preview else 1
        cy.transparent_max_bounces = 8
        cy.caustics_reflective = False
        cy.caustics_refractive = False
        cy.blur_glossy = 1.0
        cy.sample_clamp_indirect = 8.0
        cy.volume_step_rate = 3.0 if preview else 1.5
        cy.volume_max_steps = 256
        cy.light_sampling_threshold = 0.01

    vs = scene.view_settings
    _set_first(vs, "view_transform", ["AgX", "Filmic", "Standard"])
    looks = {
        "base": ["AgX - Base Contrast", "Medium Contrast", "None"],
        "punchy": ["AgX - Punchy", "AgX - High Contrast", "High Contrast", "None"],
        "none": ["None"],
    }[look]
    _set_first(vs, "look", looks)
    vs.exposure = exposure
    vs.gamma = 1.0


def add_camera(location, look_at=None, rotation_deg=None, lens=24.0,
               sensor=36.0, dof_target=None, fstop=4.0, name="Camera"):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.sensor_width = sensor
    cam_data.sensor_fit = "AUTO"
    cam_data.clip_start = 0.05
    cam_data.clip_end = 400
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    if look_at is not None:
        d = Vector(look_at) - Vector(location)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    elif rotation_deg is not None:
        cam.rotation_euler = Euler([math.radians(a) for a in rotation_deg])
    if dof_target is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (Vector(dof_target) - Vector(location)).length
        cam_data.dof.aperture_fstop = fstop
    bpy.context.scene.camera = cam
    return cam


# --------------------------------------------------------------------------
# collections
# --------------------------------------------------------------------------

def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def link(obj, col=None):
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj


# --------------------------------------------------------------------------
# node-building helper
# --------------------------------------------------------------------------

def sock(coll, ident):
    """Socket by identifier (ShaderNodeMix has several sockets named 'A')."""
    for so in coll:
        if so.identifier == ident:
            return so
    return coll[ident]


class NB:
    """Tiny DSL around a node tree. Arguments may be numbers, tuples or sockets."""

    def __init__(self, tree, clear=True):
        self.t = tree
        self.n = tree.nodes
        self.l = tree.links
        if clear:
            for nd in list(self.n):
                self.n.remove(nd)
        self._x = 0

    def new(self, typ, **props):
        nd = self.n.new(typ)
        nd.location = (self._x, 0)
        self._x += 40
        for k, v in props.items():
            setattr(nd, k, v)
        return nd

    def _feed(self, inp, val):
        if val is None:
            return
        if isinstance(val, bpy.types.NodeSocket):
            self.l.new(val, inp)
        else:
            try:
                inp.default_value = val
            except (TypeError, ValueError):
                if isinstance(val, (int, float)):
                    inp.default_value = (val, val, val, 1.0)[:len(inp.default_value)]
                else:
                    raise

    def set(self, node, key, val):
        self._feed(node.inputs[key], val)

    # ---- sources -------------------------------------------------------
    def value(self, v):
        nd = self.new("ShaderNodeValue")
        nd.outputs[0].default_value = v
        return nd.outputs[0]

    def rgb(self, c):
        nd = self.new("ShaderNodeRGB")
        nd.outputs[0].default_value = c if len(c) == 4 else (*c, 1.0)
        return nd.outputs[0]

    def position(self):
        return self.new("ShaderNodeNewGeometry").outputs["Position"]

    def geometry(self):
        return self.new("ShaderNodeNewGeometry")

    def texcoord(self):
        return self.new("ShaderNodeTexCoord")

    def object_info(self):
        return self.new("ShaderNodeObjectInfo")

    def planar(self, axes="XZ", scale=(1, 1, 1), offset=(0, 0, 0)):
        """World position remapped so 2D textures (brick, wave) sit on a plane."""
        sep = self.new("ShaderNodeSeparateXYZ")
        self.l.new(self.position(), sep.inputs[0])
        comb = self.new("ShaderNodeCombineXYZ")
        names = {"X": 0, "Y": 1, "Z": 2}
        a, b = axes[0], axes[1]
        third = ({"X", "Y", "Z"} - {a, b}).pop()
        for i, ax in enumerate((a, b, third)):
            m = self.math("MULTIPLY", sep.outputs[names[ax]], scale[i])
            m = self.math("ADD", m, offset[i])
            self.l.new(m, comb.inputs[i])
        return comb.outputs[0]

    def scaled_pos(self, scale=(1, 1, 1)):
        vm = self.new("ShaderNodeVectorMath", operation="MULTIPLY")
        self.l.new(self.position(), vm.inputs[0])
        vm.inputs[1].default_value = scale
        return vm.outputs[0]

    # ---- textures -------------------------------------------------------
    def noise(self, vector=None, scale=5.0, detail=4.0, roughness=0.55,
              distortion=0.0, dims="3D", w=0.0):
        nd = self.new("ShaderNodeTexNoise")
        try:
            nd.noise_dimensions = dims
        except (AttributeError, TypeError):
            pass
        self._feed(nd.inputs["Vector"], vector)
        nd.inputs["Scale"].default_value = scale
        nd.inputs["Detail"].default_value = detail
        nd.inputs["Roughness"].default_value = roughness
        nd.inputs["Distortion"].default_value = distortion
        if dims == "4D" and "W" in nd.inputs:
            nd.inputs["W"].default_value = w
        return nd

    def voronoi(self, vector=None, scale=5.0, feature="F1", metric="EUCLIDEAN",
                randomness=1.0):
        nd = self.new("ShaderNodeTexVoronoi")
        nd.feature = feature
        nd.distance = metric
        self._feed(nd.inputs["Vector"], vector)
        nd.inputs["Scale"].default_value = scale
        nd.inputs["Randomness"].default_value = randomness
        return nd

    def brick(self, vector, c1, c2, mortar, scale=1.0, mortar_size=0.012,
              brick_w=0.23, row_h=0.075, offset=0.5, bias=0.0, smooth=0.1):
        nd = self.new("ShaderNodeTexBrick")
        nd.offset = offset
        nd.offset_frequency = 2
        self._feed(nd.inputs["Vector"], vector)
        self._feed(nd.inputs["Color1"], c1)
        self._feed(nd.inputs["Color2"], c2)
        self._feed(nd.inputs["Mortar"], mortar)
        nd.inputs["Scale"].default_value = scale
        nd.inputs["Mortar Size"].default_value = mortar_size
        nd.inputs["Mortar Smooth"].default_value = smooth
        nd.inputs["Bias"].default_value = bias
        nd.inputs["Brick Width"].default_value = brick_w
        nd.inputs["Row Height"].default_value = row_h
        return nd

    def wave(self, vector=None, scale=3.0, distortion=4.0, detail=3.0,
             wave_type="RINGS", direction="Z"):
        nd = self.new("ShaderNodeTexWave")
        nd.wave_type = wave_type
        try:
            if wave_type == "RINGS":
                nd.rings_direction = direction
            else:
                nd.bands_direction = direction
        except (AttributeError, TypeError):
            pass
        self._feed(nd.inputs["Vector"], vector)
        nd.inputs["Scale"].default_value = scale
        nd.inputs["Distortion"].default_value = distortion
        nd.inputs["Detail"].default_value = detail
        return nd

    # ---- math -----------------------------------------------------------
    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.new("ShaderNodeMath", operation=op)
        nd.use_clamp = clamp
        self._feed(nd.inputs[0], a)
        if b is not None:
            self._feed(nd.inputs[1], b)
        if c is not None:
            self._feed(nd.inputs[2], c)
        return nd.outputs[0]

    def map_range(self, v, fmin, fmax, tmin=0.0, tmax=1.0, interp="LINEAR",
                  clamp=True):
        nd = self.new("ShaderNodeMapRange", interpolation_type=interp)
        nd.clamp = clamp
        self._feed(nd.inputs["Value"], v)
        nd.inputs["From Min"].default_value = fmin
        nd.inputs["From Max"].default_value = fmax
        nd.inputs["To Min"].default_value = tmin
        nd.inputs["To Max"].default_value = tmax
        return nd.outputs["Result"]

    def ramp(self, fac, stops, interp="LINEAR"):
        """stops: [(pos, rgba), ...]"""
        nd = self.new("ShaderNodeValToRGB")
        cr = nd.color_ramp
        cr.interpolation = interp
        while len(cr.elements) > len(stops):
            cr.elements.remove(cr.elements[-1])
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for el, (pos, col) in zip(cr.elements, stops):
            el.position = pos
            el.color = col if len(col) == 4 else (*col, 1.0)
        self._feed(nd.inputs["Fac"], fac)
        return nd.outputs["Color"]

    def mix(self, fac, a, b, blend="MIX", clamp=False):
        nd = self.new("ShaderNodeMix")
        nd.data_type = "RGBA"
        nd.blend_type = blend
        nd.clamp_result = clamp
        self._feed(sock(nd.inputs, "Factor_Float"), fac)
        self._feed(sock(nd.inputs, "A_Color"), a)
        self._feed(sock(nd.inputs, "B_Color"), b)
        return sock(nd.outputs, "Result_Color")

    def mixf(self, fac, a, b):
        nd = self.new("ShaderNodeMix")
        nd.data_type = "FLOAT"
        self._feed(sock(nd.inputs, "Factor_Float"), fac)
        self._feed(sock(nd.inputs, "A_Float"), a)
        self._feed(sock(nd.inputs, "B_Float"), b)
        return sock(nd.outputs, "Result_Float")

    def hsv(self, color, h=0.5, s=1.0, v=1.0, fac=1.0):
        nd = self.new("ShaderNodeHueSaturation")
        self._feed(nd.inputs["Hue"], h)
        self._feed(nd.inputs["Saturation"], s)
        self._feed(nd.inputs["Value"], v)
        self._feed(nd.inputs["Fac"], fac)
        self._feed(nd.inputs["Color"], color)
        return nd.outputs["Color"]

    def bump(self, height, strength=0.3, distance=0.02, normal=None, invert=False):
        nd = self.new("ShaderNodeBump")
        nd.invert = invert
        self._feed(nd.inputs["Height"], height)
        self._feed(nd.inputs["Strength"], strength)
        self._feed(nd.inputs["Distance"], distance)
        if normal is not None:
            self._feed(nd.inputs["Normal"], normal)
        return nd.outputs["Normal"]

    # ---- shaders --------------------------------------------------------
    def principled(self, color=(0.6, 0.6, 0.6, 1), rough=0.6, metal=0.0,
                   normal=None, spec=0.5, emission=None, emission_strength=0.0,
                   alpha=1.0, transmission=0.0, ior=1.45, coat=0.0,
                   coat_rough=0.05):
        p = self.new("ShaderNodeBsdfPrincipled")
        self._feed(p.inputs["Base Color"], color)
        self._feed(p.inputs["Roughness"], rough)
        self._feed(p.inputs["Metallic"], metal)
        self._feed(p.inputs["Specular IOR Level"], spec)
        self._feed(p.inputs["Alpha"], alpha)
        self._feed(p.inputs["Transmission Weight"], transmission)
        self._feed(p.inputs["IOR"], ior)
        self._feed(p.inputs["Coat Weight"], coat)
        self._feed(p.inputs["Coat Roughness"], coat_rough)
        if normal is not None:
            self._feed(p.inputs["Normal"], normal)
        if emission is not None:
            self._feed(p.inputs["Emission Color"], emission)
            self._feed(p.inputs["Emission Strength"], emission_strength)
        return p.outputs[0]

    def emission(self, color, strength):
        e = self.new("ShaderNodeEmission")
        self._feed(e.inputs["Color"], color)
        self._feed(e.inputs["Strength"], strength)
        return e.outputs[0]

    def mix_shader(self, fac, a, b):
        m = self.new("ShaderNodeMixShader")
        self._feed(m.inputs[0], fac)
        self.l.new(a, m.inputs[1])
        self.l.new(b, m.inputs[2])
        return m.outputs[0]

    def output(self, surface=None, volume=None, displacement=None):
        o = self.new("ShaderNodeOutputMaterial")
        try:
            o.target = "ALL"
        except (AttributeError, TypeError):
            pass
        if surface is not None:
            self.l.new(surface, o.inputs["Surface"])
        if volume is not None:
            self.l.new(volume, o.inputs["Volume"])
        if displacement is not None:
            self.l.new(displacement, o.inputs["Displacement"])
        return o


def new_material(name):
    mat = bpy.data.materials.new(name)
    if BV < (5, 0, 0):
        mat.use_nodes = True
    elif mat.node_tree is None:  # pragma: no cover - safety for odd builds
        mat.use_nodes = True
    return mat, NB(mat.node_tree)


# --------------------------------------------------------------------------
# THE LAYERED MATERIAL SYSTEM
# --------------------------------------------------------------------------
#
# A material is described once by a spec dict and realised per stage:
#
#   spec = dict(
#       name="brick_left", kind="brick",          # texture recipe (stage 3+)
#       color=hex_lin("#7a3b2a"),                  # stage 2 albedo
#       toy=hex_lin("#ff5a36"),                    # stage 0 flat colour
#       rough=0.85, metal=0.0,                     # stage 4 values
#       wet=0.4,                                   # 0..1 wetness (stage 4+)
#       axes="YZ",                                 # plane for 2D patterns
#       emission=(rgba, strength), emit_from=5,    # practical lights
#       puddles=True,                              # ground only
#   )
#
# Stage rules:  1 -> clay | 2 -> flat colour | 3 -> + texture/bump
#               4 -> + per-material roughness/metal/wetness/puddles
#               5 -> + emission | 7 -> + rain ripples on puddles

CLAY = (0.42, 0.42, 0.42, 1.0)
FLAT_ROUGH = 0.65


def make_material(spec, stage):
    name = f"{spec['name']}__s{stage}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat, nb = new_material(name)
    kind = spec.get("kind", "plain")

    # ---- stage 0: toy look, flat unlit colours ---------------------------
    if stage == 0:
        col = spec.get("toy", spec.get("color", CLAY))
        if kind == "ground":
            chk = nb.new("ShaderNodeTexChecker")
            nb.l.new(nb.planar("XY", (1, 1, 1)), chk.inputs["Vector"])
            chk.inputs["Scale"].default_value = 0.6
            chk.inputs["Color1"].default_value = hex_lin("#9aa3ad")
            chk.inputs["Color2"].default_value = hex_lin("#7b848e")
            col = chk.outputs["Color"]
        if kind == "rain":
            col = hex_lin("#e8f4ff")
        nb.output(surface=nb.emission(col, 1.0))
        return mat

    # ---- stage 1: clay ---------------------------------------------------
    if stage == 1:
        normal = None
        color = CLAY
        if kind == "ground":   # viewport-style grid on the floor
            grid = nb.brick(nb.planar("XY"), (0.36, 0.37, 0.38, 1), (0.36, 0.37, 0.38, 1),
                            (0.20, 0.42, 0.42, 1), mortar_size=0.015,
                            brick_w=1.0, row_h=1.0, offset=0.0, smooth=0.0)
            color = grid.outputs["Color"]
        if kind in ("glass", "emissive", "bulb"):
            color = (0.30, 0.30, 0.30, 1)
        if kind == "rain":
            nb.output(surface=nb.principled((0.8, 0.8, 0.8, 1), rough=0.3, alpha=0.5))
            return mat
        nb.output(surface=nb.principled(color, rough=0.8, normal=normal))
        return mat

    base = spec.get("color", CLAY)

    # ---- stage 2: one flat colour each -----------------------------------
    if stage == 2:
        if kind == "rain":
            nb.output(surface=nb.principled((0.85, 0.9, 0.95, 1), rough=0.2, alpha=0.4))
            return mat
        nb.output(surface=nb.principled(base, rough=FLAT_ROUGH))
        return mat

    # ---- stage 3+: textures ----------------------------------------------
    recipe = TEXTURE_RECIPES.get(kind, tex_plain)
    color, height, rough_map, extra = recipe(nb, spec, stage)

    rough = FLAT_ROUGH
    metal = 0.0
    spec_lvl = 0.5
    normal = None
    bump_strength = spec.get("bump", 0.35)
    coat = 0.0
    transmission = spec.get("transmission", 0.0) if stage >= 4 else 0.0
    alpha = spec.get("alpha", 1.0)

    if stage >= 4:
        rough = rough_map if rough_map is not None else spec.get("rough", 0.6)
        metal = spec.get("metal", 0.0)
        wet = spec.get("wet", 0.0)
        if wet > 0:
            color, rough, bump_strength, coat = apply_wetness(
                nb, spec, color, rough, bump_strength, wet, stage)

    if height is not None:
        normal = nb.bump(height, strength=bump_strength,
                         distance=spec.get("bump_dist", 0.02))

    emission = None
    emission_strength = 0.0
    if stage >= spec.get("emit_from", 5) and spec.get("emission"):
        ecol, estr = spec["emission"]
        emission = extra.get("emission_color", ecol) if extra else ecol
        emission_strength = extra.get("emission_strength", estr) if extra else estr

    surf = nb.principled(color, rough=rough, metal=metal, normal=normal,
                         spec=spec_lvl, emission=emission,
                         emission_strength=emission_strength, alpha=alpha,
                         transmission=transmission, ior=spec.get("ior", 1.45),
                         coat=coat, coat_rough=0.03)
    nb.output(surface=surf)
    if alpha < 1.0:
        try:
            mat.surface_render_method = "BLENDED"
        except AttributeError:
            mat.blend_method = "BLEND"
    return mat


# ---- texture recipes: return (color, height, roughness_map, extra) -------

def _grime(nb, color, scale=1.5, amount=0.45, vertical=False, dark=0.45):
    vec = nb.scaled_pos((1, 1, 0.12) if vertical else (1, 1, 1))
    n = nb.noise(vec, scale=scale, detail=8, roughness=0.62)
    m = nb.map_range(n.outputs["Fac"], 0.45, 0.75, 0.0, amount)
    dirt = nb.mix(1.0, color, (dark, dark * 0.95, dark * 0.9, 1), "MULTIPLY")
    return nb.mix(m, color, dirt), n.outputs["Fac"]


def _ground_rise(nb, color, height=1.4, dark=0.55):
    """Darker, dirtier band near the floor — splash-back / rising damp."""
    z = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(nb.position(), z.inputs[0])
    n = nb.noise(scale=3.0, detail=6)
    zz = nb.math("ADD", z.outputs["Z"], nb.math("MULTIPLY", n.outputs["Fac"], 0.6))
    m = nb.map_range(zz, height, 0.2, 0.0, 1.0, "SMOOTHSTEP")
    dirt = nb.mix(1.0, color, (dark, dark, dark * 0.95, 1), "MULTIPLY")
    return nb.mix(m, color, dirt)


def tex_plain(nb, spec, stage):
    base = spec.get("color", CLAY)
    col, fac = _grime(nb, base, scale=spec.get("grime_scale", 2.0),
                      amount=spec.get("grime", 0.25))
    h = nb.math("MULTIPLY", nb.noise(scale=40, detail=4).outputs["Fac"], 0.3)
    return col, h, None, None


def tex_brick(nb, spec, stage):
    base = spec.get("color")
    vec = nb.planar(spec.get("axes", "YZ"))
    # per-brick colour variation: two colours + noise hue shifts
    c1 = jitter(base, 0.18, random.Random(1))
    c2 = jitter(base, 0.30, random.Random(7))
    c2 = (c2[0] * 0.85, c2[1] * 0.8, c2[2] * 0.8, 1)
    var = nb.noise(scale=1.3, detail=2)
    c1s = nb.mix(var.outputs["Fac"], c1, (c1[0] * 1.25, c1[1] * 1.1, c1[2], 1))
    mortar = spec.get("mortar", hex_lin("#8b857b"))
    br = nb.brick(vec, c1s, c2, mortar, mortar_size=0.011, brick_w=0.225,
                  row_h=0.077, bias=0.0, smooth=0.15)
    # per-brick random tint via a voronoi keyed to the brick grid
    cell = nb.voronoi(nb.scaled_pos((4.4, 4.4, 13.0)), scale=1.0, randomness=0.9)
    col = nb.mix(nb.math("MULTIPLY", cell.outputs["Distance"], 0.35), br.outputs["Color"],
                 (0.12, 0.07, 0.05, 1), "MULTIPLY")
    col = nb.mix(0.35, br.outputs["Color"], col)
    col, gf = _grime(nb, col, scale=1.2, amount=0.55, vertical=True, dark=0.35)
    col = _ground_rise(nb, col, 1.6, 0.5)
    # soot streaks under ledges/windows
    streak = nb.noise(nb.scaled_pos((6, 6, 0.25)), scale=1.8, detail=3)
    sm = nb.map_range(streak.outputs["Fac"], 0.55, 0.75, 0, 0.35)
    col = nb.mix(sm, col, (0.05, 0.045, 0.04, 1))
    # height: mortar recessed + chipped faces
    mortar_mask = br.outputs["Fac"]
    chip = nb.noise(scale=18, detail=6, roughness=0.7).outputs["Fac"]
    h = nb.math("SUBTRACT", nb.math("MULTIPLY", chip, 0.25),
                nb.math("MULTIPLY", mortar_mask, 0.9))
    rough = nb.map_range(chip, 0.3, 0.7, 0.78, 0.95)
    return col, h, rough, None


def tex_ground(nb, spec, stage):
    base = spec.get("color")
    pos = nb.position()
    # aggregate speckle
    fine = nb.noise(scale=70, detail=6, roughness=0.75)
    col = nb.mix(nb.map_range(fine.outputs["Fac"], 0.35, 0.65, 0, 0.35),
                 base, (base[0] * 1.6, base[1] * 1.6, base[2] * 1.6, 1))
    # large stains / patches of repaired asphalt
    big = nb.noise(scale=0.35, detail=5, roughness=0.6)
    col = nb.mix(nb.map_range(big.outputs["Fac"], 0.42, 0.62, 0, 0.6), col,
                 (base[0] * 0.55, base[1] * 0.55, base[2] * 0.55, 1))
    # oil stains
    oil = nb.noise(scale=1.6, detail=3, distortion=0.8)
    col = nb.mix(nb.map_range(oil.outputs["Fac"], 0.66, 0.74, 0, 0.55), col,
                 (0.02, 0.02, 0.022, 1))
    # cracks: voronoi distance-to-edge, distorted
    warp = nb.noise(scale=1.2, detail=4)
    wv = nb.new("ShaderNodeVectorMath", operation="ADD")
    nb.l.new(pos, wv.inputs[0])
    nb.l.new(warp.outputs["Color"], wv.inputs[1])
    cr = nb.voronoi(wv.outputs[0], scale=0.9, feature="DISTANCE_TO_EDGE")
    crack = nb.map_range(cr.outputs["Distance"], 0.0, 0.018, 1.0, 0.0)
    crack_mask = nb.noise(scale=0.6, detail=2).outputs["Fac"]
    crack = nb.math("MULTIPLY", crack, nb.map_range(crack_mask, 0.45, 0.6, 0, 1))
    col = nb.mix(crack, col, (0.012, 0.012, 0.012, 1))
    # damp edges along the walls
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(pos, sep.inputs[0])
    edge = nb.map_range(nb.math("ABSOLUTE", sep.outputs["X"]),
                        spec.get("edge_from", 1.6), spec.get("edge_to", 2.5), 0, 0.5)
    col = nb.mix(edge, col, (base[0] * 0.5, base[1] * 0.5, base[2] * 0.48, 1))
    h = nb.math("SUBTRACT",
                nb.math("MULTIPLY", fine.outputs["Fac"], 0.35),
                nb.math("MULTIPLY", crack, 0.8))
    h = nb.math("ADD", h, nb.math("MULTIPLY", big.outputs["Fac"], 0.4))
    rough = nb.map_range(fine.outputs["Fac"], 0.3, 0.7, 0.8, 0.95)
    return col, h, rough, {"puddle_noise": big}


def tex_metal(nb, spec, stage):
    base = spec.get("color")
    n = nb.noise(scale=spec.get("rust_scale", 3.0), detail=8, roughness=0.65)
    rust = nb.map_range(n.outputs["Fac"], 0.5, 0.72, 0, spec.get("rust", 0.6))
    rust_col = nb.ramp(nb.noise(scale=20, detail=4).outputs["Fac"],
                       [(0.3, hex_lin("#3d1d0e")), (0.7, hex_lin("#7a3a15"))])
    col = nb.mix(rust, base, rust_col)
    col, gf = _grime(nb, col, scale=4.0, amount=0.35, dark=0.4)
    h = nb.math("MULTIPLY", rust, 0.5)
    r0 = spec.get("rough", 0.45)
    rough = nb.mixf(rust, r0, 0.9)
    return col, h, rough, {"rust": rust}


def tex_plastic_bag(nb, spec, stage):
    base = spec.get("color")
    wr = nb.noise(scale=6, detail=6, roughness=0.6, distortion=1.5)
    col = nb.mix(nb.math("MULTIPLY", wr.outputs["Fac"], 0.3), base,
                 (base[0] * 2.5 + 0.02, base[1] * 2.5 + 0.02, base[2] * 2.5 + 0.02, 1))
    h = wr.outputs["Fac"]
    rough = nb.map_range(wr.outputs["Fac"], 0.3, 0.7, 0.15, 0.4)
    return col, h, rough, None


def tex_wood(nb, spec, stage):
    base = spec.get("color")
    w = nb.wave(nb.scaled_pos((1, 1, 1)), scale=2.5, distortion=6, detail=4,
                wave_type="BANDS", direction="X")
    col = nb.mix(nb.math("MULTIPLY", w.outputs["Fac"], 0.45), base,
                 (base[0] * 0.5, base[1] * 0.45, base[2] * 0.4, 1))
    col, gf = _grime(nb, col, scale=3.0, amount=0.5, dark=0.35)
    h = nb.math("MULTIPLY", w.outputs["Fac"], 0.4)
    rough = nb.map_range(gf, 0.3, 0.7, 0.75, 0.95)
    return col, h, rough, None


def tex_cardboard(nb, spec, stage):
    base = spec.get("color")
    n = nb.noise(scale=12, detail=5)
    col = nb.mix(nb.math("MULTIPLY", n.outputs["Fac"], 0.3), base,
                 (base[0] * 0.6, base[1] * 0.55, base[2] * 0.5, 1))
    col, gf = _grime(nb, col, scale=2.0, amount=0.6, dark=0.3)  # soggy stains
    h = nb.math("MULTIPLY", n.outputs["Fac"], 0.2)
    return col, h, nb.map_range(gf, 0.3, 0.7, 0.85, 0.95), None


def tex_paint(nb, spec, stage):
    base = spec.get("color")
    col, gf = _grime(nb, base, scale=2.5, amount=0.65, vertical=True, dark=0.3)
    chips = nb.noise(scale=14, detail=6, roughness=0.7)
    chipm = nb.map_range(chips.outputs["Fac"], 0.62, 0.66, 0, 1)
    col = nb.mix(chipm, col, spec.get("under", hex_lin("#5a5550")))
    h = nb.math("MULTIPLY", chipm, -0.4)
    return col, h, nb.mixf(chipm, spec.get("rough", 0.55), 0.85), None


def tex_glass(nb, spec, stage):
    """Window glass. At night (stage>=5) selected windows glow from inside."""
    base = spec.get("color", hex_lin("#2b3340"))
    n = nb.noise(scale=4.0, detail=3)
    col = nb.mix(nb.math("MULTIPLY", n.outputs["Fac"], 0.3), base,
                 (base[0] * 1.6, base[1] * 1.6, base[2] * 1.6, 1))
    # dirty glass smudges
    rough = nb.map_range(nb.noise(scale=6, detail=6).outputs["Fac"], 0.4, 0.7, 0.03, 0.25)
    extra = {}
    if spec.get("emission"):
        ecol, estr = spec["emission"]
        # fake interior: curtains / uneven light via noise + vertical gradient
        sep = nb.new("ShaderNodeSeparateXYZ")
        nb.l.new(nb.position(), sep.inputs[0])
        inter = nb.noise(scale=1.5, detail=3)
        grad = nb.map_range(inter.outputs["Fac"], 0.3, 0.7, 0.5, 1.15)
        extra["emission_color"] = nb.mix(1.0, ecol, nb.math("MULTIPLY", grad, 1.0), "MULTIPLY")
        extra["emission_strength"] = estr
        if stage < spec.get("emit_from", 5) and spec.get("day_curtain"):
            col = nb.mix(0.55, col, spec["day_curtain"])
    return col, None, rough, extra


def tex_emissive(nb, spec, stage):
    base = spec.get("color", (0.9, 0.9, 0.9, 1))
    return base, None, spec.get("rough", 0.3), None


def tex_leaf(nb, spec, stage):
    g = nb.geometry()
    rnd = g.outputs["Random Per Island"]
    col = nb.ramp(rnd, [(0.0, hex_lin("#5a2a0c")), (0.45, hex_lin("#9b4a12")),
                        (0.8, hex_lin("#c27a1c")), (1.0, hex_lin("#4a3a1a"))])
    return col, None, 0.6, None


def tex_rain(nb, spec, stage):
    return spec.get("color", (0.85, 0.9, 1.0, 1)), None, spec.get("rough", 0.15), None


TEXTURE_RECIPES = {
    "plain": tex_plain, "brick": tex_brick, "ground": tex_ground,
    "metal": tex_metal, "plastic_bag": tex_plastic_bag, "wood": tex_wood,
    "cardboard": tex_cardboard, "paint": tex_paint, "glass": tex_glass,
    "emissive": tex_emissive, "bulb": tex_emissive, "leaf": tex_leaf,
    "rain": tex_rain, "concrete": tex_plain,
}


# ---- wetness / puddles / ripples -----------------------------------------

def apply_wetness(nb, spec, color, rough, bump_strength, wet, stage):
    """Wet surfaces: darker albedo, low roughness, flattened bump.
    Ground also gets puddles (mirror-flat) and, at stage 7, rain ripples."""
    pos = nb.position()
    coat = 0.0
    if spec.get("puddles"):
        pn = nb.noise(scale=spec.get("puddle_scale", 0.32), detail=4, roughness=0.5)
        pf = pn.outputs["Fac"]
        half = spec.get("puddle_centre")   # alley half-width: water gathers mid-alley
        if half:
            sep = nb.new("ShaderNodeSeparateXYZ")
            nb.l.new(pos, sep.inputs[0])
            centre = nb.map_range(nb.math("ABSOLUTE", sep.outputs["X"]),
                                  0.15 * half, 1.05 * half, 0.06, -0.08)
            pf = nb.math("ADD", pf, centre)
        # Blender noise Fac (detail 4) is narrow: p50≈0.43, p70≈0.46, p90≈0.51.
        # puddle_amount = Fac threshold -> 0.46 ≈ 30 % water, 0.51 ≈ 10 %.
        thr = spec.get("puddle_amount", 0.47)
        puddle = nb.map_range(pf, thr, thr + 0.04, 0.0, 1.0, "SMOOTHSTEP")
        damp = nb.map_range(pf, thr - 0.2, thr - 0.03, 0.0, 1.0, "SMOOTHSTEP")
        wetmask = nb.math("MAXIMUM", nb.math("MULTIPLY", damp, wet), puddle)
        dark = nb.mix(1.0, color, (0.45, 0.45, 0.47, 1), "MULTIPLY")
        color = nb.mix(wetmask, color, dark)
        # puddle water is almost black with a tiny blue tint
        color = nb.mix(puddle, color, (0.012, 0.013, 0.016, 1))
        r_wet = 0.09
        rough = nb.mixf(wetmask, rough, r_wet)
        rough = nb.mixf(puddle, rough, 0.015)
        flat = nb.math("SUBTRACT", 1.0, puddle)
        bump_strength = nb.math("MULTIPLY", flat, bump_strength)
        if stage >= 7:
            # ripples only on standing water; blended in make_ground_material
            ripple = rain_ripples(nb, spec.get("ripple_seed", 0.0))
            spec["_ripple"] = nb.math("MULTIPLY", ripple, puddle)
        return color, rough, bump_strength, coat
    # walls / props: wetness is strongest low and in streaks
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(pos, sep.inputs[0])
    n = nb.noise(nb.scaled_pos((2, 2, 0.3)), scale=1.5, detail=4)
    m = nb.math("MULTIPLY", nb.map_range(n.outputs["Fac"], 0.35, 0.65, 0.3, 1.0), wet)
    color = nb.mix(m, color, nb.mix(1.0, color, (0.62, 0.62, 0.64, 1), "MULTIPLY"))
    rough = nb.mixf(m, rough, 0.4)
    coat = nb.math("MULTIPLY", m, 0.25)
    return color, rough, bump_strength, coat


def rain_ripples(nb, seed=0.0):
    """Concentric rings per voronoi cell — raindrop impacts on standing water."""
    vec = nb.scaled_pos((1, 1, 1))
    v = nb.voronoi(vec, scale=2.6, randomness=1.0)
    d = v.outputs["Distance"]
    rnd = nb.new("ShaderNodeSeparateColor")
    nb.l.new(v.outputs["Color"], rnd.inputs[0])
    r = rnd.outputs[0]
    radius = nb.math("ADD", 0.12, nb.math("MULTIPLY", r, 0.3))
    t = nb.math("DIVIDE", d, radius)
    env = nb.math("MULTIPLY", t, nb.math("SUBTRACT", 1.0, t))
    env = nb.math("MAXIMUM", env, 0.0)
    rings = nb.math("SINE", nb.math("ADD", nb.math("MULTIPLY", d, 70.0),
                                    nb.math("MULTIPLY", r, 40.0 + seed)))
    keep = nb.math("GREATER_THAN", nb.math("FRACT", nb.math("MULTIPLY", r, 7.3)), 0.35)
    return nb.math("MULTIPLY", nb.math("MULTIPLY", rings, env), keep)


def make_ground_material(spec, stage):
    """Ground needs ripples blended into the bump, so it gets its own path."""
    mat = make_material(spec, stage)
    if stage >= 7 and "_ripple" in spec:
        nt = mat.node_tree
        nb = NB(nt, clear=False)
        bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        old = bsdf.inputs["Normal"].links[0].from_node if bsdf.inputs["Normal"].is_linked else None
        rip = spec.pop("_ripple")
        b2 = nb.new("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.35
        b2.inputs["Distance"].default_value = 0.01
        nb.l.new(rip, b2.inputs["Height"])
        if old is not None:
            nb.l.new(old.outputs["Normal"], b2.inputs["Normal"])
        nb.l.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# --------------------------------------------------------------------------
# world / sky
# --------------------------------------------------------------------------

def world_day(strength=1.2, horizon=hex_lin("#d9dee6"), zenith=hex_lin("#8fa6c9")):
    w = bpy.data.worlds.new("World_day")
    if BV < (5, 0, 0):
        w.use_nodes = True
    nb = NB(w.node_tree)
    tc = nb.texcoord()
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(tc.outputs["Generated"], sep.inputs[0])
    fac = nb.map_range(sep.outputs["Z"], 0.0, 0.6, 0, 1, "SMOOTHSTEP")
    col = nb.mix(fac, horizon, zenith)
    bg = nb.new("ShaderNodeBackground")
    nb.l.new(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    out = nb.new("ShaderNodeOutputWorld")
    nb.l.new(bg.outputs[0], out.inputs["Surface"])
    bpy.context.scene.world = w
    return w


def world_night(color=hex_lin("#0b1220"), strength=0.6, glow=hex_lin("#2a2430")):
    """Dark city night: deep blue zenith, faint sodium/urban glow at horizon."""
    w = bpy.data.worlds.new("World_night")
    if BV < (5, 0, 0):
        w.use_nodes = True
    nb = NB(w.node_tree)
    tc = nb.texcoord()
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(tc.outputs["Generated"], sep.inputs[0])
    fac = nb.map_range(sep.outputs["Z"], 0.0, 0.45, 0, 1, "SMOOTHSTEP")
    col = nb.mix(fac, glow, color)
    bg = nb.new("ShaderNodeBackground")
    nb.l.new(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    out = nb.new("ShaderNodeOutputWorld")
    nb.l.new(bg.outputs[0], out.inputs["Surface"])
    bpy.context.scene.world = w
    return w


def world_flat(color=(1, 1, 1, 1), strength=1.0):
    w = bpy.data.worlds.new("World_flat")
    if BV < (5, 0, 0):
        w.use_nodes = True
    nb = NB(w.node_tree)
    bg = nb.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    out = nb.new("ShaderNodeOutputWorld")
    nb.l.new(bg.outputs[0], out.inputs["Surface"])
    bpy.context.scene.world = w
    return w


# --------------------------------------------------------------------------
# lights
# --------------------------------------------------------------------------

def add_light(kind, name, location, energy, color=(1, 1, 1), rotation_deg=(0, 0, 0),
              size=0.1, spot_deg=70, blend=0.4, col=None, size_y=None,
              volume_factor=1.0):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color[:3]
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    if kind == "SPOT":
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = blend
    if kind == "AREA":
        ld.shape = "RECTANGLE" if size_y else "SQUARE"
        ld.size = size
        if size_y:
            ld.size_y = size_y
    if kind == "SUN":
        ld.angle = math.radians(size)
    try:
        ld.volume_factor = volume_factor
    except AttributeError:
        pass
    ob = bpy.data.objects.new(name, ld)
    ob.location = location
    ob.rotation_euler = Euler([math.radians(a) for a in rotation_deg])
    link(ob, col)
    return ob


# --------------------------------------------------------------------------
# geometry helpers (all return objects already linked)
# --------------------------------------------------------------------------

def _obj_from_bm(bm, name, col=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    return link(ob, col)


def box(name, size, location, rotation_deg=(0, 0, 0), col=None, bevel=0.0,
        mat=None):
    """Axis box with real dimensions (no object scale -> clean textures)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _obj_from_bm(bm, name, col)
    ob.location = location
    ob.rotation_euler = Euler([math.radians(a) for a in rotation_deg])
    if bevel > 0:
        m = ob.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
        m.limit_method = "ANGLE"
    if mat:
        ob.data.materials.append(mat)
    return ob


def cylinder(name, radius, depth, location, rotation_deg=(0, 0, 0), segments=24,
             col=None, cap=True, mat=None, smooth=True, radius2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius if radius2 is None else radius2,
                          depth=depth)
    ob = _obj_from_bm(bm, name, col, smooth=False)
    if smooth:  # smooth the sides only -> crisp caps without auto-smooth ops
        for p in ob.data.polygons:
            p.use_smooth = abs(p.normal.z) < 0.5
    ob.location = location
    ob.rotation_euler = Euler([math.radians(a) for a in rotation_deg])
    if mat:
        ob.data.materials.append(mat)
    return ob


def sphere(name, radius, location, subdiv=3, col=None, mat=None, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    ob = _obj_from_bm(bm, name, col, smooth=True)
    ob.location = location
    if mat:
        ob.data.materials.append(mat)
    return ob


def plane(name, size, location, rotation_deg=(0, 0, 0), col=None, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=Vector((size[0], size[1], 1)), verts=bm.verts)
    ob = _obj_from_bm(bm, name, col)
    ob.location = location
    ob.rotation_euler = Euler([math.radians(a) for a in rotation_deg])
    if mat:
        ob.data.materials.append(mat)
    return ob


def bm_box(bm, size, loc, rot_deg=(0, 0, 0)):
    """Add a box into an existing bmesh (for merged hero props: fire escapes,
    pallets, grates…). One object instead of hundreds = fast scene."""
    g = bmesh.ops.create_cube(bm, size=1.0)
    vs = g["verts"]
    bmesh.ops.scale(bm, vec=Vector(size), verts=vs)
    if any(rot_deg):
        R = Euler([math.radians(a) for a in rot_deg]).to_matrix()
        bmesh.ops.rotate(bm, cent=Vector((0, 0, 0)), matrix=R, verts=vs)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=vs)
    return vs


def bm_cyl(bm, radius, depth, loc, rot_deg=(0, 0, 0), segments=12):
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                              radius2=radius, depth=depth)
    vs = g["verts"]
    if any(rot_deg):
        R = Euler([math.radians(a) for a in rot_deg]).to_matrix()
        bmesh.ops.rotate(bm, cent=Vector((0, 0, 0)), matrix=R, verts=vs)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=vs)
    return vs


def bm_beam(bm, p0, p1, thickness=0.04):
    """Square beam between two points (stair stringers, diagonal braces)."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    g = bmesh.ops.create_cube(bm, size=1.0)
    vs = g["verts"]
    bmesh.ops.scale(bm, vec=Vector((thickness, thickness, d.length)), verts=vs)
    q = d.to_track_quat("Z", "Y")
    bmesh.ops.rotate(bm, cent=Vector((0, 0, 0)), matrix=q.to_matrix(), verts=vs)
    bmesh.ops.translate(bm, vec=(a + b) / 2, verts=vs)
    return vs


def catenary_wire(name, p0, p1, sag=0.6, radius=0.008, col=None, mat=None, points=24):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    sp.points.add(points - 1)
    a, b = Vector(p0), Vector(p1)
    for i in range(points):
        t = i / (points - 1)
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        sp.points[i].co = (p.x, p.y, p.z, 1)
    ob = bpy.data.objects.new(name, cu)
    if mat:
        cu.materials.append(mat)
    return link(ob, col)


def displace(ob, strength=0.1, scale=0.6, kind="CLOUDS", seed=0, subdiv=0):
    if subdiv:
        s = ob.modifiers.new("Subd", "SUBSURF")
        s.levels = s.render_levels = subdiv
    tex = bpy.data.textures.new(f"{ob.name}_disp", kind)
    if hasattr(tex, "noise_scale"):
        tex.noise_scale = scale
    m = ob.modifiers.new("Displace", "DISPLACE")
    m.texture = tex
    m.strength = strength
    m.texture_coords = "GLOBAL"
    return m


def merge_bm_objects(name, builders, col=None, smooth=False):
    """builders: list of callables(bm) that add geometry into one bmesh."""
    bm = bmesh.new()
    for f in builders:
        f(bm)
    return _obj_from_bm(bm, name, col, smooth=smooth)


# --------------------------------------------------------------------------
# atmosphere + rain
# --------------------------------------------------------------------------

def fog_volume(name, bounds_min, bounds_max, density=0.03, anisotropy=0.35,
               color=(0.82, 0.86, 0.92, 1), ground_boost=1.8, patchy=0.6, col=None):
    """Box domain with Principled Volume. Denser near the ground, patchy."""
    size = [bounds_max[i] - bounds_min[i] for i in range(3)]
    center = [(bounds_max[i] + bounds_min[i]) / 2 for i in range(3)]
    mat, nb = new_material(f"{name}_mat")
    pos = nb.position()
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(pos, sep.inputs[0])
    height = nb.map_range(sep.outputs["Z"], 0.0, size[2] * 0.6, ground_boost, 0.6,
                          "SMOOTHSTEP")
    n = nb.noise(scale=0.35, detail=3, roughness=0.5)
    patch = nb.map_range(n.outputs["Fac"], 0.3, 0.7, 1.0 - patchy, 1.0 + patchy)
    dens = nb.math("MULTIPLY", nb.math("MULTIPLY", height, patch), density)
    vol = nb.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = color
    vol.inputs["Anisotropy"].default_value = anisotropy
    nb.l.new(dens, vol.inputs["Density"])
    nb.output(volume=vol.outputs[0])
    ob = box(name, size, center, col=col)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def rain_streaks(name, cam_loc, count=2500, x_range=(-2.6, 2.6), y_range=(1.6, 26),
                 z_range=(0.0, 12.0), length=(0.25, 0.65), width=(0.004, 0.01),
                 wind_deg=6.0, seed=3, col=None, mat=None):
    """All streaks in ONE mesh: camera-facing thin quads (motion-blurred drops)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    cam = Vector(cam_loc)
    wind = math.radians(wind_deg)
    down = Vector((math.sin(wind) * 0.4, math.sin(wind) * 0.15, -1)).normalized()
    for _ in range(count):
        # more drops near camera (perspective density), but not right in the lens
        y = y_range[0] + (y_range[1] - y_range[0]) * (rng.random() ** 1.6)
        x = rng.uniform(*x_range)
        z = rng.uniform(*z_range)
        c = Vector((x, y, z))
        dist = (c - cam).length            # far drops: longer + wider so they read
        L = rng.uniform(*length) * (0.6 + 0.4 * min(1.0, dist / 6))
        W = rng.uniform(*width) * (0.7 + 0.05 * dist)
        view = (c - cam).normalized()
        side = down.cross(view).normalized() * (W / 2)
        top = c - down * (L / 2)
        bot = c + down * (L / 2)
        vs = [bm.verts.new(v) for v in (top - side * 0.3, bot - side, bot + side, top + side * 0.3)]
        bm.faces.new(vs)
    ob = _obj_from_bm(bm, name, col)
    ob.visible_shadow = False
    if mat:
        ob.data.materials.append(mat)
    return ob


def rain_splashes(name, count=180, x_range=(-2.3, 2.3), y_range=(2.4, 13),
                  ground_z=0.0, seed=5, col=None, mat=None):
    """Crown splashes: open cone ring + a few flying droplets per impact."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        x = rng.uniform(*x_range)
        y = y_range[0] + (y_range[1] - y_range[0]) * (rng.random() ** 1.3)
        r = rng.uniform(0.006, 0.016)
        h = r * rng.uniform(0.6, 1.2)
        geo = bmesh.ops.create_cone(bm, cap_ends=False, segments=10, radius1=r * 0.6,
                                    radius2=r * 1.5, depth=h)
        bmesh.ops.translate(bm, vec=Vector((x, y, ground_z + h / 2)), verts=geo["verts"])
        for k in range(rng.randint(3, 6)):
            a = rng.uniform(0, 2 * math.pi)
            rr = r * rng.uniform(1.4, 2.6)
            d = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0012, 0.0028))
            bmesh.ops.scale(bm, vec=Vector((1, 1, 1.8)), verts=d["verts"])
            bmesh.ops.translate(bm, vec=Vector((x + math.cos(a) * rr, y + math.sin(a) * rr,
                                                ground_z + h * rng.uniform(1.2, 2.4))),
                                verts=d["verts"])
    ob = _obj_from_bm(bm, name, col, smooth=True)
    ob.visible_shadow = False
    if mat:
        ob.data.materials.append(mat)
    return ob


def rain_material(stage):
    spec = dict(name="rain_water", kind="rain", color=(0.8, 0.86, 0.95, 1),
                rough=0.12, toy=hex_lin("#e8f4ff"))
    if stage < 3:
        return make_material(spec, stage)
    mat, nb = new_material(f"rain_water__s{stage}")
    # Drops catch light: a glossy/diffuse mix that is mostly transparent so
    # streaks glow near the lamp and vanish in the dark — like real rain.
    p = nb.principled((0.8, 0.84, 0.9, 1), rough=0.2, spec=1.0,
                      emission=(0.7, 0.8, 1.0, 1), emission_strength=0.015)
    tr = nb.new("ShaderNodeBsdfTransparent")
    lp = nb.new("ShaderNodeLightPath")
    # camera sees them semi-transparent; invisible to every other ray type
    fac = nb.math("MULTIPLY", lp.outputs["Is Camera Ray"], 0.7)
    nb.output(surface=nb.mix_shader(fac, tr.outputs[0], p))
    try:
        mat.surface_render_method = "BLENDED"
    except AttributeError:
        mat.blend_method = "BLEND"
    return mat


# --------------------------------------------------------------------------
# render
# --------------------------------------------------------------------------

def render_still(path):
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
