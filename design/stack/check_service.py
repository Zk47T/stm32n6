"""Replay the J2 trial against the packed, lid-off assembly with the Blender Python API.

Run headless, as a standalone script. This opens the study in the current process.
World coordinates are (X, -Y, Z) mm. No files are saved.
"""
from pathlib import Path
import json
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
if not bpy.app.background or not __debug__:
    raise SystemExit("Run with Blender in background mode or headless bpy, without -O.")
bpy.ops.wm.open_mainfile(filepath=str(HERE / 'system.blend'))
scene, = [s for s in bpy.data.scenes if s.name.startswith('09 ')]
bpy.context.window.scene = scene
scene.view_layers[0].update()
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
source = json.loads((HERE / 'stack.json').read_text())
assert json.loads(scene['Input']) == source, 'Stale geometry snapshot'
trial = source['j2_service']
travel = trial['insertion_travel']
samples = round(10 * travel)
assert samples > 0 and math.isclose(samples / 10, travel)
hood = source['case']['xyz'][2]


def bounds(obj):
    obj = obj.evaluated_get(deps)
    world = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return [(min(p[i] for p in world), max(p[i] for p in world)) for i in range(3)]


def overlaps(a, b):
    return all(max(low, lo) < min(high, hi) - .0003
               for (low, high), (lo, hi) in zip(a, b))


def mesh(obj):
    evaluated = obj.evaluated_get(deps)
    data = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ v.co for v in data.vertices]
    faces = [tuple(f.vertices) for f in data.polygons]
    evaluated.to_mesh_clear()
    return vertices, faces


static, moving = [], []
for group in scene.collection.children:
    number = int(group.name[:2])
    for obj in group.all_objects:
        if obj.type not in ('MESH', 'CURVE', 'FONT'):
            continue
        if number <= 13:
            static.append((obj, bounds(obj)))
        elif number == 16:
            moving.append((obj, bounds(obj)))
assert moving and static
body, = [box for obj, box in moving if obj.get('Concept', '').startswith('Enclosure fit guide')]
x, z = trial['axis_xz']
w, h, depth = trial['body_whd']
y = trial['face_y']
target = [(x-w/2, x+w/2), (-y, -y+depth), (z-h/2, z+h/2)]
assert all(abs(i-j) < .001 for a, b in zip(body, target) for i, j in zip(a, b)), (body, target)
contacts = set()
for part, box in moving:
    # Vertical insertion from above the case, before translating toward Main.
    (a, b), (c, d), (e, f) = box
    vertical = [(a, b), (c+travel, d+travel), (e, f+hood)]
    along = [(a, b), (c, d+travel), (e, f)]
    for other, limits in static:
        assert not overlaps(vertical, limits), ('Vertical interference', part.name, other.name)
        if not overlaps(along, limits):
            continue
        assert 'shell envelope' in part.name and other.name.split('.')[0] == 'J2', (
            'Unexpected object in plug sweep', part.name, other.name)
        obstacle = BVHTree.FromPolygons(*mesh(other))
        vertices, faces = mesh(part)
        for k in range(samples+1):
            offset = Vector((0, k/10, 0))
            shell = BVHTree.FromPolygons([v+offset for v in vertices], faces)
            if obstacle.overlap(shell):
                assert k == 0, ('Premature contact', other.name, k/10)
                contacts.add(other.name)
assert contacts, 'Review change to modeled seated stop'
print('PASS: the nominal assembly clears the vertical drop and overmold sweep.')
print(f'Shell checked at {samples+1} stations. Seated stop contacts only: {sorted(contacts)}')
print('Illustrative envelope only. Verify tolerance, engagement and handling with real parts.')
