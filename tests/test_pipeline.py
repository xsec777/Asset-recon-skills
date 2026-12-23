#!/usr/bin/env python3
"""Standard-library regression tests for Asset-recon-skills pipeline."""
import csv
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import convert_to_std_v2 as conv  # noqa: E402
import fofa_api  # noqa: E402
import gen_ledger_v2 as ledger  # noqa: E402
import infogather_quake as iq  # noqa: E402
import infogather_report as reporter  # noqa: E402
import quake_export as qe  # noqa: E402

SCHEMA_PATH = str(ROOT / "references" / "table-structure.json")
SAMPLE_PATH = ROOT / "examples" / "sample_input.json"


class PipelineTests(unittest.TestCase):
    def setUp(self):
        with open(SAMPLE_PATH, encoding="utf-8") as f:
            self.sample = json.load(f)

    def test_schema_matches_aliases(self):
        schema = conv.load_schema(SCHEMA_PATH)
        self.assertTrue(conv.validate_against_schema(schema))
        self.assertEqual(len(schema["sheet_order"]), 11)

    def test_export_targets_csv_raw_and_mapped_match(self):
        mapped = conv.convert(self.sample, SCHEMA_PATH)
        with tempfile.TemporaryDirectory() as td:
            raw_csv = os.path.join(td, "raw.csv")
            map_csv = os.path.join(td, "mapped.csv")
            raw_rows = conv.export_targets_csv(self.sample, raw_csv)
            map_rows = conv.export_targets_csv(mapped, map_csv)

            self.assertEqual(len(raw_rows), len(map_rows))
            self.assertEqual(
                [(r["host"], r["port"], r["ip"]) for r in raw_rows],
                [(r["host"], r["port"], r["ip"]) for r in map_rows],
            )
            # Check comma-separated domain IP backfill worked
            api_rows = [r for r in raw_rows if r["host"] == "api.example.com"]
            self.assertTrue(api_rows and api_rows[0]["ip"] == "203.0.113.20")
            # Check non-HTTP port 22 does NOT synthesize http:// URL
            ssh_rows = [r for r in raw_rows if r["port"] == 22]
            self.assertEqual(len(ssh_rows), 1)
            self.assertEqual(ssh_rows[0]["scheme"], "ssh")
            self.assertEqual(ssh_rows[0]["url"], "")

    def test_full_three_piece_report_and_formula_escape(self):
        data = json.loads(json.dumps(self.sample))
        data["urls"].append({
            "url": "https://formula.example.com/",
            "status": "200",
            "accessible": "公网可达",
            "ip": "203.0.113.99",
            "source": "httpx探活",
            "note": "=HYPERLINK(\"https://evil.example\")",
        })
        with tempfile.TemporaryDirectory() as td:
            out_xlsx = os.path.join(td, "custom_ledger.xlsx")
            xlsx_path, md_path, info = reporter.build_report(
                "示例科技有限公司", out_xlsx, data, ["Hunter", "nmap"], schema_path=SCHEMA_PATH
            )
            self.assertTrue(os.path.exists(xlsx_path))
            self.assertTrue(os.path.exists(md_path))
            self.assertTrue(os.path.exists(info["csv_path"]))
            self.assertEqual(len(info["sheets"]), 11)
            self.assertEqual(len(info["violations"]), 0)

            # Verify markdown reports derived queue count and exact md filename
            md_text = Path(md_path).read_text(encoding="utf-8")
            self.assertIn("custom_ledger.md", md_text)
            q_cnt = info["counts"]["种子队列"]
            self.assertGreater(q_cnt, 0)
            self.assertIn(f"| 种子队列 | {q_cnt} |", md_text)

            # Verify Excel formula injection was neutralized
            from openpyxl import load_workbook
            wb = load_workbook(xlsx_path)
            ws = wb["URL资产"]
            notes = [ws.cell(r, 7).value for r in range(2, ws.max_row + 1)]
            self.assertTrue(any(isinstance(n, str) and n.startswith("'=HYPERLINK") for n in notes))

            # Verify CSV has 13 columns and single UTF-8 BOM
            raw_bytes = Path(info["csv_path"]).read_bytes()
            self.assertTrue(raw_bytes.startswith(b"\xef\xbb\xbf"))
            self.assertFalse(raw_bytes.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"))
            with open(info["csv_path"], encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames, conv.TARGETS_CSV_COLUMNS)

    def test_fofa_csv_single_bom(self):
        with tempfile.TemporaryDirectory() as td:
            old_dir = fofa_api.EXPORT_DIR
            fofa_api.EXPORT_DIR = Path(td)
            try:
                p = fofa_api.export_to_file(
                    [{"fields": {"ip": "203.0.113.5", "port": 443, "host": "www.example.com"}}],
                    "ip,port,host",
                    "test.csv",
                )
                raw = Path(p).read_bytes()
                self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"))
            finally:
                fofa_api.EXPORT_DIR = old_dir

    def test_quake_export_and_merge(self):
        recs1 = [{
            "ip": "203.0.113.10", "port": 443, "hostname": "ops.a.example.com.cn",
            "title": "JumpServer 堡垒机", "service": "https", "status": 200,
        }]
        recs2 = [{
            "ip": "203.0.113.11", "port": 8443, "hostname": "api.a.example.com.cn",
            "title": "JumpServer 堡垒机", "service": "https", "status": 200,
        }]
        d1 = qe.parse_quake_records(recs1, "示例公司")
        d2 = qe.parse_quake_records(recs2, "示例公司")
        self.assertEqual(d1["domains"][0]["root"], "example.com.cn")
        self.assertTrue(any("JumpServer" in t["action"] for t in d1["todos"]))
        self.assertFalse(any("弱口令" in t["action"] for t in d1["todos"]))

        merged = qe.merge_datasets([d1, d2])
        self.assertEqual(len(merged["urls"]), 2)
        self.assertEqual(merged["systems"][0]["members"], 2)
        self.assertEqual(merged["systems"][0]["system_id"], "S-001")
        self.assertEqual(len(merged["social"]), 1)

    def test_infogather_quake_v2_compat(self):
        raw = [{
            "ip": "203.0.113.12", "port": 443, "hostname": "portal.example.com",
            "service": {"http": {"title": "示例门户", "status_code": 200}},
        }]
        converted = iq.quake_to_report(raw, "示例公司")
        self.assertEqual(converted["domains"][0]["sub"], "portal.example.com")
        self.assertEqual(converted["urls"][0]["status"], "200")
        self.assertFalse(any("弱口令" in t["action"] for t in converted["todos"]))
        mapped = conv.convert(converted, SCHEMA_PATH)
        self.assertEqual(mapped["域名资产"][0]["子域名"], "portal.example.com")
        self.assertEqual(mapped["URL资产"][0]["响应状态"], "200")
        self.assertEqual(mapped["系统资产"][0]["系统ID"], "S-001")


if __name__ == "__main__":
    unittest.main()
