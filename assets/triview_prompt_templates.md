# 特摄道具正交三视图生成模板（Stage 1）

调用 `image-generator` 生成三视图时，务必遵循以下原则，**避免生成透视宣传图、斜视角或杂乱背景**：

## 通用强制约束（所有品类必加）
- **投影方式**：`strictly flat orthographic technical turnaround sheet, zero perspective distortion, CAD blueprint proportions`
- **布局对齐**：`three aligned orthographic views arranged side-by-side on a clean pure white studio background: Side Profile View, Front Edge/Face View, and Back/Top View, sharing exact horizontal alignment guides`
- **质感风格**：
  - 若用于**白模/拓扑参考**：`clean matte clay / neutral grey-and-color-coded mechanical concept turnaround, crisp hard-surface bevels, clear panel lines, no dramatic shadows, even flat studio lighting, no text, no watermark`
  - 若需**同步确认配色与材质分区**：`clean Bandai Memorial Edition / CSM product design turnaround sheet, crisp studio lighting, clear material separation (metallic gold, brushed silver, glossy red/black, translucent parts), no text, no watermark`
- **参考图传递**：始终把用户上传的参考图路径一并交给 `image-generator` 作为视觉依据，同时在文字里显式写清**容易画错的机械结构**（如左右对称性、刃口朝向、折扇护手位置、可动圆盘/插槽位置）。

---

## 品类专用补充描述

### 1. 特摄武器/刀剑（Super Sentai / Kamen Rider Weapons）
- 视图组合：**主侧面全视图（完整展示刀身弧度、护手装甲、刀背脊条、握柄与剑首）** + **正刃口方向正视图（展示刀身厚度、护手/圆盘宽度与左右对称结构）** + **俯视/轴向横截面视或护手机关特写**。
- 必写特征：明确标注刀刃朝向与护手/联动机关所在侧（例如“护手折扇与刀背金条位于刀背侧，银色开刃斜面位于对侧”），要求画出清晰的**装甲阶梯厚度、分模线、凹槽血槽、扳机与独立圆盘/核心槽**。

### 2. 假面骑士驱动器/腰带（Kamen Rider Drivers / Belts）
- 视图组合：**正视图（主面板、插槽、发光窗、徽章）** + **侧视图（机身厚度、插槽深度、扳手/推杆行程）** + **俯视图（顶面卡槽、按钮、腰带接口弧度）**。
- 必写特征：区分闭合待机态与展开变形态（如适用），清晰表现透明外壳下的机械内构、卡扣与腰带连接扣。

### 3. 奥特曼变身器/手镯（Ultraman Henshin Items）
- 视图组合：**正视图** + **侧视图** + **背视图**（如具备展开机构，可标注“闭合态正/侧视 + 展开态正视”）。
- 必写特征：强调流畅的有机-工业混合曲面、水晶/宝石透明核心、金属箍环、握持手指凹槽与按键布局。

### 4. 特摄头盔/胸甲（Helmets & Armor）
- 视图组合：**正视图（严格左右对称）** + **正侧视图（展示复眼/护目镜曲率、头冠/天线/头镖轮廓、下巴与后脑线条）** + **背视图**。
- 必写特征：清晰标出复眼/护目镜边界、额头信号灯、呼吸口格栅、天线/头镖根部连接结构及头盔分件接缝线。

### 5. 全身角色
同一个【角色 / 形态】穿着【已确认分件】，三人像从左到右为正面、向左的严格侧面、背面。全身等高等比例，正交白底，无文字，留出头脚边距。双脚平行略分，双臂自然外展约 20 度，手指伸展放松。保留【角色左侧特征】与【角色右侧特征】，三视图解剖侧一致。明确排除【排除项】。缺少背面资料时沿用已知结构，图外注明推定。
