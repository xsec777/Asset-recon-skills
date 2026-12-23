#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
infogather_report.py — 资产侦察报告编排器（实战交付三件套：xlsx + targets.csv + md）

链路位置（**本文件不再自带 xlsx 渲染**，只做编排）：

    原始结果.json ──► [convert_to_std_v2.py 标准化/映射/派生队列] ──┬──► mapped ──► [gen_ledger_v2.py] ──► 全景台账.xlsx
                                                                    ├──► [targets.csv 实战目标流转表]
                                                                    └──► [本文 generate_md()] ──► 执行摘要.md

最终交付三件套文件：
  1) 全景资产台账（xlsx）：由 gen_ledger_v2.py 渲染，结构严格遵循
     references/table-structure.json（11 Sheet：概览 / 股权结构 / 域名资产 / IP资产 / URL资产 /
     系统资产 / 应用资产 / 指纹识别 / 端口服务 / 种子队列 / 社工线索）。
  2) 标准实战目标流转表（targets.csv）：由 convert_to_std_v2.py 导出，原子级 13 列标准清单，
     具备同皮泛解析集群抑制 (P3-同皮已覆盖) 与核心业务识别 (P0-核心业务)，面向自动化流水线直接消费。
  3) 简洁 MD 报告：说明用了哪些工具、统计搜集的资产数量与类型，并说明三件套交付产物与实战目标流转概况。

⚠️ 本包只做信息搜集，不含任何漏洞验证 / 利用字段。

用法:
    # 一键出三件套产物（xlsx + targets.csv + md）
    python.exe infogather_report.py --target "目标名" --input data.json --output report.xlsx
    python.exe infogather_report.py --target "目标名" --input data.json --output report.xlsx \
        --tools "Hunter鹰图,crt.sh,tscanplus-ip_scan,nmap"

    # 只生成空白表格（无 --input）
    python.exe infogather_report.py --target "目标名" --output report.xlsx

    # 追加导出中间产物 mapped.json（便于排障/复现）
    python.exe infogather_report.py --target "目标名" --input data.json --output report.xlsx --dump-mapped

JSON 输入格式（顶层 key 必须严格匹配下表；字段名大小写敏感）:
    {
      "meta": {"tools": ["Hunter鹰图", "crt.sh", "tscanplus-ip_scan", "nmap"]},   # 可选，缺省按非空 sheet 推断
      "equity":      [{"level":"母公司","company":"...","share":"...","capital":"...","person":"...",
                       "date":"...","insured":"...","website":"...","icp":"...","emails":"...","address":"...","source":"..."}],
      "domains":     [{"root":"example.com","sub":"admin.example.com","unit":"目标公司","ip":"1.2.3.4","source":"Hunter鹰图","note":"官网","port":443}],
      "ips":         [{"ip":"1.2.3.4","domain":"example.com","location":"北京","isp":"电信","type":"Hunter发现","source":"Hunter鹰图"}],
      "urls":        [{"url":"https://admin.example.com","status":"200 OK","system_id":"S-001","accessible":"公网可达","ip":"1.2.3.4","source":"DNS爆破","note":"⭐可深入"}],
      "systems":     [{"system_id":"S-001","group":"G-01","name":"后台管理","host_port":"admin.example.com:443","members":3,"title":"管理后台","server":"nginx","stack":"Vue + SpringBoot","login":"表单","unit":"目标公司","evidence":"title+Server","src_sheet":"URL资产","src_row":2}],
      "apps":        [{"type":"小程序","name":"示例助手","app_id":"wx0000000000000000","unit":"目标公司","domains":"api.example.com","channel":"微信","source":"微信搜一搜","note":""}],
      "fingerprints":[{"target":"admin.example.com","ip":"203.0.113.10","type":"CMS","system":"WordPress","fingerprint":"6.2","favicon_hash":"a3f5c1d2","note":"<meta generator>"}],
      "ports":       [{"url":"https://admin.example.com","ip":"203.0.113.10","port":443,"protocol":"tcp","service":"https","version":"","state":"open","source":"nmap -sV"}],
      "queue":       [{"host_port":"admin.example.com:443","system_id":"S-001","group":"G-01","src_sheet":"URL资产","src_row":2,"accessible":"公网可达","state":"待办","reject_reason":"","found":0,"last_op":""}],   # 可选，缺省自动派生
      "social":      [{"dim":"组织","type":"子公司","name":"示例供应链有限公司","role":"","related":"示例集团","source":"爱企查"}],
      "todos":       [{"priority":"⭐⭐⭐","action":"对发现的资产做资产展开与指纹聚类去重"}]   # 可选，仅进 MD 报告
    }

「种子队列」未提供 "queue" 键时由 convert_to_std_v2 自动派生（urls + domains → host:port 去重；
可访问性 = 公网不可达 / 需授权内网 → 终态「判废」+原因，其余「待办」）；显式提供（含空列表）则原样写入。
「系统资产」需自行聚类后写入（同皮判定四要素：title + Server + favicon 哈希 + 登录页）。
"""
import argparse
import json
import os
import sys
from datetime import datetime

# 同目录兄弟脚本作为模块复用（无需 shell 调用，规避 Windows 中文参数问题）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convert_to_std_v2 as conv          # noqa: E402
import gen_ledger_v2 as ledger            # noqa: E402


SCHEMA_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "table-structure.json"))

# 资产类型统计用的中文标签（顺序与 table-structure.json 的明细 sheet 一致）
STAT_LABELS = {
    "股权结构": "equity",
    "域名资产": "domains",
    "IP资产": "ips",
    "URL资产": "urls",
    "系统资产": "systems",
    "应用资产": "apps",
    "指纹识别": "fingerprints",
    "端口服务": "ports",
    "种子队列": "queue",
    "社工线索": "social",
}


def infer_tools(data):
    """当未显式给出工具时，按非空 sheet 推断用到的能力/工具"""
    mapping = {
        "equity": "工商/股权穿透（天眼查/爱企查/小蓝本）",
        "domains": "子域采集（Subfinder/OneForAll/crt.sh/子域爆破）",
        "ips": "IP 反查 / 三平台测绘（Quake/FOFA/Hunter）",
        "urls": "URL 采集 / 三平台测绘",
        "systems": "系统聚类（同皮合并：title + Server + favicon + 登录页）",
        "apps": "移动应用/微信生态/小程序采集（微信搜一搜/应用商店/工信部反查）",
        "fingerprints": "认指纹（whatweb/httpx/favicon）",
        "ports": "端口服务（tscanplus/nmap）",
        "social": "人员/组织核查",
    }
    tools = []
    for key, label in mapping.items():
        if data.get(key):
            tools.append(label)
    return tools or ["未记录（请通过 --tools 或 meta.tools 补充）"]


def generate_md(target, xlsx_path, data, tools, csv_path=None, csv_rows=None, counts=None, md_path=None):
    """生成简洁直观的 MD 报告：工具清单 + 资产统计 + 三件套交付说明 + 目标流转概况 + 待深入建议"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    md_name = os.path.basename(md_path) if md_path else os.path.basename(os.path.splitext(xlsx_path)[0] + ".md")
    lines = []
    lines.append(f"# 资产侦察报告：{target}")
    lines.append("")
    header_meta = [f"生成时间：{now}", f"全景台账：`{os.path.basename(xlsx_path)}`"]
    if csv_path:
        header_meta.append(f"目标流转表：`{os.path.basename(csv_path)}`")
    lines.append(f"> {'　|　'.join(header_meta)}")
    lines.append("")

    # 一、使用的工具
    lines.append("## 一、使用的工具")
    lines.append("")
    for t in tools:
        lines.append(f"- {t}")
    lines.append("")

    # 二、资产搜集统计
    lines.append("## 二、资产搜集统计")
    lines.append("")
    lines.append("| 资产类型 | 数量 |")
    lines.append("|---|---|")
    total = 0
    for sheet_name, key in STAT_LABELS.items():
        n = int(counts.get(sheet_name, 0)) if counts is not None else len(data.get(key, []))
        total += n
        lines.append(f"| {sheet_name} | {n} |")
    lines.append(f"| **合计** | **{total}** |")
    lines.append("")

    # 三、交付产物说明
    lines.append("## 三、交付产物说明")
    lines.append("")
    lines.append("本项目提供标准实战交付三件套：")
    lines.append("")
    idx = 1
    lines.append(f"{idx}. **全景资产台账 (`{os.path.basename(xlsx_path)}`)**：遵循 `table-structure.json` 架构，含 11 个标准 Sheet（概览、股权结构、域名资产、IP资产、URL资产、系统资产、应用资产、指纹识别、端口服务、种子队列、社工线索），供人工全面审阅与汇报存档。")
    idx += 1
    if csv_path:
        lines.append(f"{idx}. **标准实战目标流转表 (`{os.path.basename(csv_path)}`)**：原子级 13 列 CSV（`target_id`, `host`, `port`, `scheme`, `url`, `ip`, `domain`, `service`, `title`, `stack`, `accessible`, `priority`, `source`），面向自动化流水线、命令行过滤与下游任务调度，支持单系统闭环消费。")
        idx += 1
    lines.append(f"{idx}. **执行摘要报告 (`{md_name}`)**：轻量级执行综述、资产宏观分布与待深入建议。")
    lines.append("")

    # 四、实战目标流转概况
    if csv_rows is not None:
        p0 = sum(1 for r in csv_rows if r.get("priority") == "P0-核心业务")
        p1 = sum(1 for r in csv_rows if r.get("priority") == "P1-常规系统")
        p2 = sum(1 for r in csv_rows if r.get("priority") == "P2-边缘资产")
        p3 = sum(1 for r in csv_rows if r.get("priority") == "P3-同皮已覆盖")
        lines.append("## 四、实战目标流转概况")
        lines.append("")
        lines.append(f"- **总原子目标数**：{len(csv_rows)} 个独立系统 (`sys_<host>_<port>`)")
        lines.append(f"- **P0 核心业务**：{p0} 个（包含管理后台、SSO、API、网关等高价值系统，优先调度）")
        lines.append(f"- **P1 常规系统**：{p1} 个（公网可达的独立业务系统）")
        lines.append(f"- **P2 边缘资产**：{p2} 个（内网隔离或当前不可达系统）")
        lines.append(f"- **P3 同皮已覆盖**：{p3} 个（泛解析/模板集群站点，已由主系统覆盖，避免下游重复测试）")
        lines.append("")

    # 五、待深入（下一步建议，仅进 MD，不进资产台账）
    todos = data.get("todos", [])
    if todos:
        lines.append("## 五、待深入")
        lines.append("")
        for t in todos[:15]:
            lines.append(f"- {t.get('priority','')} {t.get('action','')}")
        lines.append("")

    return "\n".join(lines)


def create_empty_template(target):
    """空白数据（仅待办示例），供手动填写"""
    return {
        "domains": [],
        "ips": [],
        "urls": [],
        "social": [],
        "todos": [
            {"priority": "⭐⭐⭐", "action": f"nslookup 确认 {target} 的主域名解析 IP"},
            {"priority": "⭐⭐⭐", "action": "crt.sh 查询证书子域名"},
            {"priority": "⭐⭐⭐", "action": "子域名爆破（subfinder / oneforall）"},
            {"priority": "⭐⭐", "action": "FOFA/Hunter 搜 domain / icp.name"},
            {"priority": "⭐⭐", "action": "已知 IP 全端口扫描（tscanplus ip_scan + nmap -sV）"},
            {"priority": "⭐⭐", "action": "招标公告挖掘行业系统"},
        ],
    }


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_report(target, output_xlsx, data, tools, schema_path=SCHEMA_PATH,
                 dump_mapped=False, meta=None, export_csv=True, csv_path=None):
    """编排：原始 JSON → 标准化 → schema 驱动渲染 xlsx → 导出 targets.csv → 生成 MD。
    返回 (xlsx, md, info)。

    meta: 概览附加行，如 `{"目标 slug": "sample-target", "下游库路径": "<DATA_ROOT>/targets/sample-target/downstream.db",
    "项目 ID": "<12 位 hex>"}` —— 由下游阶段回填，用于把 xlsx 与本地专项库对上。
    """
    # 1) 标准化（含 queue 派生 + 中英字段映射 + schema 校验）
    mapped = conv.convert(data, schema_path)

    # 2) schema 驱动渲染 xlsx（唯一正路）
    info = ledger.render(schema_path, mapped, target, output_xlsx, tools=tools, meta=meta)

    # 2.1) 可选：落盘中间产物，便于排障与复现
    if dump_mapped:
        mapped_path = os.path.splitext(output_xlsx)[0] + ".mapped.json"
        with open(mapped_path, "w", encoding="utf-8") as f:
            json.dump(mapped, f, ensure_ascii=False, indent=2)
        info["mapped_path"] = mapped_path

    # 2.2) 导出标准实战目标流转表 (targets.csv)
    csv_rows = None
    if export_csv:
        if not csv_path:
            csv_path = os.path.splitext(output_xlsx)[0] + ".targets.csv"
        csv_rows = conv.export_targets_csv(data, csv_path)
        info["csv_path"] = csv_path
        info["targets_count"] = len(csv_rows)
        info["p0_count"] = sum(1 for r in csv_rows if r.get("priority") == "P0-核心业务")

    # 3) MD 摘要（传入 info["counts"] 保证派生「种子队列」计数一致）
    md_path = os.path.splitext(output_xlsx)[0] + ".md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(generate_md(
            target, output_xlsx, data, tools,
            csv_path=csv_path, csv_rows=csv_rows,
            counts=info.get("counts"), md_path=md_path,
        ))

    return output_xlsx, md_path, info


def main():
    parser = argparse.ArgumentParser(
        description="资产侦察报告编排器（convert_to_std_v2 + gen_ledger_v2 → xlsx + targets.csv + MD）")
    parser.add_argument("--target", required=True, help="目标名称")
    parser.add_argument("--output", default=None, help="输出 xlsx 路径（自动生成同名 .targets.csv 与 .md）")
    parser.add_argument("--input", default=None, help="输入 JSON 数据文件")
    parser.add_argument("--tools", default=None, help="使用的工具，逗号分隔（未给则从数据推断）")
    parser.add_argument("--schema", default=SCHEMA_PATH, help="table-structure.json 路径")
    parser.add_argument("--dump-mapped", action="store_true", help="追加导出中间产物 mapped.json")
    parser.add_argument("--csv", default=None, help="指定导出的 targets.csv 路径（默认自动导出同名 .targets.csv）")
    parser.add_argument("--no-csv", action="store_true", help="禁用 targets.csv 导出")
    parser.add_argument("--meta", default=None,
                        help="概览附加行 JSON（如 '{\"目标 slug\":\"sample-target\",\"项目 ID\":\"...\"}'）")
    args = parser.parse_args()

    if not args.output:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        import re as _re
        safe = _re.sub(r'[\\/:*?"<>|]+', "_", args.target.replace(" ", "_").replace("（", "").replace("）", ""))[:20]
        args.output = os.path.join(desktop, f"资产台账_{safe}_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx")

    data = load_json(args.input) if args.input else create_empty_template(args.target)

    # 工具清单：CLI > JSON meta.tools > 推断
    if args.tools:
        tools = [t.strip() for t in args.tools.split(",") if t.strip()]
    elif isinstance(data, dict) and isinstance(data.get("meta"), dict) and data["meta"].get("tools"):
        tools = data["meta"]["tools"]
    else:
        tools = infer_tools(data)

    # 概览附加行：JSON data.meta > CLI --meta（CLI 优先）
    meta = {}
    if isinstance(data, dict) and isinstance(data.get("meta"), dict):
        for k in ("目标 slug", "下游库路径", "项目 ID"):
            if data["meta"].get(k):
                meta[k] = data["meta"][k]
    if args.meta:
        meta.update(json.loads(args.meta))

    csv_dest = args.csv if not args.no_csv else None

    xlsx_path, md_path, info = build_report(
        args.target, args.output, data, tools, schema_path=args.schema,
        dump_mapped=args.dump_mapped, meta=(meta or None),
        export_csv=(not args.no_csv), csv_path=csv_dest)

    print(f"[+] 表格文件已生成: {xlsx_path}（{len(info['sheets'])} sheets，引擎 gen_ledger_v2）")
    if info.get("csv_path"):
        print(f"[+] 目标流转表已生成: {info['csv_path']}（{info['targets_count']} 个系统，P0核心: {info.get('p0_count', 0)}）")
    print(f"[+] MD 报告已生成:  {md_path}")
    print(f"[+] 工具: {tools}")
    print(f"[+] 资产合计: {sum(len(data.get(k, [])) for k in STAT_LABELS.values())} 条")
    print(f"[+] 种子队列: {info['counts'].get('种子队列', 0)} 行（host:port 原子）")
    if info.get("mapped_path"):
        print(f"[+] 中间产物 mapped.json: {info['mapped_path']}")
    if info["violations"]:
        print(f"[!] 枚举合规告警 {len(info['violations'])} 处，建议复核（详见 gen_ledger_v2 输出逻辑）")


if __name__ == "__main__":
    main()
