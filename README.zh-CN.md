# tokusatsu-blender-skill（特摄道具与皮套角色 Blender 建模 Skill）

<p align="center"><a href="README.md">English</a> | <b>简体中文</b></p>

专用于**假面骑士、超级战队、奥特曼**等特摄题材的 AI Agent Blender 建模技能包（`SKILL.md` + 品类解剖清单 + 拓扑/绑定质检脚本），覆盖**变身器、驱动器腰带、可变形联动道具、专属武器、头盔硬甲与全身皮套角色**，面向 **PC/主机游戏精度** 与 **Unity 引擎无缝交付**。

原生适配 **Antigravity**、**Codex**、**Claude Code**、**Cursor** 等支持 `SKILL.md` 的 AI 编程助手。

---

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

1. **强制「正交三视图确认闸门」（Stage 1）**：严禁直接看透视宣传图盲猜坐标。开工先产出（或沿用用户指定的）零透视正交三视图/多形态对照图，**经用户确认后才进入 Blender 建模**。
2. **CSM / 剧中皮套写实比例 + PC/主机面数预算**：拒绝肥厚缩水的 DX 玩具比例，按像素标定精确尺寸，采用「大剪影 → 装甲分层/机械联动 → 硬表面倒角/分模线」三层造型原则。
3. **游戏级拓扑与真四边线框质检（`assets/tokusatsu_qa.py`）**：强制 `0 N-gon`、`0 非流形边`、`0 孤立顶点`，使用临时线框笼渲染**真四边拓扑线框**（避免 `ShaderNodeWireframe` 强制画出三角对角线）。
4. **全身皮套与 Unity Humanoid 绑定复查（`assets/anatomy/full_suit.md` + `assets/rig_qa.py`）**：支持手套十指连续拓扑、肩线/腋下/胸章多姿态复查、Unity 4 权重上限审计与 `BVHTree` 姿态自相交穿模检测。
5. **Unity 专用 4K 防锯齿纯色贴图 + 无畸变 OpenGL (`+Y`) 法线（Stage 5）**：
   - 按色块与硬边切 UV Seam + `rotate=False` 打包，彻底消除斜向阶梯锯齿，并对屏幕/按键/徽章文字区自动提高 UV 纹素密度；
   - `EMIT` + `Standard` 烘焙 100% 纯平无光照 BaseColor（无 PBR 残留），方便进 Unity 重做材质；
   - Cycles `ShaderNodeBevel` 直接烘焙 Unity 原生 OpenGL (`+Y`) 切线空间法线，彻底避免薄刀身/窄件射穿条纹。

---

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
    ├── triview_prompt_templates.md       # 正交三视图生成提示词模板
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
