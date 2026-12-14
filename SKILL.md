---
name: tokusatsu-blender-skill
description: >-
  Specialized Blender 3D modeling workflow for Tokusatsu props and characters — Kamen Rider
  (假面骑士), Super Sentai (超级战队), Ultraman (奥特曼), transformation belts/drivers, weapons,
  henshin items, and helmets/armor. Enforces an orthographic 3-view generation + user
  confirmation gate before modeling, pixel-calibrated proportions, layered hard-surface
  construction, game-ready topology QA, silhouette overlays, segmented hair, rig fitting,
  Modular Avatar outfits, and Blender to Unity animation checks.
  Local Blender path: J:\SteamLibrary\steamapps\common\Blender\blender.exe.
---

# Tokusatsu Blender Modeling Skill (特摄道具与角色建模规范)

专用于**假面骑士、超级战队、奥特曼及各类特摄道具（变身器、驱动器腰带、专属武器、联动核心件、头盔/胸甲）**的 Blender 3D 建模工作流，兼顾**影视/CSM 机械分层质感**与**游戏可用低模拓扑规范**。

---

## 续作与返修

- 先看当前任务范围。用户要求只看、暂停或先做头部时，停在指定阶段。仅维护 Skill 时不改工程。已确认的参考可直接用于局部修订。新增实拍以能看清的部分为准，保留其余已确认设计，标记推测部位。
- 打开用户指定的最新保存版，先记录文件、对象、修改器、形态键、材质槽和绑定。用户手改后，禁止直接重跑旧生成脚本覆盖成果。另存副本，材质预览前后比对基础坐标、面连接、UV 和形态键。若要求保留网格，形体适配优先用独立形态键，导出时只在副本烘焙。
- 头部、复眼、非对称侧翼、鳞纹辫和动骨预留读 [头盔与装甲](assets/anatomy/helmets_armor.md)。皮套、变身换装、MA 和手势读 [全身角色](assets/anatomy/full_suit.md)。扣盖、腰包和单骨动作读 [腰带](assets/anatomy/belts_drivers.md)。
- 胸甲、护颈、肩甲和侧腰返修先读 [星纹装甲实例](assets/anatomy/helmets_armor.md#star-armor)。分清主体、斜切侧壁和贴图纹样，分别检查独立白模与头发试装的遮挡。
- 收到圈图时先复现同一版本、同一视角和姿势，逐圈对应到对象。区分轮廓偏差、遮挡、穿插、明暗假缝和真实断口。用同机位前后对比交付。只报告实测范围，记清未验证平台。用户要求更新 Skill 时，把可复用方法写进相应章节，替换冲突旧规则，避免把单个角色的数值设成通用要求。

## 核心铁律（不可跳过）

1. **三视图先行与用户确认闸门（Mandatory Gate）**：
   新建模型或更换整体形态时，**禁止直接看透视宣传图盲写坐标建模**。必须先在 Stage 1 取得**标准正交三视图（Orthographic 3-View Sheet）**并交由用户确认；**未获用户明确确认前，严禁进入 Blender 建模**。
2. **量化比例标定，禁止凭感觉猜尺寸**：
   三视图确认后，必须按三视图的像素比例建立各部件的精确相对尺寸表（宽度、厚度、护手展开角、核心件直径、分件起止高度），再编写 `bpy` 脚本。
3. **三层造型原则（杜绝“光面基础几何体硬拼”）**：
   - **Primary（大剪影）**：严格贴合三视图外轮廓与主轴曲线。
   - **Secondary（装甲分层与机械结构）**：底座 + 装甲外壳 + 阶梯切面 + 联动机关（卡槽、滑轨、旋转盘、翻盖、护弓、镜棱罩）。
   - **Tertiary（硬表面可读细节）**：倒角（Bevel/Chamfer）、分模线凹槽、扳机/按键、凸起徽章与肋条。
4. **游戏拓扑硬性指标（低模/白模阶段必检）**：
   - 主体全四边面（Quads），仅允许在刀尖/圆极点存在极少量合理三角面；
   - **0 N-gons、0 非流形边（Non-Manifold）、0 孤立顶点、法线统一朝外**；
   - 合理硬软边法线（Sharp Edges by Angle），绝不出现整块糊成一团的平滑着色；
   - **联动/可动部件必须独立分件并居中局部轴心（Pivot）**（如秘传圆盘、表盘、驱动器翻盖、扳机、卡槽核心）。

---

## 标准五阶段工作流（Stage 0 → Stage 4）

### Stage 0：需求定档（用户默认偏好已锁定）
默认采用以下基准（除非用户单次任务显式覆盖）：
- **比例标准（默认）**：**CSM / Memorial Edition / 剧中皮套写实比例**——刀身修长锋利、装甲线条凌厉紧致、驱动器/头盔贴合人体真实尺度，**严禁做成肥厚缩水的 DX 玩具比例**。
- **面数预算（默认 PC / 主机游戏精度）**：
  - 特摄武器/变身器：`5,000 – 15,000 tris`（允许为关键硬表面轮廓、倒角、装甲阶梯与可动圆盘/插槽分配充足段数，确保剪影锐利、光影转折干净）
  - 骑士腰带/驱动器/头盔：`8,000 – 20,000 tris`
  - （仅当用户明确要求手游低模时，降档至 `1,500 – 4,000 tris`）
- 全身角色优先执行 `assets/anatomy/full_suit.md`，按需叠加头盔与腰带清单。先锁定形态、姿态、包含与排除项，参考照片中的道具不自动纳入。
- **品类路由**：读取对应解剖清单（见下方 `assets/anatomy/`）：
  - 武器/刀剑/枪械 → `assets/anatomy/weapons.md`
  - 骑士驱动器/腰带 → `assets/anatomy/belts_drivers.md`
  - 奥特曼变身器/手镯 → `assets/anatomy/ultraman_items.md`
  - 头盔/复眼/胸甲 → `assets/anatomy/helmets_armor.md`
- **交付阶段**：先产出正交三视图确认 → 再出游戏低模拓扑白模（Clay + 真四边线框）→ 确认后再进入 UV 展开 / PBR 材质 / 贴图。

### Stage 1：正交三视图生成 & 用户确认（MANDATORY GATE）
若用户已提供并明确选定正交三视图，保留原图并沿用确认结果，转 Stage 2。未确认时先展示和确认。缺图时按下列流程生成。

1. 读取 `assets/triview_prompt_templates.md`，结合用户上传的参考图特征，编写精确的三视图生成描述。
2. 使用可用的图像生成工具或图像子代理 生成**标准工程正交三视图（Front 正视 / Side 侧视 / Back 或 Top 视 + 必要时护手/核心局部放大）**：
   - 纯白或浅灰中性底色、无背景杂物、无文字水印；
   - **严格正交投影（Flat Orthographic）**，零透视变形，三视图上下/左右基准线严格对齐；
   - 明确画出特摄道具的**装甲阶梯厚度、分模线、机械联动结构与可动件轮廓**。
3. **停止并向用户展示三视图**（直接嵌入/展示生成的三视图），请用户确认：
   - 比例与剪影是否准确（CSM/皮套比例 vs DX 玩具比例）？
   - 厚度、护手/机关结构、背面细节是否符合预期？
   - 若用户指出任何偏差，先迭代修改三视图，直到用户确认通过。

### Stage 2：三视图比例标定与分件规划
用户确认三视图后：
1. 使用 Python（Pillow/numpy）或基于已确认三视图进行**关键尺寸标定**，输出分件表：
   - 总长/总宽/总厚（真实米制单位，如特摄单手剑 `0.85–0.95 m`、驱动器主机宽 `0.18–0.22 m`）；
   - 各部件的 `Z` 起止区间、`X` 厚度、`Y` 宽度与角度；
   - 独立可动件列表及其 Pivot 轴心位置与运动轴（如 `SM_HidenDisk` 绕局部 `Z` 旋转）。
2. 确定统一游戏坐标系：
   - 武器：`+Z` 朝向刀尖/枪口，原点在握柄/护手轴心，`X = 0` 为左右对称面；
   - 腰带/驱动器：`-Y` 朝向正前方，`+Z` 朝上，原点在驱动器几何中心；
   - 头盔：`-Y` 朝向面部正前方，`+Z` 朝上，原点在颈部/头部中心。

### Stage 3：Blender 无头建模（Headless `bpy` + `bmesh`）
- Blender 路径：优先读取环境变量 `BLENDER_PATH` 或系统 `PATH` 中的 `blender`，若未命中则自动探测常见安装路径（`Program Files\Blender Foundation\` / Steam `Blender` / macOS `/Applications/Blender.app`），禁止在脚本中写死个人本机路径。
- **低模拓扑优先使用纯 `bmesh` 放样/挤出/倒角构建**，避免用布尔运算制造碎三角面和非流形边；若必须用布尔挖槽，事后必须手动或脚本清理为干净四边拓扑。
- 命名规范：统一 `SM_<PartName>`（Static/Skeletal Mesh 前缀），全部挂在 `<AssetName>_Root` Empty 下，保持层级整洁。
- 材质（白模阶段）：中性哑光黏土白模材质（带轻微 AO 增强接缝可读性）。

### Stage 4：自动质检、叠图比对与多角度交付
运行 `assets/tokusatsu_qa.py`（或在建模脚本中调用同类逻辑）完成：
1. **拓扑质检（`topology_report.json`）**：逐件输出顶点数、四边面数、三角面数、N-gon 数（必须为 0）、非流形边数（必须为 0）、孤立顶点数（必须为 0）、导出游戏三角面总数。
2. **多角度白模 + 真四边线框渲染**：
   - 正交三视图白模（全身角色用 Front / Side / Back，其他按已确认视图）
   - 3/4 英雄透视白模 + 关键机械区特写白模
   - **真四边线框图**（使用临时 `WIREFRAME` modifier 线框笼渲染，**禁止用 `ShaderNodeWireframe`**，因为后者会把四边面强行画出三角对角线）
3. **自查与迭代**：用可显示图像的工具逐张查看渲染图，与 Stage 1 确认的三视图逐项核对剪影、厚度、分件衔接与穿插问题；发现缝隙、比例偏差或造型僵硬时必须先修正重渲再交付。
全身皮套须执行 `assets/anatomy/full_suit.md` 的复查表，提交同尺度轮廓对照及领口、佩挂件、受力褶皱的斜视近景。检查结构和布料后再判定白模通过。

4. **资产导出**：输出 `.blend`、`.glb`、`.fbx` 以及可视化预览报告。

### Stage 5：Unity 引擎导入专用（UV + 纯色贴图 + 无畸变法线）
当用户需要在 Unity 中重新制作材质、仅需干净贴图与法线时，严格执行：
1. **统一单图集防锯齿 UV 展开**：
   - 展开前必须沿**所有色块分界边（`f0.material_index != f1.material_index`）**与硬边（`> 48°`）打上 UV Seam，让不同颜色区各自成岛，**从根源消灭色块交界的锯齿**；
   - 打包时固定 `rotate=False`（保持刀身、脊条等长条贴图与像素网格竖直/水平对齐，杜绝 45° 阶梯锯齿），对含精细图案的局部（如秘传圆盘 8 格窗口）可适当提高 UV 纹素密度；
   - 保持可动部件（如 `SM_HidenDisk`）独立分件与居中轴心，但所有部件共享一张 `2048×2048` 无重叠 UV 图集。
2. **纯色贴图（`*_BaseColor.png`，无任何 PBR/光照）**：
   - 使用 `ShaderNodeEmission` + `Standard` 色彩管理 + `bake(type='EMIT')` 烘焙，保证 100% 纯平 RGB 色块（无阴影、无高光、无金属/粗糙度信息），扩边 `margin=16` 防 Unity Mipmap 渗色；
   - 若道具包含复杂图案（如圆盘折神剪影、徽章、表盘刻度），禁止从低分辨率宣传图直接硬裁放大，必须用 `image-generator` 生成 **1024×1024 无光照正交高清平面图**后再精准对齐投射烘焙。
3. **无畸变切线空间法线（`*_Normal.png`，Unity OpenGL `+Y`）**：
   - 优先使用 Cycles **`ShaderNodeBevel`（`samples=16`, `radius≈0.0010–0.0012`）直接对低模烘焙 `type='NORMAL'`**（`use_selected_to_active=False`、`normal_space='TANGENT'`、`normal_r='POS_X'`、`normal_g='POS_Y'`、`normal_b='POS_Z'`、`margin=16`）；
   - 避免对薄刀身/窄辐条使用过大 `cage_extrusion` 的高低模射线烘焙，防止射线穿模产生条纹与彩虹畸变；
   - 导出 FBX 时勾选 `use_tspace=True`（导出切线空间），并仅绑定单材质槽（纯色贴图 + 法线）。

---

## 全身角色绑定与动作复查
涉及蒙皮、Humanoid、手指、握拳、肩线或姿态返修时，执行 `assets/anatomy/full_suit.md` 的「全身角色绑定与 Unity 交付」。先核对最新版工程，保留已确认部分。分别检查编辑姿态和导出姿态，使用 `assets/rig_qa.py` 审计权重和姿态穿插。已有角色只修局部时沿用已确认参考，无需重新生成整套三视图。

## 配套资产索引

- `assets/rig_qa.py` — 骨骼权重与求值网格相交检查

- `assets/anatomy/full_suit.md` — 全身角色体型、衣片连接、佩挂件和布料褶皱复查表

- `assets/triview_prompt_templates.md` — 特摄四大品类正交三视图提示词模板（Stage 1 必读）
- `assets/anatomy/weapons.md` — 战队/骑士武器解剖清单
- `assets/anatomy/belts_drivers.md` — 假面骑士驱动器/腰带解剖清单
- `assets/anatomy/ultraman_items.md` — 奥特曼变身器/手镯解剖清单
- `assets/anatomy/helmets_armor.md` — 特摄头盔/复眼/胸甲解剖清单
- `assets/tokusatsu_qa.py` — Blender 5.x 兼容拓扑审计与真四边线框渲染工具模块
