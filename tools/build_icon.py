"""Render the app icon layers from the game's own models (Bang Jopi on the bamboo raft).

    blender --background --python tools/build_icon.py -- artifacts/icon

Writes, at 1024x1024:
  icon-full.png        sky, water and raft, tight framing (Play Store icon)
  icon-background.png  sky, water and wake ring, wider framing (adaptive icon background layer)
  icon-foreground.png  raft, Bang Jopi and paddle on transparent, same framing (adaptive foreground)
  feature-backdrop.png 2048x1000 wide shot for the Play Store feature graphic
tools/build_store_art.py turns these into the Android mipmaps and the Play Store graphics.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "PetualangAir.Wpf", "wwwroot", "models")
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else os.path.join(ROOT, "artifacts", "icon")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = 1024
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
# Standard keeps the dusk gradient as saturated as painted; lights are kept moderate to avoid clipping.
scene.view_settings.view_transform = "Standard"
scene.eevee.taa_render_samples = 128
for attribute in ("use_raytracing", "use_shadows"):
    if hasattr(scene.eevee, attribute):
        setattr(scene.eevee, attribute, True)


def node(tree, kind):
    return next(n for n in tree.nodes if n.type == kind)


# --- Subject: the raft deck and Bang Jopi mid-stroke --------------------------------------------
subject = []
for name in ("raft-deck", "bang-jopi"):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, f"{name}.glb"))
    subject += [o for o in bpy.data.objects if o not in before]
for obj in list(subject):
    # The character file carries a helper sphere that is not part of the rendered model.
    if obj.type == "MESH" and obj.name.startswith("Icosphere"):
        bpy.data.objects.remove(obj)
        subject.remove(obj)
rig = next(o for o in subject if o.type == "ARMATURE")
paddle = bpy.data.actions.get("Paddle")
if paddle:
    rig.animation_data_create().action = paddle
    if hasattr(rig.animation_data, "action_slot") and paddle.slots:
        rig.animation_data.action_slot = paddle.slots[0]
    start, end = paddle.frame_range
    scene.frame_set(int(start + (end - start) * 0.3))
# Stand Jopi in the middle of the deck, slightly aft, like the engine does.
deck = next(o for o in subject if o.name.startswith("raft-deck"))
bpy.context.view_layer.update()
corners = [deck.matrix_world @ Vector(c) for c in deck.bound_box]
center = sum(corners, Vector()) / 8
top = max(c.z for c in corners)
deck.location -= Vector((center.x, center.y, 0))
rig.location = (0, 0.3, top - 0.05)
subject_root = bpy.data.objects.new("Subject", None)
scene.collection.objects.link(subject_root)
for obj in subject:
    if obj.parent is None:
        obj.parent = subject_root
subject_root.rotation_euler = (0, 0, math.radians(-12))
subject_root.location = (0, 0, 0.05)

# Paddle through both posed hands, built like the engine's (wood shaft, dark blade).
def material_color(name, color, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    principled = node(mat.node_tree, "BSDF_PRINCIPLED")
    principled.inputs["Base Color"].default_value = (*color, 1)
    principled.inputs["Roughness"].default_value = roughness
    return mat


# Held across the body: grip above the left shoulder, blade dipping into the water at the right.
upper = rig.matrix_world @ Vector((-0.45, -0.25, 1.65))
lower = rig.matrix_world @ Vector((1.95, -0.45, -0.35))
grip = (lower - upper).normalized()
bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=(lower - upper).length, location=(upper + lower) / 2)
shaft = bpy.context.object
shaft.rotation_euler = grip.to_track_quat("Z", "Y").to_euler()
shaft.data.materials.append(material_color("PaddleWood", (0.29, 0.15, 0.05)))
bpy.ops.mesh.primitive_cube_add(size=1, location=lower - grip * 0.25)
blade = bpy.context.object
blade.scale = (0.25, 0.06, 0.55)
blade.rotation_euler = shaft.rotation_euler
blade.data.materials.append(material_color("PaddleBlade", (0.03, 0.05, 0.05), 0.4))
for part in (shaft, blade):
    part.parent = subject_root
    part.matrix_parent_inverse = subject_root.matrix_world.inverted()

# --- Water: deep teal with wind ripples ----------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
water = bpy.context.object
water.name = "Water"
material = bpy.data.materials.new("IconWater")
material.use_nodes = True
tree = material.node_tree
bsdf = node(tree, "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.005, 0.11, 0.13, 1)
bsdf.inputs["Roughness"].default_value = 0.08
bsdf.inputs["Specular IOR Level"].default_value = 0.8
noise = tree.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 1.6
noise.inputs["Detail"].default_value = 6
bump = tree.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.22
tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
water.data.materials.append(material)

# Golden wake ring, the same marker the game draws around the raft.
bpy.ops.mesh.primitive_torus_add(major_radius=3.0, minor_radius=0.05, location=(0, 0, 0.03))
ring = bpy.context.object
ring.name = "WakeRing"
ring.scale.z = 0.25
glow = bpy.data.materials.new("WakeGlow")
glow.use_nodes = True
glow_bsdf = node(glow.node_tree, "BSDF_PRINCIPLED")
glow_bsdf.inputs["Base Color"].default_value = (1.0, 0.66, 0.18, 1)
glow_bsdf.inputs["Emission Color"].default_value = (1.0, 0.62, 0.12, 1)
glow_bsdf.inputs["Emission Strength"].default_value = 0.6
ring.data.materials.append(glow)

# --- Sky: dusk gradient seen by the camera, soft teal fill for lighting -------------------------
world = bpy.data.worlds.new("IconSky")
scene.world = world
world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
output = wt.nodes.new("ShaderNodeOutputWorld")
coords = wt.nodes.new("ShaderNodeTexCoord")
separate = wt.nodes.new("ShaderNodeSeparateXYZ")
ramp = wt.nodes.new("ShaderNodeValToRGB")
# Window Y: the horizon sits about three quarters up the frame; the glow hugs it.
stops = [(0.74, (1.0, 0.50, 0.18)), (0.80, (1.0, 0.68, 0.30)), (0.88, (0.98, 0.84, 0.56)), (1.0, (0.16, 0.45, 0.55))]
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = stops[0][0], (*stops[0][1], 1)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
for position, color in stops[1:-1]:
    ramp.color_ramp.elements.new(position).color = (*color, 1)
camera_sky = wt.nodes.new("ShaderNodeBackground")
camera_sky.inputs["Strength"].default_value = 1.0
fill = wt.nodes.new("ShaderNodeBackground")
fill.inputs["Color"].default_value = (0.45, 0.62, 0.66, 1)
fill.inputs["Strength"].default_value = 0.8
light_path = wt.nodes.new("ShaderNodeLightPath")
mix = wt.nodes.new("ShaderNodeMixShader")
wt.links.new(coords.outputs["Window"], separate.inputs["Vector"])
wt.links.new(separate.outputs["Y"], ramp.inputs["Fac"])
wt.links.new(ramp.outputs["Color"], camera_sky.inputs["Color"])
wt.links.new(light_path.outputs["Is Camera Ray"], mix.inputs["Fac"])
wt.links.new(fill.outputs["Background"], mix.inputs[1])
wt.links.new(camera_sky.outputs["Background"], mix.inputs[2])
wt.links.new(mix.outputs["Shader"], output.inputs["Surface"])

# --- Lights: warm low sun from behind-left (rim), cool key from the front ----------------------
def light(name, kind, energy, color, rotation, location=(0, 0, 10), size=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if size is not None:
        if kind == "SUN":
            data.angle = size
        else:
            data.size = size
    obj = bpy.data.objects.new(name, data)
    obj.rotation_euler = [math.radians(a) for a in rotation]
    obj.location = location
    scene.collection.objects.link(obj)
    return obj


light("Sun", "SUN", 5.0, (1.0, 0.74, 0.46), (78, 0, 160), size=math.radians(3))
light("Key", "AREA", 900, (0.86, 0.95, 1.0), (55, 0, -35), location=(-5, -6, 7), size=4)

# --- Camera: low three-quarter view so the raft reads as a hero shot ---------------------------
camera_data = bpy.data.cameras.new("IconCamera")
camera_data.lens = 50
camera = bpy.data.objects.new("IconCamera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
target = Vector((0, 0.1, 1.05))
camera.location = target + Vector((-3.4, -6.4, 1.45))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()


def render(path, transparent, hide):
    scene.render.film_transparent = transparent
    for obj in scene.objects:
        obj.hide_render = obj in hide
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("ICON", path)


def _is_subject(obj):
    while obj is not None:
        if obj == subject_root:
            return True
        obj = obj.parent
    return False


subject_objects = {o for o in scene.objects if _is_subject(o)}
# Play Store icon: tight hero framing (Google rounds the corners itself).
render(os.path.join(OUT, "icon-full.png"), False, set())
# Adaptive icon layers: launchers show only the middle ~66% of the 108dp layer and may mask it to a
# circle, so a wider lens keeps the raft inside the safe zone. Both layers share one camera so the
# parallax effect stays aligned.
camera_data.lens = 33.5
camera_data.shift_x, camera_data.shift_y = 0.057, -0.063  # centre the raft in the safe zone
render(os.path.join(OUT, "icon-background.png"), False, subject_objects)
render(os.path.join(OUT, "icon-foreground.png"), True, {water, ring})

# Play Store feature graphic backdrop (1024x500, rendered at 2x): the raft sits in the right third,
# leaving the sunset on the left for the title that build_store_art.py sets in type.
scene.render.resolution_x, scene.render.resolution_y = 2048, 1000
camera_data.lens = 24
camera_data.shift_x = -0.17
camera_data.shift_y = -0.02
render(os.path.join(OUT, "feature-backdrop.png"), False, set())
