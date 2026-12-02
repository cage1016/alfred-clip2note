#!/usr/bin/env python3
"""Alfred Script Filter (g2): list open QSpace Pro / Finder windows via fmctl."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from clip2note_lib import list_open_folders  # noqa: E402


def _app_icon(app_name: str) -> dict:
    lower = app_name.lower()
    if "qspace" in lower:
        return {"path": "/Applications/QSpace Pro.app", "type": "fileicon"}
    if "finder" in lower:
        return {"path": "/System/Library/CoreServices/Finder.app", "type": "fileicon"}
    return {"path": "/System/Library/CoreServices/CoreTypes.bundle/Contents/Resources/GenericFolderIcon.icns"}


def main() -> int:
    folders = list_open_folders()
    items = []
    for idx, cand in enumerate(folders, start=1):
        title_prefix = cand.app_name or "Folder"
        title_suffix = cand.window_name or Path(cand.path).name or cand.path
        items.append(
            {
                "uid": f"{title_prefix}-{idx}-{cand.path}",
                "title": f"{title_prefix} - {title_suffix}",
                "subtitle": cand.path,
                "arg": cand.path,
                "valid": True,
                "icon": _app_icon(cand.app_name),
            }
        )

    if not items:
        items.append(
            {
                "title": "找不到已開啟的 QSpace Pro 或 Finder 視窗",
                "subtitle": "可直接按 Enter 進入存檔介面再透過 Browse 選擇資料夾",
                "arg": "",
                "valid": True,
            }
        )

    print(json.dumps({"items": items}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
