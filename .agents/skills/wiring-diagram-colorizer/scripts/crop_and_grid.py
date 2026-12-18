#!/usr/bin/env python3
"""
crop_and_grid.py — Pre-processing and visual inspection helper for raster wiring diagrams.

Features:
  1. Removes colored hand-drawn markup/highlights from grayscale schematics (`clean` subcommand).
  2. Generates overlapping 3x zoomed tiles (`tiles` subcommand) for crystal-clear reading of tiny labels.
  3. Generates coordinate-gridded 2x quadrants (`quads` subcommand) for exact pixel coordinate lookup.
  4. Generates a side-by-side 5x comparison sheet (`compare` subcommand) to disambiguate easily confused
     abbreviations (e.g., Bi vs Bl, Gi vs Gr, Rs vs Ro).

Requires: Pillow (PIL). Pure Python, no numpy required.
"""

import argparse
import json
import os
from PIL import Image, ImageDraw


def clean_colored_markup(src_path: str, out_path: str, chroma_thresh: int = 20) -> None:
    """Remove colored hand-drawn strokes from a grayscale schematic while preserving dark line crossings."""
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    px = im.load()
    out = im.copy()
    opx = out.load()

    removed = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if max(r, g, b) - min(r, g, b) > chroma_thresh:
                # Preserve underlying dark wire pixels at crossings using the brightest channel
                v = min(255, int(max(r, g, b) * 1.04))
                if v > 215:
                    v = 255
                opx[x, y] = (v, v, v)
                removed += 1
            else:
                gv = int(0.299 * r + 0.587 * g + 0.114 * b)
                opx[x, y] = (gv, gv, gv)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    out.save(out_path)
    print(f"Cleaned {removed:,} colored pixels -> {out_path} ({w}x{h})")


def make_tiles(src_path: str, out_dir: str, cols: int = 3, rows: int = 2, overlap: int = 40, scale: int = 3) -> None:
    """Slice diagram into overlapping upscaled tiles for reading small text labels."""
    os.makedirs(out_dir, exist_ok=True)
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    cw, ch = w // cols, h // rows

    for r in range(rows):
        for c in range(cols):
            x0 = max(0, c * cw - overlap)
            y0 = max(0, r * ch - overlap)
            x1 = min(w, (c + 1) * cw + overlap)
            y1 = min(h, (r + 1) * ch + overlap)
            crop = im.crop((x0, y0, x1, y1))
            up = crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.LANCZOS)
            name = f"tile_r{r}_c{c}_{x0}_{y0}_{x1}_{y1}.png"
            up.save(os.path.join(out_dir, name))
            print(f"Saved {name}")


def make_quad_grids(src_path: str, out_dir: str, step: int = 20, scale: int = 2, overlap: int = 30) -> None:
    """Create 4 overlapping quadrants with labeled pixel coordinate grids."""
    os.makedirs(out_dir, exist_ok=True)
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    mx, my = w // 2, h // 2

    quads = {
        "q1_tl": (0, 0, min(w, mx + overlap), min(h, my + overlap)),
        "q2_tr": (max(0, mx - overlap), 0, w, min(h, my + overlap)),
        "q3_bl": (0, max(0, my - overlap), min(w, mx + overlap), h),
        "q4_br": (max(0, mx - overlap), max(0, my - overlap), w, h),
    }

    for name, (x0, y0, x1, y1) in quads.items():
        crop = im.crop((x0, y0, x1, y1))
        up = crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.NEAREST)
        draw = ImageDraw.Draw(up)
        for x in range((x0 // step) * step, x1 + 1, step):
            if x < x0:
                continue
            px = (x - x0) * scale
            col = (255, 110, 110) if x % 100 == 0 else (255, 205, 205)
            draw.line([(px, 0), (px, up.height)], fill=col, width=1)
            if x % (step * 2) == 0:
                draw.text((px + 2, 2), str(x), fill=(190, 0, 0))
        for y in range((y0 // step) * step, y1 + 1, step):
            if y < y0:
                continue
            py = (y - y0) * scale
            col = (110, 110, 255) if y % 100 == 0 else (205, 205, 255)
            draw.line([(0, py), (up.width, py)], fill=col, width=1)
            if y % (step * 2) == 0:
                draw.text((2, py + 2), str(y), fill=(0, 0, 190))
        out_p = os.path.join(out_dir, f"{name}.png")
        up.save(out_p)
        print(f"Saved {out_p}")


def make_compare_sheet(src_path: str, boxes_json: str, out_path: str, scale: int = 5, cols: int = 6) -> None:
    """
    Create a side-by-side 5x nearest-neighbor comparison sheet of small label boxes.
    boxes_json format: [{"name": "pin1", "box": [x0, y0, x1, y1]}, ...]
    """
    im = Image.open(src_path).convert("RGB")
    items = json.load(open(boxes_json, encoding="utf-8"))
    cell_w, cell_h = 200, 130
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)

    for idx, item in enumerate(items):
        r, c = divmod(idx, cols)
        ox, oy = c * cell_w, r * cell_h
        draw.rectangle([ox, oy, ox + cell_w - 2, oy + cell_h - 2], outline=(210, 210, 210))
        draw.text((ox + 5, oy + 4), item["name"], fill=(0, 0, 180))
        crop = im.crop(tuple(item["box"]))
        up = crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.NEAREST)
        sheet.paste(up, (ox + 8, oy + 20))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sheet.save(out_path)
    print(f"Saved comparison sheet ({len(items)} items) -> {out_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Wiring diagram inspection & pre-processing utilities")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_clean = sub.add_parser("clean", help="Remove colored markup from grayscale schematic")
    p_clean.add_argument("src")
    p_clean.add_argument("out")
    p_clean.add_argument("--chroma", type=int, default=20)

    p_tiles = sub.add_parser("tiles", help="Generate overlapping zoomed tiles")
    p_tiles.add_argument("src")
    p_tiles.add_argument("out_dir")
    p_tiles.add_argument("--cols", type=int, default=3)
    p_tiles.add_argument("--rows", type=int, default=2)
    p_tiles.add_argument("--scale", type=int, default=3)

    p_quads = sub.add_parser("quads", help="Generate coordinate-gridded quadrants")
    p_quads.add_argument("src")
    p_quads.add_argument("out_dir")
    p_quads.add_argument("--step", type=int, default=20)
    p_quads.add_argument("--scale", type=int, default=2)

    p_cmp = sub.add_parser("compare", help="Generate 5x label comparison sheet")
    p_cmp.add_argument("src")
    p_cmp.add_argument("boxes_json")
    p_cmp.add_argument("out")
    p_cmp.add_argument("--scale", type=int, default=5)

    args = ap.parse_args()
    if args.cmd == "clean":
        clean_colored_markup(args.src, args.out, args.chroma)
    elif args.cmd == "tiles":
        make_tiles(args.src, args.out_dir, args.cols, args.rows, scale=args.scale)
    elif args.cmd == "quads":
        make_quad_grids(args.src, args.out_dir, args.step, args.scale)
    elif args.cmd == "compare":
        make_compare_sheet(args.src, args.boxes_json, args.out, args.scale)


if __name__ == "__main__":
    main()
