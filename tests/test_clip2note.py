import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = REPO_ROOT / ".workflow"
SCRIPTS_DIR = WORKFLOW_DIR / "scripts"
UI_SCRIPTS_DIR = WORKFLOW_DIR / "save.alfredui" / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import clip2note_lib as lib  # noqa: E402


class TestClip2NoteLib(unittest.TestCase):
    def test_render_template_placeholders(self):
        fixed_now = dt.datetime(2026, 12, 2, 15, 30, 45)
        result = lib.render_template(
            "z community DS8K {title} - {YYYYMMDD}",
            title="meeting notes",
            now=fixed_now,
        )
        self.assertEqual(result, "z community DS8K meeting notes - 20261202")

    def test_resolve_filename_extensions(self):
        # Uses selected_ext when no extension typed
        self.assertEqual(
            lib.resolve_filename("z community DS8K meeting notes - 20261202", "md", ""),
            "z community DS8K meeting notes - 20261202.md",
        )
        self.assertEqual(
            lib.resolve_filename("notes", "txt", ""),
            "notes.txt",
        )
        # Respects explicitly typed extension
        self.assertEqual(
            lib.resolve_filename("payload.json", "md", ""),
            "payload.json",
        )
        # Custom extension overrides selected_ext
        self.assertEqual(
            lib.resolve_filename("export", "md", ".csv"),
            "export.csv",
        )
        # No extension mode
        self.assertEqual(
            lib.resolve_filename("Makefile", "none", ""),
            "Makefile",
        )
        # Rejects invalid / traversal names and invalid custom ext
        with self.assertRaises(ValueError):
            lib.resolve_filename("", "md", "")
        with self.assertRaises(ValueError):
            lib.resolve_filename("../evil.txt", "md", "")
        with self.assertRaises(ValueError):
            lib.resolve_filename("notes", "md", "md (markdown)")

    def test_save_content_auto_numbering_and_literal_newlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "資料夾 with spaces"
            folder.mkdir()

            literal_content = r'printf "hello\nworld\r\n"' + "\nsecond line 中文\n"
            p1, r1 = lib.save_content_to_file(str(folder), "meeting notes", literal_content, "md", "")
            self.assertFalse(r1)
            self.assertEqual(p1.name, "meeting notes.md")
            self.assertEqual(p1.read_text(encoding="utf-8"), literal_content)

            p2, r2 = lib.save_content_to_file(str(folder), "meeting notes", "second copy", "md", "")
            self.assertTrue(r2)
            self.assertEqual(p2.name, "meeting notes (1).md")
            self.assertEqual(p2.read_text(encoding="utf-8"), "second copy")

            p3, r3 = lib.save_content_to_file(str(folder), "meeting notes", "third copy", "md", "")
            self.assertTrue(r3)
            self.assertEqual(p3.name, "meeting notes (2).md")

    def test_load_clipboard_history_preserves_literal_escapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "clipboard.alfdb"
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                "CREATE TABLE clipboard (item TEXT, ts REAL, app TEXT, dataHash TEXT, dataType INTEGER)"
            )
            sample = r'line1 with literal \n and \r' + "\nreal newline\n中文測試"
            conn.execute(
                "INSERT INTO clipboard VALUES (?, ?, ?, ?, ?)",
                (sample, 786355200.0, "Terminal", "hash123", 0),
            )
            conn.execute(
                "INSERT INTO clipboard VALUES (?, ?, ?, ?, ?)",
                ("binary_img", 786355300.0, "Preview", "hash_img", 1),
            )
            conn.commit()
            conn.close()

            records = lib.load_clipboard_history(db_path=db_path)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].item, sample)
            self.assertEqual(records[0].app, "Terminal")

    def test_parse_lsappinfo_fm_order(self):
        # Finder above QSpace Pro
        out1 = 'ASN:0x0-0x1-"Alfred": ASN:0x0-0x2-"Finder": ASN:0x0-0x3-"QSpace_Pro":'
        self.assertEqual(
            [k for k, _ in lib.parse_lsappinfo_fm_order(out1)],
            ["finder", "qspace-pro", "qspace"],
        )
        # QSpace Pro above Finder
        out2 = 'ASN:0x0-0x1-"Antigravity": ASN:0x0-0x2-"QSpace_Pro": ASN:0x0-0x3-"Finder":'
        self.assertEqual(
            [k for k, _ in lib.parse_lsappinfo_fm_order(out2)],
            ["qspace-pro", "finder", "qspace"],
        )

    def test_parse_extensions(self):
        parsed = lib.parse_extensions(".md | Markdown\ntxt\njson\n")
        self.assertEqual(
            parsed,
            [
                ("md", ".md (Markdown)"),
                ("txt", ".txt"),
                ("json", ".json"),
                ("none", "No extension / Use typed"),
            ],
        )
        self.assertEqual(lib.clean_ext("md (markdown)"), "")
        self.assertEqual(lib.clean_ext(".YAML"), "yaml")

    def test_ui_scripts_return_valid_json_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            # 1. apply_template (template mode)
            res = subprocess.run(
                [
                    sys.executable,
                    str(UI_SCRIPTS_DIR / "apply_template"),
                    "template",
                    "z community DS8K {title} - {YYYYMMDD}",
                    "",
                    "txt",
                    "",
                    tmp,
                ],
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "default_title": "meeting notes"},
            )
            data = json.loads(res.stdout)
            self.assertIn("update", data)
            self.assertIn("filename_input", data["update"]["ids"])
            self.assertTrue(
                data["update"]["ids"]["filename_input"]["text"].startswith("z community DS8K meeting notes - ")
            )

            # 2. save_file (valid save using content env var)
            res_save = subprocess.run(
                [
                    sys.executable,
                    str(UI_SCRIPTS_DIR / "save_file"),
                    tmp,
                    "sample note",
                    "md",
                    "",
                    "{title}",
                ],
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "content": "hello world"},
            )
            save_data = json.loads(res_save.stdout)
            self.assertIn("finish", save_data)
            self.assertIn("notification", save_data)
            saved_path = Path(save_data["finish"]["args"])
            self.assertTrue(saved_path.is_file())
            self.assertEqual(saved_path.name, "sample note.md")
            self.assertEqual(saved_path.read_text(encoding="utf-8"), "hello world")

            # 3. save_file (error case: empty filename -> exits 0 with red status)
            res_err = subprocess.run(
                [
                    sys.executable,
                    str(UI_SCRIPTS_DIR / "save_file"),
                    tmp,
                    "",
                    "md",
                    "",
                    "{title}",
                ],
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "content": "hello"},
            )
            err_data = json.loads(res_err.stdout)
            self.assertNotIn("finish", err_data)
            self.assertEqual(err_data["update"]["ids"]["status_label"]["colour"], "systemRedColor")


if __name__ == "__main__":
    unittest.main()
