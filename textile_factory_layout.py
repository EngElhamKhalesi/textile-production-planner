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
COLLECTION_NAMES = [
    "01_Floor_Zones", "02_Machines", "03_HVAC", "04_Lighting",
    "05_Labels", "06_Sample_Product", "07_Reference"
]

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
        # Remove objects recursively from this generated collection only.
        for obj in list(root.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        # Unlink and remove child collections.
        for child in list(root.children):
            root.children.unlink(child)
            bpy.data.collections.remove(child)
        if root.name in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.unlink(root)
        bpy.data.collections.remove(root)


def setup_scene():
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    # Eevee engine identifier changed in Blender 4.2.
    available_engines = {item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items}
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in available_engines else 'BLENDER_EEVEE'
    scene.world.color = (0.035, 0.045, 0.055)
    clear_generated_content()
    root = get_or_create_collection(ROOT_COLLECTION)
    cols = {name: get_or_create_collection(name, root) for name in COLLECTION_NAMES}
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


def build_camera_and_sun(scene):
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

    bpy.ops.object.light_add(type='AREA', location=(0, -1, 18))
    area = bpy.context.object
    area.name = 'Factory_Overview_Area'
    area.data.energy = 4000
    area.data.shape = 'RECTANGLE'
    area.data.size = 30
    area.data.size_y = 20
    area.rotation_euler = (0, 0, 0)
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 20))
    sun = bpy.context.object
    sun.name = 'Factory_Overview_Sun'
    sun.data.energy = 1.5
    sun.rotation_euler = (math.radians(25), math.radians(-20), math.radians(-25))

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    scene, root, cols = setup_scene()
    mats = build_materials()
    build_floor(cols, mats)
    build_machines(cols, mats)
    build_hvac_and_lighting(cols, mats)
    build_sample_roll(cols, mats)
    build_reference(cols, mats)
    build_camera_and_sun(scene)
    # Select the generated root hierarchy for easy inspection.
    bpy.ops.object.select_all(action='DESELECT')
    scene['TextileFactoryLayout'] = 'Generated by textile_factory_layout.py'
    scene['Units'] = 'metres'
    scene['Zone_01'] = 'Prep / آماده‌سازی'
    scene['Zone_02'] = 'Weaving / بافندگی'
    scene['Zone_03'] = 'Finishing / تکمیل و رنگرزی'
    scene['Zone_04'] = 'QC/Packing / کنترل کیفیت و بسته‌بندی'
    print('Textile factory layout created successfully.')


if __name__ == '__main__':
    main()
