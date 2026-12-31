"""Parametric LEGO Architecture model: Mies van der Rohe's Barcelona Pavilion (1929).

Built with brickcad's grid/slab/paving/wall primitives, then validated, converted to
BrickLink Studio (.io), rendered, and exported with BOM & building instructions.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from brickcad import mcp_server as bc  # noqa: E402
from workflow import run_pipeline  # noqa: E402


def _j(raw: str) -> dict:
    data = json.loads(raw)
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(f"brickcad error: {data}")
    return data


def _rect_cells(i0: int, k0: int, i1: int, k1: int) -> list[list[int]]:
    return [[i, k] for i in range(i0, i1 + 1) for k in range(k0, k1 + 1)]


def _put_row_tiles(
    part_lengths: list[tuple[int, str]],
    color: str,
    cells: list[tuple[int, int]],
    level: int,
    step: int,
    along: str = "x",
) -> list[str]:
    """Pack a contiguous 1-stud-wide run of cells with the largest tiles from part_lengths."""
    ids: list[str] = []
    idx = 0
    n = len(cells)
    while idx < n:
        rem = n - idx
        for length, part in part_lengths:
            if length <= rem:
                i0, k0 = cells[idx]
                i1, k1 = cells[idx + length - 1]
                res = _j(
                    bc.place_on_grid(
                        part,
                        color,
                        cell=[i0, k0],
                        to=[i1, k1],
                        level=level,
                        step=step,
                    )
                )
                ids.append(res["id"])
                idx += length
                break
    return ids


TILE_1X = [(8, "4162"), (6, "6636"), (4, "2431"), (3, "63864"), (2, "3069b"), (1, "3070b")]
PLATE_1X = [(8, "3460"), (6, "3666"), (4, "3710"), (3, "3623"), (2, "3023"), (1, "3024")]


def build_barcelona_pavilion() -> None:
    project_dir = Path(__file__).resolve().parent
    bc.new_model("barcelona_pavilion")

    # =========================================================================
    # STEP 1: Black Architecture Landmark Base (34 x 16 studs, levels 0..1)
    # =========================================================================
    step = 1
    # Level 0: solid Black base layer across full 34 x 16 footprint
    _j(bc.slab(_rect_cells(0, 0, 33, 15), color="Black", level=0, layers=1, step=step))
    # Level 1 interior (1..32, 1..14): Black structural layer tying level 0 together
    _j(bc.slab(_rect_cells(1, 1, 32, 14), color="Black", level=1, layers=1, step=step))

    # Level 1 perimeter rim (1-stud Black tiles, with front-center 1x8 name tile at i=13..20)
    # Front rim left (0..12, k=0)
    _put_row_tiles(TILE_1X, "Black", [(i, 0) for i in range(0, 13)], level=1, step=step)
    # Front-center name tile (13..20, k=0)
    name_tile = _j(
        bc.place_on_grid("4162", "Black", cell=[13, 0], to=[20, 0], level=1, step=step)
    )["id"]
    # Front rim right (21..33, k=0)
    _put_row_tiles(TILE_1X, "Black", [(i, 0) for i in range(21, 34)], level=1, step=step)
    # Back rim (0..33, k=15)
    _put_row_tiles(TILE_1X, "Black", [(i, 15) for i in range(0, 34)], level=1, step=step)
    # Left rim (i=0, k=1..14)
    _put_row_tiles(TILE_1X, "Black", [(0, k) for k in range(1, 15)], level=1, step=step)
    # Right rim (i=33, k=1..14)
    _put_row_tiles(TILE_1X, "Black", [(33, k) for k in range(1, 15)], level=1, step=step)

    # =========================================================================
    # STEP 2: Roman Travertine Podium Base, Entrance Stairs & Pool Floors (L2..L3)
    # =========================================================================
    step = 2
    large_pool = set((i, k) for i in range(16, 32) for k in range(2, 6))
    small_pool = set((i, k) for i in range(27, 32) for k in range(9, 14))
    statue_cell = (30, 12)
    stairs_row1 = set((i, 1) for i in range(1, 9))
    stairs_row2 = set((i, 2) for i in range(1, 9))

    # Level 2:
    # - Large pool basin floor: Dark_Blue plates
    _j(bc.slab([list(c) for c in sorted(large_pool)], color="Dark_Blue", level=2, layers=1, step=step))
    # - Small courtyard pool basin floor: Black plates (except statue pedestal cell)
    _j(
        bc.slab(
            [list(c) for c in sorted(small_pool - {statue_cell})],
            color="Black",
            level=2,
            layers=1,
            step=step,
        )
    )
    # - Entrance stair 1 (k=1, i=1..8): Tan tiles at level 2 (smooth first step!)
    _put_row_tiles(TILE_1X, "Tan", [(i, 1) for i in range(1, 9)], level=2, step=step)
    # - Rest of podium at level 2: Tan plates (including stairs_row2 and statue pedestal base)
    podium_l2 = [
        [i, k]
        for i in range(1, 33)
        for k in range(1, 15)
        if (i, k) not in large_pool
        and (i, k) not in (small_pool - {statue_cell})
        and (i, k) not in stairs_row1
    ]
    _j(bc.slab(podium_l2, color="Tan", level=2, layers=1, step=step))

    # Level 3:
    # - Entrance stair 2 (k=2, i=1..8): Tan tiles at level 3 (smooth second step!)
    _put_row_tiles(TILE_1X, "Tan", [(i, 2) for i in range(1, 9)], level=3, step=step)
    # - Main podium structural top at level 3: Tan plates (everywhere except stairs & pools, plus statue pedestal)
    podium_l3 = [
        [i, k]
        for i in range(1, 33)
        for k in range(1, 15)
        if (i, k) not in large_pool
        and (i, k) not in (small_pool - {statue_cell})
        and (i, k) not in stairs_row1
        and (i, k) not in stairs_row2
    ]
    _j(bc.slab(podium_l3, color="Tan", level=3, layers=1, step=step))

    # =========================================================================
    # STEP 3: Reflecting Pools Water, Travertine Paving, Black Carpet & Bench
    # =========================================================================
    step = 3
    # Large reflecting pool water surface at level 3: Trans_Light_Blue smooth tiles
    _j(
        bc.paving(
            [list(c) for c in sorted(large_pool)],
            colors="Trans_Light_Blue",
            style="running",
            level=3,
            step=step,
        )
    )
    # Small courtyard pool water surface at level 3: Trans_Clear tiles over Black base (dark mirror effect)
    _j(
        bc.paving(
            [list(c) for c in sorted(small_pool - {statue_cell})],
            colors="Trans_Clear",
            style="running",
            level=3,
            step=step,
        )
    )

    # Identify all cells occupied by vertical structures at level 4 so paving leaves studs bare for them!
    columns = [(i, k) for i in (12, 16, 20, 24) for k in (7, 12)]

    # Walls footprint at level 4:
    # 1. Office annex walls (left i=1 k=7..14, back k=14 i=2..10, right i=8 k=8..11 & 13, front glass k=7 i=2..7)
    office_solid_walls = (
        {(1, k) for k in range(7, 15)}
        | {(i, 14) for i in range(2, 11)}
        | {(8, k) for k in (8, 9, 10, 11, 13)}
    )
    office_front_glass = {(i, 7) for i in range(2, 7)}  # leaves (7,7) doorway open to terrace
    # 2. Main pavilion back green marble wall (k=14, i=11..25)
    green_back_wall = {(i, 14) for i in range(11, 26)}
    # 3. Free-standing Green Alpine Marble screen wall (i=11..15, k=11)
    green_inner_wall = {(i, 11) for i in range(11, 16)}
    # 4. Iconic Onyx Doré feature wall (i=17..21, k=9)
    onyx_wall = {(i, 9) for i in range(17, 22)}
    # 5. Floor-to-ceiling glass partitions in main pavilion
    glass_front = {(i, 8) for i in range(13, 16)}
    glass_rear = {(i, 11) for i in range(21, 25)}
    glass_courtyard = {(25, k) for k in range(8, 12)}  # overlooking small pool & statue!
    # 6. Rear-right travertine courtyard enclosure walls (i=32 k=8..14, k=14 i=26..31)
    courtyard_walls = {(32, k) for k in range(8, 15)} | {(i, 14) for i in range(26, 32)}
    # 7. Interior black carpet & 2 Barcelona chairs (exclude column cell (20, 7)!)
    carpet_cells = {(i, k) for i in range(17, 22) for k in (7, 8)} - set(columns)
    chair_cells = {(18, 8), (20, 8)}
    # 8. Long travertine bench support feet at (11, 6) and (14, 6)
    bench_supports = {(11, 6), (14, 6)}

    occupied_l4 = (
        set(columns)
        | office_solid_walls
        | office_front_glass
        | green_back_wall
        | green_inner_wall
        | onyx_wall
        | glass_front
        | glass_rear
        | glass_courtyard
        | courtyard_walls
        | carpet_cells
        | bench_supports
        | {statue_cell}
    )

    # Pave all open podium deck cells at level 4 with Roman Travertine (Tan + subtle Dark_Tan)
    open_podium_l4 = [
        [i, k]
        for i in range(1, 33)
        for k in range(1, 15)
        if (i, k) not in large_pool
        and (i, k) not in small_pool
        and (i, k) not in stairs_row1
        and (i, k) not in stairs_row2
        and (i, k) not in occupied_l4
    ]
    _j(
        bc.paving(
            open_podium_l4,
            colors={"Tan": 0.88, "Dark_Tan": 0.12},
            style="running",
            level=4,
            seed=42,
            step=step,
        )
    )

    # Black carpet at level 4 (leaving chair studs open)
    _j(
        bc.paving(
            [list(c) for c in sorted(carpet_cells - chair_cells)],
            colors="Black",
            style="running",
            level=4,
            step=step,
        )
    )
    # 2 Micro Barcelona Chairs at (18, 8) and (20, 8): Dark_Bluish_Grey frame plate + White seat slope
    for ci, ck in sorted(chair_cells):
        _j(bc.place_on_grid("3024", "Black", cell=[ci, ck], level=4, step=step))
        _j(bc.place_on_grid("54200", "White", cell=[ci, ck], level=5, face="-z", step=step))

    # Iconic long floating travertine bench along terrace edge (i=11..14, k=6)
    for bi, bk in sorted(bench_supports):
        _j(bc.place_on_grid("3024", "Dark_Bluish_Grey", cell=[bi, bk], level=4, step=step))
    _j(bc.place_on_grid("2431", "Tan", cell=[11, 6], to=[14, 6], level=5, step=step))

    # =========================================================================
    # STEP 4: Eight Cruciform Chrome Columns & Georg Kolbe Statue "Dawn"
    # =========================================================================
    step = 4
    for ci, ck in columns:
        # Open-stud round plate base at level 4
        _j(bc.place_on_grid("85861", "Light_Bluish_Grey", cell=[ci, ck], level=4, step=step))
        # Bar 3L standing in the base open stud (foot at level 5 = -40 LDU, top at -100 LDU)
        _j(bc.add_part("87994", "Light_Bluish_Grey", at=[20 * ci + 10, -60 - 8 * 5, 20 * ck + 10], step=step))
        # Open-stud round plate capital at level 11 (joins to bar and supports level 12 roof)
        _j(bc.place_on_grid("85861", "Light_Bluish_Grey", cell=[ci, ck], level=11, step=step))

    # Georg Kolbe's bronze statue "Dawn" (Alba) in the rear courtyard pool at (30, 12)
    _j(bc.place_on_grid("3024", "Dark_Bluish_Grey", cell=list(statue_cell), level=4, step=step))
    _j(bc.place_on_grid("90398", "Pearl_Gold", cell=list(statue_cell), level=5, face="-x", step=step))

    # =========================================================================
    # STEP 5: Free-Standing Architectural Walls (Level 4..11 = 8 plates tall)
    # =========================================================================
    step = 5

    # 5a. Iconic Onyx Doré Feature Wall (i=17..21, k=9, levels 4..11 = 8 plates)
    # Banded warm stone layers simulating Moroccan golden onyx veining!
    onyx_bands = [
        (4, "Dark_Orange", False),     # 1 plate (L4)
        (5, "Reddish_Brown", True),    # 1 brick (L5..L7)
        (8, "Tan", False),             # 1 plate (L8)
        (9, "Dark_Orange", True),      # 1 brick (L9..L11)
    ]
    for lvl, col, is_brick in onyx_bands:
        _j(
            bc.wall(
                col,
                [[17, 9], [21, 9]],
                level=lvl,
                courses=1,
                plates=not is_brick,
                step=step,
            )
        )

    # 5b. Green Alpine Marble Walls (Dark_Green with a crisp Sand_Green vein course)
    for seg in ([[11, 14], [25, 14]], [[11, 11], [15, 11]]):
        _j(bc.wall("Dark_Green", seg, level=4, courses=1, plates=False, step=step))  # L4..6
        _j(bc.wall("Sand_Green", seg, level=7, courses=1, plates=True, step=step))   # L7
        _j(bc.wall("Dark_Green", seg, level=8, courses=1, plates=False, step=step))  # L8..10
        _j(bc.wall("Dark_Green", seg, level=11, courses=1, plates=True, step=step))  # L11

    # 5c. Roman Travertine Perimeter Walls: Office Annex + Back Privacy Wall + Sculpture Courtyard
    # Interlock L-corners across courses so walls are structurally bonded at corners!
    _j(bc.wall("Tan", [[1, 7], [1, 14]], level=4, courses=1, plates=False, step=step))   # L4..6
    _j(bc.wall("Tan", [[2, 14], [10, 14]], level=4, courses=1, plates=False, step=step))
    _j(bc.wall("Tan", [[1, 7], [1, 13]], level=7, courses=1, plates=False, step=step))   # L7..9 (corner overlaps!)
    _j(bc.wall("Tan", [[1, 14], [10, 14]], level=7, courses=1, plates=False, step=step))
    _j(bc.wall("Tan", [[1, 7], [1, 14]], level=10, courses=1, plates=True, step=step))   # L10
    _j(bc.wall("Tan", [[2, 14], [10, 14]], level=10, courses=1, plates=True, step=step))
    _j(bc.wall("Tan", [[1, 7], [1, 13]], level=11, courses=1, plates=True, step=step))   # L11
    _j(bc.wall("Tan", [[1, 14], [10, 14]], level=11, courses=1, plates=True, step=step))

    # Office right partition wall (i=8, k=8..11) + doorway pilaster at (8, 13)
    _j(bc.wall("Tan", [[8, 8], [8, 11]], level=4, courses=2, plates=False, step=step))
    _j(bc.wall("Tan", [[8, 8], [8, 11]], level=10, courses=2, plates=True, step=step))
    for lvl in (4, 7):
        _j(bc.place_on_grid("3005", "Tan", cell=[8, 13], level=lvl, step=step))
    for lvl in (10, 11):
        _j(bc.place_on_grid("3024", "Tan", cell=[8, 13], level=lvl, step=step))

    # Sculpture courtyard enclosure walls (i=32, k=8..14 + k=14, i=26..31) with interlocked corner at (32,14)
    _j(bc.wall("Tan", [[32, 8], [32, 14]], level=4, courses=1, plates=False, step=step))
    _j(bc.wall("Tan", [[26, 14], [31, 14]], level=4, courses=1, plates=False, step=step))
    _j(bc.wall("Tan", [[32, 8], [32, 13]], level=7, courses=1, plates=False, step=step))
    _j(bc.wall("Tan", [[26, 14], [32, 14]], level=7, courses=1, plates=False, step=step))
    _j(bc.wall("Tan", [[32, 8], [32, 14]], level=10, courses=1, plates=True, step=step))
    _j(bc.wall("Tan", [[26, 14], [31, 14]], level=10, courses=1, plates=True, step=step))
    _j(bc.wall("Tan", [[32, 8], [32, 13]], level=11, courses=1, plates=True, step=step))
    _j(bc.wall("Tan", [[26, 14], [32, 14]], level=11, courses=1, plates=True, step=step))
    # Cap courtyard walls & breezeway back wall (where no roof sits above) with smooth Tan tiles at L12
    _put_row_tiles(TILE_1X, "Tan", [(32, k) for k in range(8, 15)], level=12, step=step)
    _put_row_tiles(TILE_1X, "Tan", [(i, 14) for i in range(28, 32)], level=12, step=step)
    _put_row_tiles(TILE_1X, "Tan", [(9, 14)], level=12, step=step)

    # 5d. Floor-to-Ceiling Glass Partitions (Trans_Clear bricks with sleek Black top/bottom mullion plates!)
    def build_glass_wall(cells: list[tuple[int, int]], color: str = "Trans_Clear") -> None:
        seg = [list(cells[0]), list(cells[-1])]
        _j(bc.wall("Black", seg, level=4, courses=1, plates=True, step=step))
        for course_lvl in (5, 8):
            idx = 0
            while idx < len(cells):
                if idx + 1 < len(cells):
                    c0, c1 = cells[idx], cells[idx + 1]
                    _j(bc.place_on_grid("3004", color, cell=list(c0), to=list(c1), level=course_lvl, step=step))
                    idx += 2
                else:
                    _j(bc.place_on_grid("3005", color, cell=list(cells[idx]), level=course_lvl, step=step))
                    idx += 1
        _j(bc.wall("Black", seg, level=11, courses=1, plates=True, step=step))

    build_glass_wall([(i, 7) for i in range(2, 7)], color="Trans_Clear")      # Office glazed front
    build_glass_wall([(i, 8) for i in range(13, 16)], color="Trans_Clear")    # Main pavilion front glass
    build_glass_wall([(i, 11) for i in range(21, 25)], color="Trans_Clear")   # Main pavilion rear glass
    build_glass_wall([(25, k) for k in range(8, 12)], color="Trans_Clear")    # Sculpture courtyard glass

    # =========================================================================
    # STEP 6: Iconic Floating Thin White Roof Slabs (Level 12..13) + Name Sticker
    # =========================================================================
    step = 6
    # Office Annex Flat Roof (i=1..8, k=7..14 = 8 x 8 studs): two 4x8 White plates (3035) + smooth White tiles
    for i0 in (1, 5):
        _j(bc.place_on_grid("3035", "White", cell=[i0, 7], to=[i0 + 3, 14], level=12, step=step))
    office_roof_cells = _rect_cells(1, 7, 8, 14)
    _j(bc.paving(office_roof_cells, colors="White", style="running", level=13, step=step))

    # Main Pavilion Cantilevered Floating Roof (i=10..27, k=6..14 = 18 x 9 studs):
    # Front band k=6..11 (6 studs deep): three 6x6 White plates (3958) -> i=10..15, 16..21, 22..27
    for i0 in (10, 16, 22):
        _j(bc.place_on_grid("3958", "White", cell=[i0, 6], to=[i0 + 5, 11], level=12, step=step))
    # Rear band k=12..14 (3 studs deep): nine 2x3 White plates (3021) tying columns (k=12) to back wall (k=14)
    for i0 in range(10, 28, 2):
        _j(bc.place_on_grid("3021", "White", cell=[i0, 12], to=[i0 + 1, 14], level=12, step=step))
    # Smooth White tiles across the entire 18 x 9 main roof at level 13 (zero exposed studs, zero holes!)
    main_roof_cells = _rect_cells(10, 6, 27, 14)
    _j(bc.paving(main_roof_cells, colors="White", style="running", level=13, step=step))

    # Architecture Landmark Name Tile Sticker on the front-center 1x8 Black tile
    _j(
        bc.sticker(
            on=name_tile,
            text="Barcelona Pavilion",
            background="Black",
            ink="White",
            picture=False,
        )
    )

    # =========================================================================
    # Run Full Validation, Conversion, Rendering, BOM & Instruction Pipeline
    # =========================================================================
    report = run_pipeline(
        bc._sess(),
        project_dir,
        theme="architecture",
        make_instructions=True,
        max_parts_per_step=30,
    )
    print("\n=== DONE ===")
    print("Check OK:", report["brickcad_check"]["ok"])
    print("Total parts:", report["brickcad_check"]["parts"])
    print("Connected pieces:", report["brickcad_check"]["pieces"])
    print("Collisions:", report["brickcad_check"]["n_collisions"])


if __name__ == "__main__":
    build_barcelona_pavilion()
