# LEGO MOC Design Workflow (`lego-mock`)

一套面向个人乐高 MOC（My Own Creation）创作的轻量端到端工作流：**设计意图 → AI 参数化电子建模 → 物理/颜色校验与渲染 → BrickLink Studio 预览微调 → 拼装说明书 & 零件表 → 一键采购拼装**。

项目采用 **方案 B（`brickcad` + `BrickLink-Studio-MCP`）**，统一运行在项目本地 `uv` 虚拟环境中，直接复用本机 **BrickLink Studio 2.0** 的 LDraw 几何库与零件色表。

---

## 一、整体架构与工作流

```text
[1. 设计意图 spec.md]
        │  参考图 / 比例尺 / 模块拆分 / 色板约束
        ▼
[2. 参数化建模 build.py] ──▶ brickcad (Python / MCP)
        │  生成 model.mpd（LDraw 文本格式，含子模型与分步 0 STEP）
        ▼
[3. 自动化校验与渲染 scripts/workflow.py]
        ├── brickcad:      碰撞检测 / 单连通件检查 / 物理稳定性(sturdiness) / 可装配性(assembly_check)
        ├── Studio-MCP:    转换为原生 .io / 真实量产色校验(check_colors) / 线稿多视图
        └── 视觉迭代:       输出多角度 PNG 渲染图，看图修正造型与结构
        │
        ▼
[4. BrickLink Studio 2.0 预览与微调]
        │  双击 model.io 精细微调、核查 Stability / Color Validator / 估价降本
        ▼
[5. 说明书 & 零件表 → 实体采购]
        ├── instructions/  自动生成可点击单步交互网页 index.html + PDF 说明书（也可在 Studio Instruction Maker 精排）
        ├── bom.xml        BrickLink Wanted List 格式（官方正品 / Auto-Select / BrickHunter→PAB）
        └── bom.csv / bom_detailed.csv  通用清单（高砖 GoBricks / 淘宝配砖店 / Rebrickable 余料比对）
```

### 工具分工说明

| 组件 | 路径 | 职责 |
| :--- | :--- | :--- |
| **`brickcad`** | `tools/brickcad/` | AI 乐高 CAD 内核：网格/墙体/铺装/屋顶原语、真实物理连接与稳定性校验、可装配性检查、OpenGL 渲染、HTML/PDF 说明书、Web 3D 交互预览（`brickcad studio`），内置 8 大乐高主题设计指南（如 `lego-architecture`） |
| **`BrickLink-Studio-MCP`** | `tools/BrickLink-Studio-MCP/` | 直接对接本机 `/Applications/Studio 2.0` 的零件库与色表：`.mpd ↔ .io` 双向转换、真实可买颜色校验（`check_colors`）、BrickLink XML / Rebrickable CSV 导出、轮廓线多角度渲染 |
| **`scripts/workflow.py`** | `scripts/workflow.py` | 统一流水线入口：一次调用完成保存 `.mpd`、全量校验、转 `.io`、颜色检查、导出 BOM、渲染多视角图、生成说明书 |
| **`scripts/test_mcp.py`** | `scripts/test_mcp.py` | 一键验证 `.mcp.json` 中两个 MCP 服务的真实 stdio 握手与工具调用 |

---

## 二、目录结构

```text
lego-mock/
├── pyproject.toml                  # 项目本地 uv 环境配置
├── .mcp.json                       # brickcad + bricklink-studio 双 MCP 配置
├── README.md                       # 本说明文档
├── scripts/
│   ├── workflow.py                 # 标准化验证/转换/渲染/导出流水线
│   └── test_mcp.py                 # 双 MCP 连通性测试脚本
├── tools/
│   ├── brickcad/                   # brickcad（data/ldraw 软链至本机 Studio 2.0）
│   └── BrickLink-Studio-MCP/       # BrickLink Studio MCP Server
└── projects/
    └── barcelona-pavilion/         # 示例项目：密斯·巴塞罗那展览馆 (1929)
        ├── spec.md                 # 建筑规格书、分区平面与配色
        ├── build.py                # 参数化建模脚本
        ├── model.mpd               # LDraw 源码（含步骤与铭牌贴纸）
        ├── model.io                # BrickLink Studio 2.0 原生文件（可直接双击微调）
        ├── bom.xml                 # BrickLink Wanted List XML
        ├── bom.csv                 # Rebrickable / 通用 CSV 零件表
        ├── bom_detailed.csv        # 带零件英文名称的详细零件表
        ├── validation_report.json  # 完整物理/碰撞/颜色/风格校验报告
        ├── renders/                # 多角度渲染图与四视图拼图
        └── instructions/           # 自动生成的 HTML + PDF 拼装说明书
```

---

## 三、环境准备与常用命令

### 前提条件
* macOS，已安装 `uv` 与 **BrickLink Studio 2.0**（默认路径 `/Applications/Studio 2.0`）。

### 1. 初始化 / 同步本地 `uv` 环境
```bash
uv sync --python 3.13
```

### 2. 验证两个 MCP 服务连通性
```bash
.venv/bin/python scripts/test_mcp.py
```
预期输出 `bricklink-studio`（28 tools）与 `brickcad`（120 tools）均为 `[OK]`。

> `.mcp.json` 已按当前仓库绝对路径配置好 `brickcad` 与 `bricklink-studio`，支持 MCP 的 AI 客户端（如 Claude Code / Cursor / Antigravity 等）可直接读取或复制其中的 `mcpServers` 配置。

### 3. 运行示例项目（巴塞罗那展览馆）
```bash
STUDIO_DIR="/Applications/Studio 2.0" .venv/bin/python projects/barcelona-pavilion/build.py
```

### 4. 本地 3D 预览与微调（两种方式）
* **方式 A（推荐，人工精修 & 出精排说明书）**：直接用 **BrickLink Studio 2.0** 打开 `projects/<name>/model.io`：
  ```bash
  open -a "/Applications/Studio 2.0/Studio.app" projects/barcelona-pavilion/model.io
  ```
* **方式 B（轻量浏览器 3D 预览 & 逐步回放）**：
  ```bash
  .venv/bin/brickcad studio projects/barcelona-pavilion/model.mpd
  ```

---

## 四、新建一个你自己的 MOC 项目（标准步骤）

1. **建目录并写意图**：新建 `projects/<my-model>/spec.md`，写清参考图/尺寸比例、模块拆分和配色限制（可参考 `tools/brickcad/skills/lego-*/SKILL.md` 中对应主题的官方套装经验）。
2. **编写 `build.py`（或直接通过 MCP 交互搭建）**：
   * 推荐用 Python 脚本调用 `brickcad` 原语（`slab`、`wall`、`paving`、`place_on_grid`、`sticker`）按模块和步骤（`step=1..N`）生成模型，最后调用 `scripts/workflow.py` 的 `run_pipeline()`。
   * 每次运行后检查 `renders/*.png` 和 `validation_report.json`，重点关注：
     * `brickcad_check.ok == True`（`pieces == 1`，`n_collisions == 0`）
     * `brickcad_sturdiness`（无易倾倒或松动件）
     * `studio_colors`（0 个不存在的零件颜色）
3. **Studio 最终体检**：在 BrickLink Studio 2.0 打开 `model.io`，查看 `Model Info` 估价，将隐藏在内部的结构件替换为最便宜的常见色以降低成本；如需更精美的排版，可直接在 Studio 的 **Instruction Maker** 微调步骤导出 PDF。
4. **零件采购**：
   * **高性价比试拼（高砖 GoBricks / 淘宝配砖）**：上传 `bom.csv` 或 `bom.xml`（或将 `bom_detailed.csv` 发给支持配单的店铺）。
   * **100% 乐高正品**：在 Studio 点 `Add to Wanted List`，或在 BrickLink 网页端 `Want → Upload → Upload BrickLink XML format` 粘贴 `bom.xml`，再用 `Buy All → Auto-Select` 筛选地区拼单；常见在产件可配合浏览器插件 **BrickHunter** 导入乐高官网 **Pick a Brick**。
   * **查已有余料**：将 `bom.csv` 导入 **Rebrickable** 与自己的已有套装比对，只补齐缺失零件。
