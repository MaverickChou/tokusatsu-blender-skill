"""
tokusatsu_qa.py - Reusable Game-Ready Topology Audit & True-Quad Wireframe Renderer
Compatible with Blender 5.x (headless).
"""

import os
import json
import math
import bpy
import bmesh
from mathutils import Vector


def make_clay_material(name="Mat_TokusatsuClay", color=(0.80, 0.80, 0.79, 1.0), roughness=0.42):
    """Neutral matte clay shader with subtle Ambient Occlusion for crisp hard-surface readability."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def audit_topology(objects, out_json_path=None):
    """Audit game-ready topology across all mesh objects (zero n-gons, zero non-manifold)."""
    totals = {
        "verts": 0, "edges": 0, "faces": 0,
        "quads": 0, "tris": 0, "ngons": 0,
        "bad_winding": 0, "degenerate": 0, "empty_meshes": 0, "game_tris": 0, "non_manifold": 0, "loose_verts": 0,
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

    report["passed"] = totals["faces"] > 0 and not any(totals[k] for k in ("ngons", "non_manifold", "loose_verts", "bad_winding", "degenerate", "empty_meshes"))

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
    wire_mat = bpy.data.materials.new("Mat_TrueQuadWire")
    bsdf = wire_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.05, 0.08, 0.12, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9

    cages = []
    for obj in objects:
        if obj.type != 'MESH':
            continue
        cage = obj.copy()
        cage.data = obj.data.copy()
        cage.name = obj.name + "_WireCage"
        cage.data.materials.clear()
        cage.data.materials.append(wire_mat)
        mod = cage.modifiers.new("WireCage", 'WIREFRAME')
        mod.thickness = wire_thickness
        mod.offset = 0.25
        mod.use_replace = True
        mod.use_even_offset = False
        col_studio.objects.link(cage)
        cages.append(cage)

    try:
        render_fn()
    finally:
        for cage in cages:
            m = cage.data
            bpy.data.objects.remove(cage, do_unlink=True)
            bpy.data.meshes.remove(m, do_unlink=True)
        bpy.data.materials.remove(wire_mat, do_unlink=True)
