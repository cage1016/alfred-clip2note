# Design Rationale & Concept Exploration — Clip2Note (`alfred-clip2file`)

**Execution Mode**: `explore` (4 genuinely distinct visual directions rendered and QA'd for user selection before finalizing `icon-design/icon.png` or replacing `.workflow/icon.png`).

---

## 1. Core Semantic Target
> **Turns fleeting clipboard text or history snippets into cleanly named, saved note files in your chosen folder.**

All four directions avoid generic mini-UI chrome (`history.alfredui` / `save.alfredui` panes), avoid implementation details (`sqlite3`, `fmctl`, Finder/QSpace logos), and fix the existing icon's opaque white square background and tiny bottom-dot clutter.

---

## 2. Four Visual Directions

### Option 1 — `01-folio-clasp` (Folio Clasp · Standalone Tactile Object)
- **Visual Strategy**: Direct Hybrid Symbol / Standalone Custom Silhouette (transparent background — directly elevates the existing icon's clipboard DNA into refined Alfred Gallery craft).
- **Composition**: Deep slate-teal clipboard folio with a warm brushed-terracotta top clasp holding a crisp warm-ivory note page whose bottom-right corner folds upward to reveal a warm terracotta/amber underside, paired with three bold, 32 px-safe note bars.
- **Color & Contrast**: Deep Slate-Teal (`#2E5463` → `#1B3540`), Brushed Terracotta (`#F59B65` → `#CC5536`), Warm Ivory (`#FFFDF9` → `#F6EDE0`). Subtle light inner rim (`#6FA1B2` at 28%) ensures clean separation on Dark themes while the dark board holds crisp edges on Light and Selected blue rows.
- **Strengths**: Highest continuity with the current icon; zero squircle boxiness; instant recognition at 40/32/16 px.
- **Trade-offs**: Emphasizes the clipboard/note object over the "saving into a folder" action.

### Option 2 — `02-clip-into-note` (Clip Into Note · Action Composite on Dusk Squircle)
- **Visual Strategy**: Composite Composition (Object + Action) framed in a soft macOS squircle tile.
- **Composition**: Dusk indigo-slate squircle (`#353F59` → `#1E2436`) framing a warm-cream folded-corner note page; a sculptural apricot-gold paperclip clamps boldly over the upper-left edge directly onto the page.
- **Color & Contrast**: Dusk Indigo-Slate squircle with a subtle light inner rim, Warm Cream paper (`#FFFBF4`), Apricot-Gold paperclip (`#FFB76B` → `#D95D39`). High internal contrast across Light, Dark, and Selected blue bars.
- **Strengths**: Modern macOS app-tile polish; literally reads "Clip + Note" in a single glance; ultra-clean silhouette at 32 px.
- **Trade-offs**: Paperclip metaphor is slightly more "attach/clip" than "clipboard history".

### Option 3 — `03-isometric-tray` (Clipped Card → Folder · Tactile Filing Metaphor on Sage Squircle)
- **Visual Strategy**: Visual Metaphor (Physical Filing / Nesting) inspired by official Alfred Gallery craft.
- **Composition**: Soft misty sage-cream squircle (`#F1F5F1` → `#DCE5DF`) with a cool-stone hairline rim; a crisp ivory clipped note card (topped with a deep forest-teal clipboard clasp) drops cleanly into an open warm terracotta-ochre file folder pocket.
- **Color & Contrast**: Misty Sage-Cream tile, Terracotta-Ochre folder (`#EE8558` → `#C95935`), Deep Forest-Teal clasp (`#296375` → `#1A4250`), Crisp Ivory card. Warm terracotta + sage stands out strongly against macOS blue Selected rows and Dark themes; cool-stone border defines the tile on Light themes.
- **Strengths**: Best semantic match for the **full** `Clip → Note/File → Folder` workflow (including the `g2` folder picker); editorial, distinctive palette.
- **Trade-offs**: Slightly more vertical layering than Option 2 or Option 4, making 16 px slightly tighter (still clear at 32–40 px).

### Option 4 — `04-folded-monogram` (Folded Monogram · Abstract Geometric Mark)
- **Visual Strategy**: Abstract Geometry / Standalone Folded-Document Emblem.
- **Composition**: Standalone folded-corner note silhouette in warm aubergine-plum (`#6B3A5E` → `#3B1E3E`) with a bright coral-apricot dog-ear fold (`#FFB085` → `#EA7352`), unified with a bold warm-ivory paperclip loop whose lower stem flows into a horizontal note line.
- **Color & Contrast**: Rich Aubergine-Plum + Coral-Apricot + Warm Ivory. Zero color overlap with Finder, Safari, Terminal, or macOS blue selection highlights.
- **Strengths**: Most distinctive color identity in a crowded Alfred result list; razor-sharp geometric legibility even at 16 px.
- **Trade-offs**: More abstract/monogram-like; less literal than Option 1 or Option 3.

---

## 3. Qualitative Comparison (Subjective Design Judgment)

| Dimension | 1. Folio Clasp | 2. Clip Into Note | 3. Clipped Card → Folder | 4. Folded Monogram |
| :--- | :--- | :--- | :--- | :--- |
| **Semantic Accuracy** | Strong (Clipboard + Note) | Strong (Clip → Note) | **Strongest** (Clip → Note → Folder) | Good (Abstract Clip + Note) |
| **Small-Size Legibility (32/16 px)** | Very crisp | Very crisp | Crisp at 32–40 px; slightly denser at 16 px | **Sharpest** at 16 px |
| **Visual Distinctiveness** | Refined upgrade | Polished macOS feel | **Editorial Alfred Gallery standout** | **Boldest palette standout** |
| **Compositional Clarity** | Clean, centered | Dynamic, balanced | Clear 2-layer nesting | Minimalist single mark |
| **Light / Dark / Selected** | Excellent on all 3 | Excellent on all 3 | Excellent on all 3 | Excellent on all 3 |
| **Continuity w/ Existing Icon** | **Highest** | Medium | Medium | Low (fresh start) |

---

## 4. Rendering, Licensing & QA Verification

- **Renderer**: Custom original SVG (`viewBox="0 0 512 512"`) rendered to 512×512 RGBA PNG via `rsvg-convert` (`render.py`).
- **Third-Party Assets**: None (100% original vector artwork; no external icon libraries or SF Symbols used).
- **Mechanical Validation (`validate.py --json`)**: **PASS** (0 errors, 0 warnings) for all 4 candidates:
  - `01-folio-clasp.png`: 512×512 RGBA, transparent, `min_margin_pct: 4.69%`, no edge clipping.
  - `02-clip-into-note.png`: 512×512 RGBA, transparent, `min_margin_pct: 7.03%`, centered (`0.0% / 0.0%`).
  - `03-isometric-tray.png`: 512×512 RGBA, transparent, `min_margin_pct: 7.03%`, centered (`0.0% / 0.0%`).
  - `04-folded-monogram.png`: 512×512 RGBA, transparent, `min_margin_pct: 6.05%`, balanced (`-1.17% / 2.44%`).
- **Visual QA**: **Completed** via direct image inspection (`read_file`) of all four 512×512 PNGs and all four multi-size (128/64/40/32/16 px) Light/Dark/Selected **simulated** Alfred previews (`*-preview.png`). No clipping, aliasing artifacts, or dark-mode contrast failures detected.
- **Final Selection & Application**: User selected **Option 2 — Inverted Light-Tile Variant (`02-clip-into-note-light`: warm alabaster-cream squircle + deep dusk indigo-slate note + apricot-gold paperclip)** and authorized direct application. Passed `validate.py` (0 errors, 0 warnings) and full Visual QA on both 512×512 PNG and simulated multi-size preview. Promoted to `icon-design/icon.svg`, `icon-design/icon.png`, `icon-design/preview.png`, and applied to `.workflow/icon.png` (shared by the workflow and both `history.alfredui` and `save.alfredui` via `"iconpath": "../icon.png"`).
