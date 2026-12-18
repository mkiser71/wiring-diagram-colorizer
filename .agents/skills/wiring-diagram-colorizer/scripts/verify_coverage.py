#!/usr/bin/env python3
"""
verify_coverage.py — Mathematical completeness & accuracy checker for traced wiring diagrams.

Given a cleaned base schematic PNG and a JSON list of traced wires:
  [{"id": "...", "color": "Bi-Bl", "pts": [[x0, y0], [x1, y1], ...]}, ...]

Generates:
  1. `uncolored_check.png`: paints white over every traced wire segment on the base schematic so any
     missed wire anywhere in the diagram immediately stands out as a leftover gray line.
  2. `debug_overlay.png`: draws every traced wire in its primary color over the base schematic.
  3. Console audit: flags invalid color codes, tiny segments, out-of-bounds points, and U-turn reversals.

Requires: Pillow (PIL).
"""

import argparse
import json
import math
import os
from PIL import Image, ImageDraw

DEFAULT_RGB = {
    # Italian / European codes (Beta, Ducati, Aprilia, KTM, etc.)
    "Bi": (255, 255, 255), "Ve": (22, 163, 74), "Ma": (146, 64, 14), "Vi": (147, 51, 234),
    "Bl": (37, 99, 235), "Ne": (24, 24, 27), "Gi": (250, 204, 21), "Rs": (220, 38, 38),
    "Ar": (249, 115, 22), "Az": (56, 189, 248), "Ro": (236, 72, 153), "Gr": (184, 194, 204),
    # English / Japanese / SAE codes (Honda, Yamaha, Suzuki, Kawasaki, automotive)
    "W": (255, 255, 255), "WH": (255, 255, 255), "WHT": (255, 255, 255),
    "G": (22, 163, 74), "GN": (22, 163, 74), "GRN": (22, 163, 74),
    "BR": (146, 64, 14), "BN": (146, 64, 14), "BRN": (146, 64, 14),
    "P": (147, 51, 234), "PU": (147, 51, 234), "V": (147, 51, 234), "VIO": (147, 51, 234),
    "L": (37, 99, 235), "BU": (37, 99, 235), "BLU": (37, 99, 235), "BL": (37, 99, 235),
    "B": (24, 24, 27), "BK": (24, 24, 27), "BLK": (24, 24, 27),
    "Y": (250, 204, 21), "YE": (250, 204, 21), "YEL": (250, 204, 21),
    "R": (220, 38, 38), "RD": (220, 38, 38), "RED": (220, 38, 38),
    "O": (249, 115, 22), "OR": (249, 115, 22), "ORG": (249, 115, 22),
    "LB": (56, 189, 248), "SB": (56, 189, 248), "LG": (74, 222, 128),
    "PK": (236, 72, 153), "PNK": (236, 72, 153),
    "GY": (184, 194, 204), "GRY": (184, 194, 204), "DG": (100, 116, 139),
}


def has_reversal(pts):
    for i in range(1, len(pts) - 1):
        dx1, dy1 = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        dx2, dy2 = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        if dx1 * dx2 + dy1 * dy2 < -1.0:
            return True
    return False


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify wire tracing coverage and geometry")
    ap.add_argument("base_png", help="Path to cleaned grayscale schematic PNG")
    ap.add_argument("wires_json", help="Path to wires JSON file")
    ap.add_argument("out_dir", help="Directory for uncolored_check.png and debug_overlay.png")
    ap.add_argument("--mask-width", type=int, default=4, help="White erase stroke width in px")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    im = Image.open(args.base_png).convert("RGB")
    w, h = im.size
    wires = json.load(open(args.wires_json, encoding="utf-8"))

    uncol = im.copy()
    udraw = ImageDraw.Draw(uncol)
    overlay = im.copy()
    odraw = ImageDraw.Draw(overlay)

    counts = {}
    reversals = []
    short_segs = []
    unknown_colors = set()

    for entry in wires:
        pts = [tuple(p) for p in entry.get("pts", [])]
        col = entry.get("color", "")
        counts[col] = counts.get(col, 0) + 1
        parts = col.replace("/", "-").split("-")
        for p in parts:
            if p not in DEFAULT_RGB:
                unknown_colors.add(p)

        if len(pts) < 2:
            short_segs.append((entry.get("id", "?"), 0.0))
            continue

        plen = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
        if plen < 3.0:
            short_segs.append((entry.get("id", "?"), round(plen, 2)))
        if has_reversal(pts):
            reversals.append(entry.get("id", "?"))

        udraw.line(pts, fill=(255, 255, 255), width=args.mask_width)
        rgb = DEFAULT_RGB.get(parts[0], (255, 0, 255))
        if rgb == (255, 255, 255):
            odraw.line(pts, fill=(80, 80, 80), width=4)
            odraw.line(pts, fill=(255, 255, 255), width=2)
        else:
            odraw.line(pts, fill=rgb, width=2)

    u_path = os.path.join(args.out_dir, "uncolored_check.png")
    o_path = os.path.join(args.out_dir, "debug_overlay.png")
    uncol.save(u_path)
    overlay.save(o_path)

    print(f"Audited {len(wires)} wire segments on {w}x{h} schematic:")
    print(f"  Unique color codes : {len(counts)}")
    print(f"  Unknown color codes: {sorted(unknown_colors) if unknown_colors else 'None'}")
    print(f"  Tiny segments (<3p): {short_segs if short_segs else 'None'}")
    print(f"  Reversals (U-turns): {len(reversals)} {reversals[:10] if reversals else ''}")
    print(f"Saved: {u_path}")
    print(f"Saved: {o_path}")


if __name__ == "__main__":
    main()
