# tokusatsu-blender-skill

<p align="center"><b>English</b> | <a href="README.zh-CN.md">简体中文</a></p>

An AI Agent Skill (`SKILL.md` + anatomy checklists + Blender QA scripts) for modeling, rigging, animating, and Unity-exporting **Tokusatsu props, transforming henshin items, weapons, helmets, and full-body suits** (*Kamen Rider*, *Super Sentai*, *Ultraman*) in headless **Blender**.

Works with **Antigravity**, **Codex**, **Claude Code**, **Cursor**, and any coding agent that supports `SKILL.md` and Python execution.

---

## v1.4.0 — Review the parts before assembly

For new mechanical assemblies, pause for explicit approval at each of these five reviews. Keep previously approved references for local repairs.

1. Compare six orthographic views of the assembled object.
2. Review a numbered exploded drawing and parts list. Flag inferred internals separately.
3. Break each part into subfeatures and construction primitives. Give complex parts six views and dimension the cross sections of simpler parts.
4. Model the parts individually. Review clay renders, wireframes and the exploded preview before the agent reassembles the model.
5. Compare the assembled model with the original six views. Check fit and motion, correct affected IDs and get approval before final topology, UVs, materials, rigging or export.

The [workflow and example](assets/mechanical_assembly.md) use a [Blender helper](assets/assembly_preview.py) to build separate exploded and assembled copies of static meshes. Supply parent IDs and reviewed local transforms. The helper keeps display offsets separate and does not infer hidden joints from images.

[Release notes](https://github.com/MaverickChou/tokusatsu-blender-skill/releases/tag/v1.4.0)

## v1.3.0 — Driver repair and glass inspection

Start with the [driver checklist](assets/anatomy/belts_drivers.md) and [topology guide](assets/quad_topology_guide.md). These are inspection steps for an existing assembly. The regression suite does not certify a particular model.

1. Save a copy and compare all six orthographic views at matching scale. Preserve pivots and check the grip profile, latch, strap openings and underside recess from multiple directions.
2. Trace the rim corners as well as the slot centers. Relieve the obstructing housing locally, then inspect clearance, supports and moving parts at recorded angles.
3. Fit separate glass panes in front of the backing and guides. Check reflections head-on and transmission at an angle. Verify the material assigned to each GLB window and test FBX in the target renderer.

[Release notes](https://github.com/MaverickChou/tokusatsu-blender-skill/releases/tag/v1.3.0)

## Showcase

### 1. Shinken Red Full-Body Suit (Equipped with Shinkenmaru & Shodouphone)
> **Model used:** `GPT 6.3 Astra` — full-body suit proportions, realistic fabric creases, continuous 10-finger gloves, quad topology & Unity Humanoid rigging QA (`assets/anatomy/full_suit.md` + `assets/rig_qa.py`).

<p align="center">
  <img src="gallery/shinkenred_wire.jpg" width="32%" alt="Shinken Red Full-Body Quad Wireframe" />
  <img src="gallery/shinkenred_front.jpg" width="32%" alt="Shinken Red Full-Body Front 3/4" />
  <img src="gallery/shinkenred_back.jpg" width="32%" alt="Shinken Red Full-Body Back 3/4" />
</p>

### 2. Shinkenmaru (Memorial Edition) — 3-View Gate → Quad Hard-Surface → Unity 2K Flat + Normal
<p align="center">
  <img src="gallery/shinkenmaru_triview.jpg" width="46%" alt="Shinkenmaru Orthographic 3-View" />
  <img src="gallery/shinkenmaru_hilt_wire.png" width="26%" alt="Shinkenmaru True-Quad Wireframe" />
  <img src="gallery/shinkenmaru_disk_hd.png" width="26%" alt="Shinkenmaru HD Hiden Disk" />
</p>

### 3. Shodouphone (Memorial Edition) — 3-Mode Transformable Prop + 3 Unity Animation Clips + 4K Textures
<p align="center">
  <img src="gallery/shodouphone_triview.jpg" width="38%" alt="Shodouphone 5-View Turnaround" />
  <img src="gallery/shodouphone_open.png" width="19%" alt="Open Phone Mode" />
  <img src="gallery/shodouphone_transform.png" width="19%" alt="Mid-Transform Simultaneous" />
  <img src="gallery/shodouphone_brush.png" width="19%" alt="Calligraphy Brush Mode" />
</p>

### 4. Helmet wireframe study — brow extensions, layered fins and segmented braids

<p align="center">
<img src="gallery/helmet_wire_front.png" width="47%" alt="Front · 正面" />
<img src="gallery/helmet_wire_angle.png" width="48%" alt="Three-quarter · 斜侧面" />
</p>

### 5. Star armor in Blender · Wireframe and textured render

The three chest stars have tapered sides. Their blue centers and the smaller shoulder stars are painted on the texture. [Modeling and inspection notes (Chinese)](assets/anatomy/helmets_armor.md#star-armor)

![Helmet, segmented braids and asymmetric chest armor side by side in wireframe and color](gallery/star_armor_wire_render.png)

---

## Why This Skill?

Generic 3D scripting prompts often produce chunky DX-toy proportions, blind-guessed coordinates, messy boolean triangles, broken normal maps, or non-working FBX animations. **`tokusatsu-blender-skill`** enforces an engineering-grade 6-stage pipeline tailored to Tokusatsu industrial design:

1. **Stage 0 — Spec & Proportion Lock**: Defaults to **CSM / Memorial Edition / Suit-Prop realistic proportions** and **PC/Console game-ready budgets** (5k–15k tris for props, 8k–20k tris for drivers/helmets), routing to category anatomy checklists.
2. **Stage 1 — Mandatory Orthographic 3-View / 6-View Confirmation Gate**: Never blind-models from perspective promo photos. Generates (or adopts user-supplied) strictly flat, aligned orthographic 3-view or **6-view (Front / Back / Left / Right / Top / Bottom)** turnaround sheets and **waits for user approval** before touching Blender.
3. **Stage 2 — Pixel-Calibrated Proportions**: Estimates proportions from aligned landmarks. Physical dimensions need a known scale.
4. **Stage 3 & 4 — 6-View Voxel-to-Checkerboard-Quad Pipeline, Loop Wrapping & 6-Angle QA**:
   - **Precision assemblies** — Inspect six high-poly clay views under raking light before requesting approval. Preserve slots, screw seats and hinge edges by working part by part. Use the following remeshing pass for organic or single-shell geometry only.
   - **6-View Voxel-to-Quad Pipeline (`assets/voxel_quad_pipeline.py`)**: Carves a 1:1 high-poly Visual Hull from 6 orthographic silhouettes (`carve_6view_voxel_hull`) → strips high-frequency voxel staircase jitter via volume-preserving Taubin smoothing and extracts feature crease directions & turning angles (`optimize_and_extract_features`) → runs feature-preserving `Quadriflow` + `Shrinkwrap` + crease-locked **uniform checkerboard quad refinement** (`retopo_feature_quad_mesh` / `equalize_checkerboard_quads`) with quantitative checkerboard uniformity & pole valence audits.
   - **Joint & Corner Edge-Loop Wrapping (`assets/quad_topology_guide.md`)**: Integrates open-source Blender retopology & hard-surface topology rules — 3-loop fan/diamond wrapping for bending joints, C-wrap for shoulders/hips, mitred perimeter loops for hard corners, 1–2 closed boundary loops around cutouts/slots, concentric collar loops for hinges, 3-to-1 / 4-to-2 loop reduction, and strict `Boolean → Bevel → Weighted Normal` modifier order.
   - **Mandatory Per-Iteration 6-View Inspection (`render_6view_inspection`)**: Every modeling or revision round renders and inspects all 6 orthographic angles (`Front / Back / Left / Right / Top / Bottom`) in both white clay and true-quad wireframe (`assets/tokusatsu_qa.py`) before moving on.
   - For full-body suits & articulated characters, enforces `assets/anatomy/full_suit.md` + `assets/rig_qa.py` (Unity 4-bone skin weight audit + `BVHTree` pose self-intersection check).
5. **Stage 5 — Unity-Ready UV, Flat BaseColor & OpenGL Normal Baking**:
   - Use rotate=False to retain existing island orientation. Check sampling and edge padding at target resolution.
   - Check emission-baked base color against the source.
   - Verify tangent-space normals and edge artifacts in the target renderer.
   - Verify FBX/GLB, skinning and animations in the destination project.

---

## QA regression tests

Run from the repository root in a disposable Blender process. The suite replaces the active scene.

    blender --background --factory-startup --python-exit-code 1 --python tests/blender_qa.py

Windows Blender 5.3.1 is the local test target. Linux Blender 5.0.0 runs in [CI](https://github.com/MaverickChou/tokusatsu-blender-skill/actions/workflows/qa.yml). Check each run for its result. The tests generate fixtures in memory and include a small Cycles render. Unity import and animation playback require separate validation.

- audit_topology defaults to closed meshes. On a reviewed sheet use allow_boundary=True. All boundary edges are exempted, including accidental tears. Inspect the reported boundary count.
- self_hits excludes faces sharing vertices. pair_hits(a, b) returns evaluated face ID pairs in world space. Both check surfaces at the current frame. Contact can be intentional and full containment can go undetected.
- check_landmarks compares normalized vertical pixel positions across front, side and back. See [test inputs and expected results](tests/blender_qa.py). The default tolerance is 2% of anchor height. Passing does not establish real scale or depth.

## Quick Install

### Antigravity / Codex (Workspace-local)
```bash
git clone https://github.com/MaverickChou/tokusatsu-blender-skill.git .agents/skills/tokusatsu-blender-skill
```

### Antigravity (Global)
```bash
# Windows
git clone https://github.com/MaverickChou/tokusatsu-blender-skill.git "%USERPROFILE%\.gemini\config\skills\tokusatsu-blender-skill"

# macOS / Linux
git clone https://github.com/MaverickChou/tokusatsu-blender-skill.git ~/.gemini/config/skills/tokusatsu-blender-skill
```

### Claude Code / Cursor
Drop the cloned folder into `.claude/skills/tokusatsu-blender-skill` or `.cursor/skills/tokusatsu-blender-skill`.

---

## Repository Structure

```text
tokusatsu-blender-skill/
├── SKILL.md                              # Core 6-stage workflow & rules
├── README.md                             # English documentation
├── README.zh-CN.md                       # Chinese documentation
├── LICENSE                               # MIT License
├── gallery/                              # Showcase renders (Shinkenmaru & Shodouphone)
└── assets/
    ├── mechanical_assembly.md
    ├── assembly_preview.py
    ├── triview_prompt_templates.md       # Orthographic 3-view / 6-view prompt templates
    ├── voxel_quad_pipeline.py            # 6-view voxel hull, anti-jitter optimizer, checkerboard quad remesh & 6-view renderer
    ├── quad_topology_guide.md            # Joint/corner loop wrapping, pole placement, 3-to-1/4-to-2 & hard-surface topology guide
    ├── tokusatsu_qa.py                   # Topology audit & true-quad wireframe renderer
    ├── rig_qa.py                         # Unity 4-weight skinning & BVH self-intersection QA
    └── anatomy/
        ├── weapons.md                    # Sentai / Rider swords & weapons checklist
        ├── belts_drivers.md              # Kamen Rider drivers & belts checklist
        ├── ultraman_items.md             # Ultraman henshin items & bracelets checklist
        ├── helmets_armor.md              # Helmets, visors, compound eyes & armor checklist
        └── full_suit.md                  # Full-body suit proportions, creases & Humanoid rigging QA
```

## Requirements

- **Blender 5.x** (tested on Blender 5.3.1; headless CLI via `blender --background --python ...`)
- Optional: An image generation tool/subagent for Stage 1 orthographic 3-view generation (or supply your own 3-view reference sheet)

## License

MIT — see [LICENSE](LICENSE).
