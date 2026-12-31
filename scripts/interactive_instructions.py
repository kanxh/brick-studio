"""Generate a self-contained interactive step-by-step HTML LEGO instruction viewer.

Reads brickcad's `steps.json` (plus optional `bom_detailed.csv` for part titles and
optional sticker metadata) inside an `instructions/` directory and writes an upgraded
`index.html` that opens directly via `file://` with zero server required.

Usage:
    .venv/bin/python scripts/interactive_instructions.py projects/barcelona-pavilion/instructions
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
from pathlib import Path

COLOR_SWATCHES: dict[str, tuple[str, bool]] = {
    "Black": ("#1B2A34", False),
    "White": ("#FFFFFF", False),
    "Tan": ("#E4CD9E", False),
    "Dark_Tan": ("#958A73", False),
    "Light_Bluish_Gray": ("#A0A5A9", False),
    "Light_Bluish_Grey": ("#A0A5A9", False),
    "Dark_Bluish_Gray": ("#6C6E68", False),
    "Dark_Bluish_Grey": ("#6C6E68", False),
    "Dark_Blue": ("#0A3463", False),
    "Blue": ("#0055BF", False),
    "Medium_Blue": ("#5A93DB", False),
    "Sand_Blue": ("#6074A1", False),
    "Dark_Green": ("#184632", False),
    "Green": ("#237841", False),
    "Sand_Green": ("#A0BCAC", False),
    "Olive_Green": ("#9B9A5A", False),
    "Dark_Orange": ("#A95500", False),
    "Orange": ("#FE8A18", False),
    "Reddish_Brown": ("#582A12", False),
    "Dark_Brown": ("#352100", False),
    "Red": ("#C91A09", False),
    "Dark_Red": ("#720E0F", False),
    "Yellow": ("#F2CD37", False),
    "Pearl_Gold": ("#AA7F2E", False),
    "Flat_Silver": ("#898788", False),
    "Trans_Clear": ("#E8F1F5", True),
    "Trans_Light_Blue": ("#AEEFEC", True),
    "Trans_Black": ("#635F52", True),
    "Trans_Dark_Blue": ("#0020A0", True),
    "Trans_Yellow": ("#F5CD2F", True),
    "Trans_Red": ("#C91A09", True),
    "Trans_Orange": ("#F08F1C", True),
}


def _load_titles(bom_csv: Path | None, plain_html: str) -> dict[str, str]:
    titles: dict[str, str] = {}
    if bom_csv and bom_csv.exists():
        with bom_csv.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                part = (row.get("part") or "").strip()
                title = (row.get("title") or "").strip()
                if part and title:
                    titles[part] = title
    # Also parse any titles printed in brickcad's original index.html (e.g., stickers)
    for m in re.finditer(r"\d+×\s+([^\s<]+)\s+([^<(]+?)\s+\(([^)]+)\)", plain_html):
        part, title = m.group(1).strip(), m.group(2).strip()
        titles.setdefault(part, title)
    return titles


def _extract_sticker_page(inst_dir: Path, plain_html: str, n_steps: int) -> dict | None:
    next_png = inst_dir / f"{n_steps + 1:03d}.png"
    if not next_png.exists() and not (inst_dir / "stickers.pdf").exists():
        return None
    items = re.findall(r"<li>(.*?)</li>", plain_html)
    note_items = [html.unescape(re.sub(r"<[^>]+>", "", it)).strip() for it in items]
    return {
        "page": n_steps + 1,
        "step": "Stickers",
        "title": "贴纸打印与粘贴 (Stickers)",
        "image": next_png.name if next_png.exists() else "",
        "is_sticker": True,
        "sticker_pdf": "stickers.pdf" if (inst_dir / "stickers.pdf").exists() else "",
        "notes": note_items,
        "parts": [],
    }


def render_html(payload: dict) -> str:
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    title_escaped = html.escape(payload["title"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title_escaped} — 交互式拼装说明书</title>
<style>
  :root {{
    --bg: #f4f5f7;
    --panel: #ffffff;
    --text: #181c22;
    --muted: #5d6673;
    --border: #e2e6ec;
    --accent: #0f62fe;
    --accent-soft: #edf4ff;
    --done: #198754;
    --done-soft: #e9f7ef;
    --shadow: 0 4px 18px rgba(15, 23, 42, 0.06);
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Segoe UI", system-ui, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
  }}
  header {{
    position: sticky;
    top: 0;
    z-index: 20;
    background: rgba(255,255,255,0.94);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
    padding: 12px 20px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }}
  .brand {{ display: flex; align-items: center; gap: 12px; }}
  .brand h1 {{ margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.01em; }}
  .pill {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;
    background: var(--accent-soft); color: var(--accent);
  }}
  .pill.done {{ background: var(--done-soft); color: var(--done); }}
  .toolbar {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  button, .btn-link {{
    appearance: none; border: 1px solid var(--border); background: #fff; color: var(--text);
    padding: 7px 12px; border-radius: 8px; font-size: 13px; font-weight: 500;
    cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
    transition: all 0.14s ease;
  }}
  button:hover:not(:disabled), .btn-link:hover {{ border-color: #bfc7d4; background: #f8f9fb; }}
  button:disabled {{ opacity: 0.42; cursor: not-allowed; }}
  button.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  button.primary:hover:not(:disabled) {{ background: #0353e9; }}
  button.active {{ background: var(--text); border-color: var(--text); color: #fff; }}

  .progress-bar {{ height: 3px; background: var(--border); width: 100%; }}
  .progress-fill {{ height: 100%; background: var(--accent); width: 0%; transition: width 0.2s ease; }}

  main {{ max-width: 1440px; margin: 0 auto; padding: 18px 20px 32px; }}

  /* Single-step view */
  .step-layout {{
    display: grid;
    grid-template-columns: minmax(0, 1.65fr) minmax(310px, 0.95fr);
    gap: 18px;
    align-items: start;
  }}
  @media (max-width: 980px) {{
    .step-layout {{ grid-template-columns: 1fr; }}
  }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    box-shadow: var(--shadow);
  }}
  .stage-card {{ overflow: hidden; }}
  .stage-top {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 12px 16px; border-bottom: 1px solid var(--border); gap: 10px;
  }}
  .stage-title {{ font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 10px; }}
  .stage-img-wrap {{
    position: relative; background: #fff; display: flex; align-items: center; justify-content: center;
    min-height: 440px; padding: 12px; cursor: zoom-in;
  }}
  .stage-img-wrap img {{
    max-width: 100%; max-height: 68vh; width: auto; height: auto; display: block;
    user-select: none; -webkit-user-drag: none;
  }}
  .nav-arrow {{
    position: absolute; top: 50%; transform: translateY(-50%);
    width: 44px; height: 44px; border-radius: 999px; justify-content: center;
    font-size: 20px; font-weight: 700; background: rgba(255,255,255,0.92);
    box-shadow: 0 4px 14px rgba(0,0,0,0.12); padding: 0;
  }}
  .nav-arrow.prev {{ left: 14px; }}
  .nav-arrow.next {{ right: 14px; }}

  .stage-footer {{
    border-top: 1px solid var(--border);
    padding: 12px 16px;
    display: flex; flex-direction: column; gap: 10px; background: #fafbfc;
  }}
  .scrubber-row {{ display: flex; align-items: center; gap: 12px; }}
  .scrubber-row input[type=range] {{ flex: 1; accent-color: var(--accent); cursor: pointer; }}
  .step-strip {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .step-dot {{
    min-width: 34px; height: 30px; padding: 0 8px; border-radius: 7px;
    font-size: 12px; font-weight: 600; justify-content: center;
  }}
  .step-dot.current {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  .step-dot.completed:not(.current) {{
    background: var(--done-soft); border-color: #a3dfc0; color: var(--done);
  }}
  .kbd-hint {{ font-size: 12px; color: var(--muted); }}
  kbd {{
    background: #eef1f5; border: 1px solid #d5dce4; border-radius: 4px;
    padding: 1px 5px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px;
  }}

  /* Parts sidebar */
  .parts-card {{ padding: 14px 16px; position: sticky; top: 76px; max-height: calc(100vh - 96px); display: flex; flex-direction: column; }}
  .parts-head {{
    display: flex; align-items: center; justify-content: space-between;
    padding-bottom: 10px; border-bottom: 1px solid var(--border); gap: 8px;
  }}
  .parts-head h2 {{ margin: 0; font-size: 15px; }}
  .parts-sub {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
  .parts-list {{ overflow-y: auto; margin-top: 10px; display: flex; flex-direction: column; gap: 7px; padding-right: 2px; }}
  .part-row {{
    display: grid; grid-template-columns: 22px 24px 44px minmax(0, 1fr);
    align-items: center; gap: 9px; padding: 8px 10px;
    border: 1px solid var(--border); border-radius: 10px; background: #fff;
    cursor: pointer; transition: all 0.12s ease; user-select: none;
  }}
  .part-row:hover {{ border-color: #c7d1df; background: #fafcff; }}
  .part-row.checked {{ background: var(--done-soft); border-color: #b7e4cc; opacity: 0.78; }}
  .part-row.checked .part-name {{ text-decoration: line-through; }}
  .chk-box {{
    width: 18px; height: 18px; border-radius: 5px; border: 1.5px solid #b5bfcc;
    display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; color: #fff;
  }}
  .part-row.checked .chk-box {{ background: var(--done); border-color: var(--done); }}
  .swatch {{
    width: 22px; height: 22px; border-radius: 6px; border: 1px solid rgba(0,0,0,0.22);
    position: relative; flex-shrink: 0;
  }}
  .swatch.trans {{
    background-image: linear-gradient(135deg, rgba(255,255,255,0.75) 25%, transparent 25%, transparent 50%, rgba(255,255,255,0.45) 50%, rgba(255,255,255,0.45) 75%, transparent 75%);
    background-size: 10px 10px;
  }}
  .qty {{ font-size: 14px; font-weight: 800; color: var(--text); text-align: right; font-variant-numeric: tabular-nums; }}
  .part-meta {{ min-width: 0; }}
  .part-name {{ font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .part-sub {{ font-size: 11.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .sticker-box {{
    padding: 12px; border-radius: 10px; background: var(--accent-soft);
    border: 1px solid #c9ddff; font-size: 13px;
  }}

  /* Overview Grid Mode */
  .overview-grid {{
    display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px;
  }}
  .overview-item {{ cursor: pointer; overflow: hidden; transition: transform 0.14s ease, box-shadow 0.14s ease; }}
  .overview-item:hover {{ transform: translateY(-2px); box-shadow: 0 8px 24px rgba(15,23,42,0.1); }}
  .overview-item img {{ width: 100%; display: block; border-bottom: 1px solid var(--border); background: #fff; }}
  .overview-cap {{ padding: 10px 12px; display: flex; justify-content: space-between; align-items: center; font-size: 13px; font-weight: 600; }}

  /* Lightbox & BOM Modal */
  .modal-bg {{
    position: fixed; inset: 0; z-index: 50; background: rgba(15, 23, 42, 0.72);
    display: none; align-items: center; justify-content: center; padding: 20px;
  }}
  .modal-bg.open {{ display: flex; }}
  .lightbox-img {{ max-width: 95vw; max-height: 92vh; border-radius: 10px; background: #fff; box-shadow: 0 12px 40px rgba(0,0,0,0.35); cursor: zoom-out; }}
  .bom-modal {{
    background: #fff; width: min(760px, 95vw); max-height: 86vh; border-radius: 14px;
    display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 20px 50px rgba(0,0,0,0.28);
  }}
  .bom-head {{ padding: 14px 18px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
  .bom-search {{ padding: 10px 18px; border-bottom: 1px solid var(--border); }}
  .bom-search input {{ width: 100%; padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; }}
  .bom-body {{ overflow-y: auto; padding: 12px 18px 18px; }}
  .bom-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  .bom-table th, .bom-table td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  .bom-table th {{ color: var(--muted); font-size: 12px; font-weight: 600; position: sticky; top: 0; background: #fff; }}
  .hidden {{ display: none !important; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1 id="modelTitle"></h1>
    <span class="pill" id="stepBadge"></span>
    <span class="pill done" id="partsBadge"></span>
  </div>
  <div class="toolbar">
    <button id="btnSingle" class="active">单步拼装</button>
    <button id="btnOverview">全览网格</button>
    <button id="btnBom">总零件表</button>
    <a class="btn-link" id="linkPdf" href="instructions.pdf" target="_blank">PDF 说明书</a>
    <a class="btn-link hidden" id="linkSticker" href="stickers.pdf" target="_blank">1:1 贴纸页</a>
    <button id="btnReset" title="清空当前已勾选的进度">重置进度</button>
  </div>
</header>
<div class="progress-bar"><div class="progress-fill" id="progressFill"></div></div>

<main>
  <section id="singleView" class="step-layout">
    <div class="card stage-card">
      <div class="stage-top">
        <div class="stage-title" id="stageTitle"></div>
        <div style="display:flex;gap:8px;align-items:center;">
          <button id="btnZoom">🔍 放大</button>
          <button id="btnPrevTop">← 上一步</button>
          <button id="btnNextTop" class="primary">下一步 →</button>
        </div>
      </div>
      <div class="stage-img-wrap" id="imgWrap" title="点击放大查看细节">
        <button class="nav-arrow prev" id="btnPrev" aria-label="上一步">‹</button>
        <img id="stepImg" src="" alt="拼装步骤图">
        <button class="nav-arrow next" id="btnNext" aria-label="下一步">›</button>
      </div>
      <div class="stage-footer">
        <div class="scrubber-row">
          <span style="font-size:12px;color:var(--muted);min-width:54px;">进度跳转</span>
          <input type="range" id="stepSlider" min="0" max="0" value="0">
          <span id="sliderLabel" style="font-size:12px;font-weight:700;min-width:60px;text-align:right;"></span>
        </div>
        <div class="step-strip" id="stepStrip"></div>
        <div class="kbd-hint">
          快捷键：<kbd>←</kbd> / <kbd>→</kbd> 翻页 · <kbd>C</kbd> 勾选本步全部零件 · <kbd>Z</kbd> 放大图片 · 进度自动保存在本地浏览器
        </div>
      </div>
    </div>

    <aside class="card parts-card">
      <div class="parts-head">
        <div>
          <h2 id="partsHeading">本步零件清单</h2>
          <div class="parts-sub" id="partsSub"></div>
        </div>
        <button id="btnToggleAll">全部勾选</button>
      </div>
      <div class="parts-list" id="partsList"></div>
    </aside>
  </section>

  <section id="overviewView" class="overview-grid hidden"></section>
</main>

<div class="modal-bg" id="lightbox">
  <img class="lightbox-img" id="lightboxImg" src="" alt="放大预览">
</div>

<div class="modal-bg" id="bomModal">
  <div class="bom-modal">
    <div class="bom-head">
      <div>
        <strong style="font-size:16px;">总零件清单 (BOM)</strong>
        <span id="bomSummary" style="font-size:12px;color:var(--muted);margin-left:8px;"></span>
      </div>
      <button id="btnCloseBom">关闭</button>
    </div>
    <div class="bom-search">
      <input type="text" id="bomSearch" placeholder="按零件号、名称或颜色筛选（例如 3069b、Tan、Trans）...">
    </div>
    <div class="bom-body">
      <table class="bom-table">
        <thead><tr><th style="width:42px;">色块</th><th style="width:66px;">数量</th><th style="width:92px;">件号</th><th>名称</th><th>颜色</th></tr></thead>
        <tbody id="bomTbody"></tbody>
      </table>
    </div>
  </div>
</div>

<script>
const DATA = {data_json};
const STORAGE_KEY = "lego_mock_inst_" + DATA.model;

const state = {{
  idx: 0,
  mode: "single",
  checked: {{}}, // key: stepIdx -> {{ partKey: true }}
}};

function loadState() {{
  try {{
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (typeof saved.idx === "number" && saved.idx >= 0 && saved.idx < DATA.steps.length) state.idx = saved.idx;
    if (saved.checked && typeof saved.checked === "object") state.checked = saved.checked;
  }} catch (_) {{}}
}}

function saveState() {{
  try {{
    localStorage.setItem(STORAGE_KEY, JSON.stringify({{ idx: state.idx, checked: state.checked }}));
  }} catch (_) {{}}
}}

function partKey(p) {{ return `${{p.part}}__${{p.colour}}`; }}

function isStepDone(stepIdx) {{
  const s = DATA.steps[stepIdx];
  if (!s || !s.parts || !s.parts.length) return false;
  const map = state.checked[stepIdx] || {{}};
  return s.parts.every(p => !!map[partKey(p)]);
}}

function totalBuiltPartsUpTo(idx) {{
  let sum = 0;
  for (let i = 0; i <= idx; i++) {{
    for (const p of (DATA.steps[i].parts || [])) sum += p.count;
  }}
  return sum;
}}

function swatchHtml(colour) {{
  const sw = DATA.swatches[colour] || ["#cccccc", false];
  return `<span class="swatch ${{sw[1] ? "trans" : ""}}" style="background-color:${{sw[0]}}" title="${{colour}}"></span>`;
}}

function renderHeader() {{
  const s = DATA.steps[state.idx];
  const n = DATA.steps.length;
  document.getElementById("modelTitle").textContent = DATA.title;
  document.getElementById("stepBadge").textContent = s.is_sticker
    ? `贴纸页 (${{state.idx + 1}} / ${{n}})`
    : `Step ${{s.step}} / ${{DATA.num_build_steps}}`;
  const cum = totalBuiltPartsUpTo(state.idx);
  document.getElementById("partsBadge").textContent = `累计 ${{cum}} / ${{DATA.total_parts}} 块`;
  document.getElementById("progressFill").style.width = `${{((state.idx + 1) / n) * 100}}%`;
  if (!DATA.has_pdf) document.getElementById("linkPdf").classList.add("hidden");
  if (DATA.has_sticker_pdf) document.getElementById("linkSticker").classList.remove("hidden");
}}

function renderStrip() {{
  const strip = document.getElementById("stepStrip");
  strip.innerHTML = "";
  DATA.steps.forEach((s, i) => {{
    const btn = document.createElement("button");
    btn.className = "step-dot" + (i === state.idx ? " current" : "") + (isStepDone(i) ? " completed" : "");
    btn.textContent = s.is_sticker ? "贴纸" : s.step;
    btn.onclick = () => goTo(i);
    strip.appendChild(btn);
  }});
}}

function renderCurrentStep() {{
  const s = DATA.steps[state.idx];
  const n = DATA.steps.length;
  renderHeader();

  document.getElementById("stageTitle").textContent = s.is_sticker
    ? s.title
    : `第 ${{s.step}} 步（共 ${{DATA.num_build_steps}} 步）`;
  const img = document.getElementById("stepImg");
  img.src = s.image;
  img.alt = s.title || `Step ${{s.step}}`;

  document.getElementById("btnPrev").disabled = state.idx === 0;
  document.getElementById("btnPrevTop").disabled = state.idx === 0;
  document.getElementById("btnNext").disabled = state.idx === n - 1;
  document.getElementById("btnNextTop").disabled = state.idx === n - 1;

  const slider = document.getElementById("stepSlider");
  slider.max = String(n - 1);
  slider.value = String(state.idx);
  document.getElementById("sliderLabel").textContent = `${{state.idx + 1}} / ${{n}}`;

  const list = document.getElementById("partsList");
  list.innerHTML = "";
  const toggleBtn = document.getElementById("btnToggleAll");

  if (s.is_sticker) {{
    document.getElementById("partsHeading").textContent = "铭牌贴纸说明";
    document.getElementById("partsSub").textContent = "按 100% 原尺寸打印（不要缩放）";
    toggleBtn.classList.add("hidden");
    const box = document.createElement("div");
    box.className = "sticker-box";
    box.innerHTML = `
      <p style="margin:0 0 8px;">使用 <strong>100% 原始比例</strong> 打印 <a href="stickers.pdf" target="_blank">stickers.pdf</a>（标尺基准为 50 mm）：</p>
      <ul style="margin:0;padding-left:18px;">${{(s.notes || []).map(x => `<li>${{x}}</li>`).join("")}}</ul>
    `;
    list.appendChild(box);
  }} else {{
    toggleBtn.classList.remove("hidden");
    const stepPartsCount = s.parts.reduce((a, b) => a + b.count, 0);
    const map = state.checked[state.idx] || {{}};
    const checkedLots = s.parts.filter(p => map[partKey(p)]).length;
    document.getElementById("partsHeading").textContent = `本步零件（${{stepPartsCount}} 块）`;
    document.getElementById("partsSub").textContent = `${{s.parts.length}} 种零件 · 已核对 ${{checkedLots}} / ${{s.parts.length}}`;
    const allChecked = checkedLots === s.parts.length && s.parts.length > 0;
    toggleBtn.textContent = allChecked ? "取消全选" : "全部勾选";

    for (const p of s.parts) {{
      const k = partKey(p);
      const isChecked = !!map[k];
      const row = document.createElement("div");
      row.className = "part-row" + (isChecked ? " checked" : "");
      row.innerHTML = `
        <span class="chk-box">${{isChecked ? "✓" : ""}}</span>
        ${{swatchHtml(p.colour)}}
        <span class="qty">${{p.count}}×</span>
        <div class="part-meta">
          <div class="part-name" title="${{p.title}}">${{p.title}}</div>
          <div class="part-sub">${{p.part}} · ${{p.colour.replaceAll("_", " ")}}</div>
        </div>
      `;
      row.onclick = () => {{
        state.checked[state.idx] = state.checked[state.idx] || {{}};
        state.checked[state.idx][k] = !state.checked[state.idx][k];
        saveState();
        renderCurrentStep();
      }};
      list.appendChild(row);
    }}
  }}
  renderStrip();
}}

function renderOverview() {{
  const grid = document.getElementById("overviewView");
  grid.innerHTML = "";
  DATA.steps.forEach((s, i) => {{
    const card = document.createElement("div");
    card.className = "card overview-item";
    const cnt = (s.parts || []).reduce((a, b) => a + b.count, 0);
    const doneTag = isStepDone(i) ? `<span class="pill done">✓ 已完成</span>` : `<span class="pill">${{s.is_sticker ? "贴纸" : cnt + " 块"}}</span>`;
    card.innerHTML = `
      <img src="${{s.image}}" loading="lazy" alt="Step ${{s.step}}">
      <div class="overview-cap">
        <span>${{s.is_sticker ? "贴纸页" : "第 " + s.step + " 步"}}</span>
        ${{doneTag}}
      </div>
    `;
    card.onclick = () => {{
      setMode("single");
      goTo(i);
    }};
    grid.appendChild(card);
  }});
}}

function renderBom(filter = "") {{
  const q = filter.trim().toLowerCase();
  const tbody = document.getElementById("bomTbody");
  tbody.innerHTML = "";
  let rows = 0, total = 0;
  for (const p of DATA.bom) {{
    const hay = `${{p.part}} ${{p.title}} ${{p.colour}}`.toLowerCase();
    if (q && !hay.includes(q)) continue;
    rows++;
    total += p.count;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${{swatchHtml(p.colour)}}</td>
      <td><strong>${{p.count}}×</strong></td>
      <td><code>${{p.part}}</code></td>
      <td>${{p.title}}</td>
      <td>${{p.colour.replaceAll("_", " ")}}</td>
    `;
    tbody.appendChild(tr);
  }}
  document.getElementById("bomSummary").textContent = `显示 ${{rows}} 种零件，共 ${{total}} 块`;
}}

function goTo(idx) {{
  state.idx = Math.max(0, Math.min(DATA.steps.length - 1, idx));
  saveState();
  renderCurrentStep();
}}

function setMode(mode) {{
  state.mode = mode;
  const single = mode === "single";
  document.getElementById("singleView").classList.toggle("hidden", !single);
  document.getElementById("overviewView").classList.toggle("hidden", single);
  document.getElementById("btnSingle").classList.toggle("active", single);
  document.getElementById("btnOverview").classList.toggle("active", !single);
  if (!single) renderOverview();
}}

function toggleAllCurrentStep() {{
  const s = DATA.steps[state.idx];
  if (!s || !s.parts || !s.parts.length) return;
  const all = isStepDone(state.idx);
  state.checked[state.idx] = {{}};
  if (!all) {{
    for (const p of s.parts) state.checked[state.idx][partKey(p)] = true;
  }}
  saveState();
  renderCurrentStep();
}}

function openLightbox() {{
  const s = DATA.steps[state.idx];
  if (!s || !s.image) return;
  document.getElementById("lightboxImg").src = s.image;
  document.getElementById("lightbox").classList.add("open");
}}

document.getElementById("btnPrev").onclick = (e) => {{ e.stopPropagation(); goTo(state.idx - 1); }};
document.getElementById("btnNext").onclick = (e) => {{ e.stopPropagation(); goTo(state.idx + 1); }};
document.getElementById("btnPrevTop").onclick = () => goTo(state.idx - 1);
document.getElementById("btnNextTop").onclick = () => goTo(state.idx + 1);
document.getElementById("stepSlider").oninput = (e) => goTo(Number(e.target.value));
document.getElementById("btnToggleAll").onclick = toggleAllCurrentStep;
document.getElementById("btnSingle").onclick = () => setMode("single");
document.getElementById("btnOverview").onclick = () => setMode("overview");
document.getElementById("imgWrap").onclick = openLightbox;
document.getElementById("btnZoom").onclick = openLightbox;
document.getElementById("lightbox").onclick = () => document.getElementById("lightbox").classList.remove("open");

document.getElementById("btnBom").onclick = () => {{
  renderBom(document.getElementById("bomSearch").value);
  document.getElementById("bomModal").classList.add("open");
}};
document.getElementById("btnCloseBom").onclick = () => document.getElementById("bomModal").classList.remove("open");
document.getElementById("bomModal").onclick = (e) => {{ if (e.target.id === "bomModal") e.target.classList.remove("open"); }};
document.getElementById("bomSearch").oninput = (e) => renderBom(e.target.value);

document.getElementById("btnReset").onclick = () => {{
  if (!confirm("确定重置所有步骤的勾选进度并回到第 1 步吗？")) return;
  state.idx = 0;
  state.checked = {{}};
  saveState();
  renderCurrentStep();
  if (state.mode === "overview") renderOverview();
}};

document.addEventListener("keydown", (e) => {{
  if (document.activeElement && document.activeElement.tagName === "INPUT") return;
  if (e.key === "Escape") {{
    document.getElementById("lightbox").classList.remove("open");
    document.getElementById("bomModal").classList.remove("open");
    return;
  }}
  if (state.mode !== "single") return;
  if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") goTo(state.idx - 1);
  else if (e.key === "ArrowRight" || e.key === "d" || e.key === "D" || e.key === " ") {{ e.preventDefault(); goTo(state.idx + 1); }}
  else if (e.key === "Home") goTo(0);
  else if (e.key === "End") goTo(DATA.steps.length - 1);
  else if (e.key === "c" || e.key === "C") toggleAllCurrentStep();
  else if (e.key === "z" || e.key === "Z") openLightbox();
}});

loadState();
renderCurrentStep();
</script>
</body>
</html>
"""


def build_interactive_instructions(
    inst_dir: str | Path,
    *,
    bom_csv: str | Path | None = None,
    title: str | None = None,
) -> Path:
    inst = Path(inst_dir).resolve()
    steps_json_path = inst / "steps.json"
    if not steps_json_path.exists():
        raise FileNotFoundError(f"Missing {steps_json_path}")

    index_path = inst / "index.html"
    plain_html = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
    raw_steps = json.loads(steps_json_path.read_text(encoding="utf-8"))

    bom_path = Path(bom_csv) if bom_csv else inst.parent / "bom_detailed.csv"
    titles = _load_titles(bom_path if bom_path.exists() else None, plain_html)

    model_name = raw_steps[0]["model"] if raw_steps else inst.parent.name
    display_title = title or model_name.replace("_", " ").replace("-", " ").title()

    steps = []
    bom_acc: dict[tuple[str, str], dict] = {}
    total_parts = 0

    for item in raw_steps:
        page = int(item["page"])
        enriched_parts = []
        for p in item.get("parts", []):
            part_id = str(p["part"])
            colour = str(p["colour"])
            count = int(p["count"])
            part_title = titles.get(part_id, part_id)
            enriched_parts.append(
                {"part": part_id, "colour": colour, "count": count, "title": part_title}
            )
            total_parts += count
            key = (part_id, colour)
            if key not in bom_acc:
                bom_acc[key] = {"part": part_id, "colour": colour, "count": 0, "title": part_title}
            bom_acc[key]["count"] += count

        steps.append(
            {
                "page": page,
                "step": int(item["step"]),
                "title": f"Step {item['step']}",
                "image": f"{page:03d}.png",
                "is_sticker": False,
                "parts": enriched_parts,
            }
        )

    sticker_page = _extract_sticker_page(inst, plain_html, len(steps))
    if sticker_page:
        steps.append(sticker_page)

    bom_sorted = sorted(bom_acc.values(), key=lambda x: (-x["count"], x["part"], x["colour"]))
    payload = {
        "model": model_name,
        "title": display_title,
        "num_build_steps": len(raw_steps),
        "total_parts": total_parts,
        "has_pdf": (inst / "instructions.pdf").exists(),
        "has_sticker_pdf": (inst / "stickers.pdf").exists(),
        "swatches": COLOR_SWATCHES,
        "steps": steps,
        "bom": bom_sorted,
    }

    index_path.write_text(render_html(payload), encoding="utf-8")
    return index_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python scripts/interactive_instructions.py <instructions_dir> [title]")
    out_file = build_interactive_instructions(
        sys.argv[1],
        title=sys.argv[2] if len(sys.argv) > 2 else None,
    )
    print(f"Wrote interactive instructions: {out_file}")
