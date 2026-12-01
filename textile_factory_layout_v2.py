# -*- coding: utf-8 -*-
"""
Textile Production Line Factory Layout
Blender 3.6 / 4.0+

Run this script from Blender's Scripting workspace or with:
    blender --background --python textile_factory_layout.py

Units are metres. The scene is intentionally schematic: machine meshes are
accurate rectangular placeholders using their stated footprint dimensions.
"""
import bpy
import math
from mathutils import Vector

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
FACTORY_W = 50.0
FACTORY_D = 30.0
FLOOR_Z = 0.0
MACHINE_H = 1.25

# Keep all generated content under one top-level collection.
ROOT_COLLECTION = "TEXTILE_FACTORY_LAYOUT"
COLLECTION_GROUPS = {
    'Layout': ['01_Floor_Zones', '05_Labels', '07_Reference'],
    'Machinery': ['02_Machines', '06_Sample_Product'],
    'Piping': ['03_HVAC', '08_Piping'],
    'Infrastructure': ['04_Lighting', '09_Infrastructure'],
}

# -----------------------------------------------------------------------------
# Collection and scene management
# -----------------------------------------------------------------------------
def get_or_create_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target = parent or bpy.context.scene.collection
    if col.name not in target.children:
        target.children.link(col)
    return col


def clear_generated_content():
    root = bpy.data.collections.get(ROOT_COLLECTION)
    if root:
        # Remove generated objects and all nested collections recursively.
        for obj in list(root.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        def remove_collection_tree(col):
            for child in list(col.children):
                remove_collection_tree(child)
            for parent in list(col.users_scene):
                parent.collection.children.unlink(col)
            for parent in list(bpy.data.collections):
                if col.name in parent.children:
                    parent.children.unlink(col)
            bpy.data.collections.remove(col)
        remove_collection_tree(root)


def setup_scene():
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    # Eevee engine identifier changed in Blender 4.2.
    available_engines = {item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items}
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in available_engines else 'BLENDER_EEVEE'
    scene.world.color = (0.035, 0.045, 0.055)
    scene.world.use_nodes = True
    clear_generated_content()
    root = get_or_create_collection(ROOT_COLLECTION)
    # Required nested hierarchy: Layout, Machinery, Piping, Infrastructure.
    cols = {}
    for group, children in COLLECTION_GROUPS.items():
        parent = get_or_create_collection(group, root)
        for name in children:
            cols[name] = get_or_create_collection(name, parent)
    return scene, root, cols

# -----------------------------------------------------------------------------
# Materials
# -----------------------------------------------------------------------------
def make_material(name, color, metallic=0.0, roughness=0.55):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def get_wool_worsted_pinstripe():
    """Use the previous-turn material when present; create a fallback otherwise."""
    mat = bpy.data.materials.get("Wool_Worsted_Pinstripe")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Wool_Worsted_Pinstripe")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexNoise")
    ramp = nodes.new("ShaderNodeValToRGB")
    mapping = nodes.new("ShaderNodeMapping")
    coord = nodes.new("ShaderNodeTexCoord")
    tex.inputs["Scale"].default_value = 38.0
    tex.inputs["Detail"].default_value = 3.0
    ramp.color_ramp.elements[0].color = (0.06, 0.025, 0.012, 1)
    ramp.color_ramp.elements[1].color = (0.62, 0.28, 0.05, 1)
    bsdf.inputs["Roughness"].default_value = 0.82
    links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

# -----------------------------------------------------------------------------
# Geometry helpers
# -----------------------------------------------------------------------------
def link_object(obj, collection):
    # New objects are linked to the active collection by default. Move them.
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def add_box(name, location, dimensions, material, collection, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("Small edge bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
    link_object(obj, collection)
    return obj


def add_cylinder(name, location, radius, depth, material, collection, rotation=(0, 0, 0), vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                        location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    link_object(obj, collection)
    return obj


def add_pipe_between(name, start, end, radius, material, collection, vertices=24):
    """Create a cylindrical pipe between two 3D points."""
    a, b = Vector(start), Vector(end)
    delta = b - a
    midpoint = (a + b) * 0.5
    obj = add_cylinder(name, midpoint, radius, delta.length, material, collection, vertices=vertices)
    obj.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    return obj


def add_text(name, body, location, size, material, collection, rotation=(math.pi/2, 0, 0), align='CENTER'):
    bpy.ops.object.text_add(location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.data.body = body
    obj.data.align_x = align
    obj.data.align_y = 'CENTER'
    obj.data.size = size
    obj.data.extrude = 0.012
    obj.data.bevel_depth = 0.004
    obj.data.materials.append(material)
    link_object(obj, collection)
    return obj

# -----------------------------------------------------------------------------
# Materials
# -----------------------------------------------------------------------------
def build_materials():
    return {
        'floor_base': make_material('Epoxy_Factory_Base', (0.12, 0.14, 0.16), roughness=0.34),
        'prep': make_material('Epoxy_Zone_01_Prep_BlueGrey', (0.18, 0.30, 0.36), roughness=0.28),
        'weaving': make_material('Epoxy_Zone_02_Weaving_GreenGrey', (0.22, 0.36, 0.28), roughness=0.28),
        'finishing': make_material('Epoxy_Zone_03_Finishing_YellowGrey', (0.48, 0.43, 0.23), roughness=0.30),
        'qc': make_material('Epoxy_Zone_04_QC_LightGrey', (0.72, 0.74, 0.70), roughness=0.27),
        'machine': make_material('Machine_Dark_Metal', (0.075, 0.09, 0.105), metallic=0.55, roughness=0.30),
        'machine_light': make_material('Machine_Safety_Yellow', (0.85, 0.48, 0.045), metallic=0.15, roughness=0.38),
        'steel': make_material('HVAC_and_Steel', (0.34, 0.39, 0.43), metallic=0.75, roughness=0.24),
        'light': make_material('Industrial_Light_White', (0.9, 0.95, 1.0), roughness=0.2),
        'label': make_material('Label_White', (0.95, 0.98, 1.0), roughness=0.3),
        'black': make_material('Label_Dark', (0.02, 0.025, 0.03), roughness=0.45),
        'wool': get_wool_worsted_pinstripe(),
        'fire_red': make_material('Fire_Suppression_Red', (0.75, 0.025, 0.015), metallic=0.35, roughness=0.28),
        'air_blue': make_material('Compressed_Air_Blue', (0.02, 0.16, 0.85), metallic=0.4, roughness=0.25),
        'steam_yellow': make_material('Steam_Heat_Yellow', (0.95, 0.58, 0.02), metallic=0.35, roughness=0.25),
        'silver': make_material('Steam_Heat_Silver', (0.65, 0.70, 0.76), metallic=0.85, roughness=0.2),
        'glass': make_material('Control_Room_Glass', (0.08, 0.42, 0.58), metallic=0.05, roughness=0.08),
        'rack': make_material('Warehouse_Rack_Steel', (0.12, 0.16, 0.20), metallic=0.75, roughness=0.28),
        'safety_yellow': make_material('Safety_Walkway_Yellow', (1.0, 0.62, 0.015), metallic=0.05, roughness=0.38),
        'concrete': make_material('Infrastructure_Concrete', (0.28, 0.30, 0.32), roughness=0.7),
    }

# -----------------------------------------------------------------------------
# Factory floor and zones
# -----------------------------------------------------------------------------
def build_floor(cols, mats):
    # Main slab, with four epoxy zone slabs arranged along X.
    add_box('Factory_Floor_Base', (0, 0, -0.12), (FACTORY_W, FACTORY_D, 0.24), mats['floor_base'], cols['01_Floor_Zones'], 0.03)
    zones = [
        ('Zone_01_Prep', 'PREP\nآماده‌سازی', -18.75, 12.5, mats['prep']),
        ('Zone_02_Weaving', 'WEAVING\nبافندگی', -6.25, 12.5, mats['weaving']),
        ('Zone_03_Finishing', 'FINISHING\nتکمیل و رنگرزی', 6.25, 12.5, mats['finishing']),
        ('Zone_04_QC_Packing', 'QC / PACKING\nکنترل کیفیت / بسته‌بندی', 18.75, 12.5, mats['qc']),
    ]
    for name, label, cx, width, mat in zones:
        add_box(name, (cx, 0, 0.02), (width - 0.18, FACTORY_D - 0.18, 0.08), mat, cols['01_Floor_Zones'], 0.04)
        add_text(name + '_Label', label, (cx, 11.5, 0.12), 0.95, mats['label'], cols['05_Labels'])
        # Boundary stripe at each zone start.
        if cx != -18.75:
            boundary_x = cx - width / 2.0
            add_box(name + '_Boundary', (boundary_x, 0, 0.11), (0.12, FACTORY_D - 0.3, 0.025), mats['black'], cols['01_Floor_Zones'], 0.01)

# -----------------------------------------------------------------------------
# Machines
# -----------------------------------------------------------------------------
def build_machines(cols, mats):
    mc = cols['02_Machines']
    # Zone 1: Warp Sizing, exact footprint 15 x 3 m.
    add_box('Warp_Sizing_Machine_15x3m', (-18.75, -1.0, MACHINE_H/2), (3.0, 15.0, MACHINE_H), mats['machine'], mc, 0.14)
    add_box('Warp_Sizing_Safety_Rail', (-16.95, -1.0, 0.8), (0.10, 15.4, 1.6), mats['machine_light'], mc, 0.03)
    add_text('Warp_Sizing_Label', 'Warp Sizing | دستگاه آهارزنی', (-18.75, -1.0, 1.34), 0.38, mats['label'], cols['05_Labels'])

    # Zone 2: six Rapier Looms, each exact footprint 3 x 2.5 m.
    loom_ys = [-11.25, -6.75, -2.25, 2.25, 6.75, 11.25]
    for i, y in enumerate(loom_ys, 1):
        add_box(f'Rapier_Loom_{i:02d}_3x2.5m', (-6.25, y, MACHINE_H/2), (2.5, 3.0, MACHINE_H), mats['machine'], mc, 0.10)
        add_box(f'Rapier_Loom_{i:02d}_Top', (-6.25, y, 1.42), (1.65, 2.4, 0.12), mats['machine_light'], mc, 0.04)
        add_text(f'Rapier_Loom_{i:02d}_Label', f'L{i}', (-4.95, y, 1.5), 0.34, mats['label'], cols['05_Labels'])
    add_text('Weaving_Label', '6 × Rapier Looms | ۶ دستگاه لوم راپیر', (-6.25, 0, 0.14), 0.42, mats['label'], cols['05_Labels'])

    # Zone 3: Stenter, exact footprint 25 x 4 m.
    add_box('Stenter_Machine_25x4m', (6.25, 0, MACHINE_H/2), (4.0, 25.0, MACHINE_H), mats['machine'], mc, 0.15)
    # Modular heated chambers distributed along the stenter's 25 m axis.
    for i in range(8):
        y = -10.5 + i * 3.0
        add_box(f'Stenter_Heated_Chamber_{i+1:02d}', (6.25, y, 1.38), (3.45, 2.5, 0.22), mats['machine_light'], mc, 0.03)
    add_text('Stenter_Label', 'Stenter Machine | دستگاه استنتر', (6.25, 0, 1.38), 0.42, mats['label'], cols['05_Labels'])

    # Zone 4: inspection table and roll wrapper, schematic dimensions.
    add_box('Inspection_Table_6x2m', (18.5, -3.0, 0.95), (6.0, 2.0, 0.18), mats['machine'], mc, 0.06)
    for x in (16.0, 21.0):
        for y in (-3.75, -2.25):
            add_box('Inspection_Table_Leg', (x, y, 0.45), (0.16, 0.16, 0.9), mats['steel'], mc, 0.02)
    add_text('Inspection_Label', 'Inspection Table | میز بازرسی', (18.5, -1.6, 1.1), 0.34, mats['label'], cols['05_Labels'])

    add_box('Roll_Wrapper_4x2.5m', (18.5, 5.0, 0.85), (4.0, 2.5, 1.7), mats['machine'], mc, 0.13)
    add_cylinder('Roll_Wrapper_Drum', (18.5, 5.0, 1.25), 0.82, 2.25, mats['steel'], mc, rotation=(math.pi/2, 0, 0))
    add_text('Roll_Wrapper_Label', 'Roll Wrapper | رول‌پیچ', (18.5, 6.45, 1.8), 0.34, mats['label'], cols['05_Labels'])

# -----------------------------------------------------------------------------
# Advanced industrial features
# -----------------------------------------------------------------------------
def build_control_room(cols, mats):
    infra = cols['09_Infrastructure']
    # Elevated office deck at 3 m, positioned on the north side overlooking weaving/finishing.
    add_box('Control_Room_Elevated_Deck', (0.0, 10.5, 3.0), (12.0, 5.0, 0.30), mats['concrete'], infra, 0.06)
    for x in (-5.5, 5.5):
        for y in (8.5, 12.5):
            add_box('Control_Room_Support_Column', (x, y, 1.5), (0.35, 0.35, 3.0), mats['steel'], infra, 0.04)
    # Glass walls and roof are intentionally thin and transparent-looking from the overview.
    add_box('Control_Room_Glass_Front', (0.0, 8.05, 5.25), (11.8, 0.08, 4.2), mats['glass'], infra, 0.02)
    add_box('Control_Room_Glass_Back', (0.0, 12.95, 5.25), (11.8, 0.08, 4.2), mats['glass'], infra, 0.02)
    add_box('Control_Room_Glass_Left', (-5.85, 10.5, 5.25), (0.08, 4.8, 4.2), mats['glass'], infra, 0.02)
    add_box('Control_Room_Glass_Right', (5.85, 10.5, 5.25), (0.08, 4.8, 4.2), mats['glass'], infra, 0.02)
    add_box('Control_Room_Roof', (0.0, 10.5, 7.38), (12.0, 5.0, 0.18), mats['steel'], infra, 0.03)
    add_box('Control_Room_Desk', (0.0, 11.5, 3.75), (7.0, 1.1, 0.18), mats['machine'], infra, 0.03)
    add_text('Control_Room_Label', 'CONTROL ROOM | اتاق کنترل', (0.0, 8.0, 5.2), 0.42, mats['label'], cols['05_Labels'], rotation=(math.pi/2, 0, 0))


def build_piping(cols, mats):
    piping = cols['08_Piping']
    # Fire suppression main and transverse sprinkler branches at ceiling level.
    z = 7.7
    add_pipe_between('Fire_Suppression_Main', (-23.0, 13.0, z), (23.0, 13.0, z), 0.12, mats['fire_red'], piping)
    for i, x in enumerate([-18, -10, -2, 6, 14, 22], 1):
        add_pipe_between(f'Fire_Sprinkler_Branch_{i:02d}', (x, 13.0, z), (x, -12.5, z), 0.075, mats['fire_red'], piping)
        add_cylinder(f'Fire_Sprinkler_Drop_{i:02d}', (x, 0.0, 7.25), 0.055, 0.9, mats['fire_red'], piping)
        add_cylinder(f'Fire_Sprinkler_Head_{i:02d}', (x, 0.0, 6.8), 0.13, 0.10, mats['fire_red'], piping)
    # Blue compressed-air header on the west side with drops to all six rapier looms.
    add_pipe_between('Compressed_Air_Header', (-9.0, -12.5, 6.9), (-9.0, 12.5, 6.9), 0.10, mats['air_blue'], piping)
    for i, y in enumerate([-11.25, -6.75, -2.25, 2.25, 6.75, 11.25], 1):
        add_pipe_between(f'Compressed_Air_Drop_{i:02d}', (-9.0, y, 6.9), (-7.5, y, 1.7), 0.065, mats['air_blue'], piping)
        add_pipe_between(f'Compressed_Air_Loom_Link_{i:02d}', (-7.5, y, 1.7), (-6.25, y, 1.7), 0.055, mats['air_blue'], piping)
    # Steam/heat supply and return lines follow the Stenter axis.
    add_pipe_between('Steam_Heat_Supply', (3.9, -12.5, 6.6), (3.9, 12.5, 6.6), 0.11, mats['steam_yellow'], piping)
    add_pipe_between('Steam_Heat_Return', (8.6, 12.5, 6.45), (8.6, -12.5, 6.45), 0.10, mats['silver'], piping)
    for i, y in enumerate([-10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5], 1):
        add_pipe_between(f'Steam_Stenter_Branch_{i:02d}', (3.9, y, 6.6), (6.25, y, 2.0), 0.055, mats['steam_yellow'], piping)


def build_warehouse_racking(cols, mats):
    infra = cols['09_Infrastructure']
    # High-bay yarn bobbin racks near the entrance/front of Zone 1.
    def rack(name, x, y, z_levels, length=4.5, depth=1.2):
        for side in (-1, 1):
            for xoff in (-length/2, length/2):
                add_box(f'{name}_Post', (x + xoff, y + side*depth/2, z_levels[-1]/2), (0.12, 0.12, z_levels[-1]), mats['rack'], infra, 0.02)
        for z in z_levels:
            add_box(f'{name}_Beam', (x, y, z), (length, depth, 0.12), mats['rack'], infra, 0.02)
    rack('Yarn_Bobbin_High_Bay_A', -21.5, -10.5, [0.5, 2.0, 3.5, 5.0], 5.0, 1.4)
    rack('Yarn_Bobbin_High_Bay_B', -15.5, -10.5, [0.5, 2.0, 3.5, 5.0], 5.0, 1.4)
    for idx, (x, y) in enumerate([(-23.0, -10.5), (-21.5, -10.5), (-20.0, -10.5), (-17.0, -10.5), (-15.5, -10.5), (-14.0, -10.5)], 1):
        add_cylinder(f'Yarn_Bobbin_{idx:02d}', (x, y, 2.0), 0.34, 0.7, mats['wool'], infra, rotation=(math.pi/2, 0, 0), vertices=32)
    add_text('Yarn_Racking_Label', 'YARN BOBBINS | قرقره نخ', (-18.5, -11.35, 5.35), 0.32, mats['label'], cols['05_Labels'])
    # Heavy-duty racks in Zone 4 for finished rolls, using the requested wool material.
    rack('Finished_Rolls_Heavy_Duty_A', 16.0, 9.5, [0.5, 2.0, 3.5], 5.0, 1.6)
    rack('Finished_Rolls_Heavy_Duty_B', 22.0, 9.5, [0.5, 2.0, 3.5], 5.0, 1.6)
    for idx, (x, y, z) in enumerate([(14.6,9.5,1.0),(17.4,9.5,1.0),(20.6,9.5,1.0),(23.4,9.5,1.0),(14.6,9.5,2.5),(17.4,9.5,2.5),(20.6,9.5,2.5),(23.4,9.5,2.5)], 1):
        add_cylinder(f'Finished_Fabric_Roll_{idx:02d}', (x, y, z), 0.55, 2.2, mats['wool'], infra, rotation=(0, math.pi/2, 0), vertices=48)
    add_text('Finished_Racking_Label', 'FINISHED FABRIC ROLLS | رول پارچه', (19.0, 8.55, 3.95), 0.30, mats['label'], cols['05_Labels'])


def build_floor_markings(cols, mats):
    floor = cols['01_Floor_Zones']
    # Yellow walkway and forklift lanes, kept low above the floor for clean visibility.
    markings = [
        ('Walkway_WestEast', (0, -13.25, 0.16), (48.0, 0.12, 0.035)),
        ('Forklift_Lane_Main', (0, 13.25, 0.16), (48.0, 0.16, 0.035)),
        ('Forklift_Lane_Cross_1', (-12.5, 0, 0.16), (0.16, 26.0, 0.035)),
        ('Forklift_Lane_Cross_2', (12.5, 0, 0.16), (0.16, 26.0, 0.035)),
        ('Control_Room_Access', (0, 7.0, 0.16), (0.16, 4.0, 0.035)),
    ]
    for name, loc, dims in markings:
        add_box(name, loc, dims, mats['safety_yellow'], floor, 0.005)
    for x in (-20, -10, 0, 10, 20):
        add_box(f'Forklift_Directional_Mark_{x}', (x, 13.25, 0.18), (1.5, 0.45, 0.04), mats['safety_yellow'], floor, 0.005)


# -----------------------------------------------------------------------------
# HVAC ducts and lighting
# -----------------------------------------------------------------------------
def build_hvac_and_lighting(cols, mats):
    hvac = cols['03_HVAC']
    # Long main ducts running over the production line, with branch stubs.
    z = 7.0
    add_cylinder('HVAC_Main_Duct_EastWest', (0, 5.0, z), 0.45, 48.0, mats['steel'], hvac, rotation=(0, math.pi/2, 0))
    for i, x in enumerate([-18, -10, -2, 6, 14, 22], 1):
        add_cylinder(f'HVAC_Branch_{i:02d}', (x, 2.5, z), 0.23, 5.0, mats['steel'], hvac, rotation=(math.pi/2, 0, 0))
        add_cylinder(f'HVAC_Drop_{i:02d}', (x, 0.0, 5.9), 0.16, 2.2, mats['steel'], hvac)
    # Zone-specific duct over finishing heat/wet process area.
    add_cylinder('HVAC_Finishing_Main', (12.5, -5.5, 7.4), 0.36, 24.0, mats['steel'], hvac, rotation=(0, math.pi/2, 0))

    lights = cols['04_Lighting']
    light_mat = mats['light']
    # Arrays of thin boxes: each fixture is a physical rectangular object.
    xs = [-18, -12, -6, 0, 6, 12, 18, 24, 30, 36, 42]
    ys = [-8.0, 0.0, 8.0]
    for row, y in enumerate(ys, 1):
        for col, x in enumerate(xs, 1):
            add_box(f'LED_Fixture_R{row:02d}_C{col:02d}', (x, y, 6.5), (3.6, 0.16, 0.08), light_mat, lights, 0.02)
            # Dark mounting bar above each luminous fixture.
            add_box(f'LED_Mount_R{row:02d}_C{col:02d}', (x, y, 6.62), (0.08, 0.08, 0.25), mats['steel'], lights, 0.01)

    # Volumetric point lights give the ceiling fixtures a hazy industrial atmosphere.
    scene = bpy.context.scene
    if scene.world and scene.world.use_nodes:
        world_nodes = scene.world.node_tree.nodes
        world_links = scene.world.node_tree.links
        bg = world_nodes.get('Background')
        if bg:
            volume = world_nodes.get('Factory_Volumetric_Atmosphere') or world_nodes.new('ShaderNodeVolumePrincipled')
            volume.name = 'Factory_Volumetric_Atmosphere'
            volume.inputs['Density'].default_value = 0.008
            volume.inputs['Color'].default_value = (0.22, 0.27, 0.32, 1.0)
            world_out = world_nodes.get('World Output')
            if world_out:
                for link in list(world_out.inputs['Volume'].links):
                    world_links.remove(link)
                world_links.new(volume.outputs['Volume'], world_out.inputs['Volume'])
    for i, (x, y) in enumerate([(-18, -8), (-6, 0), (6, 8), (18, 0), (0, -8)], 1):
        bpy.ops.object.light_add(type='POINT', location=(x, y, 6.2))
        point = bpy.context.object
        point.name = f'Volumetric_Point_Industrial_{i:02d}'
        point.data.energy = 180
        point.data.color = (1.0, 0.58, 0.25)
        point.data.shadow_soft_size = 1.2
        point['VolumetricAtmosphere'] = True
        link_object(point, lights)

# -----------------------------------------------------------------------------
# Sample textile roll using Wool_Worsted_Pinstripe
# -----------------------------------------------------------------------------
def build_sample_roll(cols, mats):
    prod = cols['06_Sample_Product']
    # Horizontal roll in Zone 4, clearly visible beside packing equipment.
    add_cylinder('Sample_Roll_Wool_Worsted_Pinstripe', (18.5, 10.0, 1.15), 1.05, 3.6, mats['wool'], prod, rotation=(0, math.pi/2, 0), vertices=64)
    add_cylinder('Sample_Roll_Core', (18.5, 10.0, 1.15), 0.23, 3.75, mats['steel'], prod, rotation=(0, math.pi/2, 0), vertices=32)
    add_text('Sample_Roll_Label', 'Wool_Worsted_Pinstripe | نمونه پارچه پشمی', (18.5, 11.35, 2.3), 0.30, mats['label'], cols['05_Labels'])

# -----------------------------------------------------------------------------
# Reference, camera and lighting
# -----------------------------------------------------------------------------
def build_reference(cols, mats):
    ref = cols['07_Reference']
    add_box('Factory_Perimeter_Back', (0, 14.85, 2.5), (50.0, 0.3, 5.0), mats['black'], ref, 0.02)
    add_box('Factory_Perimeter_Left', (-24.85, 0, 2.5), (0.3, 30.0, 5.0), mats['black'], ref, 0.02)


def build_camera_and_sun(scene, cols):
    # Remove prior generated camera/light only if they carry these names.
    for name in ('Factory_Overview_Camera', 'Factory_Overview_Area', 'Factory_Overview_Sun'):
        obj = bpy.data.objects.get(name)
        if obj:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.ops.object.camera_add(location=(43, -43, 38))
    cam = bpy.context.object
    cam.name = 'Factory_Overview_Camera'
    direction = Vector((0, 0, 0)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 32
    scene.camera = cam
    link_object(cam, cols['09_Infrastructure'])

    bpy.ops.object.light_add(type='AREA', location=(0, -1, 18))
    area = bpy.context.object
    area.name = 'Factory_Overview_Area'
    area.data.energy = 4000
    area.data.shape = 'RECTANGLE'
    area.data.size = 30
    area.data.size_y = 20
    area.rotation_euler = (0, 0, 0)
    link_object(area, cols['04_Lighting'])
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 20))
    sun = bpy.context.object
    sun.name = 'Factory_Overview_Sun'
    sun.data.energy = 1.5
    sun.rotation_euler = (math.radians(25), math.radians(-20), math.radians(-25))
    link_object(sun, cols['04_Lighting'])

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    scene, root, cols = setup_scene()
    mats = build_materials()
    build_floor(cols, mats)
    build_machines(cols, mats)
    build_control_room(cols, mats)
    build_piping(cols, mats)
    build_warehouse_racking(cols, mats)
    build_floor_markings(cols, mats)
    build_hvac_and_lighting(cols, mats)
    build_sample_roll(cols, mats)
    build_reference(cols, mats)
    build_camera_and_sun(scene, cols)
    # Select the generated root hierarchy for easy inspection.
    bpy.ops.object.select_all(action='DESELECT')
    scene['TextileFactoryLayout'] = 'Generated by textile_factory_layout_v2.py'
    scene['AdvancedFeatures'] = 'Control Room / Piping / Warehouse Racking / Floor Markings / Volumetric Lighting'
    scene['Units'] = 'metres'
    scene['Zone_01'] = 'Prep / آماده‌سازی'
    scene['Zone_02'] = 'Weaving / بافندگی'
    scene['Zone_03'] = 'Finishing / تکمیل و رنگرزی'
    scene['Zone_04'] = 'QC/Packing / کنترل کیفیت و بسته‌بندی'
    print('Textile factory layout created successfully.')


if __name__ == '__main__':
    main()
