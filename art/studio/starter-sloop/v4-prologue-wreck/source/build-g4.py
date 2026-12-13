# Prologue wreck G4: G2 authoring source + scripted parts for the hybrid boat plan.
# blender -b --python build-g4.py -- <G2.blend> <outdir>
# Game frame: +Y up, +Z bow, metres. Blender frame: x, -z, y (glTF exporter converts back).
import bpy, bmesh, sys, os, math, json, hashlib, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
assert hashlib.sha256(open(SRC, 'rb').read()).hexdigest() == '0387f394027ef1e5c582a88942877faa26c0555873db7c9b0f85367db53134b9'
bpy.ops.wm.open_mainfile(filepath=SRC)
S = bpy.context.scene
rng = random.Random(677)

def G(p):
    return Vector((p[0], -p[2], p[1]))

def lerp(a, b, t): return a + (b - a) * t
def mix3(a, b, t): return [lerp(a[i], b[i], t) for i in range(3)]
def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

# ---- hull formula (identical to src/vessels/hull-geometry.js for the sloop) ----
LENGTH, BEAM, DEPTH, STERN_TAPER = 7.0, 2.24, 1.0, .68
def hb(z):
    t = z / 3.5
    return 1.12 * max(1 - t * t, 0) ** .62 if z > 0 else 1.12 * math.sqrt(max(1 - STERN_TAPER * t * t, 0))
def half_beam(z): return hb(z * 7 / LENGTH) * BEAM / 2.24
def deck_y(z):
    t = z * 7 / LENGTH / 3.5
    return (.62 + .36 * max(t, 0) ** 2 + .08 * max(-t, 0) ** 2) * DEPTH
def keel_y(z): return (-.62 * (1 - (abs(z * 7 / LENGTH) / 3.62) ** 3) - .02) * DEPTH
def section(z, s, side, relief=0.0):
    x = half_beam(z) * math.sin(s * math.pi / 2) ** .6
    y = lerp(keel_y(z), deck_y(z), (1 - math.cos(s * math.pi / 2)) ** .85)
    return [side * (x + relief), y, z]
STERN, BOW = -LENGTH / 2, LENGTH / 2

# ---- materials: names carry the engine material id (route C) and preview PBR ----
MATS = {}
ENGINE_ID = {'planking': 17, 'transom': 18, 'oak': 15, 'iron': 2, 'tarredPlank': 24, 'elm': 15, 'lampGlass': 23}
def material(key, rough=.85, metal=0.0):
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(f'lsm{ENGINE_ID[key]}.{key}')
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    attr = nt.nodes.new('ShaderNodeVertexColor'); attr.layer_name = 'Tint'
    nt.links.new(attr.outputs['Color'], bs.inputs['Base Color'])
    if key == 'lampGlass':
        bs.inputs['Alpha'].default_value = .35
    MATS[key] = m
    return m

OAK, WORN, TAR, IRON = (.120, .078, .047), (.223, .154, .094), (.036, .030, .023), (.088, .086, .073)
ELM, HEMP = (.062, .050, .036), (.172, .139, .092)
def lin(c): return c  # tints already scene-linear like sloop-geometry.js

class Builder:
    """Collects triangles with per-corner tint and plank-space UV, one material slot per key."""
    def __init__(self): self.v, self.f = [], []
    def face(self, pts, key, tint, uvs=None):
        uvs = uvs or [(0, 0)] * len(pts)
        self.f.append((len(self.v), len(pts), key, tint, uvs)); self.v.extend(pts)
    def quad(self, a, b, c, d, key, tint, uv=None):
        self.face([a, b, c, d], key, tint, uv)
    def grid(self, rows, key, tint, flip=False, uvs=None, tints=None):
        for i in range(len(rows) - 1):
            for j in range(len(rows[i]) - 1):
                a, b, c, d = rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]
                q = [a, b, c, d] if not flip else [a, d, c, b]
                uv = None
                if uvs:
                    u = [uvs[i][j], uvs[i + 1][j], uvs[i + 1][j + 1], uvs[i][j + 1]]
                    uv = u if not flip else [u[0], u[3], u[2], u[1]]
                self.face(q, key, tints[i][j] if tints else tint, uv)
    def box(self, lo, hi, key, tint, xf=None):
        x0, y0, z0 = lo; x1, y1, z1 = hi
        P = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]
        if xf: P = [xf(p) for p in P]
        L = [abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)]
        for idx, uv in (((0, 3, 2, 1), (L[1], L[0])), ((4, 5, 6, 7), (L[0], L[1])), ((0, 1, 5, 4), (L[0], L[2])),
                        ((2, 3, 7, 6), (L[0], L[2])), ((1, 2, 6, 5), (L[1], L[2])), ((3, 0, 4, 7), (L[1], L[2]))):
            u, w = uv
            self.face([P[i] for i in idx], key, tint, [(0, 0), (u, 0), (u, w), (0, w)])
    def cyl(self, a, b, r0, r1, sides, key, tint, caps=False):
        A, B = Vector(a), Vector(b); ax = (B - A); L = ax.length; ax.normalize()
        ref = Vector((0, 1, 0)) if abs(ax.y) < .9 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized(); w = ax.cross(u)
        ring = lambda C, r: [list(C + (u * math.cos(k * 2 * math.pi / sides) + w * math.sin(k * 2 * math.pi / sides)) * r) for k in range(sides)]
        ra, rb = ring(A, r0), ring(B, r1)
        circ = 2 * math.pi * max(r0, r1)
        for k in range(sides):
            n = (k + 1) % sides
            self.face([ra[k], ra[n], rb[n], rb[k]], key, tint,
                      [(L * 0, circ * k / sides), (0, circ * (k + 1) / sides), (L, circ * (k + 1) / sides), (L, circ * k / sides)])
        if caps:
            self.face(ra[::-1], key, tint); self.face(rb, key, tint)
    def build(self, name, parent=None, bevel=0.0, smooth_angle=None):
        me = bpy.data.meshes.new(name)
        keys = sorted({f[2] for f in self.f})
        bm = bmesh.new()
        verts = [bm.verts.new(G(p)) for p in self.v]
        uvl = bm.loops.layers.uv.new('PLANK_UV')
        col = bm.loops.layers.float_color.new('Tint')
        for start, n, key, tint, uvs in self.f:
            vs = verts[start:start + n]
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f.material_index = keys.index(key)
            for loop, uv in zip(f.loops, uvs):
                loop[uvl].uv = uv; loop[col] = (*tint, 1)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.to_mesh(me); bm.free()
        for k in keys: me.materials.append(material(k, *{'iron': (.62, .55), 'lampGlass': (.08, 0)}.get(k, (.86, 0))))
        ob = bpy.data.objects.new(name, me); S.collection.objects.link(ob)
        if parent: ob.parent = parent
        for p in me.polygons: p.use_smooth = smooth_angle is not None
        if smooth_angle is not None and hasattr(me, 'set_sharp_from_angle'): me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        if bevel:
            m = ob.modifiers.new('bevel', 'BEVEL'); m.width = bevel; m.segments = 1; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40)
        return ob

def empty(name, p, parent=None, axis=None):
    e = bpy.data.objects.new(name, None); S.collection.objects.link(e)
    e.location = G(p); e.empty_display_size = .08
    if axis: e['axis'] = axis
    if parent: e.parent = parent
    return e

# ---- remove what G4 replaces: G3 used the near shell; G4 builds a clinker shell from the formula ----
for o in list(bpy.data.objects):
    if o.name.startswith('far.') or o.name == 'near.hull.outer':
        bpy.data.objects.remove(o, do_unlink=True)

# ================= hull.shell: clinker strakes on the physics formula =================
levels = [0, .19, .32, .44, .55, .64, .72, .80, .873, .94, 1]
stations = [STERN + LENGTH * i / 88 for i in range(89)]
def lap(z, band): return .026 * min(1, (BOW - z) * 1.9) if band else 0
shell = Builder()
girth_v = {}
for side in (-1, 1):
    for band in range(len(levels) - 1):
        lo, hi = levels[band], levels[band + 1]
        face = [0, .09, .92, 1] if band >= 4 else [0, .5, 1]
        rows, uvs, tints = [], [], []
        tone = .5 + .37 * math.sin(band * 8.84 + side * 1.6)
        timber = mix3((.052, .039, .030), (.092, .061, .038), tone)
        along = 0.0
        prev = None
        for z in stations:
            row, uvr = [], []
            for f in face:
                s = lerp(lo, hi, f)
                shoulder = min(1, f / .09, (1 - f) / .08) if f not in (0, 1) else 0
                eased = .009 * DEPTH * shoulder * smooth(0, .32, s) * smooth(0, .34, LENGTH / 2 - z)
                relief = lap(z, band) * (1 - f) + eased
                p = section(z, s, side, relief)
                row.append(p); uvr.append((0, f))
            if prev is not None: along += (Vector(row[0]) - Vector(prev[0])).length
            uvr = [(along, f) for (_, f) in uvr]
            prev = row
            rows.append(row); uvs.append(uvr)
            # bilge darker and wetter toward the keel, weathered toward the sheer
            k = smooth(-.26, .18, row[0][1])
            tints.append([mix3((.032, .037, .031), timber, k)] * (len(face) - 1))
        shell.grid(rows, 'planking', None, flip=side > 0, uvs=uvs, tints=tints)
        # The upper (outer) lap edge face: the land of the strake above sits proud of this one.
        if band:
            land = []
            for z in stations:
                p0 = section(z, lo, side, 0); p1 = section(z, lo, side, lap(z, band))
                land.append([p0, p1])
            shell.grid(land, 'planking', timber, flip=side < 0)
hull_root = bpy.data.objects.new('prologue-wreck.model', None); S.collection.objects.link(hull_root)
hull_shell = shell.build('hull.shell', hull_root, smooth_angle=35)

# transom boards and cap
tr = Builder()
ty, sb = deck_y(STERN), half_beam(STERN)
outline = [section(STERN, k / 40, 1) for k in range(41)]
top = ty + .178
outline.append([outline[-1][0] * .985, top, STERN])
bounds = [keel_y(STERN) + (top - keel_y(STERN)) * i / 4 for i in range(5)]
def width_at(y):
    for p, q in zip(outline, outline[1:]):
        if p[1] <= y <= q[1]:
            return lerp(p[0], q[0], (y - p[1]) / max(q[1] - p[1], 1e-9))
    return outline[-1][0]
for i in range(4):
    y0, y1 = bounds[i], bounds[i + 1] - .004
    ys = [lerp(y0, y1, k / 6) for k in range(7)]
    right = [[width_at(y), y, STERN - .016] for y in ys]
    left = [[-p[0], p[1], p[2]] for p in right[::-1]]
    tint = mix3(OAK, WORN, .25 + .2 * rng.random())
    poly = right + left
    tr.face(poly[::-1], 'transom', tint, [(p[0], (p[1] - y0) / (y1 - y0)) for p in poly[::-1]])
    tr.face([[p[0], p[1], p[2] + .03] for p in poly], 'transom', tint)
tr.box([-sb - .011, ty + .164, STERN - .041], [sb + .011, ty + .200, STERN + .054], 'transom', WORN)
tr.build('hull.transom', hull_root, bevel=.006)

# ================= carving & wear: frames (ribs), the counted rib, the elm floorboard =================
frames_z = [-3.15, -2.62, -2.05, -1.47, -.87, -.30, .28, .86, 1.44, 2.02, 2.60, 3.08]
SOLE = .51          # G2 deck.walk height: ribs below it follow the shell, above it they stand as top timbers
SIDED, MOULD = .028, .040   # half-width along the boat, depth across the frame
def rib_profile(z, side):
    """(outer, inner) pairs from the turn of the bilge to the cap, in game coordinates."""
    pts = []
    for k in range(8):
        s = .14 + .80 * k / 7
        p = Vector(section(z, s, side, 0))
        if p.y > SOLE - .02: break
        t = Vector(section(z, s + .01, side, 0)) - p
        n = Vector((t.y, -t.x, 0)).normalized()
        if n.dot(Vector((-side, .6, 0))) < 0: n = -n
        pts.append((p + n * .004, p + n * (MOULD + .004)))
    inset = half_beam(z) - .062
    for y in (SOLE + .02, deck_y(z), deck_y(z) + .15):
        o = Vector((side * inset, y, z)); pts.append((o, o + Vector((-side * MOULD, 0, 0))))
    return pts
rib, story_rib = Builder(), Builder()
for z in frames_z:
    for side in (-1, 1):
        target = story_rib if (z == -.87 and side == -1) else rib
        prof = rib_profile(z, side)
        strips = [[list(o + Vector((0, 0, -SIDED))), list(i + Vector((0, 0, -SIDED))), list(i + Vector((0, 0, SIDED))), list(o + Vector((0, 0, SIDED)))] for o, i in prof]
        tint = mix3(OAK, WORN, .35 + .3 * rng.random())
        for a4 in range(4):
            col = [[r[a4], r[(a4 + 1) % 4]] for r in strips]
            target.grid(col, 'oak', tint, flip=(side < 0) ^ (a4 % 2 == 1))
        target.face(strips[-1], 'oak', tint) if side > 0 else target.face(strips[-1][::-1], 'oak', tint)
# Four groups of tally cuts on the inboard face of the counted rib (port side, frame z=-0.87), above the sole
# where a seated or standing player can see them. Four upright strokes and a slash; the last group is one stroke.
groups = [5, 5, 5, 1]
cuts = Builder()
z, side = -.87, -1
face_x = side * (half_beam(z) - .062) - side * MOULD - side * .0015
for gi, count in enumerate(groups):
    y0 = SOLE + .045 + gi * .052
    for c in range(count):
        jitter = .002 * (rng.random() - .5)
        if c < 4:
            a = [face_x, y0 + c * .0085 + jitter, z - .019]; b = [face_x, y0 + c * .0085 - jitter, z + .019]
        else:
            a = [face_x, y0 - .006, z - .022]; b = [face_x, y0 + .032, z + .022]
        A, B = Vector(a), Vector(b); along = (B - A).normalized(); up = Vector((0, 0, 0))
        across = Vector((-side, 0, 0)).cross(along).normalized() * .0018
        deep = Vector((side * .003, 0, 0))
        # V groove: two inclined faces meeting below the surface
        cuts.quad(list(A + across), list(B + across), list(B + deep), list(A + deep), 'oak', (.035, .024, .015))
        cuts.quad(list(A + deep), list(B + deep), list(B - across), list(A - across), 'oak', (.060, .043, .028))
carving_root = bpy.data.objects.new('carving', None); S.collection.objects.link(carving_root); carving_root.parent = hull_root
rib.build('carving.frames', carving_root, bevel=.004)
sr = story_rib.build('carving.counted-rib', carving_root, bevel=.004)
cuts.build('carving.tally-cuts', carving_root)
empty('anchor.story.counted-rib', [face_x, SOLE + .12, -.87], hull_root)

# the last rotten elm floorboard: one swollen, cupped board in the cockpit sole
elm = Builder()
z0, z1, x0, x1 = -2.45, -1.05, -.27, -.11
rows, uvs = [], []
for i in range(13):
    z = lerp(z0, z1, i / 12)
    row, uvr = [], []
    for j in range(5):
        x = lerp(x0, x1, j / 4)
        cup = .012 * (1 - ((j / 4) * 2 - 1) ** 2) + .004 * math.sin(i * 1.7) + .022 * smooth(.6, 1, i / 12)
        row.append([x, .515 + cup, z]); uvr.append(((z - z0), j / 4))
    rows.append(row); uvs.append(uvr)
elm.grid(rows, 'elm', ELM, uvs=uvs)
for j in (0, 4):
    elm.grid([[[rows[i][j][0], .508, rows[i][j][2]], rows[i][j]] for i in range(13)], 'elm', (.07, .055, .04), flip=j == 4)
wear_root = bpy.data.objects.new('wear', None); S.collection.objects.link(wear_root); wear_root.parent = hull_root
elm.build('wear.elm-floorboard', wear_root, smooth_angle=50)
empty('anchor.story.elm-floorboard', [-.19, .52, -1.75], hull_root)

# ================= cabin: the cuddy =================
cabinA, cabinB = -.36, 1.66
def half_cabin(z): return lerp(.555, .489, (z - cabinA) / (cabinB - cabinA))
def roof(x, z=0): return 1.245 + .050 * z - .103 * (x / half_cabin(z)) ** 2
sill, lintel = .831, 1.054
bays = [cabinA, -.10, .19, .32, .61, .77, 1.06, cabinB]
cab = Builder()
def panel(side, z, h, inner=0): return [side * (half_cabin(z) - inner), h, z]
for side in (-1, 1):
    for i in range(len(bays) - 1):
        za, zb = bays[i], bays[i + 1]
        t1 = mix3(OAK, WORN, .2 + .25 * rng.random())
        # coaming boards are separate strakes with a thickness, not one painted panel
        for (y0, y1) in ((.637, .735), (.735, sill)):
            a = panel(side, za, y0); b = panel(side, zb, y0); c = panel(side, zb, y1); d = panel(side, za, y1)
            cab.quad(a, b, c, d, 'oak', t1, [(0, 0), (zb - za, 0), (zb - za, 1), (0, 1)]) if side < 0 else cab.quad(b, a, d, c, 'oak', t1)
        a = panel(side, za, lintel); b = panel(side, zb, lintel); c = [side * half_cabin(zb), roof(half_cabin(zb), zb), zb]; d = [side * half_cabin(za), roof(half_cabin(za), za), za]
        cab.quad(a, b, c, d, 'oak', WORN) if side < 0 else cab.quad(b, a, d, c, 'oak', WORN)
        if i % 2 == 0:
            a = panel(side, za, sill); b = panel(side, zb, sill); c = panel(side, zb, lintel); d = panel(side, za, lintel)
            cab.quad(a, b, c, d, 'oak', WORN) if side < 0 else cab.quad(b, a, d, c, 'oak', WORN)
            continue
        outer = [panel(side, za, sill), panel(side, zb, sill), panel(side, zb, lintel), panel(side, za, lintel)]
        inner = [panel(side, za + .027, sill + .020, .052), panel(side, zb - .027, sill + .020, .052),
                 panel(side, zb - .027, lintel - .019, .052), panel(side, za + .027, lintel - .019, .052)]
        for e in range(4):
            n = (e + 1) % 4
            q = [outer[e], outer[n], inner[n], inner[e]]
            cab.face(q if side < 0 else q[::-1], 'oak', WORN if e == 0 else mix3(OAK, (0, 0, 0), .34))
    # corner posts
    for z in (cabinA + .02, cabinB - .02):
        x = side * (half_cabin(z) - .018)
        cab.box([x - .022, .63, z - .022], [x + .022, roof(abs(x), z) - .005, z + .022], 'oak', mix3(OAK, WORN, .5))
# fore bulkhead and sole runner
cab.box([-.47, .64, cabinB - .040], [.47, roof(.47, cabinB), cabinB], 'transom', OAK)
cab.box([-.48, .625, cabinA + .04], [.48, .665, cabinB - .03], 'oak', TAR)
# aft bulkhead with two stern lights flanking the companionway
for side in (-1, 1):
    pt = lambda w, y, d=0: [side * w, y, cabinA + d]
    frame = [.205, .252, .480, half_cabin(cabinA)]
    for i in range(3):
        a, b = frame[i], frame[i + 1]
        base = 1.094 if i == 1 else .633
        q = [pt(a, base), pt(b, base), pt(b, roof(b, cabinA)), pt(a, roof(a, cabinA))]
        cab.face(q if side > 0 else q[::-1], 'transom', OAK)
    a, b, lo, hi = frame[1], frame[2], .858, 1.094
    q = [pt(a, .633), pt(b, .633), pt(b, lo), pt(a, lo)]
    cab.face(q if side > 0 else q[::-1], 'transom', OAK)
    outer = [pt(a, lo), pt(b, lo), pt(b, hi), pt(a, hi)]
    inner = [pt(a + .014, lo + .013, .057), pt(b - .014, lo + .013, .057), pt(b - .014, hi - .013, .057), pt(a + .014, hi - .013, .057)]
    for k in range(4):
        n = (k + 1) % 4
        q = [outer[k], outer[n], inner[n], inner[k]]
        cab.face(q if side > 0 else q[::-1], 'oak', WORN if k == 0 else mix3(OAK, (0, 0, 0), .34))
# companion drop boards
for j in range(3):
    y = .648 + j * .102
    cab.box([-.192, y, cabinA + .012], [.192, y + .095, cabinA + .054], 'transom', WORN if j == 1 else OAK)
# roof: cambered boards with tarred seams; the three between the runners stop at the companion opening
def rp(z, x): return [x, roof(x, z) + .032, z]
edges_x = [-1, -.62, -.36, -.215, -.072, .072, .215, .36, .62, 1]
OPEN_Z = .41
for j in range(len(edges_x) - 1):
    za, zb = cabinA - .09, cabinB + .06
    xa = edges_x[j] * (half_cabin(0) + .045) if abs(edges_x[j]) == 1 else edges_x[j]
    xb = edges_x[j + 1] * (half_cabin(0) + .045) if abs(edges_x[j + 1]) == 1 else edges_x[j + 1]
    if -.215 <= xa and xb <= .215: za = OPEN_Z
    a0, a1, b1, b0 = rp(za, xa), rp(zb, xa), rp(zb, xb), rp(za, xb)
    tint = WORN if j % 3 else mix3(WORN, (0, 0, 0), .2)
    cab.quad(a0, a1, b1, b0, 'transom', tint, [(0, 0), (zb - za, 0), (zb - za, 1), (0, 1)])
    for (p, q) in ((b0, b1), (a1, a0), (a0, b0), (b1, a1)):
        cab.quad(p, q, [q[0], q[1] - .03, q[2]], [p[0], p[1] - .03, p[2]], 'transom', OAK)
    if j > 0: cab.cyl(a0, a1, .005, .005, 4, 'iron', TAR)
# opening trim across the forward end of the companion
cab.box([-.215, roof(0, OPEN_Z) + .032 - .03, OPEN_Z - .03], [.215, roof(0, OPEN_Z) + .032 + .035, OPEN_Z], 'oak', OAK)
# companion runners and the grab rail
for x in (-.215, .215):
    y = roof(x, -.30) + .044
    cab.box([x - .024, y, -.40], [x + .024, y + .039, .41], 'oak', OAK)
for i in range(3):
    t0 = (0, .48, 1)[i]
    z = -.255 + 1.43 * t0; x = -.361 + .016 * t0
    cab.box([x - .02, roof(x, z) + .03, z - .025], [x + .02, roof(x, z) + .12, z + .025], 'oak', OAK)
cab.box([-.361 - .022, roof(-.36, .5) + .10, -.255], [-.361 + .022, roof(-.36, .5) + .135, 1.175], 'oak', WORN)
cabin = cab.build('cabin', hull_root, bevel=.005)

# ================= hatches: sliding companion cover; foredeck locker over the deck sandwich =================
hat = Builder()
def hp(x, z, h): return [x, 1.325 + .047 * z - .029 * (x / .237) ** 2 + h, z]
for i in range(5):
    za = -.17 + i * .11; zb = za + .109
    tint = mix3(WORN, (0, 0, 0), .15 - .10 * math.sin(i * 2.8))
    for j in range(6):
        a, b = .237 * (j / 3 - 1), .237 * ((j + 1) / 3 - 1)
        hat.quad(hp(a, za, 0), hp(b, za, 0), hp(b, zb, 0), hp(a, zb, 0), 'transom', tint, [(za, a), (za, b), (zb, b), (zb, a)])
        for zz in (za, zb): hat.quad(hp(a, zz, -.034), hp(b, zz, -.034), hp(b, zz, 0), hp(a, zz, 0), 'transom', OAK)
    for x in (-.237, .237): hat.quad(hp(x, za, 0), hp(x, zb, 0), hp(x, zb, -.034), hp(x, za, -.034), 'oak', OAK)
for x in (-.085, .085): hat.cyl(hp(x, -.092, 0), hp(x, -.092, .041), .014, .012, 7, 'iron', IRON)
hat.cyl(hp(-.09, -.092, .041), hp(.09, -.092, .041), .016, .016, 8, 'transom', WORN, caps=True)
hatch_root = bpy.data.objects.new('hatch.companion.slide', None); S.collection.objects.link(hatch_root)
hatch_root.parent = hull_root; hatch_root.location = G([0, 1.325, -.17]); hatch_root['axis'] = '+Z game, metres, closed=0 open=0.42'
companion = hat.build('hatch.companion', None, bevel=.004)
bpy.context.view_layer.update(); companion.parent = hatch_root; companion.matrix_parent_inverse = hatch_root.matrix_world.inverted()

# Foredeck locker: a double-planked deck section with a hinged lid; the cavity under it is the deck sandwich.
lk = Builder()
lz0, lz1, lw = 1.95, 2.55, .30
def dk(z): return deck_y(z) + .002
for side in (-1, 1):
    lk.box([side * lw - .02, dk(lz0), lz0], [side * lw + .02, dk(lz0) + .05, lz1], 'oak', OAK)
lk.box([-lw, dk(lz0), lz0 - .02], [lw, dk(lz0) + .05, lz0 + .02], 'oak', OAK)
lk.box([-lw, dk(lz1), lz1 - .02], [lw, dk(lz1) + .05, lz1 + .02], 'oak', OAK)
# cavity floor and the false bottom boards (the sandwich), visible when the lid is open
for k in range(4):
    x0 = -lw + .02 + k * (2 * lw - .04) / 4
    lk.box([x0 + .004, dk(lz0) - .16, lz0 + .03], [x0 + (2 * lw - .04) / 4 - .004, dk(lz0) - .14, lz1 - .03], 'oak', mix3(OAK, (0, 0, 0), .3))
lk_lid = Builder()
for k in range(3):
    z0 = lz0 + .025 + k * (lz1 - lz0 - .05) / 3
    lk_lid.box([-lw + .025, 0, z0 - lz1 + .004], [lw - .025, .03, z0 + (lz1 - lz0 - .05) / 3 - lz1 - .004], 'transom', mix3(WORN, OAK, .3 * k))
lk_lid.box([-lw + .05, .03, -.12], [lw - .05, .045, -.08], 'iron', IRON)
lk_lid.box([-lw + .05, .03, -(lz1 - lz0) + .09], [lw - .05, .045, -(lz1 - lz0) + .13], 'iron', IRON)
lk.build('hatch.locker.coaming', hull_root, bevel=.004)
deck = bpy.data.objects['near.deck.walk']
cutter = bpy.data.objects.new('cutter', bpy.data.meshes.new('cutter')); S.collection.objects.link(cutter)
cb = bmesh.new(); bmesh.ops.create_cube(cb, size=1.0); cb.to_mesh(cutter.data); cb.free()
cutter.location = G([0, dk(lz0), (lz0 + lz1) / 2]); cutter.scale = (2 * (lw - .02), lz1 - lz0 - .04, .8)
bpy.context.view_layer.update()
mod = deck.modifiers.new('locker', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cutter
try: mod.solver = 'EXACT'
except TypeError: pass
dg = bpy.context.evaluated_depsgraph_get()
cut = bpy.data.meshes.new_from_object(deck.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
deck.modifiers.clear(); deck.data = cut
bpy.data.objects.remove(cutter, do_unlink=True)
hinge = bpy.data.objects.new('hatch.locker.hinge', None); S.collection.objects.link(hinge)
hinge.parent = hull_root; hinge.location = G([0, dk(lz1) + .05, lz1]); hinge['axis'] = 'X game, radians, closed=0 open=+1.9'
lid = lk_lid.build('hatch.locker.lid', hinge, bevel=.004)
empty('anchor.story.deck-sandwich', [0, dk(lz0) - .12, (lz0 + lz1) / 2], hull_root)

# ================= masts and yards =================
rig_root = bpy.data.objects.new('rig', None); S.collection.objects.link(rig_root); rig_root.parent = hull_root
mastZ, mastH = 1.04, 6.63
mast_foot = roof(0, mastZ) + .04
m = Builder()
# tapered, slightly faceted spar with hoops
sides = 14
for k in range(24):
    y0 = lerp(.70, mastH, k / 24); y1 = lerp(.70, mastH, (k + 1) / 24)
    r0 = lerp(.103, .042, ((y0 - .7) / (mastH - .7)) ** 1.15); r1 = lerp(.103, .042, ((y1 - .7) / (mastH - .7)) ** 1.15)
    m.cyl([0, y0, mastZ], [0, y1, mastZ], r0, r1, sides, 'oak', mix3(WORN, OAK, .25 + .15 * math.sin(k)))
m.cyl([0, mastH, mastZ], [0, mastH + .035, mastZ], .042, .03, sides, 'oak', OAK, caps=True)
for y in (1.12, 1.17, 1.22, 5.91, 5.96):
    r = .107 if y < 2 else .058
    m.cyl([0, y, mastZ], [0, y + .032, mastZ], r, r, 12, 'oak', HEMP)
m.build('rig.mast', rig_root, smooth_angle=40)
mp = Builder()
for x in (-.12, .12): mp.box([x - .035, mast_foot - .045, mastZ - .19], [x + .035, mast_foot + .1, mastZ + .16], 'oak', OAK)
mp.box([-.17, mast_foot + .047, mastZ - .145], [.17, mast_foot + .085, mastZ - .109], 'transom', WORN)
mp.build('rig.mast-partners', rig_root, bevel=.005)
# boom and gaff: local frames start at the jaw/gooseneck, +Z game along the spar; the game poses them
footY = 2.02
tack, clew = [0, footY, -.12], [0, footY + .18, -3.69]
throat, peak = [0, 4.88, -.11], [0, 6.42, -2.63]
def spar(name, a, b, r, jaw):
    A, B = Vector(a), Vector(b); D = B - A; L = D.length; d = D.normalized()
    at = lambda t, lift=.035: list(A + D * t + Vector((0, lift, 0)))
    sp = Builder()
    for k in range(10):
        t0, t1 = -.047 + 1.102 * k / 10, -.047 + 1.102 * (k + 1) / 10
        rr0 = r * (1 - .33 * max(0, t0 - .3) / .75); rr1 = r * (1 - .33 * max(0, t1 - .3) / .75)
        sp.cyl(at(t0), at(t1), rr0, rr1, 10, 'oak', mix3(WORN, OAK, .2 * (k % 3)), caps=k in (0, 9))
    if jaw:
        for side in (-1, 1):
            j0 = A + Vector((side * .07, .035, 0)) - d * .30; j1 = A + Vector((side * .07, .035, 0)) + d * .02
            sp.cyl(list(j0), list(j1), .02, .024, 6, 'oak', OAK, caps=True)
    pivot = bpy.data.objects.new(name + '.pivot', None); S.collection.objects.link(pivot); pivot.parent = rig_root
    pivot.location = G(a); pivot['spar_direction_game'] = [d.x, d.y, d.z]; pivot['length_m'] = L
    ob = sp.build(name, None, smooth_angle=40)
    bpy.context.view_layer.update()
    ob.parent = pivot; ob.matrix_parent_inverse = pivot.matrix_world.inverted()
    return ob
spar('rig.gaff', throat, peak, .052, True)
spar('rig.boom', tack, clew, .058, True)
# stem head and iron shoe
st = Builder()
stem = [[.018, 3.37, .034], [.23, 3.48, .047], [.66, 3.55, .055], [1.15, 3.54, .065], [1.30, 3.48, .049]]
for i in range(1, len(stem)):
    y0, z0, r0 = stem[i - 1]; y1, z1, r1 = stem[i]
    st.cyl([0, y0, z0], [0, y1, z1], r0, r1, 10, 'oak', OAK, caps=i == len(stem) - 1)
    st.cyl([0, y0, z0 + .8 * r0], [0, y1, z1 + .8 * r1], r0 * .4, r1 * .4, 6, 'iron', IRON)
st.build('fittings.stem', hull_root, smooth_angle=40)

# chainplates and deadeyes (static; shrouds and lanyards stay in code)
fit = Builder()
for side in (-1, 1):
    for z in (-.84, mastZ + .12):
        x, y = side * (half_beam(z) + .021), deck_y(z)
        eye = lambda dy, fore=0: [x - side * .061 * dy, y + dy, z + fore]
        fit.cyl(eye(-.11), eye(.223), .029, .023, 6, 'iron', IRON)
        for h in (.23, .425):
            c = eye(h)
            fit.cyl([c[0] - side * .022, c[1], c[2]], [c[0] + side * .022, c[1], c[2]], .058, .055, 12, 'oak', OAK, caps=True)
fit.build('fittings.chainplates', hull_root)
empty('anchor.rig.forestay', [0, 1.237, 3.50], hull_root)
for side in (-1, 1):
    for z in (-.84, mastZ + .12):
        x, y = side * (half_beam(z) + .021), deck_y(z)
        empty(f'anchor.rig.shroud.{"port" if side < 0 else "starboard"}.{"aft" if z < 0 else "fore"}', [x - side * .061 * .425, y + .425, z], hull_root)
empty('anchor.rig.masthead', [0, mastH - .13, mastZ], hull_root)

# ================= lamp housing: stern lantern on its post =================
lantern = [.63, 1.13, STERN + .27]
lp = Builder()
lp.cyl([.72, ty, lantern[2]], [.72, 1.38, lantern[2]], .030, .023, 8, 'oak', OAK, caps=True)
lp.cyl([.72, 1.306, lantern[2]], [.63, 1.306, lantern[2]], .018, .014, 6, 'iron', IRON)
cx, cy, cz = lantern
hw, h0, h1 = .062, cy - .10, cy + .09
for sx in (-1, 1):
    for sz in (-1, 1):
        lp.box([cx + sx * hw - .007, h0, cz + sz * hw - .007], [cx + sx * hw + .007, h1, cz + sz * hw + .007], 'iron', IRON)
lp.box([cx - hw - .012, h0 - .02, cz - hw - .012], [cx + hw + .012, h0, cz + hw + .012], 'iron', IRON)
lp.box([cx - hw - .012, h1, cz - hw - .012], [cx + hw + .012, h1 + .016, cz + hw + .012], 'iron', IRON)
lp.cyl([cx, h1 + .016, cz], [cx, h1 + .075, cz], .07, .012, 8, 'iron', IRON)
lp.cyl([cx, h1 + .08, cz], [cx, h1 + .12, cz], .018, .018, 8, 'iron', IRON)
lamp_root = bpy.data.objects.new('lamp.stern', None); S.collection.objects.link(lamp_root); lamp_root.parent = hull_root
lp.build('lamp.stern.housing', lamp_root, bevel=.002)
gl = Builder()
for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
    pa = [cx + a[0] * hw, h0, cz + a[1] * hw]; pb = [cx + b[0] * hw, h0, cz + b[1] * hw]
    gl.quad(pa, pb, [pb[0], h1, pb[2]], [pa[0], h1, pa[2]], 'lampGlass', (.47, .326, .166))
gl.build('lamp.stern.glass', lamp_root)
empty('lamp.stern.light', lantern, lamp_root)

# ================= naming: G3 nodes become hybrid-list parts =================
ren = {'near.deck.walk': 'deck.walk', 'near.hull.inner': 'hull.inner', 'near.hull.gunwale': 'hull.gunwale', 'near.hull.endplates': 'hull.endplates'}
for old, new in ren.items():
    o = bpy.data.objects.get(old)
    if o: o.name = new
helm_root = bpy.data.objects.new('helm', None); S.collection.objects.link(helm_root); helm_root.parent = hull_root
for o in list(S.objects):
    if o.parent is None and o not in (hull_root,) and o.type in ('MESH', 'EMPTY') and o.name != 'prologue-wreck.model':
        mw = o.matrix_world.copy()
        if o.name.startswith(('helm.', 'pilot.')): o.parent = helm_root if o.name.startswith('helm.') else hull_root
        else: o.parent = hull_root
        o.matrix_world = mw
hull_root['units'] = 'metres'; hull_root['axis'] = '+Y up, +Z bow'; hull_root['version'] = 'v4-prologue-wreck'
hull_root['material_contract'] = 'material name lsm<id>.<key> = engine vessel material id; COLOR_0 = tint (scene-linear); TEXCOORD_0 = plank space (u metres along grain, v across board)'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'G4-authoring.blend'))
print('G4_BUILT', len([o for o in S.objects if o.type == 'MESH']))
