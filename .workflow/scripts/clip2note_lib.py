#!/usr/bin/env python3
"""Shared pure-Python 3 standard-library core for Clip2Note (Alfred 6)."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ALFRED_CLIPBOARD_DB_REL = Path(
    "Library/Application Support/Alfred/Databases/clipboard.alfdb"
)
CORE_DATA_EPOCH = _dt.datetime(2001, 1, 1, tzinfo=_dt.timezone.utc)

DEFAULT_TEMPLATES = [
    "z community DS8K {title} - {YYYYMMDD}",
    "{title} - {YYYYMMDD}",
    "{YYYYMMDD} {title}",
    "{title}",
]

DEFAULT_EXTENSIONS = [
    "md",
    "txt",
    "json",
    "yaml",
    "sh",
    "py",
    "log",
]

_KNOWN_EXT_RE = re.compile(r"^[A-Za-z0-9]{1,10}$")


@dataclass
class ClipboardRecord:
    item: str
    ts: float
    app: str
    data_hash: str


@dataclass
class FolderCandidate:
    path: str
    app_name: str
    window_name: str = ""

    @property
    def label(self) -> str:
        short = format_folder_display(self.path, keep_parts=2, max_len=24)
        if self.app_name:
            return f"[{self.app_name}] {short}"
        return short


def find_fmctl() -> Optional[str]:
    """Locate fmctl deterministically without relying on interactive shell PATH."""
    candidates = [
        shutil.which("fmctl"),
        str(Path.home() / ".local" / "bin" / "fmctl"),
        "/opt/homebrew/bin/fmctl",
        "/usr/local/bin/fmctl",
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def _run_fmctl(args: Sequence[str], timeout_sec: float = 3.5) -> Tuple[int, str, str]:
    fmctl = find_fmctl()
    if not fmctl:
        return 127, "", "fmctl not found"
    try:
        proc = subprocess.run(
            [fmctl, *args],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)


def _normalize_dir_path(raw_path: str) -> Optional[str]:
    if not raw_path:
        return None
    p = Path(raw_path).expanduser()
    if p.is_file():
        p = p.parent
    if p.is_dir():
        return str(p)
    return None


def _extract_path_from_fmctl_json(stdout: str) -> Optional[str]:
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    if isinstance(payload, dict):
        # selection returns {"items": [...]} or {"paths": [...]}; cwd returns {"path": "..."}
        for key in ("path", "cwd"):
            val = payload.get(key)
            if isinstance(val, str):
                norm = _normalize_dir_path(val)
                if norm:
                    return norm
        for key in ("paths", "selection", "windows"):
            vals = payload.get(key)
            if isinstance(vals, list):
                for entry in vals:
                    if isinstance(entry, str):
                        norm = _normalize_dir_path(entry)
                        if norm:
                            return norm
        items = payload.get("items")
        if isinstance(items, list):
            for entry in items:
                if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                    norm = _normalize_dir_path(entry["path"])
                    if norm:
                        return norm
                elif isinstance(entry, str):
                    norm = _normalize_dir_path(entry)
                    if norm:
                        return norm
    return None


def _jxa_list_open_folders(timeout_sec: float = 3.0) -> List[FolderCandidate]:
    """Fallback when fmctl is unavailable: query QSpace Pro & Finder via JXA."""
    script = r"""
(() => {
    const out = [];
    const add = (appName, winName, rawUrl) => {
        if (!rawUrl || !rawUrl.startsWith("file://")) return;
        let p = decodeURIComponent(rawUrl.slice(7));
        if (p.length > 1 && p.endsWith("/")) p = p.slice(0, -1);
        out.push({ app_name: appName, window_name: winName || "", path: p });
    };
    try {
        const qs = Application("QSpace Pro");
        if (qs.running()) {
            const wins = qs.windows();
            for (let i = 0; i < wins.length; i++) {
                try { add("QSpace Pro", wins[i].name(), wins[i].rootItem.urlstr()); } catch (e) {}
            }
        }
    } catch (e) {}
    try {
        const finder = Application("Finder");
        if (finder.running()) {
            const wins = finder.windows();
            for (let i = 0; i < wins.length; i++) {
                try { add("Finder", wins[i].target().name(), wins[i].target().url()); } catch (e) {}
            }
        }
    } catch (e) {}
    return JSON.stringify(out);
})();
"""
    try:
        proc = subprocess.run(
            ["/usr/bin/osascript", "-l", "JavaScript", "-e", script],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return []
        raw_items = json.loads(proc.stdout)
        results: List[FolderCandidate] = []
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            norm = _normalize_dir_path(str(entry.get("path", "")))
            if norm:
                results.append(
                    FolderCandidate(
                        path=norm,
                        app_name=str(entry.get("app_name", "")),
                        window_name=str(entry.get("window_name", "")),
                    )
                )
        return results
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return []


_DEFAULT_FM_ORDER = [
    ("qspace-pro", "QSpace Pro"),
    ("qspace", "QSpace"),
    ("finder", "Finder"),
]

_LSAPPINFO_NAME_MAP = {
    "qspace_pro": ("qspace-pro", "QSpace Pro"),
    "qspace pro": ("qspace-pro", "QSpace Pro"),
    "qspace": ("qspace", "QSpace"),
    "finder": ("finder", "Finder"),
}


def parse_lsappinfo_fm_order(output: str) -> List[Tuple[str, str]]:
    """Parse `/usr/bin/lsappinfo visibleProcessList` into front-to-back file manager priority."""
    ordered: List[Tuple[str, str]] = []
    seen = set()
    for match in re.finditer(r'"([^"]+)"', output or ""):
        name = match.group(1).strip().lower()
        entry = _LSAPPINFO_NAME_MAP.get(name)
        if entry and entry[0] not in seen:
            seen.add(entry[0])
            ordered.append(entry)

    for fallback in _DEFAULT_FM_ORDER:
        if fallback[0] not in seen:
            seen.add(fallback[0])
            ordered.append(fallback)
    return ordered


def _file_manager_z_order() -> List[Tuple[str, str]]:
    """Return file managers ordered front-to-back by macOS visible window Z-order."""
    try:
        proc = subprocess.run(
            ["/usr/bin/lsappinfo", "visibleProcessList"],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return parse_lsappinfo_fm_order(proc.stdout)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return list(_DEFAULT_FM_ORDER)


def _canonical_app_key(app_name: str) -> str:
    lower = (app_name or "").strip().lower()
    if "qspace" in lower and "pro" in lower:
        return "qspace-pro"
    if "qspace" in lower:
        return "qspace"
    if "finder" in lower:
        return "finder"
    return lower


def list_open_folders(preset_folder: str = "") -> List[FolderCandidate]:
    """Return deduplicated target folders ordered by macOS Z-order priority:
    preset_folder -> topmost active file manager (via lsappinfo + fmctl) -> remaining open windows.
    """
    ordered: List[FolderCandidate] = []
    seen = set()

    def push(path: Optional[str], app_name: str, window_name: str = "") -> None:
        if not path:
            return
        norm = _normalize_dir_path(path)
        if not norm or norm in seen:
            return
        seen.add(norm)
        ordered.append(FolderCandidate(path=norm, app_name=app_name, window_name=window_name))

    if preset_folder:
        push(preset_folder, "Selected")

    fm_order = _file_manager_z_order()
    app_rank = {app_key: idx for idx, (app_key, _) in enumerate(fm_order)}

    if find_fmctl():
        # 1. Pick active folder from the topmost file manager that has an open window
        for app_flag, label in fm_order:
            rc, out, _ = _run_fmctl(
                ["selection", "--app", app_flag, "--fallback-cwd", "--json", "--timeout", "2000"]
            )
            if rc == 0:
                path = _extract_path_from_fmctl_json(out)
                if path:
                    push(path, label)
                    break

        # 2. Enumerate all open windows and sort by file manager Z-order (preserving per-app order)
        rc, out, _ = _run_fmctl(["windows", "--all", "--json", "--timeout", "2500"])
        if rc == 0:
            try:
                payload = json.loads(out)
                items = payload.get("items") if isinstance(payload, dict) else []
                if isinstance(items, list):
                    indexed_items = [
                        (
                            app_rank.get(_canonical_app_key(str(entry.get("app", entry.get("app_name", "")))), 99),
                            idx,
                            entry,
                        )
                        for idx, entry in enumerate(items)
                        if isinstance(entry, dict)
                    ]
                    indexed_items.sort(key=lambda t: (t[0], t[1]))
                    for _, _, entry in indexed_items:
                        push(
                            str(entry.get("path", "")),
                            str(entry.get("app_name", entry.get("app", ""))),
                            str(entry.get("name", "")),
                        )
            except json.JSONDecodeError:
                pass
    else:
        jxa_cands = _jxa_list_open_folders()
        jxa_cands.sort(key=lambda c: app_rank.get(_canonical_app_key(c.app_name), 99))
        for cand in jxa_cands:
            push(cand.path, cand.app_name, cand.window_name)

    # Always provide a safe fallback so picker is never empty
    if not ordered:
        desktop = Path.home() / "Desktop"
        push(str(desktop if desktop.is_dir() else Path.home()), "Fallback")

    return ordered


def alfred_clipboard_db_path() -> Path:
    return Path.home() / ALFRED_CLIPBOARD_DB_REL


def load_clipboard_history(
    query: str = "",
    limit: int = 50,
    db_path: Optional[Path] = None,
) -> List[ClipboardRecord]:
    """Read text entries (dataType = 0) from Alfred's clipboard.alfdb using sqlite3."""
    target = Path(db_path) if db_path is not None else alfred_clipboard_db_path()
    if not target.is_file():
        raise FileNotFoundError(f"找不到 Alfred clipboard database: {target}")

    uri = f"file:{target}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=2.0)
    except sqlite3.Error:
        conn = sqlite3.connect(str(target), timeout=2.0)

    try:
        sql = (
            "SELECT COALESCE(item, ''), ts, COALESCE(app, ''), COALESCE(dataHash, '') "
            "FROM clipboard "
            "WHERE dataType = 0 "
        )
        params: List[object] = []
        if query:
            sql += "AND item LIKE ? "
            params.append(f"%{query}%")
        sql += "ORDER BY ts DESC LIMIT ?"
        params.append(limit)

        rows = conn.execute(sql, params).fetchall()
        records: List[ClipboardRecord] = []
        for item, ts, app, data_hash in rows:
            try:
                ts_val = float(ts)
            except (TypeError, ValueError):
                continue
            records.append(
                ClipboardRecord(
                    item=str(item),
                    ts=ts_val,
                    app=str(app),
                    data_hash=str(data_hash),
                )
            )
        return records
    finally:
        conn.close()


def format_clipboard_time(ts: float) -> str:
    dt = CORE_DATA_EPOCH + _dt.timedelta(seconds=ts)
    return dt.astimezone().strftime("%Y-%m-%d %H:%M:%S")


def one_line_preview(text: str, max_chars: int = 80) -> str:
    normalized = " ".join(text.replace("\r\n", "\n").replace("\r", "\n").split())
    if not normalized:
        return "(空白內容)"
    if len(normalized) > max_chars:
        return normalized[:max_chars] + "..."
    return normalized


def write_clipboard_preview(
    record: ClipboardRecord,
    cache_dir: Path,
    max_cached_files: int = 100,
) -> Path:
    preview_dir = cache_dir / "clipboard-previews"
    preview_dir.mkdir(parents=True, exist_ok=True)

    filename = record.data_hash.strip()
    if not filename:
        digest = hashlib.sha1(
            f"{record.item}|{record.ts}|{record.app}".encode("utf-8", errors="replace")
        ).hexdigest()
        filename = digest

    # Sanitize filename just in case
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
    preview_path = preview_dir / f"{safe_name}.txt"

    app_label = record.app.strip() or "(未知)"
    preview_text = (
        f"來源 App: {app_label}\n"
        f"時間: {format_clipboard_time(record.ts)}\n\n"
        f"內容:\n{record.item}"
    )
    preview_path.write_text(preview_text, encoding="utf-8")
    _prune_preview_dir(preview_dir, max_cached_files)
    return preview_path


def _prune_preview_dir(preview_dir: Path, max_files: int) -> None:
    try:
        files = sorted(
            preview_dir.glob("*.txt"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for stale in files[max_files:]:
            stale.unlink(missing_ok=True)
    except OSError:
        pass


def format_folder_display(path_str: str, keep_parts: int = 3, max_len: int = 20) -> str:
    path = Path(path_str)
    parts = [p for p in path.parts if p != "/"]
    if not parts:
        return "/"
    tail = parts[-keep_parts:]

    def trunc(seg: str) -> str:
        return seg if len(seg) <= max_len else seg[: max_len - 1] + "…"

    prefix = "…/" if len(parts) > keep_parts else "/"
    return prefix + "/".join(trunc(seg) for seg in tail)


def parse_templates(raw_text: str) -> List[str]:
    lines = [line.strip() for line in (raw_text or "").splitlines() if line.strip()]
    return lines if lines else list(DEFAULT_TEMPLATES)


def parse_extensions(raw_text: str) -> List[Tuple[str, str]]:
    """Parse user-configured extension lines into (value, display_text) pairs.

    Supports formats per line:
    - `md` or `.md` -> ("md", ".md")
    - `md | Markdown` -> ("md", ".md (Markdown)")
    - `none` -> ("none", "No extension / Use typed")
    """
    raw_lines = [line.strip() for line in (raw_text or "").splitlines() if line.strip()]
    if not raw_lines:
        raw_lines = list(DEFAULT_EXTENSIONS)

    items: List[Tuple[str, str]] = []
    seen = set()
    for line in raw_lines:
        if "|" in line:
            left, right = line.split("|", 1)
            val = left.strip().lstrip(".").lower()
            desc = right.strip()
        else:
            val = line.strip().lstrip(".").lower()
            desc = ""

        if not val or val in seen:
            continue
        seen.add(val)

        if val == "none":
            items.append(("none", desc or "No extension / Use typed"))
        else:
            label = f".{val} ({desc})" if desc else f".{val}"
            items.append((val, label))

    if "none" not in seen:
        items.append(("none", "No extension / Use typed"))
    return items


def render_template(
    template: str,
    title: str = "",
    now: Optional[_dt.datetime] = None,
) -> str:
    dt = now or _dt.datetime.now()
    replacements: Dict[str, str] = {
        "{title}": title,
        "{query}": title,
        "{YYYYMMDD}": dt.strftime("%Y%m%d"),
        "{YYYY-MM-DD}": dt.strftime("%Y-%m-%d"),
        "{YYYY}": dt.strftime("%Y"),
        "{MM}": dt.strftime("%m"),
        "{DD}": dt.strftime("%d"),
        "{HHMM}": dt.strftime("%H%M"),
        "{HHMMSS}": dt.strftime("%H%M%S"),
    }
    result = template
    for key, val in replacements.items():
        result = result.replace(key, val)
    return result.strip()


def clean_ext(ext: str) -> str:
    cleaned = (ext or "").strip().lstrip(".").lower()
    if cleaned in ("", "none", "<null>"):
        return ""
    if not _KNOWN_EXT_RE.match(cleaned):
        return ""
    return cleaned


_clean_ext = clean_ext


def has_typed_extension(raw_name: str) -> bool:
    """Return True if raw_name already ends with a valid file extension like .md or .dfd."""
    name = (raw_name or "").strip()
    if not name or name == "<null>":
        return False
    p = Path(name)
    typed_ext = p.suffix.lstrip(".")
    return bool(typed_ext and p.stem and _KNOWN_EXT_RE.match(typed_ext))


def resolve_filename(
    raw_name: str,
    selected_ext: str = "",
    custom_ext: str = "",
) -> str:
    """Resolve final sanitized filename with smart extension handling.

    Rules:
    - Rejects empty names, '/', '\\', or '..' traversal.
    - If raw_name already has a valid extension (e.g. notes.json, a.dfd), preserves it.
    - Else if custom_ext is given, validates it and appends .<custom_ext>.
    - Else if selected_ext is non-empty (and not 'none'), appends .<selected_ext>.
    """
    name = (raw_name or "").strip()
    if not name or name == "<null>":
        raise ValueError("檔名不可為空白")
    if "/" in name or "\\" in name or name in (".", ".."):
        raise ValueError("檔名不可包含路徑分隔符號 / 或 \\")

    if has_typed_extension(name):
        return name

    raw_custom = (custom_ext or "").strip()
    if raw_custom and raw_custom != "<null>":
        c_ext = clean_ext(raw_custom)
        if not c_ext:
            raise ValueError("Custom ext 僅限 1–10 碼英數字（如 csv、xml）")
        return f"{name}.{c_ext}"

    s_ext = clean_ext(selected_ext)
    if s_ext:
        return f"{name}.{s_ext}"

    return name


def next_available_path(folder: Path, filename: str) -> Tuple[Path, bool]:
    """Return a non-colliding file path inside folder using `stem (N).ext`."""
    candidate = folder / filename
    if not candidate.exists():
        return candidate, False

    p = Path(filename)
    stem = p.stem if p.suffix else filename
    suffix = p.suffix

    counter = 1
    while True:
        numbered = folder / f"{stem} ({counter}){suffix}"
        if not numbered.exists():
            return numbered, True
        counter += 1


def save_content_to_file(
    folder_path: str,
    raw_filename: str,
    content: str,
    selected_ext: str = "",
    custom_ext: str = "",
) -> Tuple[Path, bool]:
    """Write content to folder_path with collision-safe auto-numbering."""
    if not folder_path or folder_path == "<null>":
        raise ValueError("未指定目標資料夾")
    folder = Path(folder_path).expanduser()
    if not folder.is_dir():
        raise FileNotFoundError(f"目標資料夾不存在: {folder}")

    filename = resolve_filename(raw_filename, selected_ext=selected_ext, custom_ext=custom_ext)
    target, renamed = next_available_path(folder, filename)
    target.write_text(content, encoding="utf-8")
    return target, renamed


def get_system_clipboard() -> str:
    try:
        proc = subprocess.run(
            ["/usr/bin/pbpaste"],
            capture_output=True,
            text=True,
            timeout=2.0,
            check=False,
        )
        return proc.stdout if proc.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""
