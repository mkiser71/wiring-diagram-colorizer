---
name: wiring-diagram-colorizer
description: >-
  Convert monochrome or partially annotated electrical wiring diagrams and component legends into
  vivid, 100% pure-vector color-coded SVG diagrams, 3x PNGs, and side-by-side interactive HTML
  viewers with bidirectional wire/net and component highlighting plus Dim/Hide focus modes. Use
  whenever the user attaches a wiring schematic (motorcycle, automotive, marine, appliance, or
  industrial) and asks to colorize wires to match a color legend, clean up schematic readability,
  or build an interactive wiring reference.
---

# Wiring Diagram Colorizer

Convert raster monochrome electrical schematics into publication-grade, 100% pure-vector
color-coded schematics and interactive side-by-side HTML viewers.

> **Critical Rule:** Never use AI image generation/editing (`generate_image`) on electrical
> schematics—image generators hallucinate wire connections and garble small color abbreviations.
> Always use pixel-exact Python tracing + pure-vector SVG reconstruction.

---

## Bundled Resources

- [`scripts/crop_and_grid.py`](./scripts/crop_and_grid.py) — Cleans hand-drawn color markup,
  slices overlapping 3× zoom tiles, creates coordinate-gridded quadrants, and generates 5×
  side-by-side label comparison sheets.
- [`scripts/wire_tracer.py`](./scripts/wire_tracer.py) — Subpixel centerline orthogonal wire
  tracer (`WireTracer`), bundle peak-finders (`peaks_vertical_slice`, `peaks_horizontal_slice`),
  and U-turn reversal detector.
- [`scripts/verify_coverage.py`](./scripts/verify_coverage.py) — Paints traced wires white over
  the cleaned base schematic (`uncolored_check.png`) to expose any missed line segments and audits
  color codes/reversals.
- [`resources/viewer_template.html`](./resources/viewer_template.html) — Self-contained
  side-by-side interactive viewer shell with `Dim Others` / `Hide Others` focus modes,
  bidirectional Wire/Net ↔ Component Legend highlighting, color swatch filtering, zoom/pan, and
  direct client-side PNG/SVG export.

---

## 5-Phase Workflow

### Phase 1: Clean, Zoom, and Disambiguate Every Label

1. Inspect the uploaded diagram and component legend images using `view_file`.
2. If the schematic has existing hand-drawn color markup, strip it cleanly first:
   ```bash
   python3 scripts/crop_and_grid.py clean <diagram.png> scratch/base_clean.png
   ```
3. Generate 3× overlapping tiles and 2× coordinate-gridded quadrants:
   ```bash
   python3 scripts/crop_and_grid.py tiles scratch/base_clean.png scratch/tiles
   python3 scripts/crop_and_grid.py quads scratch/base_clean.png scratch/quads
   ```
4. View the tiles and **disambiguate easily confused codes** before tracing (for example, Italian
   `Bi` White vs `Bl` Blue, `Gi` Yellow vs `Gr` Grey, `Rs` Red vs `Ro` Pink; or English `B` Black
   vs `BL` Blue vs `BR` Brown). Build a `boxes.json` and run:
   ```bash
   python3 scripts/crop_and_grid.py compare scratch/base_clean.png scratch/boxes.json scratch/compare_sheet.png
   ```
5. Transcribe the full component legend (`1..N`) and wire color legend verbatim.

### Phase 2: Trace Exact Wire Paths & Verify 100% Coverage

1. Use `WireTracer` from `scripts/wire_tracer.py`:
   - Use `peaks_vertical_slice` / `peaks_horizontal_slice` to measure exact subpixel centerlines of
     dense parallel wire bundles and connector pins.
   - Define `stop_boxes` around all splice dots, connector housings, and component enclosures so
     traces never bleed across pins or change color across connectors.
   - Trace each wire with `trace_both()` from a clean interior seed point, plus add exact explicit
     polylines for diagonal splice fan-out spokes and short component-side leads.
2. Save `scratch/wires.json` (`[{"id", "color", "net", "pts": [[x,y], ...]}, ...]`) and run the
   coverage verifier:
   ```bash
   python3 scripts/verify_coverage.py scratch/base_clean.png scratch/wires.json scratch/audit
   ```
3. Inspect `scratch/audit/uncolored_check.png` and `scratch/audit/debug_overlay.png` with
   `view_file`. Iterate until **zero uncolored wire segments** remain and **zero unintended U-turn
   reversals** exist.
4. Record any factory print errors or label discrepancies found in the source drawing so you can
   preserve the source routing faithfully while alerting the user.

### Phase 3: Build Electrical Netlist & 100% Pure-Vector SVG

1. Group every wire segment into a named electrical net (`net_id`, `name`, `color`, `comps: [...]`).
2. Rebuild **every visual element in pure vector SVG** (never leave a blurry raster base image
   underneath):
   - **Wires:** Single-color wires at ~2.1px (`stroke-linejoin="round"`). Light colors (`White`,
     `Yellow`, `Grey`, `Light Blue`) get a crisp dark contrasting casing stroke underneath (~3.0px)
     so they pop vividly on white.
   - **Two-color wires (`Base-Stripe`):** Draw the primary color solid + secondary color dashed
     (`stroke-dasharray="5.5 5.5" stroke-linecap="butt"`), with a dark outer casing whenever either
     color is light.
   - **Interactive hit areas:** Include a transparent `stroke-width="8.5"` `.wire-hit` polyline and
     a golden `.wire-halo` highlight polyline inside every `.wire-seg` group.
   - **Components & Connectors:** Crisp `#0F172A` strokes (`1.3–1.6px`), soft `#F8FAFC` / `#FFFFFF`
     fills, crisp connector housings & pin symbols, and clickable `<g class="component" data-comp="N">`
     groups with numbered callout circles `(1)..(N)`.
   - **Wire Color Labels:** Crisp vector text centered on tight white rounded pill backdrops
     (`fill="#FFFFFF" fill-opacity="0.96"`), using compact sizing (`6.2px`) in dense pin columns so
     adjacent labels never overlap.
   - **Wire Color Legend Card:** Swatched legend matching the source diagram's exact color codes,
     plus a two-color Base+Stripe example row. Every swatch carries `class="legend-swatch"
     data-swatch="<code>"`.
3. Render a 3× high-resolution PNG via headless Chrome (`--force-device-scale-factor=3`) and save
   both `.svg` and `.png` to the workspace and artifact directory.

### Phase 4: Build Side-by-Side Interactive HTML Viewer

1. Using [`resources/viewer_template.html`](./resources/viewer_template.html) as the blueprint,
   create a self-contained HTML artifact in the artifact directory via `write_to_file` (with
   `ArtifactMetadata` `UserFacing: true`, `RequestFeedback: false`):
   - **Visible side-by-side layout:** Pure-vector interactive diagram on the left (scroll-zoom,
     drag-pan, `Fit`, direct browser **PNG** & **SVG** download buttons) with the searchable
     Component Legend (`1..N`) docked right beside it.
   - **Bidirectional highlighting:**
     - Clicking any wire/net highlights the full net, its connected components on the diagram, and
       all linked items in the Component Legend.
     - Clicking any component (on the diagram or in the legend) highlights that component, its
       direct circuits, and connected peers, scrolling the legend smoothly to the selected item.
     - Treat shared buses (like main `GND` or `+12V` distribution) as dashed expandable circuit
       pills on component-click so selecting one component doesn't flood the entire diagram with
       unrelated grounded parts; clicking a bus wire or bus pill highlights the full bus.
     - Clicking any swatch in the Wire Color Legend filters all wires containing that color.
   - **Focus mode toggle:** Prominent **Dim Others** / **Hide Others** segmented toggle in the top
     bar; clicking empty background, re-clicking the active item, or pressing `Esc` resets focus.

### Phase 5: Visual Verification (Required)

Before delivering, render and visually inspect with `view_file`:
1. Full 3× pure-vector PNG (verify zero overlapping labels, zero missing symbols, crisp legend).
2. Interactive HTML viewer captured in headless Chrome across 3 states:
   - Default side-by-side layout (`1440×860`).
   - Clicked wire/net state (verify net glow + linked legend rows).
   - Clicked component in **Hide Others** mode (verify clean laser isolation).

Fix any visual collision or alignment defect before presenting the final artifact and files.
