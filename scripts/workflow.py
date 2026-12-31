"""Reusable LEGO MOC workflow pipeline (Plan B: brickcad + BrickLink-Studio-MCP).

Takes a brickcad Session (or .mpd file) in a project directory and runs:
1. Save .mpd
2. brickcad physical/structural checks (check, sturdiness, assembly_check, architecture metrics)
3. BrickLink-Studio-MCP conversion to native Studio .io + Studio color check + BOM (.xml / .csv)
4. Multi-angle renders (brickcad OpenGL PNGs + Studio-MCP outline contact sheet)
5. Step-by-step building instructions (HTML + PDF via brickcad)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
STUDIO_MCP_DIR = ROOT / "tools" / "BrickLink-Studio-MCP"
DEFAULT_STUDIO_DIR = Path("/Applications/Studio 2.0")


def _load_studio_mcp():
    os.environ.setdefault("STUDIO_DIR", str(DEFAULT_STUDIO_DIR))
    if str(STUDIO_MCP_DIR) not in sys.path:
        sys.path.insert(0, str(STUDIO_MCP_DIR))
    import server as studio_mcp  # type: ignore

    return studio_mcp


def run_pipeline(
    session,
    project_dir: str | Path,
    *,
    theme: str = "architecture",
    make_instructions: bool = True,
    max_parts_per_step: int = 12,
    render_views: Iterable[tuple[str, float, float]] = (
        ("front_3q", 22.0, -32.0),
        ("back_3q", 24.0, 148.0),
        ("front", 12.0, 0.0),
        ("top", 65.0, -20.0),
    ),
) -> dict:
    """Run full validation, conversion, rendering, BOM export, and instruction generation."""
    from brickcad import export as bc_export
    from brickcad import mcp_server as bc_mcp
    from brickcad import session as bc_session
    from brickcad import sturdy as bc_sturdy

    out = Path(project_dir).resolve()
    renders_dir = out / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    mpd_path = out / "model.mpd"
    io_path = out / "model.io"
    bom_xml_path = out / "bom.xml"
    bom_csv_path = out / "bom.csv"
    report_path = out / "validation_report.json"

    # 1. Save LDraw .mpd
    session.save(mpd_path)
    print(f"[1/5] Saved LDraw MPD: {mpd_path}")

    # 2. brickcad physical, structural & assembly checks
    chk = session.check()
    sturdy = bc_sturdy.sturdiness(session)
    asm = session.assembly_check()
    desc = session.describe()

    # Optional theme comparison via brickcad.mcp_server
    theme_summary = None
    if theme:
        bc_mcp.open_model(str(mpd_path))
        try:
            theme_summary = json.loads(bc_mcp.describe_model(like=theme))
        except Exception as exc:
            theme_summary = {"error": str(exc)}

    print(
        f"[2/5] brickcad check: parts={chk['parts']}, joints={chk['joints']}, "
        f"pieces={chk['pieces']}, collisions={chk['n_collisions']}, ok={chk['ok']}"
    )
    print(
        f"      sturdiness: {sturdy.get('verdict', sturdy.get('ok', sturdy))} | "
        f"assembly: {asm.get('ok', asm.get('verdict', 'checked'))}"
    )

    # 3. BrickLink Studio .io conversion + Studio color validation + BOM export
    smcp = _load_studio_mcp()
    conv = smcp.convert_model(str(mpd_path), str(io_path), overwrite=True)
    studio_colors = smcp.check_colors(str(io_path))
    xml_res = smcp.export_parts_list(str(io_path), str(bom_xml_path), overwrite=True)
    csv_res = smcp.export_parts_list(str(io_path), str(bom_csv_path), overwrite=True)

    # Also write brickcad's BOM CSV (includes part titles for easier manual/GoBricks lookup)
    (out / "bom_detailed.csv").write_text(bc_export.bom_csv(session), encoding="utf-8")
    print(f"[3/5] Converted to Studio .io: {io_path}")
    print(
        f"      Studio color check: {len(studio_colors.get('problems', studio_colors.get('issues', [])))} issues | "
        f"BOM exported: {bom_xml_path.name}, {bom_csv_path.name}, bom_detailed.csv"
    )

    # 4. Multi-angle renders (brickcad OpenGL + Studio-MCP contact sheet)
    rendered_files: list[str] = []
    for name, lat, lon in render_views:
        png = renders_dir / f"{name}.png"
        try:
            bc_session.render(session, str(png), lat=lat, lon=lon, size=(1200, 900), glass=True)
            rendered_files.append(str(png))
        except Exception as exc:
            print(f"      Warning: brickcad render {name} failed ({exc})")

    # Studio-MCP outline contact sheet (4 angles in one image)
    sheet_path = renders_dir / "contact_sheet.png"
    try:
        sm_model = smcp.Model.load(str(io_path))
        smcp.render_views(
            sm_model,
            [(0, 12), (35, 22), (145, 24), (215, 24)],
            640,
            480,
            columns=2,
        ).save(sheet_path)
        rendered_files.append(str(sheet_path))
    except Exception as exc:
        print(f"      Warning: Studio-MCP contact sheet failed ({exc})")
    print(f"[4/5] Rendered {len(rendered_files)} preview images in {renders_dir}")

    # 5. Step-by-step building instructions (HTML + PDF + Interactive Viewer)
    inst_res = None
    if make_instructions:
        inst_dir = out / "instructions"
        try:
            inst_res = bc_session.instructions(
                session,
                str(inst_dir),
                size=(1000, 750),
                lat=25.0,
                lon=-32.0,
                pdf=True,
                max_parts_per_step=max_parts_per_step,
            )
            from interactive_instructions import build_interactive_instructions

            interactive_html = build_interactive_instructions(
                inst_dir,
                bom_csv=out / "bom_detailed.csv",
            )
            inst_res["interactive_html"] = str(interactive_html)
            print(f"[5/5] Generated interactive instructions in {inst_dir}: {inst_res}")
        except Exception as exc:
            inst_res = {"error": str(exc)}
            print(f"[5/5] Warning: instruction generation failed ({exc})")

    report = {
        "mpd": str(mpd_path),
        "io": str(io_path),
        "bom_xml": str(bom_xml_path),
        "bom_csv": str(bom_csv_path),
        "brickcad_check": chk,
        "brickcad_sturdiness": sturdy,
        "brickcad_assembly": asm,
        "brickcad_describe": desc,
        "brickcad_theme": theme_summary,
        "studio_convert": conv,
        "studio_colors": studio_colors,
        "studio_bom_xml": xml_res,
        "studio_bom_csv": csv_res,
        "renders": rendered_files,
        "instructions": inst_res,
    }
    report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report
