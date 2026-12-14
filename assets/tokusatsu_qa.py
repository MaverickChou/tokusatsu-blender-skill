"""
tokusatsu_qa.py - Reusable Game-Ready Topology Audit & True-Quad Wireframe Renderer
See README for tested Blender versions.
"""

import os
import json
import math
import bpy
import bmesh
from mathutils import Vector


def _shader(name):
    mat = bpy.data.materials.new(name)
    try:
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        if nt is None:
            raise RuntimeError("Material node tree unavailable")
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat, nt, bsdf
    except Exception:
        bpy.data.materials.remove(mat)
        raise


def make_clay_material(name="Mat_TokusatsuClay", color=(0.80, 0.80, 0.79, 1.0), roughness=0.42):
    """Neutral matte clay shader with subtle Ambient Occlusion for crisp hard-surface readability."""
    mat, nt, bsdf = _shader(name)
    try:
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Specular IOR Level"].default_value = 0.48

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 12
        ao.inputs["Distance"].default_value = 0.035

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs["Factor"].default_value = 0.30
        mix.inputs[6].default_value = color

        nt.links.new(ao.outputs["AO"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        return mat
    except Exception:
        bpy.data.materials.remove(mat)
        raise


def audit_topology(objects, out_json_path=None, *, allow_boundary=False):
    """Report base meshes. Only intentional open edges may be exempted."""
    totals = {
        "verts": 0, "edges": 0, "faces": 0,
        "quads": 0, "tris": 0, "ngons": 0,
        "bad_winding": 0, "degenerate": 0, "empty_meshes": 0, "game_tris": 0, "boundary": 0, "non_manifold": 0, "loose_verts": 0,
    }
    report = {"parts": [], "totals": totals}

    all_pts = []
    for obj in objects:
        if obj.type != 'MESH':
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        part = {
            "name": obj.name,
            "empty_meshes": int(not len(bm.faces)),
            "bad_winding": sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous),
            "degenerate": sum(1 for f in bm.faces if f.calc_area() <= 1e-14),
            "verts": len(bm.verts),
            "edges": len(bm.edges),
            "faces": len(bm.faces),
            "quads": sum(1 for f in bm.faces if len(f.verts) == 4),
            "tris": sum(1 for f in bm.faces if len(f.verts) == 3),
            "ngons": sum(1 for f in bm.faces if len(f.verts) > 4),
            "game_tris": sum(len(f.verts) - 2 for f in bm.faces),
            "boundary": sum(e.is_boundary for e in bm.edges),
            "non_manifold": sum(1 for e in bm.edges if not e.is_manifold),
            "loose_verts": sum(1 for v in bm.verts if len(v.link_edges) == 0),
        }
        bm.free()
        report["parts"].append(part)
        for k in totals:
            totals[k] += part[k]
        for corner in obj.bound_box:
            all_pts.append(obj.matrix_world @ Vector(corner))

    if all_pts:
        min_v = Vector((min(p.x for p in all_pts), min(p.y for p in all_pts), min(p.z for p in all_pts)))
        max_v = Vector((max(p.x for p in all_pts), max(p.y for p in all_pts), max(p.z for p in all_pts)))
        dims = max_v - min_v
        report["dimensions_m"] = {"x": round(dims.x, 4), "y": round(dims.y, 4), "z": round(dims.z, 4)}
        report["bbox_min"] = [round(min_v.x, 4), round(min_v.y, 4), round(min_v.z, 4)]
        report["bbox_max"] = [round(max_v.x, 4), round(max_v.y, 4), round(max_v.z, 4)]

    report["allow_boundary"] = allow_boundary
    violations = totals["non_manifold"] - (totals["boundary"] if allow_boundary else 0)
    report["passed"] = totals["faces"] > 0 and violations == 0 and not any(
        totals[k] for k in ("ngons", "loose_verts", "bad_winding", "degenerate", "empty_meshes"))

    if out_json_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_json_path)), exist_ok=True)
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    return report


def render_true_quad_wireframe(objects, col_studio, render_fn, wire_thickness=0.00045):
    """
    Render true quad-edge wireframe without ShaderNodeWireframe triangulation diagonals.
    Creates temporary wireframe-modifier cages, executes render_fn(), and cleans up.
    """
    wire_mat, _, bsdf = _shader("Mat_TrueQuadWire")
    cages, meshes = [], []
    try:
        bsdf.inputs["Base Color"].default_value = (0.05, 0.08, 0.12, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
        for obj in list(objects):
            if obj.type != 'MESH':
                continue
            cage = obj.copy()
            cages.append(cage)
            mesh = obj.data.copy()
            meshes.append(mesh)
            cage.data = mesh
            cage.name = obj.name + "_WireCage"
            mesh.materials.clear()
            mesh.materials.append(wire_mat)
            mod = cage.modifiers.new("WireCage", 'WIREFRAME')
            mod.thickness = wire_thickness
            mod.offset = 0.25
            mod.use_replace = True
            mod.use_even_offset = False
            col_studio.objects.link(cage)
        render_fn()
    finally:
        for cage in cages:
            bpy.data.objects.remove(cage, do_unlink=True)
        for mesh in meshes:
            bpy.data.meshes.remove(mesh, do_unlink=True)
        bpy.data.materials.remove(wire_mat, do_unlink=True)


def check_landmarks(views, tolerance=0.02):
    """Compare shared landmark heights in pixels. Each view supplies top/bottom anchors."""
    if not math.isfinite(tolerance) or not 0 <= tolerance < 1:
        raise ValueError("Expected a fraction in [0, 1)")
    normalized = {}
    for view in ("front", "side", "back"):
        points = views.get(view, {})
        top, bottom = points.get("top"), points.get("bottom")
        if (top is None or bottom is None or bottom <= top
                or not all(math.isfinite(v) for v in points.values())):
            raise ValueError(f"Invalid anchors or coordinates: {view}")
        normalized[view] = {k: (v-top)/(bottom-top) for k, v in points.items()
                            if k not in ("top", "bottom")}
    keys = set(normalized["front"])
    if not keys or any(set(p) != keys for p in normalized.values()):
        raise ValueError("Use the same nonempty landmark set in all views")
    errors = {}
    for key in sorted(keys):
        heights = [p[key] for p in normalized.values()]
        if min(heights) < 0 or max(heights) > 1 or max(heights)-min(heights) > tolerance + 1e-12:
            errors[key] = dict(zip(normalized, heights))
    return dict(passed=not errors, errors=errors, tolerance=tolerance)
