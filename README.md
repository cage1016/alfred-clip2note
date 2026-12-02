# Clip2Note

An **Alfred 6** workflow to browse your text clipboard history with a live Markdown preview and save snippets directly to files using configurable filename & extension templates.

![Clip2Note Screenshot](screenshot.png)

## Features

- **Side-by-side Clipboard History & Live Markdown Preview**: Standalone Alfred 6 Native UI (`history.alfredui`) with instant search, keyboard navigation (`↑`/`↓`), and live Markdown rendering (`markdownarea`).
- **Native Save Sheet**: Press `↩` (or `⌘↩` / double-click) to open a native macOS sheet right over the history window to configure filename, extension, and target folder.
- **Separate Filename & Extension Templates**: Configure your own reusable templates directly in Alfred's **Workflow Configuration** (no code edits needed).
- **Foolproof Extension Handling**:
  - Typing an extension directly in **Filename** (e.g., `notes.dfd`) automatically locks the Extension dropdown and Custom ext field.
  - Choosing an extension from the dropdown clears Custom ext.
  - Typing a one-off **Custom ext** validates alphanumeric input and switches the dropdown to *Use typed*.
- **Z-Order Folder Detection**: Uses [`fmctl`](https://github.com/cage1016/fmctl) (with JXA fallback) plus macOS window Z-order (`/usr/bin/lsappinfo`) to automatically select whichever **QSpace Pro**, **QSpace**, or **Finder** window is topmost, plus a **Browse…** folder dialog.
- **Collision-Safe Saving**: Never overwrites existing files — duplicates are automatically numbered as `name (1).ext`, `name (2).ext`, etc.
- **Universal Action Support**: Select any text or URL in macOS and trigger the **Clip2Note** Universal Action to jump straight to the save window (`save.alfredui`).
- **Zero External Python Dependencies**: Built purely with macOS Python 3 standard library (`sqlite3`, `json`, `pathlib`) — total workflow size under 120 KiB.

## Requirements

- **macOS** with **Alfred 6** (Powerpack + Clipboard History enabled)
- **Python 3** (`/usr/bin/python3`, included with Xcode Command Line Tools)
- Optional (recommended): [`fmctl`](https://github.com/cage1016/fmctl) in `~/.local/bin/fmctl` or `PATH` for fast QSpace Pro / QSpace / Finder folder detection (falls back to JXA automatically if not installed)

## Installation

### From Release
1. Download the latest `Clip2Note-<version>.alfredworkflow` from [Releases](https://github.com/cage1016/alfred-clip2note/releases).
2. Double-click the `.alfredworkflow` file to import it into Alfred 6.

### Local Development (Symlink)
```bash
make link && make reload
```

## Usage

| Trigger | Action |
| :--- | :--- |
| `Clip2Note` | Open standalone Clipboard History window with live Markdown preview (`↑↓` preview, `↩` open Save sheet, `⎋` / `⌘W` close) |
| Universal Action `Clip2Note` | Save selected text or URL directly via the Save Note window |
| `g2` | Pick an open QSpace Pro / Finder folder and open the Save Note window |

Inside the Save sheet / window:
- `↩` or `⌘↩`: Save file, show macOS notification, and close
- `⎋`: Close sheet (returns to history list) or close window

## Workflow Configuration

Open **Configure Workflow…** in Alfred Preferences to customize:

- **Filename Templates** (one per line):
  ```text
  z community DS8K {title} - {YYYYMMDD}
  {title} - {YYYYMMDD}
  {YYYYMMDD} {title}
  {title}
  ```
  Supported placeholders: `{title}` (or `{query}`), `{YYYYMMDD}`, `{YYYY-MM-DD}`, `{YYYY}`, `{MM}`, `{DD}`, `{HHMM}`, `{HHMMSS}`.
- **Extension Templates** (one per line):
  ```text
  md
  txt
  json
  yaml
  sh
  py
  log
  ```
  Supports `md`, `.md`, or `md | Markdown` (custom label).
- **Default Title**: Default text substituted for `{title}` (default: `meeting notes`).

## Development & Testing

```bash
make lint        # Lint info.plist and validate .alfredui bundles
make test        # Run Python unit tests (tests/test_clip2note.py)
make reload      # Reload workflow in Alfred 6
make pack-local  # Build local .alfredworkflow archive
```

## License

MIT © KAI CHU CHUNG
