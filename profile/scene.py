"""Model and render the banner landscape in Blender, one transparent layer at a time.

    blender -b --factory-startup -P profile/scene.py -- [dark|light] [layer ...] [--draft]

Positions are given in banner pixels (880 by 280) plus a distance from the camera, so
the 3D scene lines up with the text that gen_assets.py draws over it. Layers are saved
to profile/scene/ and only need rendering again when the scene changes.
"""

import json
import math
import random
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

OUT = Path(__file__).resolve().parent / "scene"
WIDTH, HEIGHT = 880, 280
BLEED = 40  # extra picture on every side, so layers can drift without showing an edge
CANVAS = (WIDTH + BLEED * 2, HEIGHT + BLEED * 2)
LENS, SENSOR = 50, 36
EYE = 2.0
FLAP_FRAMES = 12

PALETTE = {
    # Dusk: the sun sits behind the hills and the sky fills the shadows with violet.
    "dark": {
        "haze": "#6a4a5c", "ambient": ("#5a5c9a", .95), "key": ("#ffe6d2", 1.75), "rim": ("#ffa274", 2.1), "fill": ("#a0a6f0", .5),
        "far": "#5e466a", "mid": "#41456a", "near": "#24505c", "ground": "#174640", "shrub": "#1d4239",
        "grass": ("#1c5248", "#4f8260"), "bark": ("#2b2024", "#4a3836"), "core": "#d9a41e", "bloom": ("#f7bd1e", "#ffe26a"), "glow": .1,
        "fog": {"far": .42, "mid": .18, "near": .05},
    },
    # Late afternoon in Campo Grande.
    "light": {
        "haze": "#f3d3ac", "ambient": ("#e9e2d6", .85), "key": ("#fff0d2", 2.5), "rim": ("#ffc27a", 2.6), "fill": ("#cfe0f0", .3),
        "far": "#d59a78", "mid": "#a3ab76", "near": "#6f8f58", "ground": "#5d8350", "shrub": "#54733f",
        "grass": ("#5c8446", "#93ad5c"), "bark": ("#4a3327", "#735340"), "core": "#dfae28", "bloom": ("#f7bf1e", "#ffe67c"), "glow": .05,
        "fog": {"far": .42, "mid": .20, "near": .04},
    },
}


# --- helpers -----------------------------------------------------------------

def linear(value, alpha=1.0):
    channels = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels), alpha)


def scale_at(distance):
    """World units covered by one banner pixel at this distance."""
    return distance * SENSOR / LENS / CANVAS[0]


def place(x, y, distance):
    unit = scale_at(distance)
    return Vector(((x - WIDTH / 2) * unit, distance, EYE - (y - HEIGHT / 2) * unit))


def fbm(x, y, seed, octaves=4):
    return noise.fractal(Vector((x, y, seed)), 1.0, 2.0, octaves)


def material(name, colour, *, second=None, fog=None, fog_amount=0.0, roughness=.85, by="noise", scale=2.0, translucent=0.0, glow=0.0):
    """Matte surface that can vary between two colours and fade into the haze."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    surface = nodes.new("ShaderNodeBsdfPrincipled")
    surface.inputs["Roughness"].default_value = roughness
    surface.inputs["Specular IOR Level"].default_value = .15
    surface.inputs["Base Color"].default_value = linear(colour)
    if second:
        ramp = nodes.new("ShaderNodeMix")
        ramp.data_type = "RGBA"
        ramp.inputs["A"].default_value = linear(colour)
        ramp.inputs["B"].default_value = linear(second)
        if by == "island":
            source = nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
        else:
            texture = nodes.new("ShaderNodeTexNoise")
            texture.inputs["Scale"].default_value = scale
            source = texture.outputs[0]
        links.new(source, ramp.inputs["Factor"])
        links.new(ramp.outputs["Result"], surface.inputs["Base Color"])
        colour_out = ramp.outputs["Result"]
        if glow:
            links.new(colour_out, surface.inputs["Emission Color"])
            surface.inputs["Emission Strength"].default_value = glow
    shader = surface.outputs["BSDF"]
    if translucent:
        through = nodes.new("ShaderNodeBsdfTranslucent")
        if second:
            links.new(colour_out, through.inputs["Color"])
        else:
            through.inputs["Color"].default_value = linear(colour)
        blend = nodes.new("ShaderNodeMixShader")
        blend.inputs["Fac"].default_value = translucent
        links.new(shader, blend.inputs[1])
        links.new(through.outputs[0], blend.inputs[2])
        shader = blend.outputs[0]
    if fog:
        haze = nodes.new("ShaderNodeEmission")
        haze.inputs["Color"].default_value = linear(fog)
        blend = nodes.new("ShaderNodeMixShader")
        blend.inputs["Fac"].default_value = fog_amount
        links.new(shader, blend.inputs[1])
        links.new(haze.outputs[0], blend.inputs[2])
        shader = blend.outputs[0]
    links.new(shader, out.inputs["Surface"])
    return mat


def add_mesh(name, verts, faces, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def icosphere(level):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=level, radius=1)
    obj = bpy.context.object
    verts = np.array([v.co[:] for v in obj.data.vertices])
    faces = np.array([p.vertices[:] for p in obj.data.polygons])
    bpy.data.objects.remove(obj)
    return verts, faces


def scatter(name, shape, transforms, mat, smooth=True):
    """Merge many copies of one small shape into a single mesh."""
    base, faces = shape
    count = len(base)
    points = np.concatenate([base @ np.array(m.to_3x3()).T + np.array(m.translation) for m in transforms])
    index = np.concatenate([faces + i * count for i in range(len(transforms))])
    return add_mesh(name, points, index, mat, smooth)


def tube(name, strands, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = 1.0, 6, 10
    curve.use_fill_caps = True
    for strand in strands:
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(strand) - 1)
        for point, (co, radius) in zip(spline.bezier_points, strand):
            point.co, point.radius = co, radius
            point.handle_left_type = point.handle_right_type = "AUTO"
    curve.materials.append(mat)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# --- landscape ---------------------------------------------------------------

def ridge_line(points):
    """Smooth height profile through (x, y) banner positions."""
    xs, ys = zip(*points)

    def at(x):
        for i in range(len(xs) - 1):
            if x <= xs[i + 1] or i == len(xs) - 2:
                t = min(max((x - xs[i]) / (xs[i + 1] - xs[i]), 0), 1)
                t = t * t * (3 - 2 * t)
                return ys[i] + (ys[i + 1] - ys[i]) * t
    return at


class Hill:
    """A rounded ridge. Its crest follows a line drawn in banner pixels."""

    def __init__(self, name, crest, distance, depth, drop, rough, seed, mat):
        self.crest, self.distance, self.depth, self.drop = ridge_line(crest), distance, depth, drop
        self.rough, self.seed = rough, seed
        columns, rows = 260, 90
        verts, faces = [], []
        for row in range(rows):
            for column in range(columns):
                verts.append(self.point(-110 + 1100 * column / (columns - 1), row / (rows - 1) * 1.35))
        for row in range(rows - 1):
            for column in range(columns - 1):
                a = row * columns + column
                faces.append((a, a + 1, a + columns + 1, a + columns))
        self.object = add_mesh(name, verts, faces, mat)

    def point(self, x, t):
        """t runs from the foot of the slope (0) over the crest (1) to the far side."""
        top = place(x, self.crest(x), self.distance)
        y = self.distance - self.depth * (1 - t)
        fold = fbm(top.x / self.depth * 1.1, y / self.depth * 1.6, self.seed) * self.rough * min(1, abs(1 - t) * 2.2 + .12)
        return Vector((top.x, y, top.z - self.drop * (1 - t) ** 2 + fold))


def bushes(name, hill, count, size, seed, mat, span=(-60, 940), band=(.45, 1.0)):
    rng = random.Random(seed)
    blob = icosphere(2)
    unit = scale_at(hill.distance)
    transforms = []
    for _ in range(count):
        x, t = rng.uniform(*span), rng.uniform(*band)
        # Vegetation gathers in patches instead of spreading evenly.
        if fbm(x / 90, t * 3, seed + 40) < -.05:
            continue
        foot = hill.point(x, t)
        body = size * unit * rng.uniform(.6, 1.25)
        transforms.append(Matrix.LocRotScale(foot + Vector((0, 0, body * .5)), None, Vector((body * .12, body * .12, body * .8))))
        for _ in range(5):
            shift = Vector((rng.uniform(-.75, .75), rng.uniform(-.5, .5), rng.uniform(1.0, 1.65))) * body
            r = body * rng.uniform(.38, .62)
            transforms.append(Matrix.LocRotScale(foot + shift, Euler((0, 0, rng.random() * 6)), Vector((r, r, r * .8))))
    return scatter(name, blob, transforms, mat)


def grass(hill, count, seed, mat):
    rng = random.Random(seed)
    blade = (np.array([(-.5, 0, 0), (.5, 0, 0), (.28, .25, .55), (-.28, .25, .55), (0, .75, 1)]), [(0, 1, 2, 3)], [(3, 2, 4)])
    verts, faces = [], []
    for _ in range(count):
        x, t = rng.uniform(-60, 940), rng.uniform(.05, 1.02)
        foot = hill.point(x, t)
        tall = rng.uniform(.035, .095) * (1 + .6 * fbm(x / 60, t * 5, seed))
        turn = Matrix.Rotation(rng.random() * 6.3, 3, "Z")
        start = len(verts)
        for px, py, pz in blade[0]:
            verts.append(foot + turn @ Vector((px * .014, py * tall * .6, pz * tall)))
        faces.append(tuple(start + i for i in blade[1][0]))
        faces.append(tuple(start + i for i in blade[2][0]))
    return add_mesh("grass", verts, faces, mat)


# --- ipê ---------------------------------------------------------------------

# Blossom clusters in banner pixels: x, y, radius, and depth towards the camera.
CROWN = [(736, 112, 33, 0), (703, 126, 27, -.1), (769, 124, 29, .05), (682, 147, 20, .05), (792, 146, 21, -.05), (721, 141, 26, -.42),
         (755, 144, 25, -.4), (741, 90, 22, .05), (711, 103, 19, -.28), (768, 101, 19, -.25), (736, 124, 27, .42), (700, 140, 20, .34),
         (776, 138, 20, .36), (738, 150, 20, -.3)]
TREE_AT = 16.0


def tree(colours, hill):
    rng = random.Random(7)
    unit = scale_at(TREE_AT)
    bark = material("bark", colours["bark"][0], second=colours["bark"][1], scale=14)
    core = material("core", colours["core"])
    bloom = material("bloom", colours["bloom"][0], second=colours["bloom"][1], by="island", translucent=.4, glow=colours["glow"])

    def spot(x, y, z=0.0):
        return place(x, y, TREE_AT) + Vector((0, z, 0))

    trunk = [(spot(738, 256), 12 * unit), (spot(737, 244), 8 * unit), (spot(735, 214), 6 * unit), (spot(737, 182), 5.2 * unit), (spot(736, 140), 3 * unit)]
    strands = [trunk]
    for x, y, z, start in ((700, 134, -.1, 196), (772, 132, .1, 190), (684, 150, .1, 186), (792, 150, -.05, 182), (722, 132, -.35, 188), (756, 134, .3, 186)):
        strands.append([(spot(736, start + 8), 4.6 * unit), (spot(736 + (x - 736) * .45, start - (start - y) * .42, z * .5), 3.1 * unit), (spot(x, y, z), 1.3 * unit)])
    for x, y, depth in ((722, 259, -.22), (756, 258, -.18), (736, 262, -.3)):
        strands.append([(spot(737, 238), 5 * unit), (spot((x + 737) / 2, 250, depth / 2), 4 * unit), (spot(x, y, depth), 1.2 * unit)])
    objects = [tube("trunk", strands, bark)]

    clusters = [(spot(x, y, z), r * unit) for x, y, r, z in CROWN]
    objects.append(scatter("core", icosphere(3), [Matrix.LocRotScale(p, None, Vector((r, r, r)) * .86) for p, r in clusters], core))

    petals = []
    for centre, radius in clusters:
        for _ in range(int(2600 * (radius / (30 * unit)) ** 2)):
            direction = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            lump = 1 + .16 * noise.noise(direction * 2.6 + centre * 3)
            at = centre + direction * radius * lump * rng.choice((rng.uniform(.9, 1.04), rng.uniform(.96, 1.13)))
            if any((at - c).length < r * .82 for c, r in clusters):
                continue
            size = rng.uniform(1.5, 3.0) * unit
            tilt = direction.to_track_quat("Z", "Y") @ Euler((rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), rng.random() * 6)).to_quaternion()
            petals.append(Matrix.LocRotScale(at, tilt, Vector((size, size * rng.uniform(.55, .9), size * .16))))
    objects.append(scatter("bloom", icosphere(1), petals, bloom))

    # Ipês drop a yellow carpet, so the ground below gets one too.
    fallen = []
    while len(fallen) < 520:
        x, t = rng.gauss(738, 46), min(max(rng.gauss(.62, .16), .1), 1)
        size = rng.uniform(1.1, 2.0) * unit
        fallen.append(Matrix.LocRotScale(hill.point(x, t) + Vector((0, 0, .02)), Euler((rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.random() * 6)),
                                         Vector((size, size * .8, size * .35))))
    carpet = scatter("carpet", icosphere(1), fallen, bloom)
    return objects, carpet


# --- macaw -------------------------------------------------------------------

def macaw():
    """Blue-and-yellow macaw flying to the right, built around the origin, one unit long."""
    blue = material("blue", "#2f7fb5", second="#4da0d0", scale=6, roughness=.6)
    gold = material("gold", "#f0ad2c", roughness=.6)
    ink = material("ink", "#1b1c22", roughness=.35)
    white = material("white", "#f3eee2", roughness=.6)
    parts = []
    ball, faces = icosphere(4)

    def blob(name, centre, size, mat, pitch=0.0):
        obj = scatter(name, (ball, faces), [Matrix.LocRotScale(Vector(centre), Euler((0, pitch, 0)), Vector(size))], mat)
        parts.append(obj)
        return obj

    blob("body", (0, 0, 0), (.27, .085, .085), blue, .06)
    blob("belly", (.015, 0, -.022), (.245, .078, .076), gold, .06)
    blob("head", (.27, 0, .03), (.088, .07, .074), blue)
    blob("throat", (.262, 0, .004), (.07, .062, .058), gold)
    for side in (-1, 1):
        blob("cheek", (.297, side * .038, .026), (.036, .03, .032), white)
        blob("eye", (.302, side * .066, .036), (.009, .006, .009), ink)
    beak = [((.335, 0, .04), .034), ((.376, 0, .026), .026), ((.388, 0, -.012), .006)]
    parts.append(tube("beak", [beak], ink))
    # Long tail: overlapping flat feathers that taper to a point.
    for i, (length, spread, lift) in enumerate(((.62, 0, .004), (.52, .02, 0), (.52, -.02, 0), (.4, .036, -.004), (.4, -.036, -.004))):
        blob(f"tail{i}", (-.22 - length / 2, spread, -.02 + lift), (length / 2, .02, .007), blue, .05)
        blob(f"undertail{i}", (-.22 - length / 2 + .02, spread, -.027 + lift), (length / 2 * .94, .017, .006), gold, .05)

    wings = []
    for side in (-1, 1):
        for name, mat, offset in (("upper", blue, .004), ("under", gold, -.004)):
            wing = add_mesh(f"{name}{side}", [(0, 0, 0)] * (25 * 13), [
                (r * 13 + c, r * 13 + c + 1, (r + 1) * 13 + c + 1, (r + 1) * 13 + c) for r in range(24) for c in range(12)], mat)
            wings.append((wing, side, offset))
            parts.append(wing)

    def pose(phase):
        """Bend the wings. The outer half trails the inner half, as in real flight."""
        beat = math.sin(phase)
        inner, outer = math.radians(18 + 42 * beat), math.radians(8 + 58 * math.sin(phase - .75))
        for wing, side, offset in wings:
            points = []
            for r in range(25):
                s = r / 24
                span = .62 * s
                reach = min(span, .26)
                beyond = max(span - .26, 0)
                out = reach * math.cos(inner) + beyond * math.cos(outer)
                up = reach * math.sin(inner) + beyond * math.sin(outer)
                chord = (.24 - .05 * s) * (1 - max(0, s - .62) ** 1.6 * 2.6)
                lead = .12 + .05 * math.sin(s * 2.4) - .16 * s ** 2.2
                for c in range(13):
                    k = c / 12
                    feather = .018 * abs(math.sin(s * 22)) * k ** 3 * (1 if s > .3 else .4)
                    camber = .03 * math.sin(k * math.pi) * (1 - s * .6)
                    points.append((lead - chord * k + feather, side * (.05 + out), .03 + up + camber + offset - .03 * k * s))
            wing.data.vertices.foreach_set("co", np.array(points).ravel())
            wing.data.update()
        # The body dips as the wings push down.
        return -.03 * beat

    return parts, pose


# --- scene -------------------------------------------------------------------

def reset(draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32 if draft else 220
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    preferences = bpy.context.preferences.addons["cycles"].preferences
    try:
        preferences.compute_device_type = "METAL"
        preferences.get_devices()
        for device in preferences.devices:
            device.use = True
        scene.cycles.device = "GPU"
    except TypeError:
        pass  # no Metal on this machine, the CPU renders the same picture
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    return scene


def light(scene, colours, rim_from):
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = linear(colours["ambient"][0]), colours["ambient"][1]
    for name, direction, angle in (("key", (.62, .55, -.62), 14), ("rim", rim_from, 5), ("fill", (-.5, .7, -.3), 40)):
        lamp = bpy.data.lights.new(name, "SUN")
        lamp.color, lamp.energy, lamp.angle = linear(colours[name][0])[:3], colours[name][1], math.radians(angle)
        obj = bpy.data.objects.new(name, lamp)
        obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)


def camera(scene, size, location, **settings):
    data = bpy.data.cameras.new("camera")
    for key, value in settings.items():
        setattr(data, key, value)
    data.clip_end = 400
    obj = bpy.data.objects.new("camera", data)
    obj.location, obj.rotation_euler = location, (math.pi / 2, 0, 0)
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = size


def shoot(scene):
    """Render the current view and return its pixels, top row first."""
    path = str(Path(tempfile.gettempdir()) / "banner-layer.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path)
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height, width, 4)[::-1]


def store(name, pixels):
    height, width = pixels.shape[:2]
    image = bpy.data.images.new(name, width, height, alpha=True)
    image.pixels.foreach_set(pixels[::-1].astype(np.float32).ravel())
    image.file_format = "WEBP"
    image.save(filepath=str(OUT / f"{name}.webp"), quality=86)
    bpy.data.images.remove(image)


def landscape(theme, wanted, draft):
    colours = PALETTE[theme]
    scene = reset(draft)
    # The sun hangs at x=572, so its light comes from behind and slightly from the right.
    light(scene, colours, (-.12, -.95, -.26))
    factor = 1 if draft else 2
    camera(scene, (CANVAS[0] * factor, CANVAS[1] * factor), (0, 0, EYE), lens=LENS, sensor_width=SENSOR)

    def ground(name, second):
        return material(name, colours[name], second=second, fog=colours["haze"], fog_amount=colours["fog"].get(name, 0), scale=.35)

    far = Hill("far", [(-110, 196), (60, 184), (190, 200), (330, 186), (450, 178), (560, 196), (680, 200), (800, 178), (990, 168)], 90, 34, 9, 3.4, 3, ground("far", colours["mid"]))
    mid = Hill("mid", [(-110, 214), (80, 222), (250, 206), (420, 218), (560, 210), (700, 216), (860, 200), (990, 196)], 48, 18, 4.2, 1.5, 11, ground("mid", colours["near"]))
    near = Hill("near", [(-110, 236), (120, 226), (300, 240), (470, 232), (640, 238), (800, 226), (990, 220)], 27, 9, 2.0, .5, 23, ground("near", colours["ground"]))
    lawn = Hill("ground", [(-110, 258), (160, 250), (380, 258), (560, 252), (740, 244), (900, 248), (990, 250)], 17.4, 5.5, 1.1, .12, 31, ground("ground", colours["near"]))

    def shrub(name):
        return material(f"shrub-{name}", colours["shrub"], second=colours[name], fog=colours["haze"], fog_amount=colours["fog"][name], by="island")

    layers = {
        "far": [far.object, bushes("far-bushes", far, 260, 2.6, 5, shrub("far"), band=(.5, 1.0))],
        "mid": [mid.object, bushes("mid-bushes", mid, 150, 4.0, 8, shrub("mid"), band=(.4, 1.0))],
        "near": [near.object, bushes("near-bushes", near, 46, 7.0, 13, shrub("near"), band=(.55, 1.0))],
    }
    tree_objects, carpet = tree(colours, lawn)
    layers["tree"] = tree_objects
    layers["ground"] = [lawn.object, carpet, grass(lawn, 9000 if draft else 26000, 17, material("grass", colours["grass"][0], second=colours["grass"][1], by="island", translucent=.35))]

    # Each layer is trimmed, and its place in the banner (x, y, width, height) is noted down.
    record = OUT / "layers.json"
    boxes = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    everything = [obj for group in layers.values() for obj in group]
    for name, group in layers.items():
        if wanted and name not in wanted:
            continue
        # Hidden objects still cast shadows and bounce light, so the layers fit together.
        for obj in everything:
            obj.visible_camera = obj in group
        pixels = shoot(scene)[:(HEIGHT + BLEED + 4) * factor]
        rows, columns = (np.where(pixels[..., 3].max(axis=axis) > .01)[0] for axis in (1, 0))
        top, bottom, left, right = rows[0], rows[-1] + 1, columns[0], columns[-1] + 1
        store(f"{theme}-{name}", pixels[top:bottom, left:right])
        boxes[f"{theme}-{name}"] = [round(v / factor, 1) for v in (left - BLEED * factor, top - BLEED * factor, right - left, bottom - top)]
    record.write_text(json.dumps(boxes, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def birds(theme, draft):
    colours = PALETTE[theme]
    scene = reset(draft)
    light(scene, colours, (-.3, -.85, -.35))
    camera(scene, (200, 200), (0, -10, 0), type="ORTHO", ortho_scale=1.5)
    parts, pose = macaw()
    root = bpy.data.objects.new("macaw", None)
    scene.collection.objects.link(root)
    for part in parts:
        part.parent = root
    # Seen a little from below and from the front, which shows both wing surfaces.
    root.rotation_euler = (math.radians(-16), math.radians(-7), math.radians(-24))
    # One wing beat as a strip of frames. It opens on raised wings, the pose shown without motion.
    strip = []
    for frame in range(FLAP_FRAMES):
        root.location = (.1, 0, pose((frame / FLAP_FRAMES + .25) * math.tau))
        strip.append(shoot(scene))
    store(f"{theme}-macaw", np.concatenate(strip, axis=1))


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "--draft" in arguments
    themes = [a for a in arguments if a in PALETTE] or list(PALETTE)
    chosen = [a for a in arguments if a not in PALETTE and a != "--draft"]
    OUT.mkdir(exist_ok=True)
    for theme_name in themes:
        if not chosen or set(chosen) - {"macaw"}:
            landscape(theme_name, chosen, quick)
        if not chosen or "macaw" in chosen:
            birds(theme_name, quick)
