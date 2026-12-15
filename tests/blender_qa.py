"""Run in a fresh, disposable Blender process. Generates all fixtures in memory."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'assets'))
from mathutils import Vector
from assembly_preview import build_preview
import rig_qa as rig
import tokusatsu_qa as qa

A = [(-2,-2,0), (2,-2,0), (2,2,0), (-2,2,0)]
B = [(0,-1,-1), (0,1,-1), (0,0,1)]


def mesh(points, faces, edges=()):
    data = bpy.data.meshes.new('fixture')
    data.from_pydata(points, edges, faces)
    obj = bpy.data.objects.new('fixture', data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


class Checks(unittest.TestCase):
    def test_assembly_round_trip(self):
        source = mesh(A, [(0, 1, 2, 3)])
        source.location.x = 9
        parent = dict(id="A", object=source.name, parent=None, approved=True,
                      location_m=[1, 0, 0], rotation_deg=[0, 0, 90], explode_world_m=[5, 0, 0])
        child = dict(parent, id="B", parent="A", explode_world_m=[0, 0, 3])
        parts = [child, parent]
        spread = build_preview(parts, exploded=True, name="Spread")
        fit = build_preview(parts, name="Fit")
        self.assertLess((spread["B"].matrix_world.translation - Vector((1, 1, 3))).length, 1e-5)
        self.assertLess((fit["B"].matrix_world.translation - Vector((1, 1, 0))).length, 1e-5)
        self.assertEqual(fit["B"].parent, fit["A"])
        self.assertEqual(source.location.x, 9)
        self.assertNotEqual(source.data, fit["B"].data)
        self.assertEqual(source.data.vertices[0].co, fit["B"].data.vertices[0].co)
        with self.assertRaises(ValueError):
            build_preview(parts, name="Fit")

    def test_assembly_preflight(self):
        source = mesh(A, [(0, 1, 2, 3)])
        row = dict(id="A", object=source.name, parent=None, approved=True,
                   location_m=[0]*3, rotation_deg=[0]*3, explode_world_m=[0]*3)
        for rows in ([row, row], [dict(row, parent="A")], [dict(row, parent="missing")],
                     [dict(row, approved=False)], [dict(row, object="unknown")],
                     [dict(row, rotation_deg=[0, float("nan"), 0])]):
            with self.assertRaises(ValueError):
                build_preview(rows)
            self.assertIsNone(bpy.data.collections.get("AssemblyPreview"))

    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def test_region_ids(self):
        obj = mesh(A + [(9,0,0),(10,0,0),(9,1,0)] + B,
                   [(0,1,2,3),(4,5,6),(7,8,9)])
        self.assertEqual(rig.self_hits(obj, [0,1,2,3,7,8,9]), [(0,2)])
        self.assertEqual(rig.self_hits(obj, range(4)), [])
        with self.assertRaises(ValueError):
            rig.self_hits(obj, [])

    def test_landmarks(self):
        views = dict(front=dict(top=0, bottom=100, collar=30),
                     side=dict(top=10, bottom=210, collar=70),
                     back=dict(top=0, bottom=100, collar=32))
        self.assertTrue(qa.check_landmarks(views)['passed'])
        views['back']['collar'] = 35
        self.assertIn('collar', qa.check_landmarks(views)['errors'])
        del views['side']['collar']
        with self.assertRaises(ValueError):
            qa.check_landmarks(views)

    def test_skin(self):
        bpy.ops.object.armature_add()
        arm = bpy.context.object
        obj = mesh(A, [(0,1,2,3)])
        obj.modifiers.new('Rig', 'ARMATURE').object = arm
        group = obj.vertex_groups.new(name=arm.data.bones[0].name)
        group.add([0,1,2], 1.0, 'REPLACE')
        self.assertEqual(rig.audit_skin([obj], arm)['errors'][obj.name], [3])
        group.add([3], 1.0, 'REPLACE')
        self.assertTrue(rig.audit_skin([obj], arm)['passed'])

    def test_neighbors(self):
        obj = mesh(A + [(0,0,2)], [(0,1,2,3),(1,0,4)])
        self.assertEqual(rig.self_hits(obj), [])

    def test_world_space(self):
        a = mesh(A, [(0,1,2,3)])
        b = mesh(B, [(0,1,2)])
        b.location.x = 10
        self.assertEqual(rig.pair_hits(a,b), [])
        a.location.x = 10
        self.assertEqual(rig.pair_hits(a,b), [(0,0)])
        with self.assertRaises(ValueError):
            rig.pair_hits(a,a)

    def test_modifier(self):
        a = mesh(A, [(0,1,2,3)])
        b = mesh(B, [(0,1,2)])
        b.location.x = 5
        mod = b.modifiers.new('repeat', 'ARRAY')
        mod.use_relative_offset = False
        mod.use_constant_offset = True
        mod.constant_offset_displace = (-5,0,0)
        mod.count = 2
        self.assertEqual(rig.pair_hits(a,b), [(0,1)])

    def test_boundaries(self):
        sheet = mesh(A, [(0,1,2,3)])
        self.assertFalse(qa.audit_topology([sheet])['passed'])
        self.assertTrue(qa.audit_topology([sheet], allow_boundary=True)['passed'])
        broken = mesh(A + [(2,2,1)], [(0,1,2,3)], [(2,4)])
        self.assertFalse(qa.audit_topology([broken], allow_boundary=True)['passed'])
        self.assertFalse(qa.audit_topology([])['passed'])

    def test_cube_report(self):
        bpy.ops.mesh.primitive_cube_add()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'report.json'
            r = qa.audit_topology([bpy.context.object], path)
            self.assertEqual(json.loads(path.read_text()), r)
            self.assertTrue(r['passed'])
            self.assertEqual(r['totals']['game_tris'], 12)

    def test_material_render_and_cleanup(self):
        bpy.ops.mesh.primitive_cube_add()
        cube = bpy.context.object
        cube.data.materials.append(qa.make_clay_material())
        bpy.ops.object.camera_add(location=(0,0,5))
        s = bpy.context.scene
        s.camera = bpy.context.object
        bpy.ops.object.light_add(type='SUN', location=(0,0,4))
        s.render.engine = 'CYCLES'
        s.cycles.samples = 1
        s.cycles.use_denoising = False
        s.render.resolution_x = s.render.resolution_y = 64
        s.render.resolution_percentage = 100

        def counts():
            return tuple(map(len, (bpy.data.objects, bpy.data.meshes, bpy.data.materials)))

        def render():
            for material in (cube.active_material, bpy.data.materials['Mat_TrueQuadWire']):
                tree = material.node_tree
                output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
                self.assertEqual(output.inputs['Surface'].links[0].from_node.type, 'BSDF_PRINCIPLED')
            self.assertIn('FINISHED', bpy.ops.render.render())

        before = counts()
        qa.render_true_quad_wireframe([cube], s.collection, render)
        self.assertEqual(counts(), before)
        with self.assertRaises(ZeroDivisionError):
            qa.render_true_quad_wireframe([cube], s.collection, lambda: 1/0)
        self.assertEqual(counts(), before)
        with self.assertRaises(AttributeError):
            qa.render_true_quad_wireframe([cube], None, render)
        self.assertEqual(counts(), before)
        with self.assertRaises((TypeError, ValueError)):
            qa.make_clay_material(color=(1,))
        self.assertEqual(counts(), before)


print('Blender', bpy.app.version_string)
result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
if not result.wasSuccessful() or not result.testsRun:
    raise RuntimeError('Blender regression suite failed')
