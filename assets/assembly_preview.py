"""Build a fresh static preview from a reviewed parts list in Blender."""
from math import isfinite, radians

import bpy
from mathutils import Euler, Matrix, Vector


def _vector(row, field):
    values = row.get(field)
    if not isinstance(values, (list, tuple)) or len(values) != 3 or not all(
        type(v) in (float, int) and isfinite(v) for v in values
    ):
        raise ValueError(f"Invalid {field} for {row.get('id')}")
    return Vector(values)


def build_preview(parts, *, exploded=False, name="AssemblyPreview"):
    """Copy static local meshes. Offsets are absolute world-space display deltas."""
    if not parts or bpy.data.collections.get(name):
        raise ValueError("Supply parts and a fresh collection name")
    pending = {}
    for row in parts:
        key = row.get("id")
        if not isinstance(key, str) or not key.strip() or key in pending:
            raise ValueError(f"Missing or duplicate part ID: {key}")
        if row.get("approved") is not True or "parent" not in row:
            raise ValueError(f"Unconfirmed part or missing parent field: {key}")
        source = bpy.context.scene.objects.get(row["object"])
        if source is None or source.type not in {"MESH", "EMPTY"}:
            raise ValueError(f"Missing mesh or pivot: {key}")
        if source.modifiers or source.constraints or source.animation_data or (
            source.type == "MESH" and source.data.shape_keys
        ) or any(abs(x - 1) > 1e-6 for x in source.scale):
            raise ValueError(f"Expected static local geometry at unit scale: {key}")
        pos = _vector(row, "location_m")
        rot = Euler(tuple(map(radians, _vector(row, "rotation_deg"))), "XYZ")
        delta = _vector(row, "explode_world_m")
        local = Matrix.Translation(pos) @ rot.to_matrix().to_4x4()
        pending[key] = (row["parent"], source, local, delta)

    plan, rest, display = {}, {}, {}
    while pending:
        ready = [k for k, (p, *_) in pending.items() if p is None or p in plan]
        if not ready:
            raise ValueError(f"Missing parent or cycle: {list(pending)}")
        for key in ready:
            parent, source, local, delta = pending.pop(key)
            rest[key] = local if parent is None else rest[parent] @ local
            world = Matrix.Translation(delta) @ rest[key] if exploded else rest[key]
            display[key] = world
            basis = world if parent is None else display[parent].inverted() @ world
            plan[key] = (parent, source, basis)

    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    copies = {}
    for key, (parent, source, basis) in plan.items():
        data = source.data.copy() if source.type == "MESH" else None
        obj = bpy.data.objects.new(f"{name}.{key}", data)
        collection.objects.link(obj)
        obj["part_id"] = key
        obj.parent = copies.get(parent)
        obj.matrix_basis = basis
        copies[key] = obj
    bpy.context.view_layer.update()
    return copies
