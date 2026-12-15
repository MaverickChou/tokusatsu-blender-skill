# tokusatsu-blender-skill（特摄道具与皮套角色 Blender 建模 Skill）

<p align="center"><a href="README.md">English</a> | <b>简体中文</b></p>

专用于**假面骑士、超级战队、奥特曼**等特摄题材的 AI Agent Blender 建模技能包（`SKILL.md` + 品类解剖清单 + 拓扑/绑定质检脚本），覆盖**变身器、驱动器腰带、可变形联动道具、专属武器、头盔硬甲与全身皮套角色**，面向 **PC/主机游戏精度** 与 **Unity 引擎交付流程**。

原生适配 **Antigravity**、**Codex**、**Claude Code**、**Cursor** 等支持 `SKILL.md` 的 AI 编程助手。

---

## v1.4.0 — 先拆件确认，再由 AI 复装

新建精密机械装配时，以下五步分别展示成果并等待用户明确确认。局部返修沿用已确认的参考。

1. 整机六视图，确认比例和姿态。
2. 编号爆炸图与零件清单，单列推测的内部结构。
3. 逐件拆到造型子件和基础几何体，复杂件出独立六视图，简单件标截面尺寸。
4. 逐件建模，展示独立白模、线框和爆炸预览。用户确认后，AI 按清单复装。
5. 整机同机位六视图复验，检查接缝、装配间隙和运动干涉。按编号返修，确认后再做最终拓扑优化、UV、材质、绑定和导出。

[流程与示例](assets/mechanical_assembly.md)配有 [Blender 脚本](assets/assembly_preview.py)。输入零件父级和已确认的局部位姿，分别生成静态零件的爆炸与装配副本。爆炸位移单独保存，隐藏连接关系仍需参考依据。

[查看发布说明](https://github.com/MaverickChou/tokusatsu-blender-skill/releases/tag/v1.4.0)

## v1.3.0 — 驱动器返修与玻璃视窗检查

返修现有装配时，先读[腰带与驱动器清单](assets/anatomy/belts_drivers.md)和[拓扑指南](assets/quad_topology_guide.md)。下列步骤需要结合具体模型检查，仓库回归测试不覆盖单个成品的验收。

1. 另存副本，同尺度对照六个正交视角。保留活动轴，从不同方向检查握把截面、锁扣、带耳穿孔和底部凹槽。
2. 分别检查槽口中心和边框斜角。局部修整遮挡边框的壳体，再核对装配间隙、承托和各采样角度的活动件。
3. 在背板与导条前安装独立玻璃片。正面看反射，斜面看透光。逐窗检查 GLB 材质绑定，在目标渲染器中复核 FBX。

[查看发布说明](https://github.com/MaverickChou/tokusatsu-blender-skill/releases/tag/v1.3.0)

## 实战案例展示

### 1. 侍战队真剑红（Shinken Red）全身皮套角色（佩挂真剑丸与书道手机）
> **使用模型**：`GPT 6.3 Astra` — 全身皮套写实比例、真实受力布料褶皱、十指连续软手套拓扑与 Unity Humanoid 绑定复查（`assets/anatomy/full_suit.md` + `assets/rig_qa.py`）。

<p align="center">
  <img src="gallery/shinkenred_wire.jpg" width="32%" alt="真剑红全身四边拓扑线框" />
  <img src="gallery/shinkenred_front.jpg" width="32%" alt="真剑红全身正面 3/4 效果" />
  <img src="gallery/shinkenred_back.jpg" width="32%" alt="真剑红全身背面 3/4 效果" />
</p>

### 2. 真剑丸（Memorial Edition）— 正交三视图确认 → 全四边硬表面白模 → Unity 2K 纯色贴图与法线
<p align="center">
  <img src="gallery/shinkenmaru_triview.jpg" width="46%" alt="真剑丸正交三视图" />
  <img src="gallery/shinkenmaru_hilt_wire.png" width="26%" alt="真剑丸真四边线框" />
  <img src="gallery/shinkenmaru_disk_hd.png" width="26%" alt="真剑丸高清秘传圆盘" />
</p>

### 3. 书道手机（Memorial Edition）— 三形态可变形机械绑定 + 3 段 Unity 动画 + 4K 贴图
<p align="center">
  <img src="gallery/shodouphone_triview.jpg" width="38%" alt="书道手机五视图" />
  <img src="gallery/shodouphone_open.png" width="19%" alt="手机展开态" />
  <img src="gallery/shodouphone_transform.png" width="19%" alt="笔头与机翼同步变形中段" />
  <img src="gallery/shodouphone_brush.png" width="19%" alt="毛笔变身态" />
</p>

### 4. 头雕白模线框对照 · 眉形前辫、分层侧翼与分节后辫

<p align="center">
<img src="gallery/helmet_wire_front.png" width="47%" alt="Front · 正面" />
<img src="gallery/helmet_wire_angle.png" width="48%" alt="Three-quarter · 斜侧面" />
</p>

### 5. 星纹头雕与胸甲 · Blender 线框和渲染对照

胸前三颗大星采用底宽面窄的斜切侧壁，蓝色星心和肩部小星用贴图表现。[查看建模与检查方法](assets/anatomy/helmets_armor.md#star-armor)

![独立分节辫、非对称肩甲和胸星的线框与渲染对照](gallery/star_armor_wire_render.png)

---

## 核心特性

1. **强制「正交三视图 / 六视图确认闸门」（Stage 1）**：严禁直接看透视宣传图盲猜坐标。开工先产出（或沿用用户指定的）零透视正交三视图或**正交六视图（正/背/左/右/顶/底）**，**经用户确认后才进入 Blender 建模**。
2. **六视图体素高模 → 去抖动转角优化 → 类棋盘格四边化管线（`assets/voxel_quad_pipeline.py`）**：
   - 6 张正交剪影体素求交（Visual Hull）直接锁定六方向 1:1 高模底胚；
   - 保体积 Taubin 低通优化器滤除体素阶梯高频抖动，提取特征折线并计算边线走向与转折角度；
   - 高模先用斜侧光逐一自检六个白模视角，修正后交用户确认。精密机械装配逐件布线，保留槽口、螺丝座和铰链硬边。下列重拓扑流程适用于有机或单壳高模。
   - 特征引导 `Quadriflow` 保锐边四边化 + `Shrinkwrap` 贴面 + 锁定硬棱折痕的**类棋盘格均匀四边细化**（切向均匀松弛 + `BVHTree` 贴面），并输出四边面占比、极点分布与棋盘格均匀度指标。
3. **融合开源布线规范的关节与拐角环绕指南（`assets/quad_topology_guide.md`）**：系统规定单轴关节外展内收 3 环扇形/菱形环绕、球关节斜向 C 字环绕、硬表面 L/T 折角斜接包边环、开孔/卡槽闭合边框环、圆柱交汇同心颈环、极点远离折角与高光区、3-to-1 / 4-to-2 规范减线与 `Boolean → Bevel → Weighted Normal` 修改器栈。
4. **每轮必做六角度出图检查与游戏级拓扑质检（`assets/tokusatsu_qa.py` + `render_6view_inspection`）**：每改完一轮必须从 **Front / Back / Left / Right / Top / Bottom** 六个正交角度出白模与**真四边拓扑线框图**（临时线框笼，杜绝 `ShaderNodeWireframe` 伪三角线）进行逐角精修；全身皮套同步执行 `assets/anatomy/full_suit.md` + `assets/rig_qa.py`（Unity 4 权重上限审计 + `BVHTree` 姿态自相交穿模检测）。
5. **Unity 专用 4K 纯色贴图 + OpenGL (`+Y`) 法线（Stage 5）**：
   - 需要保留已有 UV 方向时用 rotate=False，另查分辨率、扩边和锯齿。
   - 自发光烘焙后核对底色与原始色值。
   - Cycles `ShaderNodeBevel` 直接烘焙 Unity 原生 OpenGL (`+Y`) 切线空间法线，在目标引擎复核接缝与条纹。

---

## QA 回归测试

在仓库根目录用独立 Blender 进程运行。测试会重置当前场景。

    blender --background --factory-startup --python-exit-code 1 --python tests/blender_qa.py

本地测试环境为 Windows Blender 5.3.1。Linux Blender 5.0.0 的结果以 [CI 记录](https://github.com/MaverickChou/tokusatsu-blender-skill/actions/workflows/qa.yml) 为准。测试在内存中生成场景并实际调用 Cycles 渲染。Unity 导入和动作播放需要单独验证。

- audit_topology 默认检查封闭实体。经确认的单层衣料可传 allow_boundary=True。此选项会豁免所有边界，包括意外裂口，需复查边界数。
- self_hits 排除共享顶点的面。pair_hits(a, b) 返回当前帧世界空间中相交的求值网格面编号对。接触不一定是穿模，完全包裹可能漏检。
- check_landmarks 对比正侧背关键点的归一化纵坐标，默认容差为锚点高度的 2%。无法据此确认真实尺度或深度。[查看测试输入和预期输出](tests/blender_qa.py)。

## 快速安装

### Antigravity / Codex（当前项目级）
```bash
git clone https://github.com/MaverickChou/tokusatsu-blender-skill.git .agents/skills/tokusatsu-blender-skill
```

### Antigravity（全局安装）
```bash
# Windows
git clone https://github.com/MaverickChou/tokusatsu-blender-skill.git "%USERPROFILE%\.gemini\config\skills\tokusatsu-blender-skill"

# macOS / Linux
git clone https://github.com/MaverickChou/tokusatsu-blender-skill.git ~/.gemini/config/skills/tokusatsu-blender-skill
```

### Claude Code / Cursor
将克隆后的目录放入 `.claude/skills/tokusatsu-blender-skill` 或 `.cursor/skills/tokusatsu-blender-skill` 即可。

---

## 目录结构

```text
tokusatsu-blender-skill/
├── SKILL.md                              # 核心全流程规范（Stage 0 - Stage 5 + 绑定复查）
├── README.md                             # 英文说明文档
├── README.zh-CN.md                       # 简体中文说明文档
├── LICENSE                               # MIT 开源协议
├── gallery/                              # 实战案例效果图（真剑丸 & 书道手机）
└── assets/
    ├── mechanical_assembly.md
    ├── assembly_preview.py
    ├── triview_prompt_templates.md       # 正交三视图 / 六视图生成提示词模板
    ├── voxel_quad_pipeline.py            # 六视图体素高模、去抖动转角优化、类棋盘格四边化与六角度出图工具
    ├── quad_topology_guide.md            # 关节/拐角环绕布线、极点管理、3-to-1/4-to-2 减线与硬表面拓扑指南
    ├── tokusatsu_qa.py                   # 拓扑质检与真四边线框渲染工具
    ├── rig_qa.py                         # Unity 权重审计与 BVH 姿态穿插检测工具
    └── anatomy/
        ├── weapons.md                    # 战队/骑士武器解剖清单
        ├── belts_drivers.md              # 假面骑士驱动器/腰带解剖清单
        ├── ultraman_items.md             # 奥特曼变身器/手镯解剖清单
        ├── helmets_armor.md              # 头盔/复眼/护目镜/胸甲解剖清单
        └── full_suit.md                  # 全身皮套比例、受力褶皱与 Unity 绑定验收清单
```

## 开源协议

MIT License — 详见 [LICENSE](LICENSE)。
