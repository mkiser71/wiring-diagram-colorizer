#!/usr/bin/env python3
"""
wire_tracer.py — Subpixel centerline orthogonal wire tracer for raster electrical schematics.

Extracts exact polylines directly from grayscale schematic images without drifting onto
adjacent parallel bundle wires (~4px apart). Also provides peak-finding utilities for
measuring exact pin/bundle coordinates and detecting trace reversals/overshoots.

Requires: Pillow (PIL). Pure Python, no numpy required.
"""

from typing import List, Optional, Tuple
from PIL import Image


class WireTracer:
    def __init__(self, image_path: str, thresh: int = 218):
        self.im = Image.open(image_path).convert("L")
        self.w, self.h = self.im.size
        self.px = self.im.load()
        self.thresh = thresh

    def val(self, x: float, y: float) -> int:
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < self.w and 0 <= yi < self.h:
            return self.px[xi, yi]
        return 255

    def peaks_vertical_slice(self, x: int, y0: int, y1: int, thresh: Optional[int] = None) -> List[float]:
        """Return subpixel y-centers of all horizontal wires crossing column `x` in [y0..y1]."""
        t = thresh if thresh is not None else self.thresh
        res, run, start = [], False, 0
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            if self.px[x, y] < t:
                if not run:
                    run, start = True, y
            else:
                if run:
                    run = False
                    ws = [(yy, 255 - self.px[x, yy]) for yy in range(start, y)]
                    res.append(round(sum(yy * v for yy, v in ws) / sum(v for _, v in ws), 2))
        return res

    def peaks_horizontal_slice(self, y: int, x0: int, x1: int, thresh: Optional[int] = None) -> List[float]:
        """Return subpixel x-centers of all vertical wires crossing row `y` in [x0..x1]."""
        t = thresh if thresh is not None else self.thresh
        res, run, start = [], False, 0
        for x in range(max(0, x0), min(self.w, x1 + 1)):
            if self.px[x, y] < t:
                if not run:
                    run, start = True, x
            else:
                if run:
                    run = False
                    ws = [(xx, 255 - self.px[xx, y]) for xx in range(start, x)]
                    res.append(round(sum(xx * v for xx, v in ws) / sum(v for _, v in ws), 2))
        return res

    def snap_y(self, x: float, y: float, rad: int = 2) -> Optional[float]:
        xi, yi = int(round(x)), int(round(y))
        if not (0 <= xi < self.w and rad <= yi < self.h - rad):
            return None
        best = min(range(yi - rad, yi + rad + 1), key=lambda yy: self.px[xi, yy])
        if self.px[xi, best] >= self.thresh:
            return None
        ws = [
            (yy, 255 - self.px[xi, yy])
            for yy in (best - 1, best, best + 1)
            if 0 <= yy < self.h and self.px[xi, yy] < self.thresh
        ]
        return sum(yy * v for yy, v in ws) / sum(v for _, v in ws)

    def snap_x(self, x: float, y: float, rad: int = 2) -> Optional[float]:
        xi, yi = int(round(x)), int(round(y))
        if not (rad <= xi < self.w - rad and 0 <= yi < self.h):
            return None
        best = min(range(xi - rad, xi + rad + 1), key=lambda xx: self.px[xx, yi])
        if self.px[best, yi] >= self.thresh:
            return None
        ws = [
            (xx, 255 - self.px[xx, yi])
            for xx in (best - 1, best, best + 1)
            if 0 <= xx < self.w and self.px[xx, yi] < self.thresh
        ]
        return sum(xx * v for xx, v in ws) / sum(v for _, v in ws)

    def has_straight(self, x: float, y: float, dx: int, dy: int, dist: int = 6) -> bool:
        for i in range(1, dist + 1):
            nx, ny = x + dx * i, y + dy * i
            if dx != 0:
                if min(self.val(nx, ny - 1), self.val(nx, ny), self.val(nx, ny + 1)) >= self.thresh:
                    return False
            else:
                if min(self.val(nx - 1, ny), self.val(nx, ny), self.val(nx + 1, ny)) >= self.thresh:
                    return False
        return True

    def is_dot(self, x: float, y: float) -> bool:
        """Detect solid black junction/splice dots."""
        xi, yi = int(round(x)), int(round(y))
        dark_cnt = sum(
            1
            for dy in range(-2, 3)
            for dx in range(-2, 3)
            if self.val(xi + dx, yi + dy) < 110
        )
        return dark_cnt >= 10

    def trace(
        self,
        sx: float,
        sy: float,
        dx: int,
        dy: int,
        stop_boxes: Optional[List[Tuple[float, float, float, float, str]]] = None,
        stop_at_dots: bool = True,
        max_steps: int = 3500,
    ) -> Tuple[List[List[float]], str]:
        """Trace an orthogonal wire in direction (dx, dy), going straight across '+' crossings and turning at 'L' corners."""
        stop_boxes = stop_boxes or []
        if dx != 0:
            y = self.snap_y(sx, sy, rad=2)
            if y is None:
                return [[sx, sy]], "no_start"
            x = float(sx)
        else:
            x = self.snap_x(sx, sy, rad=2)
            if x is None:
                return [[sx, sy]], "no_start"
            y = float(sy)

        pts = [[round(x, 2), round(y, 2)]]
        seg_len = 0

        for _ in range(max_steps):
            if seg_len > 2:
                for bx0, by0, bx1, by1, bname in stop_boxes:
                    if bx0 <= x <= bx1 and by0 <= y <= by1:
                        pts.append([round(x, 2), round(y, 2)])
                        return pts, f"box:{bname}"

            if stop_at_dots and seg_len > 4 and self.is_dot(x, y):
                pts.append([round(x, 2), round(y, 2)])
                return pts, "dot"

            nx, ny = x + dx, y + dy
            if dx != 0:
                if min(self.val(nx, y - 1), self.val(nx, y), self.val(nx, y + 1)) < self.thresh:
                    if self.val(nx, y - 2) >= 225 and self.val(nx, y + 2) >= 225:
                        cy = self.snap_y(nx, y, rad=1)
                        if cy is not None and abs(cy - y) < 0.7:
                            y = 0.85 * y + 0.15 * cy
                    x = nx
                    seg_len += 1
                    continue
            else:
                if min(self.val(x - 1, ny), self.val(x, ny), self.val(x + 1, ny)) < self.thresh:
                    if self.val(x - 2, ny) >= 225 and self.val(x + 2, ny) >= 225:
                        cx = self.snap_x(x, ny, rad=1)
                        if cx is not None and abs(cx - x) < 0.7:
                            x = 0.85 * x + 0.15 * cx
                    y = ny
                    seg_len += 1
                    continue

            # Straight stopped -> search back 0..3px for a clean 90-degree corner
            perp_dirs = [(0, -1), (0, 1)] if dx != 0 else [(-1, 0), (1, 0)]
            turn_found = None
            for back in (0, 1, 2, 3):
                bx, by = x - dx * back, y - dy * back
                valid = [(pdx, pdy) for pdx, pdy in perp_dirs if self.has_straight(bx, by, pdx, pdy, dist=6)]
                if len(valid) == 1:
                    pdx, pdy = valid[0]
                    if pdx != 0:
                        cy = self.snap_y(bx + pdx * 4, by, rad=1)
                        if cy is not None:
                            by = cy
                    else:
                        cx = self.snap_x(bx, by + pdy * 4, rad=1)
                        if cx is not None:
                            bx = cx
                    turn_found = (bx, by, pdx, pdy)
                    break
                elif len(valid) == 2:
                    pts.append([round(bx, 2), round(by, 2)])
                    return pts, "T_junction"

            if turn_found:
                bx, by, ndx, ndy = turn_found
                pts.append([round(bx, 2), round(by, 2)])
                x, y, dx, dy = bx, by, ndx, ndy
                seg_len = 0
                continue
            else:
                pts.append([round(x, 2), round(y, 2)])
                return pts, "end"

        pts.append([round(x, 2), round(y, 2)])
        return pts, "max_steps"

    def trace_both(
        self,
        sx: float,
        sy: float,
        dx: int,
        dy: int,
        stop_boxes: Optional[List[Tuple[float, float, float, float, str]]] = None,
        stop_at_dots: bool = True,
    ) -> Tuple[List[List[float]], str]:
        """Trace both forward and backward from an interior wire seed point and merge into one polyline."""
        fwd, rf = self.trace(sx, sy, dx, dy, stop_boxes=stop_boxes, stop_at_dots=stop_at_dots)
        bwd, rb = self.trace(sx, sy, -dx, -dy, stop_boxes=stop_boxes, stop_at_dots=stop_at_dots)
        return list(reversed(bwd)) + fwd[1:], f"{rb} <-> {rf}"


def has_reversal(pts: List[List[float]]) -> bool:
    """Return True if a polyline doubles back on itself (useful for catching splice bounces)."""
    for i in range(1, len(pts) - 1):
        dx1, dy1 = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        dx2, dy2 = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        if dx1 * dx2 + dy1 * dy2 < -1.0:
            return True
    return False
