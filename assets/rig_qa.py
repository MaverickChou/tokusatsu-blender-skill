"""Pose checks for Blender. Call in object mode on evaluated topology."""
import bpy
import math
from mathutils.bvhtree import BVHTree

def audit_skin(meshes, rig, limit=4, tolerance=1e-4):
    names = {b.name for b in rig.data.bones if b.use_deform}
    used, errors, count = set(), {}, 0
    for obj in meshes:
        if obj.type != 'MESH':
            continue
        problems = []
        if obj.find_armature() != rig:
            problems.append('missing or wrong armature')
        groups = [g.name for g in obj.vertex_groups]
        for v in obj.data.vertices:
            count += 1
            weights = [(groups[g.group], g.weight) for g in v.groups
                       if groups[g.group] in names and g.weight != 0]
            used.update(n for n, _ in weights)
            if (not 1 <= len(weights) <= limit
                or any(not math.isfinite(w) or w < 0 for _, w in weights)
                or abs(sum(w for _, w in weights) - 1) > tolerance):
                problems.append(v.index)
        if problems:
            errors[obj.name] = problems
    return dict(vertices=count, errors=errors, unused=sorted(names-used),
                passed=count > 0 and not errors)

def self_hits(obj, vertex_ids=None):
    """Return intersecting non-neighbor polygon pairs in the evaluated mesh."""
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.data
    selected = None if vertex_ids is None else set(vertex_ids)
    faces = [(p.index, tuple(p.vertices)) for p in mesh.polygons
             if selected is None or selected.issuperset(p.vertices)]
    if not faces:
        raise ValueError('No faces in the requested region')
    ids, polys = zip(*faces)
    tree = BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices], polys)
    return [(ids[i], ids[j]) for i, j in tree.overlap(tree)
            if i < j and set(polys[i]).isdisjoint(polys[j])]
