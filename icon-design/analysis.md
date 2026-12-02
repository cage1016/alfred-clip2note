# Codebase Analysis & Semantic Understanding — Clip2Note (`alfred-clip2file`)

## 1. Inspected Files (Read-Only)
- `ak.json`
- `.workflow/info.plist`
- `.workflow/icon.png` (visual inspection)
- `.workflow/history.alfredui/ui.json`
- `.workflow/save.alfredui/ui.json`
- `.workflow/scripts/clip2note_lib.py` (lines 1–120)
- `.workflow/scripts/list_folders.py`
- `.workflow/save.alfredui/scripts/save_file`

*(Note: `.env` was present in the repository root and strictly excluded per privacy rules. No `README.md` exists in the root; workflow documentation was read from `.workflow/info.plist`.)*

---

## 2. Verified Facts
- **Active Workflow Identity**: While the repo folder (`20.11.0064 codes alfred-clip2file`) and legacy `ak.json` reference `Clip2File`, the active Alfred 6 workflow in `.workflow/info.plist` is named **Clip2Note** (`bundleid`: `com.kaichu.clip2note`, `category`: `Tools`), described as *"Preview text clipboard history and save as a note with filename templates in Alfred 6."*
- **Three User Entrypoints** (`.workflow/info.plist`):
  1. **Keyword `Clip2Note`**: Opens `history.alfredui` (*"Clip2Note — Clipboard History"*), a split-pane Alfred 6 UI with searchable clipboard history on the left and a live Markdown preview (`markdownarea`) on the right. Pressing Return / `Save As…` opens `save.alfredui`.
  2. **Script Filter `g2`**: Runs `scripts/list_folders.py` to list open **QSpace Pro** and **Finder** folders (via `fmctl`), then opens `save.alfredui` pre-populated with the chosen folder (`preset_folder`).
  3. **Universal Action `Clip2Note`**: Accepts selected text or URLs and opens `save.alfredui` directly with that content.
- **Core Save Flow** (`.workflow/save.alfredui/ui.json`, `.workflow/save.alfredui/scripts/save_file`, `.workflow/scripts/clip2note_lib.py`):
  - Lets the user choose a filename template (with date/title placeholders), edit the filename, pick an extension (default `.md`, plus `.txt`, `.json`, `.yaml`, `.sh`, `.py`, `.log`, or custom), and select/browse a target folder.
  - Writes the clipboard text to disk with collision-safe auto-numbering (`name (1).ext`) so existing files are never overwritten, then posts a completion notification.
- **Icon Usage**: Both `history.alfredui/ui.json` and `save.alfredui/ui.json` reference `"iconpath": "../icon.png"` (`.workflow/icon.png`), so one cohesive workflow icon represents the entire tool across Alfred search results, Universal Actions, and both Alfred 6 UI windows.

---

## 3. Inferences & Open Questions
- **Inferred primary format**: Because the default extension is `md`, the history window uses a `markdownarea` live preview, and the default title is `meeting notes`, the workflow is primarily used for capturing copied text/snippets into structured Markdown notes and text files rather than binary files.
- **Open question**: Confirm whether the final chosen icon should replace `.workflow/icon.png` (and whether any separate icon is desired for the `g2` folder-picker Script Filter).

---

## 4. User Journey
`Trigger (Clip2Note / g2 / Universal Action)` → `Select clipboard text (with live preview)` → `Name & format with template/extension` → `Save safely as a note file in the target folder`

---

## 5. Existing Icon Assessment (`.workflow/icon.png`)
- **Current visual**: A dark-navy clipboard with an orange top clip, cream paper sheet, horizontal navy/orange text bars, four tiny orange dots at the bottom, and a curled bottom-right corner—rendered on a **solid white square background**.
- **Strengths**: Instantly recognizable clipboard silhouette; warm orange + deep navy contrast has good energy.
- **Weaknesses**:
  - **Opaque white square background** clashes with macOS Dark Mode and Alfred's Selected-Row highlight bars.
  - **Incomplete semantics**: Communicates only "clipboard", omitting the crucial "→ note / saved file" transformation.
  - **Small-size clutter**: Multiple thin bars and four tiny dots at the bottom blur into visual noise at 32 px and 16 px.

---

## 6. Phase 2 — Semantic Understanding

### One-Sentence Core Value
> **Turns fleeting clipboard text or history snippets into cleanly named, saved note files in your chosen folder.**

### Semantic Type
- **Hybrid (Object + Action/Transformation)**: Combines the source artifact (*clipboard / clipping*) with the destination artifact and action (*landing / saving into a note or file*).

### Semantic Priority Ranking
1. **Clipboard-to-Note transformation** (capturing copied text and making it a real, saved note/file).
2. **Warm, tactile note/document identity** (clean writing/notes feel, not generic system utility).
3. **Filing / nesting into a destination** (secondary cue—only include when silhouette remains effortless at 32 px).

### Technical Implementation Details Excluded from Visuals
- SQLite / `clipboard.alfdb`, `fmctl`, QSpace Pro / Finder app icons, `plist`, filename template tokens (`{YYYYMMDD}`), and mini Alfred UI chrome (split panes, search bars, dropdowns).
