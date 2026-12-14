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

def _surface(obj, graph, vertex_ids=None):
    if obj is None or obj.type != 'MESH' or obj.mode != 'OBJECT':
        raise ValueError('Expected a mesh in object mode')
    ev = obj.evaluated_get(graph)
    mesh = ev.data
    selected = None if vertex_ids is None else set(vertex_ids)
    faces = [(p.index, tuple(p.vertices)) for p in mesh.polygons
             if selected is None or selected.issuperset(p.vertices)]
    if not faces:
        raise ValueError('No faces in the requested region')
    ids, polys = zip(*faces)
    coords = [ev.matrix_world @ v.co for v in mesh.vertices]
    return BVHTree.FromPolygons(coords, polys), ids, polys


def self_hits(obj, vertex_ids=None):
    """Evaluated face IDs, excluding faces sharing any vertex. Region IDs are evaluated."""
    tree, ids, polys = _surface(obj, bpy.context.evaluated_depsgraph_get(), vertex_ids)
    return sorted({tuple(sorted((ids[i], ids[j]))) for i, j in tree.overlap(tree)
                   if i != j and set(polys[i]).isdisjoint(polys[j])})


def pair_hits(first, second):
    """World-space surface overlaps (first face, second face), not containment."""
    if first == second:
        raise ValueError('Use self_hits for one object')
    graph = bpy.context.evaluated_depsgraph_get()
    a, ia, _ = _surface(first, graph)
    b, ib, _ = _surface(second, graph)
    return sorted({(ia[i], ib[j]) for i, j in a.overlap(b)})
