# Barcelona Pavilion (1929) — LEGO Architecture Micro-Scale Spec

> 建筑原型：路德维希·密斯·凡·德·罗（Ludwig Mies van der Rohe）& 莉莉·赖希（Lilly Reich），1929 年巴塞罗那国际博览会德国馆（1986 年原址复建）。

## 1. 比例与整体尺寸
* **真实建筑尺寸**：石灰华台基约 `53 m × 17 m`，主体净高约 `3.1 m`，平屋顶极薄。
* **乐高模型尺寸（Architecture Landmark 桌面规格）**：
  * 黑色标准展示底座：**`34 × 16 studs`**（约 `27.2 cm × 12.8 cm`），厚 2 plates，四周 1-stud 黑色光面砖边框，前缘居中为 `1×8` 铭牌 `"Barcelona Pavilion"`。
  * 石灰华台基（Podium）：**`32 × 14 studs`**（`i = 1..32, k = 1..14`），台面高度 `level 4`（相对底座高 2 plates）。
  * 主体净空高度：**`8 plates`**（`level 4 → 12`，约 `25.6 mm`），使细长柱列、黄金玛瑙墙与庭院铜像都能清晰呈现且比例舒展。
  * 屋顶板：**`2 plates`**（`level 12` 白色结构板 + `level 13` 白色光面砖封顶，零外露凸点）。
* **预估零件数**：约 300 ~ 450 块常见量产件。

## 2. 平面分区（俯视坐标系：`i = 0..33` 左→右，`k = 0..15` 前→后，前立面朝 `-z`）

| 区域 | 坐标范围 `(i, k)` | 高度 `(level)` | 关键建筑特征与用料 |
| :--- | :--- | :--- | :--- |
| **黑色底座与边框** | `0..33, 0..15` | `0..2` | Black plates + 1-stud Black tiles 边框 + 前中 `4162` 铭牌 |
| **入口石灰华台阶** | `1..9, 1..3` | `2..4` | Tan 阶梯（`k=1` 为 `L2`，`k=2` 为 `L3`，`k=3` 接入 `L4` 台面） |
| **前部开放平台** | `1..15, 3..7` | `4` | Tan / Dark_Tan 光面地砖（模拟石灰华大块石板网格） |
| **主水池（大水池）** | `16..31, 2..7` | `2..3` | 下沉式浅池：Dark_Blue 底板 + Trans_Light_Blue 光面砖水面，四周 Tan 压顶 |
| **左侧办公附属体量** | `1..8, 8..14` | `4..14` | Tan 围护墙 + Trans_Clear 玻璃隔断 + 独立 White 薄平屋顶 |
| **主展厅屋顶** | `10..27, 5..14` | `12..14` | 标志性大悬挑极薄 White 平屋顶（板 + 光面砖全覆盖） |
| **8 根十字镀铬钢柱** | `i∈{12,16,20,24}`, `k∈{6,12}` | `4..12` | `2×4` 严格柱网：Light_Bluish_Grey `85861` 柱础 + `87994` (3L 细杆) + `85861` 柱头，上下实接承重 |
| **黄金玛瑙主墙 (Onyx Doré)** | `17..21, 9` | `4..12` | 独立自由墙体：Dark_Orange / Reddish_Brown / Tan 分层拼色模拟玛瑙纹理 |
| **绿色大理石墙 (Tinian/Alpine)** | `11..15, 13` & `25, 8..11` | `4..12` | Dark_Green + Sand_Green 层次墙面，界定展厅与水院 |
| **玻璃隔断与光墙** | `13..15, 7` & `22..24, 11` | `4..12` | Trans_Clear / Trans_Black 透明砖板，体现流动空间 |
| **室内微缩陈设** | `17..21, 7..8` | `4..6` | Black 地毯光面砖 + 2 张微缩白色巴塞罗那椅（Barcelona Chair） |
| **后院小水池 & 雕塑《晨曦》** | `27..31, 9..13` | `2..12` | 外侧高墙围合（Tan + Dark_Green），Black 底 + Trans_Black/Trans_Clear 暗镜水面，池中底座立 `90398` 铜像（Pearl_Gold / Dark_Bluish_Grey） |

## 3. 配色约束（全采用真实常见量产色，方便国内高砖或 BrickLink 采购）
* **底座/地毯/小水池底**：`Black`
* **石灰华台基/墙面/台阶**：`Tan`（主色）+ 少量 `Dark_Tan` 点缀石板肌理
* **悬挑平屋顶/巴塞罗那椅**：`White`
* **镀铬钢柱**：`Light_Bluish_Grey`
* **黄金玛瑙墙**：`Dark_Orange`、`Reddish_Brown`、`Tan`
* **绿大理石墙**：`Dark_Green`、`Sand_Green`
* **水池与玻璃**：`Trans_Light_Blue`、`Dark_Blue`、`Trans_Clear`、`Trans_Black`
* **《晨曦》雕塑**：`Pearl_Gold`（或 `Dark_Bluish_Grey`）

## 4. 拼装步骤规划（写入 `.mpd` 便于 Studio 直接出说明书）
1. **Step 1**：黑色展示底座底层（`L0..L1`）与前缘铭牌边框
2. **Step 2**：石灰华台基主体（`L2..L3`）、入口台阶与大小水池池底
3. **Step 3**：台面石灰华光面铺装（`L4`）、水池透明水面与室内黑地毯/长凳
4. **Step 4**：8 根独立柱网（柱础 + 细杆 + 柱头）与《晨曦》雕塑底座
5. **Step 5**：自由平面隔墙（黄金玛瑙墙、绿大理石墙、石灰华围墙、玻璃隔断与巴塞罗那椅）
6. **Step 6**：左侧办公区屋顶与主展厅大悬挑白色平屋顶（结构层 + 光面封顶）

## 5. 校验与交付清单
* `brickcad` 物理校验：`check()`（单连通件、0 碰撞）、`sturdiness()`（稳定性评估）、`assembly_check()`（可逐步装配）、`describe_model(like="architecture")`
* `BrickLink-Studio-MCP` 校验与转换：`check_colors`（颜色存在性检查）、生成 `.io` 文件供 BrickLink Studio 2.0 直接打开
* 视觉预览：多角度渲染图（前 3/4、后 3/4、正面、俯视）
* 采购与说明书输出：`bom.xml`（BrickLink Wanted List）、`bom.csv`（通用/高砖配单表）、`instructions/`（brickcad 自动生成 HTML/PDF 说明书，同时 `.io` 可直接在 Studio Instruction Maker 微调）
