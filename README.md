# Wiring Diagram Colorizer — Agent Skill & Toolkit

Turn blurry black-and-white motorcycle, automotive, marine, or industrial wiring schematics into:

1. **100% Pure-Vector Color-Coded SVG & 3× High-Res PNG** — every wire color-matched to the schematic's legend (including crisp alternating stripes for two-color wires and dark casings for white/yellow/grey wires), plus redrawn razor-sharp vector symbols, connectors, callouts, and labels.
2. **Side-by-Side Interactive HTML Viewer** — the pure-vector diagram docked right next to the searchable Component Legend with:
   - **Bidirectional Net ↔ Component highlighting** (click any wire to highlight its net + linked legend items; click any component on the diagram or legend to highlight its circuits)
   - **Dim Others / Hide Others** focus mode toggle
   - **Interactive Wire Color Legend filtering**
   - **Scroll-zoom, drag-pan, and one-click local PNG/SVG downloads**

---

## Repository Structure

```text
wiring-diagram-colorizer/
├── README.md
├── .agents/
│   └── skills/
│       └── wiring-diagram-colorizer/
│           ├── SKILL.md                      # Agent skill instructions (Antigravity / Claude Code / Cursor / Gemini CLI)
│           ├── scripts/
│           │   ├── crop_and_grid.py          # Markup cleaner, 3x zoom tiles, coordinate grids, 5x label comparator
│           │   ├── wire_tracer.py            # Subpixel centerline orthogonal wire tracer & peak finder
│           │   └── verify_coverage.py        # Masks traced wires out of base image to verify 100% coverage
│           └── resources/
│               └── viewer_template.html      # Reusable side-by-side interactive HTML viewer shell
└── examples/
    └── beta-2022-24-125-300-2t/              # Complete worked example (2022–24 Beta 125–300 2T)
        ├── 2022-24_125-300_2T_Color_Wiring_Diagram.svg
        ├── 2022-24_125-300_2T_Color_Wiring_Diagram.png
        └── beta_wiring_interactive.html
```

---

## How to Use / Share This Skill

### 1. Antigravity (Recommended)
- **Project-level:** Clone this repository (or copy `.agents/skills/wiring-diagram-colorizer/` into your own repo's `.agents/skills/` folder). Antigravity auto-discovers it.
- **Global (all conversations):** Copy `.agents/skills/wiring-diagram-colorizer/` into `~/.gemini/config/skills/wiring-diagram-colorizer/` (or save it as a custom skill).
- **How to invoke:** Attach your wiring diagram image + component legend image in chat and say:
  > *"Use the `wiring-diagram-colorizer` skill to colorize this wiring diagram and build the interactive side-by-side viewer."*

### 2. Claude Code / Cursor / Gemini CLI / Codex
This repository follows the open `SKILL.md` standard. Copy `.agents/skills/wiring-diagram-colorizer/` into your agent's skills directory (e.g., `.claude/skills/`, `.cursor/skills/`, or `.agents/skills/`), attach your wiring diagram images, and reference `wiring-diagram-colorizer`.

### 3. Zero-Setup Copy-Paste Prompt (Any Coding Agent with Python + Vision)

```markdown
Convert the attached wiring diagram and component legend into a crisp, 100% pure-vector
interactive color wiring diagram (HTML + downloadable SVG & 3x PNG).

Follow this exact engineering workflow—do NOT use AI image generation/editing on the schematic:

1. INSPECT & VERIFY LABELS FIRST
   - Create zoomed, coordinate-gridded crops of the diagram so every wire color code and
     component number is legible.
   - Create a side-by-side 5x zoom comparison sheet for any easily confused abbreviations
     (e.g., Bi vs Bl, Gi vs Gr, Rs vs Ro) before assigning colors.
   - Transcribe the full component legend and wire color legend verbatim.

2. TRACE EXACT WIRE PATHS WITH PYTHON & VERIFY 100% COVERAGE
   - Clean any existing hand-drawn markup if present.
   - Write a Python centerline wire tracer (orthogonal + splice fan-out diagonals) to extract
     exact polylines for every wire directly from the image pixels.
   - Generate a coverage-check image (masking out traced wires in white over the original)
     and visually inspect it to confirm zero missed wires, zero overshoots, and zero jumps
     across parallel bundles.
   - Flag any factory print errors or label mismatches found in the source diagram.

3. BUILD A 100% PURE-VECTOR SVG (NO RASTER BACKGROUND)
   - Redraw all component symbols, connectors/pins, callout numbers, splice dots, and wire
     color labels in crisp vector SVG so every element is equally sharp and vivid.
   - Style single-color wires vividly; add a dark contrasting casing around light colors
     (White, Yellow, Grey, Light Blue).
   - Style two-color wires as Base color + alternating contrasting stripes.
   - Place compact white pill backdrops behind wire labels so text never collides with wires.
   - Include a crisp swatched Wire Color Legend card with a two-color stripe key.

4. BUILD A SIDE-BY-SIDE INTERACTIVE HTML VIEWER
   - Pure-vector diagram on the left (scroll-zoom, drag-pan, Fit, and direct browser PNG &
     SVG download buttons) and the searchable Component Legend docked right beside it.
   - Bidirectional Net ↔ Component highlighting:
     * Clicking a wire/net highlights the entire electrical net, its connected components on
       the diagram, and all linked entries in the Component Legend.
     * Clicking a component on the diagram OR in the legend highlights that component, its
       direct signal circuits, and connected peers (keeping shared GND / +12V buses as
       optional expandable chips so clicking one part doesn't flood the whole diagram).
     * Clicking a color swatch in the Wire Color Legend filters wires containing that color.
   - Provide a "Dim Others" vs "Hide Others" switch in the toolbar; clicking blank canvas
     or pressing Esc clears focus.

5. VISUALLY VERIFY BEFORE FINISHING
   - Render the final SVG/HTML in headless Chrome and inspect screenshots of:
     (a) default side-by-side view, (b) a clicked wire net, and (c) a clicked component in
     "Hide Others" mode. Fix any label collisions or defects before delivering.
```

---

## Included Worked Example

See [`examples/beta-2022-24-125-300-2t/`](./examples/beta-2022-24-125-300-2t/) for a complete output generated using this workflow on the **2022–24 Beta 125–300 2T** electrical schematic (50 components, 39 nets, 221 traced wire segments):

- Open [`beta_wiring_interactive.html`](./examples/beta-2022-24-125-300-2t/beta_wiring_interactive.html) in any browser for the interactive side-by-side viewer.
- Use [`2022-24_125-300_2T_Color_Wiring_Diagram.png`](./examples/beta-2022-24-125-300-2t/2022-24_125-300_2T_Color_Wiring_Diagram.png) or [`.svg`](./examples/beta-2022-24-125-300-2t/2022-24_125-300_2T_Color_Wiring_Diagram.svg) for high-resolution printing.
