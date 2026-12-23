#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
quake_export.py — Quake 原始数据 → xlsx 导出管线

用法:
  # 1. 从 JSON 文件直接导出 xlsx（推荐，数据已从 Quake JS fetch 获取）
  python quake_export.py --input quake_raw.json --target "目标名" --output report.xlsx

  # 2. 合并多个搜索词的结果再导出
  python quake_export.py --merge data_domain.json data_cert.json --target "目标名" --output report.xlsx

字段映射: 见 references/08-report-format.md 的 11 sheet 契约
         （概览 / equity / domains / ips / urls / systems / apps / fingerprints / ports / queue / social）
链路:    本脚本产出「原始结果 JSON」→ infogather_report.py 编排
         （convert_to_std_v2.py 标准化 → gen_ledger_v2.py schema 驱动渲染 xlsx + MD 摘要）
"""

import json, sys, os, argparse
from datetime import datetime

# 修复 stdout 编码（防止中文/emoji在GBK终端报错）
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
elif hasattr(sys.stdout, 'buffer'):
    sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

# 同目录脚本目录（infogather_report / convert_to_std_v2 / gen_ledger_v2 均在此）
SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SKILL_DIR)

# 可访问性枚举（table-structure.json · enumerations.可访问性）
_ACCESSIBLE_OK = "公网可达"


def _root_domain(host: str) -> str:
    """复用 convert_to_std_v2._root_domain（正确处理 .com.cn / .edu.cn 等多级 TLD）。"""
    import convert_to_std_v2 as conv
    return conv._root_domain(host)


def parse_quake_records(records: list, target_name: str = "", source_label: str = "Quake360") -> dict:
    """
    将 Quake JS fetch 返回的原始记录（带ip/port/hostname/title/service等）
    解析为 infogather_report 可吃的 urls 格式
    去重规则: 相同 (IP, port, title) 只保留一条
    """
    seen = set()
    urls = []
    domains_map = {}
    ips_map = {}
    systems_map = {}
    todos = []

    for r in records:
        ip = r.get("ip", "")
        port = str(r.get("port", 0))
        title = (r.get("title") or "").strip()
        hostname = (r.get("hostname") or "").strip()
        service = (r.get("service") or "").strip()
        location = (r.get("location") or "").strip()
        isp = (r.get("isp") or "").strip()
        status = r.get("status", 0)
        cert_org = (r.get("cert_org") or "").strip()

        key = f"{ip}:{port}|{title}"
        if key in seen:
            continue
        seen.add(key)

        scheme = "https" if port in ("443", "8443", "9443") else "http"
        url = f"{scheme}://{ip}:{port}"

        # 备注识别
        note = ""
        if "JumpServer" in title or "堡垒机" in title:
            note = "⚠️堡垒机"
        elif "日志" in title or "LogViewer" in title:
            note = "⚠️日志查看器"
        elif "Swagger" in title or "swagger" in title.lower() or "API文档" in title or "接口文档" in title:
            note = "⭐API文档"
        elif "后台" in title or "管理" in title:
            note = "管理后台"
        elif "登录" in title or "login" in title.lower() or "Login" in title:
            note = "登录页"
        elif not title:
            note = ""
        elif "nginx" in title.lower() or "openresty" in title.lower():
            note = "默认页"

        # 状态码标注：状态码进「响应状态」列；「可访问性」只取枚举值，不掺状态码
        status_text = str(status) if status else ""
        if status == 403 and not note:
            note = "需认证"
        elif status == 502 and not note:
            note = "测试环境"

        urls.append({
            "url": url,
            "status": status_text,
            "system_id": "",
            "accessible": _ACCESSIBLE_OK,
            "ip": ip,
            "source": source_label,
            "note": (title + " " + note).strip() if title else note.strip(),
        })

        # IP 去重
        if ip and ip not in ips_map:
            ips_map[ip] = {
                "ip": ip,
                "domain": hostname or "",
                "location": location,
                "isp": isp,
                "type": "Quake发现",
                "source": source_label
            }

        # 域名去重（契约键：root / sub / unit / ip / source / note / port）
        if hostname and hostname not in domains_map:
            domains_map[hostname] = {
                "root": _root_domain(hostname),
                "sub": hostname,
                "unit": target_name,
                "ip": ip,
                "source": source_label,
                "note": title or "",
                "port": int(port) if str(port).isdigit() else "",
            }

        # 系统初筛聚类（以 <title> 单一要素分组；同皮判定需指纹，故 evidence 标注为「初筛」）
        if title:
            if title not in systems_map:
                systems_map[title] = {
                    "name": title,
                    "title": title,
                    "stack": f"{service} {cert_org}".strip(),
                    "unit": target_name,
                    "host_port": f"{ip}:{port}",
                    "members": 1,
                    "src_sheet": "URL资产",
                    "src_row": len(urls) + 1,   # urls 已 append，行号 = 序号 + 1（首行为表头）
                }
            else:
                systems_map[title]["members"] += 1

    # 自动生成侦察跟进待办（严格只做信息搜集，不含漏洞利用）
    high_items = [u for u in urls if "⚠️" in u.get("note", "") or "⭐" in u.get("note", "")]
    for item in high_items[:5]:
        todos.append({
            "priority": "⭐⭐⭐",
            "action": f"{item['note']} ({item['url']})"
        })
    if urls:
        todos.append({
            "priority": "⭐⭐",
            "action": f"核验 {len(urls)} 个公网可达系统的指纹、认证入口与暴露面"
        })

    # 系统资产落规范键（系统ID 顺序编号；group/server/login 留空，待指纹聚类阶段补）
    systems = []
    for i, s in enumerate(systems_map.values(), 1):
        systems.append({
            "system_id": f"S-{i:03d}",
            "group": "",
            "name": s.get("name", ""),
            "host_port": s.get("host_port", ""),
            "members": s.get("members", 0),
            "title": s.get("title", ""),
            "server": "",
            "stack": s.get("stack", ""),
            "login": "",
            "unit": s.get("unit", ""),
            "evidence": "Quake title（初筛，待指纹确认）",
            "src_sheet": s.get("src_sheet", "URL资产"),
            "src_row": s.get("src_row", ""),
        })

    return {
        "domains": list(domains_map.values()),
        "ips": list(ips_map.values()),
        "urls": urls,
        "systems": systems,
        "social": [
            {"dim": "组织", "type": "Quake搜索", "name": target_name,
             "role": "", "related": source_label, "source": source_label}
        ],
        "todos": todos
    }


def merge_datasets(datasets: list) -> dict:
    """合并多个搜索词的 parsed 数据，去重并重编号 system_id。"""
    merged = {"domains": {}, "ips": {}, "urls": [], "systems": {}, "social": [], "todos": []}
    seen_urls = set()
    seen_social = set()
    seen_todos = set()

    for ds in datasets:
        for item in ds.get("domains", []):
            key = item.get("sub", "")
            if key and key not in merged["domains"]:
                merged["domains"][key] = dict(item)

        for item in ds.get("ips", []):
            key = item.get("ip", "")
            if key and key not in merged["ips"]:
                merged["ips"][key] = dict(item)

        for item in ds.get("urls", []):
            key = f"{item.get('ip','')}:{item.get('url','')}"
            if key not in seen_urls:
                seen_urls.add(key)
                merged["urls"].append(dict(item))

        for item in ds.get("systems", []):
            key = item.get("name", "")
            if not key:
                continue
            if key not in merged["systems"]:
                merged["systems"][key] = dict(item)
            else:
                merged["systems"][key]["members"] = (
                    int(merged["systems"][key].get("members") or 0) + int(item.get("members") or 0)
                )

        for item in ds.get("social", []):
            sk = (item.get("dim", ""), item.get("type", ""), item.get("name", ""))
            if sk not in seen_social:
                seen_social.add(sk)
                merged["social"].append(dict(item))

        for item in ds.get("todos", []):
            tk = item.get("action", "")
            if tk and tk not in seen_todos:
                seen_todos.add(tk)
                merged["todos"].append(dict(item))

    systems_list = []
    for i, s in enumerate(merged["systems"].values(), 1):
        s["system_id"] = f"S-{i:03d}"
        systems_list.append(s)

    return {
        "domains": list(merged["domains"].values()),
        "ips": list(merged["ips"].values()),
        "urls": merged["urls"],
        "systems": systems_list,
        "social": merged["social"],
        "todos": merged["todos"][:10],
    }


def main():
    parser = argparse.ArgumentParser(description="Quake 数据 → xlsx 导出管线")
    parser.add_argument("--input", "-i", help="Quake 原始 JSON 文件路径（JS fetch 返回的 records 数组）")
    parser.add_argument("--merge", "-m", nargs="+", help="合并多个 JSON 文件再导出")
    parser.add_argument("--target", "-t", default="目标", help="目标名称（用于 xlsx 标题）")
    parser.add_argument("--output", "-o", default="quake_report.xlsx", help="输出 xlsx 路径")
    parser.add_argument("--label", "-l", default="Quake360", help="数据来源标签")

    args = parser.parse_args()

    if not args.input and not args.merge:
        parser.print_help()
        print("\n错误: 请提供 --input 或 --merge 参数")
        sys.exit(1)

    # 加载数据
    datasets = []

    if args.merge:
        for fp in args.merge:
            with open(fp, "r", encoding="utf-8") as f:
                raw = json.load(f)
            # 兼容两种格式：顶层 list 或 {records: [...]}
            records = raw if isinstance(raw, list) else raw.get("records", [])
            print(f"  加载 {fp}: {len(records)} 条记录")
            parsed = parse_quake_records(records, args.target, args.label)
            datasets.append(parsed)

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            raw = json.load(f)
        records = raw if isinstance(raw, list) else raw.get("records", [])
        print(f"  加载 {args.input}: {len(records)} 条记录")
        parsed = parse_quake_records(records, args.target, args.label)
        datasets.append(parsed)

    # 合并
    report_data = merge_datasets(datasets) if len(datasets) > 1 else datasets[0]

    print(f"\n数据汇总:")
    print(f"  domains: {len(report_data['domains'])}")
    print(f"  ips: {len(report_data['ips'])}")
    print(f"  urls: {len(report_data['urls'])}")
    print(f"  systems: {len(report_data['systems'])}")
    print(f"  todos: {len(report_data['todos'])}")

    # 保存中间 JSON
    json_path = os.path.splitext(args.output)[0] + ".json"
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, ensure_ascii=False, indent=2)
    print(f"\n中间 JSON 保存到: {json_path}")

    # 生成 xlsx + targets.csv + MD：直接复用编排器（import 调用，避免 os.system 在中文 Windows 下走 cmd.exe 破坏中文参数）
    try:
        import infogather_report as reporter
        tools = reporter.infer_tools(report_data)
        xlsx_path, md_path, info = reporter.build_report(
            args.target, args.output, report_data, tools)
        print(f"\n[OK] 表格文件已生成: {xlsx_path}（{len(info['sheets'])} sheets，引擎 gen_ledger_v2）")
        if info.get("csv_path"):
            print(f"[OK] 目标流转表已生成: {info['csv_path']}（{info.get('targets_count', 0)} 个系统）")
        print(f"[OK] MD 报告已生成:  {md_path}")
        if info["violations"]:
            print(f"[!] 枚举合规告警 {len(info['violations'])} 处，建议复核")
    except Exception as e:  # noqa: BLE001
        print(f"\n⚠️ 报告生成失败: {e}")
        print(f"   中间 JSON 已保留: {json_path}")
        print(f"   可手动: python infogather_report.py --target \"{args.target}\" "
              f"--input \"{json_path}\" --output \"{args.output}\"")


if __name__ == "__main__":
    main()
