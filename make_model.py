import bpy, bmesh, math, random, sys
from mathutils import Vector
random.seed(11)
out = sys.argv[-1]
WATER_Z = -0.5

bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, rough=0.7, metal=0.0, emit=None, strength=3.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

M = {
    "rock": mat("Rock", (0.33, 0.31, 0.32), 0.95),
    "rock2": mat("RockLight", (0.5, 0.48, 0.46), 0.95),
    "grass": mat("Grass", (0.24, 0.55, 0.2), 0.9),
    "grass2": mat("GrassDark", (0.15, 0.4, 0.15), 0.9),
    "sand": mat("Sand", (0.86, 0.76, 0.5), 0.95),
    "water": mat("Water", (0.06, 0.38, 0.6), 0.2),
    "foam": mat("Foam", (0.95, 0.98, 1.0), 0.6),
    "white": mat("White", (0.95, 0.95, 0.92), 0.5),
    "red": mat("Red", (0.78, 0.1, 0.09), 0.5),
    "trunk": mat("Trunk", (0.33, 0.2, 0.11), 0.9),
    "leaf": mat("Leaf", (0.1, 0.42, 0.18), 0.85),
    "leaf2": mat("LeafLight", (0.3, 0.6, 0.2), 0.85),
    "glass": mat("Lamp", (1, 0.85, 0.4), 0.2, emit=(1, 0.75, 0.2)),
    "dark": mat("Dark", (0.1, 0.1, 0.13), 0.6),
    "wood": mat("Wood", (0.55, 0.35, 0.18), 0.8),
    "wood2": mat("WoodDark", (0.38, 0.23, 0.12), 0.85),
    "blue": mat("Blue", (0.15, 0.35, 0.75), 0.5),
    "yellow": mat("Yellow", (0.95, 0.8, 0.15), 0.5),
    "pink": mat("Pink", (0.95, 0.45, 0.6), 0.5),
    "metal": mat("Metal", (0.35, 0.37, 0.4), 0.4, metal=0.8),
    "window": mat("Window", (0.55, 0.8, 0.95), 0.1, emit=(0.4, 0.7, 1.0), strength=0.6),
}

def put(obj, m, smooth=False):
    obj.data.materials.append(M[m])
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def cyl(name, r, h, loc, m, verts=16, r2=None, smooth=False, rot=(0, 0, 0)):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    return put(o, m, smooth)

def box(name, size, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    return put(o, m)

def ico(name, r, loc, m, scale=(1, 1, 1), sub=1, rot=(0, 0, 0), smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = scale
    return put(o, m, smooth)

def torus(name, R, r, loc, m, major=32, minor=8):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=major,
                                     minor_segments=minor, location=loc)
    o = bpy.context.object; o.name = name
    return put(o, m)

def jitter(obj, amt):
    bm = bmesh.new(); bm.from_mesh(obj.data)
    for v in bm.verts:
        v.co += Vector((random.uniform(-amt, amt), random.uniform(-amt, amt), random.uniform(-amt, amt)))
    bm.to_mesh(obj.data); bm.free()

# ---------------- WATER: big wavy grid to the horizon ----------------
N, HALF = 72, 80
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=N, y_segments=N, size=1.0)
xs = [v.co.x for v in bm.verts]
k = HALF / max(abs(min(xs)), abs(max(xs)))
for v in bm.verts:
    v.co.x *= k; v.co.y *= k; v.co.z = WATER_Z
bmesh.ops.triangulate(bm, faces=bm.faces[:])
wm = bpy.data.meshes.new("Water")
bm.to_mesh(wm); bm.free()
water = bpy.data.objects.new("Water", wm)
bpy.context.collection.objects.link(water)
put(water, "water")

# ---------------- ISLAND ----------------
bpy.ops.mesh.primitive_cone_add(vertices=22, radius1=4.6, radius2=3.4, depth=1.6, location=(0, 0, -0.2))
rk = bpy.context.object; rk.name = "IslandRock"
bm = bmesh.new(); bm.from_mesh(rk.data)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
for v in bm.verts:
    if abs(v.co.z) < 0.79 or True:
        a = math.atan2(v.co.y, v.co.x)
        d = 1 + 0.07 * math.sin(a * 5) + 0.05 * math.sin(a * 11 + 1)
        if abs(v.co.z) < 0.79:
            v.co.x *= d; v.co.y *= d
            v.co.z += random.uniform(-0.08, 0.08)
bm.to_mesh(rk.data); bm.free()
put(rk, "rock")

# cliff lighter strata bands
for i, (rr, zz) in enumerate([(4.35, -0.55), (4.0, -0.05), (3.7, 0.35)]):
    cyl(f"Strata{i}", rr, 0.08, (0, 0, zz), "rock2", 22)

cyl("IslandSand", 3.75, 0.35, (0, 0, 0.75), "sand", 22)
cyl("IslandGrass", 3.3, 0.35, (0, 0, 1.05), "grass", 22)
cyl("GrassRim", 3.32, 0.06, (0, 0, 1.2), "grass2", 22)

# foam rings on the water
torus("Foam1", 4.35, 0.17, (0, 0, WATER_Z), "foam", 40)
torus("Foam2", 5.0, 0.09, (0, 0, WATER_Z), "foam", 40)

# scattered boulders
for i in range(16):
    a = random.uniform(0, 2 * math.pi)
    d = random.uniform(4.3, 7.5)
    s = random.uniform(0.25, 0.8)
    o = ico(f"Boulder{i}", s, (math.cos(a) * d, math.sin(a) * d, WATER_Z + s * 0.25), "rock",
            scale=(1, 1, 0.7), rot=(random.random(), random.random(), random.random()))
    jitter(o, s * 0.12)
    if d < 5.8:
        torus(f"BoulderFoam{i}", s * 1.1, 0.05, (math.cos(a) * d, math.sin(a) * d, WATER_Z), "foam", 12, 6)

# ---------------- LIGHTHOUSE ----------------
lx, ly = -0.6, 0.4
base = 1.2
cyl("LH_Base", 0.98, 0.3, (lx, ly, base + 0.15), "rock2", 24)
cyl("LH_BaseRing", 1.05, 0.08, (lx, ly, base + 0.04), "rock", 24)
z = base + 0.3
radii = [0.82, 0.72, 0.62, 0.52, 0.44]
for i in range(4):
    h = 0.85
    cyl(f"LH_{i}", radii[i], h, (lx, ly, z + h / 2), "red" if i % 2 else "white", 28, r2=radii[i + 1], smooth=True)
    z += h
# door with frame and arch
box("LH_DoorFrame", (0.12, 0.42, 0.62), (lx + 0.8, ly, base + 0.6), "dark")
box("LH_Door", (0.14, 0.34, 0.54), (lx + 0.82, ly, base + 0.58), "wood")
cyl("LH_DoorArch", 0.21, 0.14, (lx + 0.82, ly, base + 0.85), "wood", 12, rot=(0, math.pi / 2, 0))
ico("LH_Knob", 0.03, (lx + 0.9, ly + 0.1, base + 0.58), "yellow")
# windows on several sides, with frames
for i, (zz, ang) in enumerate([(1.0, 0.9), (1.9, -0.8), (2.7, 2.2), (3.0, -2.4), (1.6, 3.5)]):
    rr = radii[min(int((zz - 0.3) / 0.85), 3)] - 0.1
    wx, wy = lx + math.cos(ang) * rr, ly + math.sin(ang) * rr
    box(f"LH_WinFrame{i}", (0.2, 0.2, 0.34), (wx, wy, base + zz), "dark", rot=(0, 0, ang))
    box(f"LH_Win{i}", (0.22, 0.14, 0.26), (wx + math.cos(ang) * 0.03, wy + math.sin(ang) * 0.03, base + zz), "window", rot=(0, 0, ang))
# balcony
cyl("LH_Deck", 0.8, 0.12, (lx, ly, z + 0.06), "dark", 28)
torus("LH_RailTop", 0.76, 0.025, (lx, ly, z + 0.38), "dark", 32, 6)
for kx in range(16):
    a = kx * math.pi / 8
    cyl(f"LH_Rail{kx}", 0.018, 0.3, (lx + math.cos(a) * 0.76, ly + math.sin(a) * 0.76, z + 0.24), "dark", 6)
z += 0.12
cyl("LH_Lamp", 0.34, 0.55, (lx, ly, z + 0.28), "glass", 20, smooth=True)
for kx in range(8):
    a = kx * math.pi / 4
    cyl(f"LH_Bar{kx}", 0.022, 0.58, (lx + math.cos(a) * 0.36, ly + math.sin(a) * 0.36, z + 0.28), "dark", 6)
cyl("LH_Collar", 0.42, 0.06, (lx, ly, z + 0.57), "dark", 20)
z += 0.58
cyl("LH_Roof", 0.52, 0.5, (lx, ly, z + 0.25), "red", 24, r2=0.03, smooth=True)
cyl("LH_Rod", 0.015, 0.35, (lx, ly, z + 0.65), "dark", 6)
ico("LH_Ball", 0.045, (lx, ly, z + 0.84), "yellow")
box("LH_Vane", (0.24, 0.01, 0.07), (lx, ly, z + 0.75), "dark")

# ---------------- COTTAGE ----------------
cx, cy, th = 1.7, -1.0, 0.3
c, s_ = math.cos(th), math.sin(th)
def cw(x, y, z):
    return (cx + x * c - y * s_, cy + x * s_ + y * c, z)
box("Cottage", (1.1, 0.9, 0.7), cw(0, 0, 1.22 + 0.35), "white", rot=(0, 0, th))
box("CottageBase", (1.18, 0.98, 0.14), cw(0, 0, 1.3), "rock2", rot=(0, 0, th))
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.98, radius2=0.0, depth=0.55,
                                location=(cx, cy, 1.22 + 0.7 + 0.27), rotation=(0, 0, math.pi / 4 + th))
o = bpy.context.object; o.name = "CottageRoof"; o.scale.y = 0.85; put(o, "red")
box("Chimney", (0.14, 0.14, 0.4), cw(0.25, 0.12, 2.25), "rock2", rot=(0, 0, th))
box("ChimneyCap", (0.19, 0.19, 0.04), cw(0.25, 0.12, 2.47), "dark", rot=(0, 0, th))
box("CottageDoor", (0.24, 0.06, 0.42), cw(0.18, -0.47, 1.22 + 0.21), "wood", rot=(0, 0, th))
box("DoorStep", (0.34, 0.16, 0.05), cw(0.18, -0.55, 1.26), "rock", rot=(0, 0, th))
for i, (lx_, ly_, rz) in enumerate([(-0.28, -0.46, 0), (0.56, 0.0, math.pi / 2), (-0.56, 0.0, math.pi / 2)]):
    box(f"CotWinFrame{i}", (0.26, 0.05, 0.26), cw(lx_, ly_, 1.22 + 0.4), "wood2", rot=(0, 0, th + rz))
    box(f"CotWin{i}", (0.2, 0.06, 0.2), cw(lx_, ly_, 1.22 + 0.4), "window", rot=(0, 0, th + rz))
ico("Flowerbox", 0.001, cw(-0.28, -0.52, 1.5), "pink")
for i in range(5):
    ico(f"Bloom{i}", 0.04, cw(-0.38 + i * 0.05, -0.52, 1.5), random.choice(["pink", "yellow", "red"]))

# fence around cottage garden
for i in range(14):
    a = i * 2 * math.pi / 14
    if 4.4 < a < 5.2:
        continue  # gate gap
    fx, fy = cx + math.cos(a) * 1.35, cy + math.sin(a) * 1.35
    if math.hypot(fx - lx, fy - ly) < 1.6 or math.hypot(fx, fy) > 3.1:
        continue
    box(f"FencePost{i}", (0.06, 0.06, 0.32), (fx, fy, 1.38), "white")
    a2 = (i + 0.5) * 2 * math.pi / 14
    if not (4.4 < a2 < 5.2):
        mx, my = cx + math.cos(a2) * 1.35, cy + math.sin(a2) * 1.35
        box(f"FenceRail{i}", (0.04, 0.36, 0.04), (mx, my, 1.45), "white", rot=(0, 0, a2 + math.pi / 2))

# ---------------- VEGETATION ----------------
def pine(x, y, s=1.0):
    cyl("PineTrunk", 0.09 * s, 0.5 * s, (x, y, 1.22 + 0.25 * s), "trunk", 8)
    for (r, h, dz) in [(0.58, 0.7, 0.7), (0.45, 0.6, 1.05), (0.3, 0.5, 1.4), (0.16, 0.35, 1.7)]:
        cyl("PineLeaf", r * s, h * s, (x, y, 1.22 + dz * s), "leaf", 9, r2=0.02)

def oak(x, y, s=1.0):
    cyl("OakTrunk", 0.11 * s, 0.7 * s, (x, y, 1.22 + 0.35 * s), "trunk", 8)
    jit = lambda: random.uniform(-0.1, 0.1)
    for (dx, dy, dz, r, m) in [(0, 0, 1.0, 0.55, "leaf"), (0.3, 0.1, 0.85, 0.4, "leaf2"),
                               (-0.28, -0.1, 0.88, 0.4, "leaf"), (0.05, 0.28, 1.2, 0.35, "leaf2")]:
        ico("OakCrown", r * s, (x + dx * s, y + dy * s, 1.22 + dz * s), m, sub=1)

for (x, y, s) in [(-2.0, -0.9, 1.15), (0.5, 2.0, 0.95), (2.4, 1.2, 1.2), (-1.7, 1.8, 0.85), (0.1, -2.2, 1.0), (-2.5, 0.4, 0.8)]:
    pine(x, y, s)
oak(-1.0, -2.0, 1.0)
oak(2.6, -2.0, 0.8)

def free(x, y, r=0.3):
    if math.hypot(x - lx, y - ly) < 1.2 + r: return False
    if math.hypot(x - cx, y - cy) < 1.0 + r: return False
    return True

for i in range(16):
    for _ in range(20):
        a = random.uniform(0, 2 * math.pi); d = random.uniform(1.0, 3.05)
        x, y = math.cos(a) * d, math.sin(a) * d
        if free(x, y, 0.3): break
    s = random.uniform(0.15, 0.3)
    ico(f"Bush{i}", s, (x, y, 1.22 + s * 0.5), random.choice(["leaf", "grass2", "leaf2"]), scale=(1, 1, 0.8))
for i in range(40):
    for _ in range(20):
        a = random.uniform(0, 2 * math.pi); d = random.uniform(0.8, 3.15)
        x, y = math.cos(a) * d, math.sin(a) * d
        if free(x, y, 0.1): break
    m = random.choice(["yellow", "pink", "white", "blue"])
    cyl(f"Stem{i}", 0.008, 0.12, (x, y, 1.28), "leaf", 4)
    ico(f"Flower{i}", 0.04, (x, y, 1.36), m)
for i in range(50):
    a = random.uniform(0, 2 * math.pi); d = random.uniform(0.5, 3.2)
    x, y = math.cos(a) * d, math.sin(a) * d
    if free(x, y, 0.05):
        cyl(f"Tuft{i}", 0.035, 0.18, (x, y, 1.3), "leaf2", 4, r2=0.0)

# path of stepping stones: lighthouse door -> cottage -> pier
path = [(lx + 1.15, ly - 0.1), (0.7, -0.4), (1.1, -0.9), (2.3, -1.65), (2.9, -1.6), (3.3, -1.35)]
for i, (px, py) in enumerate(path):
    cyl(f"Stone{i}", 0.2, 0.05, (px, py, 1.25), "rock2", 8)

# beach pebbles & shells
for i in range(14):
    a = random.uniform(0, 2 * math.pi); d = random.uniform(3.35, 3.6)
    ico(f"Pebble{i}", random.uniform(0.04, 0.09), (math.cos(a) * d, math.sin(a) * d, 0.95), "rock2", scale=(1, 1, 0.6))

# ---------------- PIER ----------------
deck_z = 0.38
for i in range(8):
    box(f"PierPlank{i}", (0.5, 1.0, 0.07), (3.45 + i * 0.5, -1.35, deck_z), "wood")
for i in range(0, 4):
    for sx in (-0.88, -1.82):
        cyl(f"PierPost{i}{sx}", 0.065, 1.6, (3.7 + i * 1.1, sx, deck_z - 0.5), "wood2", 8)
        ico("PostCap", 0.07, (3.7 + i * 1.1, sx, deck_z + 0.32), "wood2")
box("PierRailA", (4.4, 0.04, 0.04), (5.65, -0.88, deck_z + 0.28), "wood2")
box("PierRailB", (4.4, 0.04, 0.04), (5.65, -1.82, deck_z + 0.28), "wood2")
for i in range(4):
    cyl(f"PierRailPost{i}", 0.04, 0.34, (3.7 + i * 1.1, -0.88, deck_z + 0.2), "wood2", 6)
    cyl(f"PierRailPostB{i}", 0.04, 0.34, (3.7 + i * 1.1, -1.82, deck_z + 0.2), "wood2", 6)
# steps from sand to pier
box("Step1", (0.5, 1.0, 0.12), (3.2, -1.35, 0.62), "rock2")
box("Step2", (0.5, 1.0, 0.12), (3.05, -1.35, 0.86), "rock2")
# lantern, barrels, crates
cyl("LanternPost", 0.04, 0.9, (7.2, -0.9, deck_z + 0.45), "dark", 6)
ico("LanternLamp", 0.1, (7.2, -0.9, deck_z + 0.98), "glass", sub=2, smooth=True)
for i, (bx, by) in enumerate([(6.6, -1.6), (6.95, -1.7)]):
    cyl(f"Barrel{i}", 0.17, 0.4, (bx, by, deck_z + 0.24), "wood2", 12)
    cyl(f"BarrelBand{i}", 0.18, 0.04, (bx, by, deck_z + 0.14), "metal", 12)
    cyl(f"BarrelBand2{i}", 0.18, 0.04, (bx, by, deck_z + 0.34), "metal", 12)
box("Crate1", (0.36, 0.36, 0.36), (6.3, -1.0, deck_z + 0.22), "wood", rot=(0, 0, 0.2))
box("Crate2", (0.28, 0.28, 0.28), (6.33, -1.0, deck_z + 0.54), "wood", rot=(0, 0, 0.7))
cyl("Bollard", 0.06, 0.2, (7.35, -1.55, deck_z + 0.14), "dark", 8)

# ---------------- BOATS ----------------
ico("Boat", 0.5, (7.4, -3.3, WATER_Z + 0.05), "red", scale=(1.4, 0.5, 0.36), rot=(0, 0, 0.5), smooth=True)
ico("BoatStripe", 0.5, (7.4, -3.3, WATER_Z + 0.2), "white", scale=(1.38, 0.47, 0.12), rot=(0, 0, 0.5), smooth=True)
cyl("Mast", 0.03, 1.3, (7.4, -3.3, 0.2), "wood2", 6)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.55, radius2=0.55, depth=0.02,
                                location=(7.65, -3.25, 0.4), rotation=(math.pi / 2, 0, 0.5))
o = bpy.context.object; o.name = "Sail"; o.scale = (0.9, 1.0, 1.0); put(o, "white")
box("SailFlag", (0.2, 0.02, 0.1), (7.4, -3.3, 0.9), "red", rot=(0, 0, 0.5))
# rowboat by the pier
ico("Rowboat", 0.45, (5.2, -2.7, WATER_Z + 0.05), "wood", scale=(1.3, 0.5, 0.3), rot=(0, 0, -0.15), smooth=True)
box("RowSeat", (0.06, 0.4, 0.04), (5.2, -2.7, WATER_Z + 0.2), "wood2", rot=(0, 0, -0.15))
box("Oar", (0.8, 0.03, 0.02), (5.15, -2.5, WATER_Z + 0.25), "wood2", rot=(0, 0, -0.15))
# buoys
for i, (bx, by) in enumerate([(-6.2, -3.2), (-6.8, 2.5), (5.8, 5.4), (-3.0, -6.4), (2.5, 6.8)]):
    cyl(f"Buoy{i}", 0.17, 0.3, (bx, by, WATER_Z + 0.1), "red", 10, r2=0.13, smooth=True)
    cyl(f"BuoyBand{i}", 0.155, 0.08, (bx, by, WATER_Z + 0.1), "white", 10)
    ico(f"BuoyTop{i}", 0.06, (bx, by, WATER_Z + 0.32), "yellow")

# ---------------- SEAGULLS ----------------
def gull(name, x, y, z, rz=0.0, flying=False):
    ico(f"{name}Body", 0.1, (x, y, z), "white", scale=(1.6, 0.8, 0.8), rot=(0, 0, rz))
    ico(f"{name}Head", 0.05, (x + math.cos(rz) * 0.17, y + math.sin(rz) * 0.17, z + 0.06), "white")
    cone = cyl(f"{name}Beak", 0.02, 0.06, (x + math.cos(rz) * 0.23, y + math.sin(rz) * 0.23, z + 0.06), "yellow", 4, r2=0.0,
               rot=(0, math.pi / 2, rz))
    for sd in (-1, 1):
        ang = 0.5 if flying else 0.1
        box(f"{name}Wing{sd}", (0.16, 0.3, 0.02),
            (x - math.sin(rz) * sd * 0.18, y + math.cos(rz) * sd * 0.18, z + (0.04 if flying else 0)),
            "white", rot=(sd * -ang, 0, rz))
gull("GullA", 7.2, -0.55, deck_z + 0.5, 0.8)
gull("GullB", 3.4, -1.0, deck_z + 0.55, 2.4)
gull("GullC", lx + 2.0, ly + 1.0, 5.2, 0.3, True)
gull("GullD", lx - 1.6, ly - 0.6, 5.7, 3.5, True)

# ---------------- PREVIEW ----------------
bpy.ops.object.light_add(type="SUN", location=(5, -5, 10))
bpy.context.object.data.energy = 4
bpy.context.object.rotation_euler = (math.radians(50), 0, math.radians(35))
bpy.ops.object.empty_add(location=(0, 0, 1.8)); tgt = bpy.context.object
bpy.ops.object.camera_add(location=(15, -15, 8)); cam = bpy.context.object
t = cam.constraints.new("TRACK_TO"); t.target = tgt
t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
bpy.context.scene.camera = cam
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.78, 0.95, 1)
bpy.context.scene.world = w
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 1100, 750
sc.render.filepath = "/home/claude/build/preview2.png"
bpy.ops.render.render(write_still=True)

for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA", "EMPTY"):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True)
print("EXPORTED", out)
