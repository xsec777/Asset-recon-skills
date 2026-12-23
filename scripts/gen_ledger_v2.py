#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_ledger_v2.py —— schema 驱动的综合资产台账生成器（v2.0 / 唯一 xlsx 正路）

读取 table-structure.json（单一真源 schema）的 sheet_order + 每表 columns，
把 convert_to_std_v2.py 产出的「已映射行数据」（中文 sheet 名 + 中文列名）渲染为 xlsx。
概览 sheet 按其余各表计数自动生成；对 enum_ref 列做枚举合规校验。

链路位置：

    原始结果.json ──convert_to_std_v2.py──▶ mapped.json ──gen_ledger_v2.py──▶ 台账.xlsx
                                                            ↑ 本文件：唯一 xlsx 渲染引擎

设计要点：**不硬编码任何列名**——列名、列序、sheet 顺序全部来自 schema。
改结构只需改 table-structure.json 一处；本文件无需改动。

用法:
  python gen_ledger_v2.py --schema <table-structure.json> --input <mapped.json> \
        --output <out.xlsx> --target <目标名> [--tools "Hunter鹰图,crt.sh,tscanplus-ip_scan,nmap"]

  # 作为模块被 infogather_report.py 复用
  import gen_ledger_v2 as ledger
  info = ledger.render(schema_path, mapped, target, out_xlsx, tools=["..."])
"""
import argparse
import json
import os
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=13)
BODY_FONT = Font(size=10)

THIN = Side(style="thin", color="B4C6E7")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
ALT_FILL = PatternFill("solid", fgColor="D6E4F0")

DEFAULT_TOOLS_LABEL = "recon skill + gen_ledger_v2（schema 驱动）"


def load_schema(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _sanitize_excel_value(v):
    """防 Excel 公式注入：文本以 =/+/-/@/\\t/\\r 开头时前置单引号。"""
    if isinstance(v, str) and v and v[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def _cell_display_len(v):
    return sum(2 if ord(ch) > 127 else 1 for ch in str(v))


def render(schema_path, mapped, target, output, tools=None, meta=None):
    """把 mapped 数据按 schema 渲染为 xlsx。

    参数:
      schema_path: table-structure.json 路径
      mapped:      {中文sheet名: [ {中文列名: 值}, ... ]}
      target:      目标名称（写入概览标题）
      output:      输出 xlsx 路径
      tools:       工具清单 list[str]（写入概览「工具」行）
      meta:        概览附加行 dict{概览字段 key: 值}，如
                   {"目标 slug": "sample-target", "下游库路径": "<DATA_ROOT>/targets/sample-target/downstream.db",
                    "项目 ID": "<12 位 hex>"}
    返回:
      {"output", "sheets", "counts", "violations"}
    """
    schema = load_schema(schema_path)
    enums = schema.get("enumerations", {})
    sheet_order = schema["sheet_order"]
    sheets_def = schema["sheets"]
    mapped = mapped or {}
    meta = meta or {}

    tools_label = "；".join(tools) if tools else DEFAULT_TOOLS_LABEL

    wb = Workbook()
    wb.remove(wb.active)

    counts = {name: len(mapped.get(name, [])) for name in sheet_order if name != "概览"}
    violations = []  # (sheet, col, value)

    for name in sheet_order:
        if name == "概览":
            ws = wb.create_sheet("概览")
            ws["A1"] = f"{target} · 综合资产台账概览"
            ws["A1"].font = TITLE_FONT
            ws.append([])
            for f in sheets_def["概览"]["fields"]:
                k = f["key"]
                if k == "生成时间":
                    val = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                elif k == "工具":
                    val = tools_label
                elif k in meta:
                    val = meta[k]
                elif k in counts:
                    val = f"{counts[k]} 条"
                else:
                    val = "—"
                ws.append([k, val])
            ws.column_dimensions["A"].width = 18
            ws.column_dimensions["B"].width = 60
            continue

        sheet_def = sheets_def.get(name)
        if not sheet_def:
            continue
        cols = sheet_def["columns"]
        headers = [c["name"] for c in cols]
        ws = wb.create_sheet(name)
        ws.append(headers)
        for ci in range(1, len(headers) + 1):
            cell = ws.cell(1, ci)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = BORDER
        ws.freeze_panes = "A2"

        rows = mapped.get(name, [])
        for ri, r in enumerate(rows, start=2):
            for ci, c in enumerate(cols, start=1):
                v = r.get(c["name"], "")
                if c.get("enum_ref") and v not in (None, ""):
                    allowed = enums.get(c["enum_ref"], [])
                    if allowed and v not in allowed:
                        violations.append((name, c["name"], v))
                cell = ws.cell(ri, ci, value=_sanitize_excel_value(v))
                cell.font = BODY_FONT
                cell.border = BORDER
                if ri % 2 == 1:
                    cell.fill = ALT_FILL

        # 列宽自适应（轻量、按表头与内容估算；用 get_column_letter 兼容 >26 列）
        for ci, c in enumerate(cols, start=1):
            best = _cell_display_len(c["name"]) + 4
            for r in rows[:200]:
                v = r.get(c["name"], "")
                if v not in ("", None):
                    best = max(best, _cell_display_len(v) + 2)
            ws.column_dimensions[get_column_letter(ci)].width = min(max(best, 10), 40)

    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    wb.save(output)

    return {"output": output, "sheets": wb.sheetnames, "counts": counts, "violations": violations}


def main():
    ap = argparse.ArgumentParser(description="schema 驱动的资产台账 xlsx 生成器（唯一正路）")
    ap.add_argument("--schema", default=None, help="table-structure.json（缺省取包内 references/）")
    ap.add_argument("--input", required=True, help="mapped JSON（convert_to_std_v2.py 产出）")
    ap.add_argument("--output", required=True, help="输出 xlsx 路径")
    ap.add_argument("--target", default="SRC目标", help="目标名称")
    ap.add_argument("--tools", default=None, help="工具清单，逗号分隔（写入概览「工具」行）")
    ap.add_argument("--meta", default=None,
                    help="概览附加行 JSON（如 '{\"目标 slug\":\"sample-target\",\"项目 ID\":\"...\"}'）")
    args = ap.parse_args()

    schema_path = args.schema or os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "table-structure.json"))
    with open(args.input, encoding="utf-8") as f:
        mapped = json.load(f)
    tools = [t.strip() for t in args.tools.split(",") if t.strip()] if args.tools else None

    meta = json.loads(args.meta) if args.meta else None
    info = render(schema_path, mapped, args.target, args.output, tools=tools, meta=meta)

    print(f"已生成: {info['output']}")
    print(f"sheets: {info['sheets']}")
    print("各表条数:", info["counts"])
    if info["violations"]:
        print(f"\n⚠ 枚举合规告警 {len(info['violations'])} 处（已落盘，建议复核）:")
        for s, col, v in info["violations"][:20]:
            print(f"   {s}.{col} = {v!r}")
    else:
        print("\n✓ 全部 enum_ref 列值均在枚举词表内")


if __name__ == "__main__":
    main()
