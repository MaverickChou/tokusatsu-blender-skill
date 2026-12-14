"""
6-View Voxel Visual Hull -> Anti-Jitter & Feature Direction Optimizer -> Feature-Aligned Quad Remesh
===================================================================================================
Zero-external-dependency Blender (bpy + bmesh + numpy) pipeline for 1:1 Tokusatsu prop/armor modeling.

Workflow:
  Stage 1: carve_6view_voxel_hull(...)
      Projects a 3D voxel grid onto 6 orthographic silhouette masks
      (front, back, left, right, top, bottom) to build a 1:1 silhouette-locked high-poly mesh.
  Stage 2: optimize_and_extract_features(...)
      Applies volume-preserving Taubin smoothing + bilateral normal filtering to remove
      high-frequency voxel staircase jitter, then extracts feature crease chains, simplifies
      them with Douglas-Peucker, computes turning angles & corner directions, and marks sharp edges.
  Stage 3: retopo_feature_quad_mesh(...)
      Runs feature-preserving Quadriflow remeshing guided by the extracted sharp creases,
      shrinkwraps back to the smoothed high-poly, applies edge-flow relaxation on non-feature
      loops, and runs a quad/pole topology audit.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ==============================================================================
# STAGE 1: 6-VIEW ORTHOGRAPHIC SILHOUETTE CARVING (VOXEL VISUAL HULL)
# ==============================================================================

def load_silhouette_mask(
    image_path: str,
    threshold: float = 0.92,
    use_alpha: bool = True,
    invert: bool = False,
) -> np.ndarray:
    """
    Load an orthographic view image via Blender's bpy.data.images and return a 2D bool mask
    (H, W) where True = foreground object, False = background.
    Row 0 is bottom (Blender image origin), Row H-1 is top; Col 0 is left, Col W-1 is right.
    """
    img = bpy.data.images.load(image_path, check_existing=True)
    w, h = img.size[0], img.size[1]
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    if use_alpha and np.min(px[:, :, 3]) < 0.98:
        mask = px[:, :, 3] > 0.5
    else:
        luma = 0.2126 * px[:, :, 0] + 0.7152 * px[:, :, 1] + 0.0722 * px[:, :, 2]
        mask = luma < threshold
    if invert:
        mask = ~mask
    return mask


def _sample_mask(mask: np.ndarray, u_norm: np.ndarray, v_norm: np.ndarray) -> np.ndarray:
    """Nearest-neighbor vectorized sampling of a (H, W) bool mask with u,v in [0, 1]."""
    h, w = mask.shape
    ix = np.clip((u_norm * (w - 1)).astype(np.int32), 0, w - 1)
    iy = np.clip((v_norm * (h - 1)).astype(np.int32), 0, h - 1)
    return mask[iy, ix]


def carve_6view_voxel_hull(
    masks: Dict[str, np.ndarray],
    bounds_min: Tuple[float, float, float] = (-0.15, -0.15, -0.15),
    bounds_max: Tuple[float, float, float] = (0.15, 0.15, 0.15),
    resolution: int = 128,
    name: str = "Voxel_HighPoly",
    voxel_remesh_size: Optional[float] = None,
) -> bpy.types.Object:
    """
    Build a 3D Visual Hull high-poly mesh from up to 6 orthographic silhouette masks.

    Coordinate convention (Tokusatsu standard):
      -X = Viewer Left (when looking at Front), +X = Viewer Right
      -Y = Front, +Y = Back
      -Z = Bottom, +Z = Top

    Supported keys in `masks`:
      - 'front':  (u = +X, v = +Z)
      - 'back':   (u = -X, v = +Z)
      - 'left':   (u = -Y, v = +Z)  # looking from -X toward +X
      - 'right':  (u = +Y, v = +Z)  # looking from +X toward -X
      - 'top':    (u = +X, v = +Y)  # looking from +Z down (front at bottom of image)
      - 'bottom': (u = +X, v = -Y)  # looking from -Z up
    """
    res = int(resolution)
    bmin = np.array(bounds_min, dtype=np.float32)
    bmax = np.array(bounds_max, dtype=np.float32)
    span = bmax - bmin
    step = span / res

    lin = (np.arange(res, dtype=np.float32) + 0.5) / res
    occ = np.ones((res, res, res), dtype=bool)  # axes: (x, y, z)

    # Intersect each available orthographic mask
    if "front" in masks:
        u, v = np.meshgrid(lin, lin, indexing="ij")
        m_xz = _sample_mask(masks["front"], u, v)  # (X, Z)
        occ &= m_xz[:, None, :]

    if "back" in masks:
        u, v = np.meshgrid(1.0 - lin, lin, indexing="ij")
        m_xz = _sample_mask(masks["back"], u, v)
        occ &= m_xz[:, None, :]

    if "left" in masks:
        u, v = np.meshgrid(1.0 - lin, lin, indexing="ij")
        m_yz = _sample_mask(masks["left"], u, v)  # (Y, Z)
        occ &= m_yz[None, :, :]

    if "right" in masks:
        u, v = np.meshgrid(lin, lin, indexing="ij")
        m_yz = _sample_mask(masks["right"], u, v)
        occ &= m_yz[None, :, :]

    if "top" in masks:
        u, v = np.meshgrid(lin, lin, indexing="ij")
        m_xy = _sample_mask(masks["top"], u, v)  # (X, Y)
        occ &= m_xy[:, :, None]

    if "bottom" in masks:
        u, v = np.meshgrid(lin, 1.0 - lin, indexing="ij")
        m_xy = _sample_mask(masks["bottom"], u, v)
        occ &= m_xy[:, :, None]

    # Extract exposed boundary quads (manifold voxel skin) using padded occupancy array
    pad = np.pad(occ, 1, mode="constant", constant_values=False)

    # Collect quad faces along all 6 cardinal directions
    bm = bmesh.new()
    vert_cache: Dict[Tuple[int, int, int], bmesh.types.BMVert] = {}

    def get_v(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
        key = (ix, iy, iz)
        v = vert_cache.get(key)
        if v is None:
            v = bm.verts.new((
                float(bmin[0] + ix * step[0]),
                float(bmin[1] + iy * step[1]),
                float(bmin[2] + iz * step[2]),
            ))
            vert_cache[key] = v
        return v

    # 6 face directions: (neighbor offset, 4 corner offsets in outward CCW winding)
    dirs = [
        ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),  # -X
        ((+1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),  # +X
        ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),  # -Y
        ((0, +1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),  # +Y
        ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))),  # -Z
        ((0, 0, +1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),  # +Z
    ]

    for (dx, dy, dz), corners in dirs:
        xs = slice(1 + dx, 1 + dx + res)
        ys = slice(1 + dy, 1 + dy + res)
        zs = slice(1 + dz, 1 + dz + res)
        exposed = occ & (~pad[xs, ys, zs])
        coords = np.argwhere(exposed)
        for ix, iy, iz in coords:
            ix_i, iy_i, iz_i = int(ix), int(iy), int(iz)
            vs = [get_v(ix_i + cx, iy_i + cy, iz_i + cz) for (cx, cy, cz) in corners]
            try:
                bm.faces.new(vs)
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)

    # Optional Voxel Remesh pass to eliminate any non-manifold voxel corners & unify density
    remesh_sz = voxel_remesh_size if voxel_remesh_size is not None else float(np.min(step)) * 0.9
    mod = obj.modifiers.new("VoxelRemesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = remesh_sz
    mod.use_smooth_shade = False
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
    return obj


# ==============================================================================
# STAGE 2: ANTI-JITTER OPTIMIZER + FEATURE CREASE & CORNER-DIRECTION EXTRACTOR
# ==============================================================================

def _taubin_smooth_bmesh(
    bm: bmesh.types.BMesh,
    iterations: int = 12,
    lam: float = 0.50,
    mu: float = -0.53,
    preserve_sharp: bool = True,
) -> None:
    """
    Volume-preserving Taubin low-pass filter (alternating shrink + inflate steps)
    to strip high-frequency voxel staircase jitter without shrinking the mesh.
    """
    bm.verts.ensure_lookup_table()
    for _ in range(iterations):
        for factor in (lam, mu):
            displacements = {}
            for v in bm.verts:
                if not v.link_edges:
                    continue
                if preserve_sharp and any(not e.smooth for e in v.link_edges):
                    # Smooth only along connected sharp edges to remove stair-step jitter along creases
                    sharp_nb = [e.other_vert(v).co for e in v.link_edges if not e.smooth]
                    if len(sharp_nb) == 2:
                        avg = (sharp_nb[0] + sharp_nb[1]) * 0.5
                        displacements[v] = (avg - v.co) * (factor * 0.65)
                    continue
                avg = Vector((0.0, 0.0, 0.0))
                for e in v.link_edges:
                    avg += e.other_vert(v).co
                avg /= len(v.link_edges)
                displacements[v] = (avg - v.co) * factor
            for v, delta in displacements.items():
                v.co += delta


def _douglas_peucker(pts: List[Vector], eps: float) -> List[int]:
    """Return simplified vertex indices along an open 3D polyline."""
    n = len(pts)
    if n <= 2:
        return list(range(n))
    a, b = pts[0], pts[-1]
    ab = b - a
    ab_len = ab.length
    max_d = -1.0
    max_i = 0
    for i in range(1, n - 1):
        if ab_len < 1e-9:
            d = (pts[i] - a).length
        else:
            t = max(0.0, min(1.0, (pts[i] - a).dot(ab) / (ab_len * ab_len)))
            proj = a + ab * t
            d = (pts[i] - proj).length
        if d > max_d:
            max_d = d
            max_i = i
    if max_d > eps:
        left = _douglas_peucker(pts[: max_i + 1], eps)
        right = _douglas_peucker(pts[max_i:], eps)
        return left[:-1] + [max_i + idx for idx in right]
    return [0, n - 1]


def optimize_and_extract_features(
    obj: bpy.types.Object,
    taubin_iters: int = 14,
    dihedral_deg: float = 32.0,
    dp_epsilon: float = 0.0025,
    corner_turn_deg: float = 22.0,
) -> Dict[str, object]:
    """
    Stage 2 Optimizer:
      1. Removes high-frequency voxel staircase jitter via volume-preserving Taubin smoothing.
      2. Detects sharp feature crease edges by dihedral angle (`dihedral_deg`).
      3. Chains feature edges into polylines, denoises them with Douglas-Peucker (`dp_epsilon`),
         and computes segment directions and corner turning angles (`corner_turn_deg`).
      4. Marks feature edges as sharp (`edge.smooth = False`) so Stage 3 Quadriflow preserves them.

    Returns a feature report dict with chains, segment directions, and detected corner vertices.
    """
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Pass 1: Initial volume-preserving Taubin denoise to eliminate voxel stair-stepping
    _taubin_smooth_bmesh(bm, iterations=taubin_iters, lam=0.50, mu=-0.53, preserve_sharp=False)
    bm.normal_update()

    # Pass 2: Extract sharp feature edges via dihedral angle
    thresh_rad = math.radians(dihedral_deg)
    sharp_edges = set()
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            if ang >= thresh_rad:
                e.smooth = False
                sharp_edges.add(e)
            else:
                e.smooth = True
        else:
            e.smooth = False
            sharp_edges.add(e)

    # Pass 3: Edge-preserving refinement pass to straighten crease lines without rounding corners
    _taubin_smooth_bmesh(bm, iterations=max(4, taubin_iters // 3), lam=0.45, mu=-0.47, preserve_sharp=True)
    bm.normal_update()

    # Pass 4: Chain sharp edges & compute polyline directions + turning angles
    adj: Dict[bmesh.types.BMVert, List[bmesh.types.BMEdge]] = {}
    for e in sharp_edges:
        adj.setdefault(e.verts[0], []).append(e)
        adj.setdefault(e.verts[1], []).append(e)

    visited_edges = set()
    chains_report = []
    corners_report = []

    def trace_chain(start_v: bmesh.types.BMVert, first_e: bmesh.types.BMEdge) -> List[bmesh.types.BMVert]:
        chain = [start_v]
        curr_e = first_e
        curr_v = start_v
        while curr_e is not None and curr_e not in visited_edges:
            visited_edges.add(curr_e)
            nxt_v = curr_e.other_vert(curr_v)
            chain.append(nxt_v)
            if nxt_v == start_v:
                break
            nxt_edges = [e for e in adj.get(nxt_v, []) if e not in visited_edges]
            if len(adj.get(nxt_v, [])) != 2 or not nxt_edges:
                break
            curr_v = nxt_v
            curr_e = nxt_edges[0]
        return chain

    # Start from branch/end vertices first, then closed loops
    start_verts = [v for v, es in adj.items() if len(es) != 2] + [v for v, es in adj.items() if len(es) == 2]
    for sv in start_verts:
        for e in adj.get(sv, []):
            if e in visited_edges:
                continue
            v_chain = trace_chain(sv, e)
            if len(v_chain) < 3:
                continue
            pts = [v.co.copy() for v in v_chain]
            keep_idx = _douglas_peucker(pts, dp_epsilon)
            simp_pts = [pts[i] for i in keep_idx]

            seg_dirs = []
            for i in range(len(simp_pts) - 1):
                d = simp_pts[i + 1] - simp_pts[i]
                if d.length > 1e-6:
                    seg_dirs.append(d.normalized())

            chain_corners = []
            for i in range(1, len(simp_pts) - 1):
                d0 = (simp_pts[i] - simp_pts[i - 1])
                d1 = (simp_pts[i + 1] - simp_pts[i])
                if d0.length > 1e-6 and d1.length > 1e-6:
                    cos_a = max(-1.0, min(1.0, d0.normalized().dot(d1.normalized())))
                    turn_deg = math.degrees(math.acos(cos_a))
                    if turn_deg >= corner_turn_deg:
                        c_info = {
                            "co": [round(c, 5) for c in simp_pts[i]],
                            "turn_deg": round(turn_deg, 2),
                            "dir_in": [round(c, 4) for c in d0.normalized()],
                            "dir_out": [round(c, 4) for c in d1.normalized()],
                        }
                        chain_corners.append(c_info)
                        corners_report.append(c_info)

            chains_report.append({
                "raw_verts": len(v_chain),
                "simplified_verts": len(simp_pts),
                "segments": len(seg_dirs),
                "corners": len(chain_corners),
            })

    bm.to_mesh(me)
    bm.free()
    me.update()

    return {
        "sharp_edges": len(sharp_edges),
        "feature_chains": len(chains_report),
        "detected_corners": len(corners_report),
        "corners": corners_report[:64],  # cap serialized summary
    }


# ==============================================================================
# STAGE 3: FEATURE-ALIGNED QUAD REMESHING + POLE & TOPOLOGY AUDIT
# ==============================================================================

def audit_quad_topology(obj: bpy.types.Object) -> Dict[str, object]:
    """
    Audit quad ratio, N-gons, non-manifold edges, vertex pole valences
    (N-poles = 3, regular = 4, E-poles = 5, high-poles >= 6), and
    checkerboard grid uniformity (edge length CV, quad aspect ratio, 90-deg angle deviation).
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    n_faces = len(bm.faces)
    n_quads = sum(1 for f in bm.faces if len(f.verts) == 4)
    n_tris = sum(1 for f in bm.faces if len(f.verts) == 3)
    n_ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    n_non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    n_boundary = sum(1 for e in bm.edges if e.is_boundary)

    n_verts = max(1, len(bm.verts))
    val_3 = sum(1 for v in bm.verts if len(v.link_edges) == 3)
    val_4 = sum(1 for v in bm.verts if len(v.link_edges) == 4)
    val_5 = sum(1 for v in bm.verts if len(v.link_edges) == 5)
    val_6p = sum(1 for v in bm.verts if len(v.link_edges) >= 6)

    # Checkerboard uniformity metrics
    edge_lens = np.array([e.calc_length() for e in bm.edges], dtype=np.float64)
    edge_mean = float(np.mean(edge_lens)) if len(edge_lens) else 0.0
    edge_cv = float(np.std(edge_lens) / max(edge_mean, 1e-9)) if len(edge_lens) else 0.0

    aspect_ratios = []
    angle_devs = []
    for f in bm.faces:
        if len(f.verts) != 4:
            continue
        elens = [e.calc_length() for e in f.edges]
        mn_l = min(elens)
        if mn_l > 1e-9:
            aspect_ratios.append(max(elens) / mn_l)
        for loop in f.loops:
            ang_deg = math.degrees(loop.calc_angle())
            angle_devs.append(abs(90.0 - ang_deg))

    mean_aspect = float(np.mean(aspect_ratios)) if aspect_ratios else 1.0
    mean_ang_dev = float(np.mean(angle_devs)) if angle_devs else 0.0
    reg_ratio = val_4 / n_verts

    bm.free()
    return {
        "name": obj.name,
        "faces": n_faces,
        "quads": n_quads,
        "tris": n_tris,
        "ngons": n_ngons,
        "quad_ratio": round(n_quads / max(1, n_faces), 4),
        "non_manifold": n_non_manifold,
        "boundary": n_boundary,
        "poles": {
            "n_pole_3": val_3,
            "regular_4": val_4,
            "e_pole_5": val_5,
            "high_pole_6plus": val_6p,
        },
        "checkerboard_uniformity": {
            "regular_valence4_ratio": round(reg_ratio, 4),
            "edge_len_mean_m": round(edge_mean, 5),
            "edge_len_cv": round(edge_cv, 4),
            "mean_quad_aspect_ratio": round(mean_aspect, 4),
            "mean_90deg_angle_dev": round(mean_ang_dev, 2),
        },
        "passed": (n_ngons == 0 and n_non_manifold == 0 and n_quads / max(1, n_faces) >= 0.95),
    }


def equalize_checkerboard_quads(
    quad_obj: bpy.types.Object,
    highpoly_obj: bpy.types.Object,
    relax_iters: int = 8,
    relax_step: float = 0.35,
    subdivide_levels: int = 1,
    sharp_angle_deg: float = 35.0,
) -> None:
    """
    Refine a quad mesh into a uniform checkerboard-like grid distribution:
      1. Optional uniform Subdivision Surface (`subdivide_levels`) with sharp-edge crease lock
         so hard corners stay crisp while every panel subdivides into uniform square quads.
      2. Tangential Laplacian / Edge-Flow relaxation (`relax_iters`) equalizing quad edge lengths
         and interior angles toward 90 degrees, with sharp crease vertices sliding only along their
         crease tangent and regular vertices sliding along the surface tangent.
      3. Exact BVHTree projection back onto `highpoly_obj` after each iteration to prevent any
         volume shrinkage or silhouette drift.
    """
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = quad_obj
    quad_obj.select_set(True)

    # Mark sharp creases before subdivision so hard edges stay razor-sharp
    ang_rad = math.radians(sharp_angle_deg)
    bm_pre = bmesh.new()
    bm_pre.from_mesh(quad_obj.data)
    bm_pre.normal_update()
    crease_layer = bm_pre.edges.layers.float.get("crease_edge")
    if crease_layer is None:
        crease_layer = bm_pre.edges.layers.float.new("crease_edge")
    for e in bm_pre.edges:
        is_sharp = (len(e.link_faces) != 2) or (e.calc_face_angle(0.0) >= ang_rad)
        e.smooth = not is_sharp
        e[crease_layer] = 1.0 if is_sharp else 0.0
    bm_pre.to_mesh(quad_obj.data)
    bm_pre.free()

    # Step 1: Uniform subdivision into finer checkerboard grid
    if subdivide_levels > 0:
        sub = quad_obj.modifiers.new("CheckerboardSubsurf", "SUBSURF")
        sub.subdivision_type = "CATMULL_CLARK"
        sub.levels = int(subdivide_levels)
        sub.render_levels = int(subdivide_levels)
        sub.use_creases = True
        bpy.ops.object.modifier_apply(modifier=sub.name)

    # Build BVHTree of highpoly surface for exact zero-shrinkage re-projection
    bm_hp = bmesh.new()
    bm_hp.from_mesh(highpoly_obj.data)
    bvh = BVHTree.FromBMesh(bm_hp)
    bm_hp.free()

    # Step 2: Tangential checkerboard relaxation + BVHTree surface lock
    bm = bmesh.new()
    bm.from_mesh(quad_obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.normal_update()

    # Re-detect sharp edges after subdivision
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) < ang_rad
        else:
            e.smooth = False

    for _ in range(max(0, int(relax_iters))):
        bm.normal_update()
        new_pos: Dict[bmesh.types.BMVert, Vector] = {}
        for v in bm.verts:
            if not v.link_edges:
                continue
            sharp_nb = [e.other_vert(v).co for e in v.link_edges if not e.smooth]
            if len(sharp_nb) >= 3:
                # Corner junction: pin in place to preserve turning angle
                continue
            elif len(sharp_nb) == 2:
                # Slide smoothly along the feature crease to equalize spacing along edges
                target = (sharp_nb[0] + sharp_nb[1]) * 0.5
                delta = (target - v.co) * (relax_step * 0.6)
                cand = v.co + delta
            else:
                # Regular interior vertex: tangential relaxation toward 1:1 square checkerboard
                avg = Vector((0.0, 0.0, 0.0))
                for e in v.link_edges:
                    avg += e.other_vert(v).co
                avg /= len(v.link_edges)
                delta = avg - v.co
                # Project delta onto tangent plane (remove normal component)
                n = v.normal
                delta_t = delta - n * delta.dot(n)
                cand = v.co + delta_t * relax_step

            # Snap back onto high-poly surface via BVHTree
            loc, _nrm, _idx, _dist = bvh.find_nearest(cand)
            if loc is not None:
                new_pos[v] = loc
        for v, p in new_pos.items():
            v.co = p

    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(quad_obj.data)
    bm.free()
    quad_obj.data.update()
    quad_obj.select_set(False)


def retopo_feature_quad_mesh(
    highpoly_obj: bpy.types.Object,
    target_faces: int = 2500,
    name: str = "SM_Quad_Retopo",
    use_symmetry: bool = False,
    shrinkwrap_project: bool = True,
    sharp_angle_deg: float = 35.0,
    checkerboard_subdiv: int = 1,
    checkerboard_relax_iters: int = 8,
) -> Tuple[bpy.types.Object, Dict[str, object]]:
    """
    Stage 3 Quad Remesher + Uniform Checkerboard Grid Refinement:
      1. Duplicates the smoothed, sharp-marked high-poly mesh.
      2. Runs Blender's Quadriflow Remesher with `use_preserve_sharp=True` & `use_preserve_boundary=True`
         so quad edge loops flow along Stage 2's extracted feature lines and turning angles.
      3. Shrinkwraps the resulting quad mesh back onto the high-poly surface to eliminate volume loss.
      4. Refines the entire mesh into a uniform checkerboard-like quad grid (`equalize_checkerboard_quads`)
         via crease-locked subdivision + tangential relaxation + BVHTree surface projection.
      5. Re-marks hard edges by angle and adds a Weighted Normal pass for crisp hard-surface shading.
      6. Audits quad ratio, pole distribution, and checkerboard uniformity metrics.
    """
    quad_obj = highpoly_obj.copy()
    quad_obj.data = highpoly_obj.data.copy()
    quad_obj.name = name
    bpy.context.collection.objects.link(quad_obj)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = quad_obj
    quad_obj.select_set(True)

    # Feature-preserving Quadriflow remesh
    bpy.ops.object.quadriflow_remesh(
        use_mesh_symmetry=use_symmetry,
        use_preserve_sharp=True,
        use_preserve_boundary=True,
        preserve_attributes=False,
        smooth_normals=False,
        mode="FACES",
        target_faces=int(target_faces),
    )

    # Shrinkwrap projection back to smoothed high-poly to keep 1:1 silhouette fidelity
    if shrinkwrap_project:
        sw = quad_obj.modifiers.new("ShrinkwrapToHighPoly", "SHRINKWRAP")
        sw.target = highpoly_obj
        sw.wrap_method = "NEAREST_SURFACEPOINT"
        sw.wrap_mode = "ON_SURFACE"
        bpy.ops.object.modifier_apply(modifier=sw.name)

    # Uniform checkerboard quad refinement + tangential equalization
    if checkerboard_subdiv > 0 or checkerboard_relax_iters > 0:
        equalize_checkerboard_quads(
            quad_obj,
            highpoly_obj,
            relax_iters=checkerboard_relax_iters,
            subdivide_levels=checkerboard_subdiv,
            sharp_angle_deg=sharp_angle_deg,
        )

    # Re-apply sharp edges by angle + Weighted Normal for crisp hard-surface shading
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = quad_obj
    quad_obj.select_set(True)

    bm = bmesh.new()
    bm.from_mesh(quad_obj.data)
    bm.normal_update()
    ang_rad = math.radians(sharp_angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) < ang_rad
        else:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(quad_obj.data)
    bm.free()
    quad_obj.data.update()

    wn = quad_obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=wn.name)

    quad_obj.select_set(False)
    report = audit_quad_topology(quad_obj)
    return quad_obj, report


# ==============================================================================
# STAGE 4: MANDATORY 6-VIEW ORTHOGRAPHIC INSPECTION RENDERER (EVERY ITERATION)
# ==============================================================================

def render_6view_inspection(
    objects: List[bpy.types.Object],
    out_dir: str,
    prefix: str = "Inspect",
    res: int = 768,
    wireframe: bool = False,
) -> Dict[str, str]:
    """
    Render all 6 canonical orthographic views (front, back, left, right, top, bottom)
    for mandatory per-iteration visual & topology inspection.

    Coordinate convention: -Y = Front, +Y = Back, -X = Left, +X = Right, +Z = Top, -Z = Bottom.
    Returns a dict mapping view name -> saved PNG path.
    """
    import os
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.image_settings.file_format = "PNG"

    # Compute combined world bounding box
    pts = []
    for o in objects:
        if o.type == "MESH":
            for corner in o.bound_box:
                pts.append(o.matrix_world @ Vector(corner))
    if not pts:
        return {}
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (bmin + bmax) * 0.5
    max_span = max(bmax.x - bmin.x, bmax.y - bmin.y, bmax.z - bmin.z, 0.05)
    dist = max_span * 2.5

    # Temporary orthographic camera
    cam_data = bpy.data.cameras.new("_Inspect6V_Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max_span * 1.25
    cam_obj = bpy.data.objects.new("_Inspect6V_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    prev_cam = scene.camera
    scene.camera = cam_obj

    # Optional temporary wireframe cages for true-quad wireframe inspection
    wire_cages = []
    if wireframe:
        mat_w = bpy.data.materials.new("_Inspect6V_WireMat")
        mat_w.use_nodes = True
        bsdf = next((n for n in mat_w.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.04, 0.05, 0.07, 1.0)
        for o in objects:
            if o.type != "MESH":
                continue
            wc = o.copy()
            wc.data = o.data.copy()
            wc.name = f"_WireCage_{o.name}"
            scene.collection.objects.link(wc)
            wc.data.materials.clear()
            wc.data.materials.append(mat_w)
            mod = wc.modifiers.new("WireCage", "WIREFRAME")
            mod.thickness = max_span * 0.0022
            mod.offset = 0.25
            wire_cages.append(wc)

    views = {
        "front":  (center + Vector((0.0, -dist, 0.0)), (math.radians(90), 0.0, 0.0)),
        "back":   (center + Vector((0.0,  dist, 0.0)), (math.radians(90), 0.0, math.radians(180))),
        "left":   (center + Vector((-dist, 0.0, 0.0)), (math.radians(90), 0.0, math.radians(-90))),
        "right":  (center + Vector(( dist, 0.0, 0.0)), (math.radians(90), 0.0, math.radians(90))),
        "top":    (center + Vector((0.0, 0.0,  dist)), (0.0, 0.0, 0.0)),
        "bottom": (center + Vector((0.0, 0.0, -dist)), (math.radians(180), 0.0, 0.0)),
    }

    saved: Dict[str, str] = {}
    tag = "Wire" if wireframe else "Clay"
    for vname, (loc, rot) in views.items():
        cam_obj.location = loc
        cam_obj.rotation_euler = rot
        out_path = os.path.join(out_dir, f"{prefix}_{tag}_{vname}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        saved[vname] = out_path

    # Cleanup temporary camera & cages
    scene.camera = prev_cam
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    for wc in wire_cages:
        me_w = wc.data
        bpy.data.objects.remove(wc, do_unlink=True)
        bpy.data.meshes.remove(me_w, do_unlink=True)

    return saved
