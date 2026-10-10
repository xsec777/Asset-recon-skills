#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
convert_to_std_v2.py — 原始结果 → 标准映射（mapped）JSON

链路位置（gen_ledger_v2.py 声明的上游，本版补齐）：

    原始结果.json ──convert_to_std_v2.py──▶ mapped.json ──gen_ledger_v2.py──▶ 台账.xlsx
      (英文 key)                              (中文 sheet 名/列名)               (schema 驱动)

职责（三件事，全部纯本地、无网络）：
  1) 种子队列派生：未显式提供 "queue" 时，由 urls + domains 按 host:port 归一化去重派生；
     可访问性 ∈ {公网不可达, 需授权内网} → 终态=判废 + 原因，其余=待办。
  2) 字段中英映射：把管线各阶段天然产出的英文 key 行，映射成
     references/table-structure.json 定义的中文列名（列名 = 该 schema 的正本）。
  3) schema 一致性校验：启动即比对「映射表 ↔ schema 列名与顺序」，
     任一侧漂移立即报错退出（防止结构改了但映射没跟上）。

⚠️ 本包只做信息搜集，不含任何漏洞验证 / 利用字段。

用法:
  python convert_to_std_v2.py --input data.json --output mapped.json \
        [--schema references/table-structure.json]

  # 作为模块被 infogather_report.py 复用
  import convert_to_std_v2 as conv
  mapped = conv.convert(raw_data, schema_dict)
"""
import argparse
import json
import os
import sys

# ── 英文顶层 key → 中文 sheet 名（与 table-structure.json 的 sheet_order 对齐，不含概览）──
KEY_TO_SHEET = {
    "equity": "股权结构",
    "domains": "域名资产",
    "ips": "IP资产",
    "urls": "URL资产",
    "systems": "系统资产",
    "apps": "应用资产",
    "fingerprints": "指纹识别",
    "ports": "端口服务",
    "queue": "种子队列",
    "social": "社工线索",
}

# ── 中文列名 → 英文字段名（列名/顺序的正本是 table-structure.json，此处必须逐字一致）──
SHEET_ALIASES = {
    "股权结构": {
        "层级": "level", "公司名称": "company", "持股比例": "share", "注册资本": "capital",
        "法人": "person", "成立日期": "date", "参保数": "insured", "官网/域名": "website",
        "ICP备案": "icp", "邮箱": "emails", "地址": "address", "来源": "source",
    },
    "域名资产": {
        "根域名": "root", "子域名": "sub", "所属单位": "unit", "IP": "ip",
        "来源": "source", "备注": "note", "端口": "port",
    },
    "IP资产": {
        "IP": "ip", "关联域名": "domain", "地理位置": "location",
        "运营商": "isp", "类型": "type", "来源": "source",
    },
    "URL资产": {
        "URL": "url", "响应状态": "status", "系统ID": "system_id",
        "可访问性": "accessible", "IP": "ip", "来源": "source", "备注": "note",
    },
    "系统资产": {
        "系统ID": "system_id", "同皮组": "group", "系统名": "name", "host:port": "host_port",
        "成员数": "members", "标题": "title", "Server": "server", "技术栈": "stack",
        "登录页": "login", "归属单位": "unit", "聚类依据": "evidence",
        "来源sheet": "src_sheet", "来源行号": "src_row",
    },
    "应用资产": {
        "类型": "type", "名称": "name", "标识": "app_id", "归属单位": "unit",
        "关联域名/接口": "domains", "分发渠道": "channel", "来源": "source", "备注": "note",
    },
    "指纹识别": {
        "URL": "target", "IP": "ip", "类型": "type", "系统": "system",
        "指纹识别": "fingerprint", "favicon哈希": "favicon_hash", "备注": "note",
    },
    "端口服务": {
        "URL": "url", "IP": "ip", "端口": "port", "协议": "protocol",
        "服务": "service", "版本": "version", "状态": "state", "来源": "source",
    },
    "种子队列": {
        "host:port": "host_port", "系统ID": "system_id", "同皮组": "group",
        "来源sheet": "src_sheet", "来源行号": "src_row", "可访问性": "accessible",
        "终态": "state", "判废原因": "reject_reason", "已出漏洞数": "found",
        "最后操作时间": "last_op",
    },
    "社工线索": {
        "维度": "dim", "类型": "type", "名称": "name",
        "角色": "role", "关联": "related", "来源": "source",
    },
}

# ── 旧字段名兼容（仅当目标字段为空时回退），如 URL资产.响应状态 曾叫 system ──
FIELD_FALLBACKS = {
    "URL资产": {"status": ["system"]},
}

# ── 可访问性 → 判废原因（用于种子队列派生）──
INACCESSIBLE_REASONS = {
    "公网不可达": "公网不可达",
    "需授权内网": "需授权内网",
    "内网/VPN": "需授权内网",
    "内网": "需授权内网",
    "VPN": "需授权内网",
}

SCHEMA_DRIFT_HINT = "请同步修改 convert_to_std_v2.py 的 SHEET_ALIASES 与 references/table-structure.json"


def _default_schema_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, "..", "references", "table-structure.json"))


def load_schema(path=None):
    return json.load(open(path or _default_schema_path(), encoding="utf-8"))


def validate_against_schema(schema):
    """映射表 ↔ schema 列名与顺序必须逐字一致，漂移即报错退出。"""
    errors = []
    for zh_sheet, aliases in SHEET_ALIASES.items():
        sheet_def = schema.get("sheets", {}).get(zh_sheet)
        if not sheet_def:
            errors.append(f"{zh_sheet}: schema 中不存在该 sheet")
            continue
        cols = [c["name"] for c in sheet_def["columns"]]
        if list(aliases.keys()) != cols:
            errors.append(f"{zh_sheet}:\n    映射表 = {list(aliases.keys())}\n    schema = {cols}")
    if errors:
        raise SystemExit("[schema 漂移] 映射表与 table-structure.json 不一致：\n  - "
                         + "\n  - ".join(errors) + f"\n  → {SCHEMA_DRIFT_HINT}")
    return True


def _reject_reason(accessible):
    """可访问性 → 判废原因；可达/未知返回空串。"""
    return INACCESSIBLE_REASONS.get((accessible or "").strip(), "")


def _host_port(raw, default_port=None):
    """把 URL / 域名 归一化成 host:port（种子队列去重键）。"""
    s = (raw or "").strip()
    if not s:
        return ""
    scheme = ""
    if "://" in s:
        scheme, s = s.split("://", 1)
    s = s.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if "@" in s:
        s = s.rsplit("@", 1)[1]
    if s.startswith("["):                        # IPv6 字面量
        host, _, rest = s.partition("]")
        host, port = host + "]", (rest[1:] if rest.startswith(":") else "")
    elif ":" in s:
        host, _, port = s.rpartition(":")
        if not port.isdigit():
            host, port = s, ""
    else:
        host, port = s, ""
    if not port:
        if default_port:
            port = str(default_port)
        else:
            port = "443" if scheme == "https" else ("80" if scheme == "http" else "")
    return "%s:%s" % (host, port) if port else host


def derive_queue(data):
    """按 urls + domains 机械派生「种子队列」（英文键，随后统一映射为中文列名）。

    仅在 data 未显式给出 queue 时启用；显式给出（含空列表）则原样保留。
    去重键 host:port；可访问性 ∈ {公网不可达, 需授权内网} → 终态=判废 + 原因，其余=待办。
    纯信息搜集动作：只做列投影与归一化，不产出任何漏洞内容（已出漏洞数恒为 0）。
    """
    if "queue" in data:
        return data["queue"]

    rows, seen = [], set()

    def _push(host_port, acc, system_id, src_sheet, src_row):
        if not host_port or host_port in seen:
            return
        seen.add(host_port)
        reason = _reject_reason(acc)
        rows.append({
            "host_port": host_port,
            "system_id": system_id,
            "group": "",
            "src_sheet": src_sheet,
            "src_row": src_row,
            "accessible": acc,
            "state": "判废" if reason else "待办",
            "reject_reason": reason,
            "found": 0,
            "last_op": "",
        })

    for i, r in enumerate(data.get("urls") or [], 2):
        _push(_host_port(r.get("url")), (r.get("accessible") or "").strip(),
              r.get("system_id", ""), "URL资产", i)
    for i, r in enumerate(data.get("domains") or [], 2):
        target = r.get("sub") or r.get("root") or r.get("ip") or ""
        _push(_host_port(target, r.get("port") or 443), "", "", "域名资产", i)
    return rows


def convert(raw, schema=None, validate=True):
    """原始结果 dict（英文 key）→ mapped dict（中文 sheet 名 + 中文列名）。

    - 自动派生 queue（若原始数据未显式提供）
    - 未知 key 静默忽略；缺失字段写空串
    - validate=True 时先做 schema 一致性校验
    """
    if isinstance(schema, str):
        schema = load_schema(schema)
    if schema is not None and validate:
        validate_against_schema(schema)

    data = dict(raw or {})
    if "queue" not in data:
        data["queue"] = derive_queue(data)

    mapped = {}
    for en_key, zh_sheet in KEY_TO_SHEET.items():
        aliases = SHEET_ALIASES[zh_sheet]
        fb = FIELD_FALLBACKS.get(zh_sheet, {})
        out_rows = []
        for r in (data.get(en_key) or []):
            row = {}
            for zh_col, en_field in aliases.items():
                v = r.get(en_field, "")
                if v in ("", None):
                    for alt in fb.get(en_field, []):
                        v = r.get(alt, "")
                        if v not in ("", None):
                            break
                row[zh_col] = "" if v is None else v
            out_rows.append(row)
        mapped[zh_sheet] = out_rows
    return mapped


def counts(mapped):
    """mapped → {sheet: 行数}（供概览/日志）"""
    return {s: len(mapped.get(s, [])) for s in KEY_TO_SHEET.values()}


def main():
    ap = argparse.ArgumentParser(description="原始结果 JSON → 标准映射 JSON（gen_ledger_v2 的上游）")
    ap.add_argument("--input", required=True, help="原始结果 JSON（英文顶层 key）")
    ap.add_argument("--output", required=True, help="输出的 mapped JSON（中文 sheet 名）")
    ap.add_argument("--schema", default=None, help="table-structure.json 路径（缺省取包内 references/）")
    ap.add_argument("--no-validate", action="store_true", help="跳过 schema 一致性校验（不建议）")
    args = ap.parse_args()

    schema = load_schema(args.schema)
    raw = json.load(open(args.input, encoding="utf-8"))
    mapped = convert(raw, schema, validate=not args.no_validate)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(mapped, f, ensure_ascii=False, indent=2)

    c = counts(mapped)
    print(f"[+] mapped 已生成: {args.output}")
    print(f"[+] 各表条数: {c}")
    print(f"[+] 合计: {sum(c.values())} 条（不含概览）")


if __name__ == "__main__":
    main()
