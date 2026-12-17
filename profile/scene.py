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
FLAP_FRAMES = 16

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

# Profile of the body from tail to beak: x, centre height, reach up, reach down, half width.
BODY = [(-.34, -.012, .012, .012, .02), (-.24, -.006, .040, .036, .046), (-.12, 0, .064, .070, .068), (.02, 0, .080, .094, .086),
        (.14, .004, .074, .088, .080), (.215, .016, .064, .070, .066), (.27, .030, .070, .066, .066), (.32, .034, .070, .066, .064),
        (.365, .030, .052, .056, .050), (.392, .022, .026, .034, .030), (.40, .018, .004, .006, .006)]
PLUMAGE = {"back": "#1f8fc6", "nape": "#2aa3c9", "crown": "#5f9a3a", "gold": "#ffb31a", "vent": "#2b86b8", "face": "#f6f1e6", "ink": "#17181d",
           "primary": "#1b56a8", "secondary": "#1f74bd", "covert": "#2b9fd2", "under": "#e6a526", "lining": "#ffb92e"}


def painted(name, roughness=.6):
    """Material that reads one colour for the top of a feather and another for its underside."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    surface = nodes["Principled BSDF"]
    surface.inputs["Roughness"].default_value = roughness
    surface.inputs["Specular IOR Level"].default_value = .2
    blend = nodes.new("ShaderNodeMix")
    blend.data_type = "RGBA"
    links.new(nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], blend.inputs["Factor"])
    for socket, attribute in (("A", "top"), ("B", "under")):
        source = nodes.new("ShaderNodeVertexColor")
        source.layer_name = attribute
        links.new(source.outputs["Color"], blend.inputs[socket])
    links.new(blend.outputs["Result"], surface.inputs["Base Color"])
    links.new(blend.outputs["Result"], surface.inputs["Emission Color"])
    surface.inputs["Emission Strength"].default_value = .08
    return mat


def paint(obj, top, under=None):
    for name, colours in (("top", top), ("under", under or top)):
        layer = obj.data.color_attributes.new(name, "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", np.array([linear(c) for c in colours], dtype=np.float32).ravel())


class Plumes:
    """Flat feathers kept in wing space: out along the arm, back along the chord, and layer height."""
    ROWS, COLUMNS = 12, 5

    def __init__(self):
        self.points, self.faces, self.top, self.under = [], [], [], []

    def add(self, root, angle, length, width, height, top, under, tip=None):
        start, (out, back) = len(self.points), root
        along, across = (math.sin(angle), math.cos(angle)), (math.cos(angle), -math.sin(angle))
        for r in range(self.ROWS):
            t = r / (self.ROWS - 1)
            half = width / 2 * (.55 + .45 * min(1, t * 3)) * math.sqrt(max(0, 1 - max(0, (t - .72) / .28) ** 2.2)) + .0006
            for c in range(self.COLUMNS):
                k = c / (self.COLUMNS - 1) * 2 - 1
                self.points.append((out + along[0] * length * t + across[0] * half * k, back + along[1] * length * t + across[1] * half * k,
                                    height + .006 * (1 - k * k) * (1 - t) - .010 * t))
                self.top.append(tip if tip and t > .8 else top)
                self.under.append(under)
        for r in range(self.ROWS - 1):
            for c in range(self.COLUMNS - 1):
                a = start + r * self.COLUMNS + c
                self.faces.append((a, a + self.COLUMNS, a + self.COLUMNS + 1, a + 1))


def wing_plumes():
    """Ten long primaries spread like fingers, then secondaries, then rows of coverts."""
    c, wing = PLUMAGE, Plumes()
    for i in range(10):
        t = i / 9
        wing.add((.24 + .13 * t, .050 - .030 * t), math.radians(14 + 66 * t ** .9), .30 + .15 * math.sin(math.pi * .62 * t) ** 1.2, .052 - .012 * t,
                 -.0016 * i, c["primary"], c["under"], "#153f86")
    for i in range(10):
        t = i / 9
        wing.add((.02 + .22 * t, .060), math.radians(-4 + 16 * t), .235 + .03 * t, .046, .0016 * (10 - i), c["secondary"], c["under"])
    for row, (count, length, back, lift, colour) in enumerate(((13, .135, .035, .020, c["back"]), (14, .085, .012, .028, c["covert"]))):
        for i in range(count):
            t = i / (count - 1)
            wing.add((.01 + .37 * t, back), math.radians(-2 + 46 * t ** 1.6), length * (1 - .2 * t), .042, lift + .0012 * (count - i), colour, c["lining"])
            # The lining covers the bones from below.
            wing.add((.01 + .37 * t, back), math.radians(-2 + 46 * t ** 1.6), length * (1.05 - .2 * t), .044, -lift - .0012 * i, colour, c["lining"])
    return wing


def macaw():
    """Blue-and-yellow macaw in flight, heading to +x and built around the origin."""
    c = PLUMAGE
    feather = painted("feather")
    horn = material("horn", "#15161b", roughness=.32)
    parts = []

    # Body, neck and head are one surface, so the outline has no seams. Colour is painted by position.
    profile = np.array(BODY)
    xs = np.linspace(BODY[0][0], BODY[-1][0], 190)
    shape = np.stack([np.interp(xs, profile[:, 0], profile[:, i]) for i in range(1, 5)], axis=1)
    for _ in range(3):
        shape[2:-2] = (shape[:-4] + shape[1:-3] + shape[2:-2] + shape[3:-1] + shape[4:]) / 5
    around = 112

    def surface(x, angle, swell=1.0):
        middle, up, down, wide = (np.interp(x, xs, shape[:, i]) for i in range(4))
        return (x, wide * math.cos(angle) * swell, middle + (up if math.sin(angle) > 0 else down) * math.sin(angle) * swell)

    def plumage(x, h):
        """h runs from -1 under the body to 1 on top."""
        if x > .262:
            face = ((x - .335) / .056) ** 2 + ((h + .02) / .62) ** 2 < 1
            if face:
                # Rows of tiny feathers draw dark lines across the bare skin.
                return "#4a4a50" if h > -.1 and x < .352 and math.sin(h * 34) > .86 else c["face"]
            if h < -.34 and x > .272 or (x < .292 and -.95 < h < -.05 and x > .268):
                return c["ink"]
            if h > .3:
                return c["crown"] if x > .315 else c["nape"]
            return c["gold"]
        if x < -.17:
            return c["vent"]
        edge = .02 + .5 * min(1, max(0, (x - .06) / .15))
        return c["gold"] if h < edge else (c["nape"] if x > .16 else c["back"])

    verts, colours = [], []
    for x in xs:
        for a in range(around):
            angle = a / around * math.tau
            verts.append(surface(x, angle))
            colours.append(plumage(x, math.sin(angle)))
    faces = [(r * around + a, r * around + (a + 1) % around, (r + 1) * around + (a + 1) % around, (r + 1) * around + a)
             for r in range(len(xs) - 1) for a in range(around)]
    body = add_mesh("body", verts, faces, feather)
    paint(body, colours)
    parts.append(body)

    # A heavy hooked beak. The upper half is deep at the base and curls over the lower one.
    upper = tube("beak", [[((.365, 0, .040), .040), ((.405, 0, .036), .040), ((.440, 0, .010), .030), ((.452, 0, -.030), .016), ((.442, 0, -.062), .003)]], horn)
    lower = tube("jaw", [[((.362, 0, -.008), .032), ((.398, 0, -.022), .027), ((.424, 0, -.032), .012)]], horn)
    for half in (upper, lower):
        half.scale.y = .72
        parts.append(half)

    ball = icosphere(3)
    iris, pupil = material("iris", "#f2dc7a", roughness=.3), material("pupil", "#0c0c10", roughness=.15)
    for side in (0, math.pi):
        angle = math.radians(24) if side == 0 else math.pi - math.radians(24)
        for name, mat, size, swell in (("iris", iris, .0125, .97), ("pupil", pupil, .0075, 1.10)):
            parts.append(scatter(name, ball, [Matrix.LocRotScale(Vector(surface(.333, angle, swell)), None, Vector((size, size * .7, size)))], mat))

    # The tail is longer than the body and steps down to one central point.
    tail = Plumes()
    for i, (spread, length) in enumerate(((5.5, .34), (4.2, .46), (3.0, .58), (1.8, .70), (.6, .80))):
        for side in (-1, 1):
            tail.add((side * .007 * (5 - i), 0), math.radians(side * spread), length, .050, .0022 * i, c["primary"] if i < 3 else c["secondary"], c["under"])
    fan = add_mesh("tail", [(-.20 - back, out, .004 + height - .10 * back) for out, back, height in tail.points], [f[::-1] for f in tail.faces], feather)
    paint(fan, tail.top, tail.under)
    parts.append(fan)

    plumes = wing_plumes()
    rest = np.array(plumes.points)
    wings = []
    for side in (-1, 1):
        order = plumes.faces if side < 0 else [f[::-1] for f in plumes.faces]
        wing = add_mesh(f"wing{side}", rest, order, feather)
        paint(wing, plumes.top, plumes.under)
        wings.append((wing, side))
        parts.append(wing)

    def pose(phase):
        """Beat the wings. The hand trails the arm, so the tips lag and the wing bends."""
        beat = math.sin(phase)
        arm, hand = math.radians(14 + 38 * beat), math.radians(10 + 54 * math.sin(phase - .7))
        steps = np.linspace(0, 1, 200)
        ease = np.clip((steps - .08) / .26, 0, 1)
        bend = arm + (hand - arm) * ease * ease * (3 - 2 * ease)
        reach = np.concatenate([[0], np.cumsum(np.cos(bend[:-1]) * np.diff(steps))])
        climb = np.concatenate([[0], np.cumsum(np.sin(bend[:-1]) * np.diff(steps))])
        out, back, height = rest.T
        angle = np.interp(out, steps, bend)
        for wing, side in wings:
            x = .165 - back + .02 * beat * out
            y = side * (.045 + np.interp(out, steps, reach) - height * np.sin(angle))
            z = .042 + np.interp(out, steps, climb) + height * np.cos(angle) - .12 * back
            wing.data.vertices.foreach_set("co", np.stack([x, y, z], axis=1).astype(np.float32).ravel())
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
    for direction, energy in (((.2, .9, .45), 1.1), ((.5, .8, -.5), .9)):
        lamp = bpy.data.lights.new("bounce", "SUN")  # keeps the gold underside bright against the sky
        lamp.energy, lamp.angle = energy, math.radians(40)
        obj = bpy.data.objects.new("bounce", lamp)
        obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)
    camera(scene, (280, 280), (0, -10, 0), type="ORTHO", ortho_scale=1.9)
    parts, pose = macaw()
    root = bpy.data.objects.new("macaw", None)
    scene.collection.objects.link(root)
    for part in parts:
        part.parent = root
    # Turned towards the viewer and banked, so the face, the gold breast and the blue back all show.
    root.rotation_euler = (math.radians(20), math.radians(-6), math.radians(-24))
    # One wing beat as a strip of frames. It opens on raised wings, the pose shown without motion.
    strip = []
    for frame in range(FLAP_FRAMES):
        root.location = (.24, 0, pose((frame / FLAP_FRAMES + .25) * math.tau))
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
