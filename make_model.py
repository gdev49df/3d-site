import bpy, math, random, sys
random.seed(7)
out = sys.argv[-1]

bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, rough=0.7, metal=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 3.0
    return m

M = {
    "rock": mat("Rock", (0.35, 0.33, 0.34), 0.9),
    "grass": mat("Grass", (0.25, 0.55, 0.22), 0.85),
    "sand": mat("Sand", (0.85, 0.75, 0.5), 0.9),
    "water": mat("Water", (0.1, 0.45, 0.65), 0.15),
    "white": mat("White", (0.95, 0.95, 0.92), 0.5),
    "red": mat("Red", (0.8, 0.12, 0.1), 0.5),
    "trunk": mat("Trunk", (0.35, 0.22, 0.12), 0.9),
    "leaf": mat("Leaf", (0.12, 0.45, 0.2), 0.8),
    "glass": mat("Lamp", (1, 0.85, 0.4), 0.2, emit=(1, 0.75, 0.2)),
    "dark": mat("Dark", (0.12, 0.12, 0.14), 0.6),
    "wood": mat("Wood", (0.55, 0.35, 0.18), 0.8),
}

def put(obj, m, smooth=False):
    obj.data.materials.append(M[m])
    if smooth:
        bpy.ops.object.shade_smooth()
    return obj

def cyl(name, r, h, loc, m, verts=16, r2=None, smooth=False):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc)
    o = bpy.context.object; o.name = name
    return put(o, m, smooth)

def box(name, size, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    return put(o, m)

# water disc
cyl("Water", 9, 0.3, (0, 0, -0.65), "water", 64)

# island layers
cyl("IslandRock", 4.6, 1.6, (0, 0, -0.2), "rock", 14, r2=3.4)
cyl("IslandSand", 3.7, 0.35, (0, 0, 0.75), "sand", 14)
cyl("IslandGrass", 3.3, 0.35, (0, 0, 1.05), "grass", 14)

# random rocks around
for i in range(9):
    a = random.uniform(0, 2 * math.pi)
    d = random.uniform(4.2, 5.8)
    s = random.uniform(0.3, 0.7)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s,
        location=(math.cos(a) * d, math.sin(a) * d, -0.3 + s * 0.3))
    o = bpy.context.object; o.name = f"Rock{i}"
    o.scale.z = 0.7
    o.rotation_euler = (random.random(), random.random(), random.random())
    put(o, "rock")

# lighthouse
lx, ly = -0.6, 0.4
base = 1.2
cyl("LH_Base", 0.95, 0.3, (lx, ly, base + 0.15), "rock", 20)
heights = [(0.8, 0.62, "white"), (0.8, 0.54, "red"), (0.8, 0.47, "white"), (0.8, 0.4, "red")]
z = base + 0.3
radii = [0.82, 0.72, 0.62, 0.52, 0.44]
for i in range(4):
    h = 0.85
    cyl(f"LH_{i}", radii[i], h, (lx, ly, z + h / 2), "red" if i % 2 else "white", 24, r2=radii[i + 1], smooth=True)
    z += h
cyl("LH_Deck", 0.75, 0.12, (lx, ly, z + 0.06), "dark", 24)
z += 0.12
cyl("LH_Lamp", 0.34, 0.55, (lx, ly, z + 0.28), "glass", 20, smooth=True)
for k in range(8):
    a = k * math.pi / 4
    cyl(f"LH_Bar{k}", 0.025, 0.55, (lx + math.cos(a) * 0.36, ly + math.sin(a) * 0.36, z + 0.28), "dark", 6)
z += 0.55
cyl("LH_Roof", 0.5, 0.45, (lx, ly, z + 0.22), "red", 24, r2=0.02, smooth=True)
# door and windows
box("LH_Door", (0.3, 0.12, 0.5), (lx + 0.7, ly, base + 0.55), "wood", rot=(0, 0, 0))
for i, zz in enumerate([2.6, 3.6]):
    box(f"LH_Win{i}", (0.12, 0.1, 0.22), (lx + radii[i + 1] - 0.02, ly, base + zz), "dark")

# cottage
cx, cy = 1.6, -0.9
box("Cottage", (1.1, 0.9, 0.7), (cx, cy, 1.22 + 0.35), "white", rot=(0, 0, 0.3))
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.95, radius2=0.0, depth=0.55,
    location=(cx, cy, 1.22 + 0.7 + 0.27), rotation=(0, 0, math.pi / 4 + 0.3))
o = bpy.context.object; o.name = "CottageRoof"; o.scale.y = 0.85; put(o, "red")
box("CottageDoor", (0.22, 0.05, 0.4), (cx + 0.2, cy - 0.5, 1.22 + 0.2), "wood", rot=(0, 0, 0.3))

# trees
def tree(x, y, s=1.0):
    cyl("Trunk", 0.09 * s, 0.5 * s, (x, y, 1.22 + 0.25 * s), "trunk", 8)
    for i, (r, h, dz) in enumerate([(0.55, 0.7, 0.7), (0.42, 0.6, 1.05), (0.28, 0.5, 1.38)]):
        cyl("Leaf", r * s, h * s, (x, y, 1.22 + dz * s), "leaf", 9, r2=0.02)
for (x, y, s) in [(-1.9, -0.9, 1.1), (0.4, 1.9, 0.9), (2.1, 0.9, 1.2), (-1.7, 1.7, 0.8), (0.2, -2.1, 1.0)]:
    tree(x, y, s)

# pier + boat
for i in range(5):
    box(f"Pier{i}", (0.5, 0.9, 0.08), (3.9 + i * 0.52, -1.2, 0.85 - i * 0.0), "wood")
for i in range(3):
    cyl("Post", 0.06, 0.9, (4.2 + i * 1.0, -0.72, 0.5), "trunk", 6)
    cyl("Post", 0.06, 0.9, (4.2 + i * 1.0, -1.68, 0.5), "trunk", 6)

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.5, location=(6.9, -2.6, -0.4))
o = bpy.context.object; o.name = "Boat"; o.scale = (1.3, 0.5, 0.35); o.rotation_euler = (0, 0, 0.4)
put(o, "red", smooth=True)
cyl("Mast", 0.03, 1.1, (6.9, -2.6, 0.2), "trunk", 6)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.5, radius2=0.5, depth=0.02, location=(7.1, -2.55, 0.35), rotation=(math.pi / 2, 0, 0.4))
o = bpy.context.object; o.name = "Sail"; o.scale = (0.9, 1.0, 1.0); put(o, "white")

# lighting + camera for preview
bpy.ops.object.light_add(type="SUN", location=(5, -5, 10))
bpy.context.object.data.energy = 3.5
bpy.context.object.rotation_euler = (math.radians(50), 0, math.radians(35))
bpy.ops.object.camera_add(location=(13, -13, 9))
cam = bpy.context.object
cam.rotation_euler = (math.radians(63), 0, math.radians(45))
bpy.context.scene.camera = cam
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.78, 0.95, 1)
bpy.context.scene.world = w

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1000, 700
sc.render.filepath = "/home/claude/build/preview.png"
bpy.ops.render.render(write_still=True)

# export only meshes
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True)
print("EXPORTED", out)
