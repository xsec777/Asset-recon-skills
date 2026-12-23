#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
convert_to_std_v2.py — 原始结果 → 标准映射（mapped）JSON 及标准目标流转表 (targets.csv)

链路位置（gen_ledger_v2.py 声明的上游，本版补齐）：

    原始结果.json ──convert_to_std_v2.py──┬──▶ mapped.json ──gen_ledger_v2.py──▶ 台账.xlsx
      (英文 key)                          │      (中文 sheet 名/列名)               (schema 驱动)
                                          └──▶ targets.csv (原子 13 列实战目标流转表，面向自动化调度)

职责（四件事，全部纯本地、无网络）：
  1) 种子队列派生：未显式提供 "queue" 时，由 urls + domains 按 host:port 归一化去重派生；
     可访问性 ∈ {公网不可达, 需授权内网} → 终态=判废 + 原因，其余=待办。
  2) 字段中英映射：把管线各阶段天然产出的英文 key 行，映射成
     references/table-structure.json 定义的中文列名（列名 = 该 schema 的正本）。
  3) schema 一致性校验：启动即比对「映射表 ↔ schema 列名与顺序」，
     任一侧漂移立即报错退出（防止结构改了但映射没跟上）。
  4) 实战目标流转表导出：聚合全源资产，去重生成面向后续任务调度/安全审计的标准 targets.csv（原子 13 列）。

⚠️ 本包只做信息搜集，不含任何漏洞验证 / 利用字段。

用法:
  python convert_to_std_v2.py --input data.json --output mapped.json \
        [--schema references/table-structure.json] [--export-csv targets.csv]

  # 作为模块被 infogather_report.py 复用
  import convert_to_std_v2 as conv
  mapped = conv.convert(raw_data, schema_dict)
  rows = conv.export_targets_csv(raw_data, "targets.csv")
"""
import argparse
import csv
import json
import os
import re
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
    with open(path or _default_schema_path(), encoding="utf-8") as f:
        return json.load(f)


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


# ── 实战目标流转表 (targets.csv) 导出逻辑 ──

CORE_KEYWORDS = (
    "管理", "admin", "crm", "oa", "sso", "portal", "vpn", "api", "登录", "auth",
    "平台", "后台", "中心", "user", "login", "gateway", "认证", "权限", "控制台",
    "console", "master", "corp", "internal"
)

TARGETS_CSV_COLUMNS = [
    "target_id",
    "host",
    "port",
    "scheme",
    "url",
    "ip",
    "domain",
    "service",
    "title",
    "stack",
    "accessible",
    "priority",
    "source",
]


def make_target_id(host, port):
    """生成合规的原子系统唯一标识: sys_<HOST>_<PORT>
    点号/短横等非数字字母字符统一替换为下划线，全小写，安全防注入
    """
    clean = re.sub(r"[^a-zA-Z0-9]", "_", str(host).lower()).strip("_")
    return f"sys_{clean}_{port}"


def _root_domain(host):
    """提取主机名的根域名 (支持 .com.cn / .edu.cn / .gov.cn 等多级顶级域)"""
    if not host or host.replace(".", "").isdigit() or ":" in host:
        return ""
    parts = host.strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in ("com", "edu", "gov", "net", "org", "ac", "co"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


NON_HTTP_PORTS = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns",
    110: "pop3", 135: "msrpc", 139: "netbios-ssn", 143: "imap", 445: "smb",
    1433: "mssql", 1521: "oracle", 2181: "zookeeper", 3306: "mysql",
    3389: "rdp", 5432: "postgresql", 5672: "amqp", 6379: "redis",
    9200: "elasticsearch", 11211: "memcached", 27017: "mongodb",
}


def _parse_host_port_scheme(raw, default_port=None, assume_http=True):
    """从 url 或 host[:port] 中解析出 (host, port, scheme)。
    非 HTTP 知名端口（如 22/3306/6379）在无显式协议前缀时返回对应协议名而非 http。
    """
    s = (str(raw) if raw is not None else "").strip()
    scheme = ""
    if "://" in s:
        scheme, s = s.split("://", 1)
        scheme = scheme.lower()
    s = s.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if "@" in s:
        s = s.rsplit("@", 1)[1]
    if s.startswith("["):
        host, _, rest = s.partition("]")
        host = host + "]"
        port = rest[1:] if rest.startswith(":") else ""
    elif ":" in s:
        host, _, port = s.rpartition(":")
        if not port.isdigit():
            host, port = s, ""
    else:
        host, port = s, ""
    if not port:
        if default_port:
            port = str(default_port)
        elif scheme == "https":
            port = "443"
        elif scheme == "http":
            port = "80"
        else:
            port = "443"
    p_int = int(port) if str(port).isdigit() else 443
    if not scheme:
        if p_int in (443, 8443, 9443):
            scheme = "https"
        elif p_int in (80, 8080, 8000, 8888):
            scheme = "http"
        elif p_int in NON_HTTP_PORTS:
            scheme = NON_HTTP_PORTS[p_int]
        elif assume_http:
            scheme = "http"
        else:
            scheme = "tcp"
    return host, p_int, scheme


def _format_entry_url(scheme, host, port):
    if scheme in ("http", "https"):
        return f"{scheme}://{host}/" if (scheme, port) in (("https", 443), ("http", 80)) else f"{scheme}://{host}:{port}/"
    return ""


def export_targets_csv(data, output_csv):
    """从搜集成果中聚合生成标准实战目标流转表 (targets.csv)

    聚合 systems / urls / domains / ports / fingerprints / ips，
    提取 (host, port) 原子实体，计算实战优先级与指纹聚合，
    输出 13 列标准字段，UTF-8-SIG 编码。
    兼容原始 JSON (英文 key) 与映射后 JSON (中文 sheet 名)。
    返回导出的行列表（dict 数组）。
    """
    targets = {}

    # 1. 系统资产 (systems / 系统资产)
    systems_data = data.get("systems") or data.get("系统资产") or []
    for s in systems_data:
        hp = s.get("host_port") or s.get("访问地址") or ""
        host, port, scheme = _parse_host_port_scheme(hp)
        if not host:
            continue
        key = (host.lower(), port)
        stack_parts = []
        stack_val = s.get("stack") or s.get("技术栈") or s.get("Web框架") or ""
        server_val = s.get("server") or s.get("Server") or s.get("Web容器") or ""
        if stack_val:
            stack_parts.append(str(stack_val).strip())
        if server_val and str(server_val) not in str(stack_val):
            stack_parts.append(str(server_val).strip())
        combined_stack = " / ".join(filter(None, stack_parts))

        title = s.get("title") or s.get("标题") or s.get("网页标题") or s.get("name") or s.get("系统名") or s.get("系统名称") or ""
        src = s.get("src_sheet") or s.get("来源sheet") or s.get("来源表") or "系统资产"
        group = s.get("group") or s.get("同皮组") or s.get("同皮分组") or ""
        is_core = any(k in (str(title) + " " + host).lower() for k in CORE_KEYWORDS)

        targets[key] = {
            "host": host,
            "port": port,
            "scheme": scheme,
            "url": _format_entry_url(scheme, host, port),
            "ip": s.get("ip") or s.get("IP") or s.get("解析IP") or "",
            "domain": _root_domain(host),
            "service": scheme,
            "title": title,
            "stack": combined_stack,
            "accessible": "公网可达",
            "priority": "P0-核心业务" if is_core else "P1-常规系统",
            "source": src,
            "cluster_group": group,
        }

    # 2. URL资产 (urls / URL资产)
    urls_data = data.get("urls") or data.get("URL资产") or []
    for u in urls_data:
        raw_url = u.get("url") or u.get("URL") or u.get("网页URL") or ""
        host, port, scheme = _parse_host_port_scheme(raw_url)
        if not host:
            continue
        key = (host.lower(), port)
        acc = (u.get("accessible") or u.get("可访问性") or "").strip() or "公网可达"
        src = u.get("source") or u.get("来源") or u.get("信息来源") or "URL资产"
        ip = u.get("ip") or u.get("IP") or u.get("解析IP") or ""
        note = u.get("note") or u.get("备注") or u.get("系统名") or u.get("系统名称") or ""
        is_core = any(k in (str(note) + " " + host).lower() for k in CORE_KEYWORDS)

        if key not in targets:
            targets[key] = {
                "host": host,
                "port": port,
                "scheme": scheme,
                "url": _format_entry_url(scheme, host, port),
                "ip": ip,
                "domain": _root_domain(host),
                "service": scheme,
                "title": note,
                "stack": "",
                "accessible": acc,
                "priority": "P0-核心业务" if is_core else "P1-常规系统",
                "source": src,
                "cluster_group": "",
            }
        else:
            t = targets[key]
            if ip and not t["ip"]:
                t["ip"] = ip
            if acc:
                t["accessible"] = acc
            if src and src not in t["source"]:
                t["source"] += f"; {src}"
            if not t["title"] and note:
                t["title"] = note
            if is_core and t["priority"] != "P0-核心业务":
                t["priority"] = "P0-核心业务"

    # 3. 域名资产 (domains / 域名资产)
    domains_data = data.get("domains") or data.get("域名资产") or []
    for d in domains_data:
        sub = d.get("sub") or d.get("子域名") or d.get("root") or d.get("根域名") or ""
        p_val = d.get("port") or d.get("端口") or 443
        host, port, scheme = _parse_host_port_scheme(sub, default_port=p_val)
        if not host:
            continue
        key = (host.lower(), port)
        ip = d.get("ip") or d.get("IP") or d.get("解析IP") or ""
        root = d.get("root") or d.get("根域名") or _root_domain(host)
        src = d.get("source") or d.get("来源") or d.get("信息来源") or "域名资产"
        note = d.get("note") or d.get("备注") or ""
        is_core = any(k in (str(note) + " " + host).lower() for k in CORE_KEYWORDS)

        if key not in targets:
            targets[key] = {
                "host": host,
                "port": port,
                "scheme": scheme,
                "url": _format_entry_url(scheme, host, port),
                "ip": ip,
                "domain": root,
                "service": scheme,
                "title": note,
                "stack": "",
                "accessible": "公网可达",
                "priority": "P0-核心业务" if is_core else "P1-常规系统",
                "source": src,
                "cluster_group": "",
            }
        else:
            t = targets[key]
            if ip and not t["ip"]:
                t["ip"] = ip
            if root and not t["domain"]:
                t["domain"] = root
            if src and src not in t["source"]:
                t["source"] += f"; {src}"
            if not t["title"] and note:
                t["title"] = note
            if is_core and t["priority"] != "P0-核心业务":
                t["priority"] = "P0-核心业务"

    # 4. 端口服务 (ports / 端口服务)
    ports_data = data.get("ports") or data.get("端口服务") or []
    for p in ports_data:
        raw_target = p.get("url") or p.get("URL") or p.get("目标资产") or p.get("ip") or p.get("IP") or p.get("解析IP") or ""
        p_val = p.get("port") or p.get("端口") or 80
        host, port, scheme = _parse_host_port_scheme(raw_target, default_port=p_val, assume_http=False)
        if not host:
            continue
        key = (host.lower(), port)
        svc = (p.get("service") or p.get("服务") or p.get("应用协议") or "").strip() or scheme
        if svc.lower() in NON_HTTP_PORTS.values() and not str(raw_target).lower().startswith(("http://", "https://")):
            scheme = svc.lower()
        src = p.get("source") or p.get("来源") or p.get("信息来源") or "端口服务"
        ip = p.get("ip") or p.get("IP") or p.get("解析IP") or ""
        ver = p.get("version") or p.get("版本") or p.get("产品版本") or ""

        if key not in targets:
            targets[key] = {
                "host": host,
                "port": port,
                "scheme": scheme,
                "url": _format_entry_url(scheme, host, port),
                "ip": ip,
                "domain": _root_domain(host),
                "service": svc,
                "title": "",
                "stack": ver,
                "accessible": "公网可达",
                "priority": "P1-常规系统",
                "source": src,
                "cluster_group": "",
            }
        else:
            t = targets[key]
            if ip and not t["ip"]:
                t["ip"] = ip
            if svc and t["service"] in ("http", "https", "tcp"):
                t["service"] = svc
            if ver and ver not in t["stack"]:
                t["stack"] = (t["stack"] + " / " + ver).strip(" /")
            if src and src not in t["source"]:
                t["source"] += f"; {src}"

    # 5. 指纹反哺 (fingerprints / 指纹识别)
    fps_data = data.get("fingerprints") or data.get("指纹识别") or []
    for fp in fps_data:
        t_raw = fp.get("target") or fp.get("URL") or fp.get("目标资产") or fp.get("ip") or fp.get("IP") or fp.get("解析IP") or ""
        host, port, _ = _parse_host_port_scheme(t_raw)
        has_explicit_port = "://" in str(t_raw) or re.search(r":\d+$", str(t_raw).strip())
        fp_sys = fp.get("system") or fp.get("系统") or fp.get("组件名称") or ""
        fp_ver = fp.get("fingerprint") or fp.get("指纹识别") or fp.get("组件版本") or ""
        fp_str = f"{fp_sys} {fp_ver}".strip()
        if not fp_str:
            continue
        match_keys = [(host.lower(), port)] if has_explicit_port else [
            k for k in targets if k[0] == host.lower()
        ]
        for key in match_keys:
            if key in targets and fp_str not in targets[key]["stack"]:
                targets[key]["stack"] = (targets[key]["stack"] + " / " + fp_str).strip(" /")

    # 6. IP 反向补齐 (ips / IP资产)
    ips_data = data.get("ips") or data.get("IP资产") or []
    for item in ips_data:
        ip_val = item.get("ip") or item.get("IP") or item.get("IP地址") or ""
        dom_val = item.get("domain") or item.get("关联域名") or item.get("绑定域名") or ""
        if ip_val and dom_val:
            dom_set = {x.strip().lower() for x in re.split(r"[,;，；\s]+", str(dom_val)) if x.strip()}
            for (h, p), t in targets.items():
                if h in dom_set and not t["ip"]:
                    t["ip"] = ip_val

    # 7. 可达性与边缘判断
    for (h, p), t in targets.items():
        if t["accessible"] in ("公网不可达", "需授权内网"):
            t["priority"] = "P2-边缘资产"

    # 8. 泛解析与同皮模板聚类抑制 (P3-同皮已覆盖)
    clusters = {}
    for (h, p), t in targets.items():
        if t["ip"] and t["title"] and t["accessible"] == "公网可达":
            c_key = (t["ip"], t["title"].strip())
            clusters.setdefault(c_key, []).append((h, p))

    for c_key, members in clusters.items():
        if len(members) >= 3:
            members_sorted = sorted(members, key=lambda x: (len(x[0]), x[0]))
            for duplicate_key in members_sorted[1:]:
                if targets[duplicate_key]["priority"] != "P0-核心业务":
                    targets[duplicate_key]["priority"] = "P3-同皮已覆盖"

    # 9. 排序输出 (P0 核心业务优先，其次域名与端口)
    priority_order = {"P0-核心业务": 0, "P1-常规系统": 1, "P2-边缘资产": 2, "P3-同皮已覆盖": 3}
    sorted_targets = sorted(
        targets.values(),
        key=lambda x: (
            priority_order.get(x["priority"], 9),
            x["domain"],
            x["host"],
            x["port"]
        )
    )

    rows = []
    for t in sorted_targets:
        target_id = make_target_id(t["host"], t["port"])
        rows.append({
            "target_id": target_id,
            "host": t["host"],
            "port": t["port"],
            "scheme": t["scheme"],
            "url": t["url"],
            "ip": t["ip"],
            "domain": t["domain"],
            "service": t["service"],
            "title": t["title"],
            "stack": t["stack"],
            "accessible": t["accessible"],
            "priority": t["priority"],
            "source": t["source"],
        })

    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)
    with open(output_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TARGETS_CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    return rows


def main():
    ap = argparse.ArgumentParser(description="原始结果 JSON → 标准映射 JSON 与标准目标流转表")
    ap.add_argument("--input", required=True, help="原始结果 JSON（英文顶层 key）")
    ap.add_argument("--output", required=True, help="输出的 mapped JSON（中文 sheet 名）")
    ap.add_argument("--schema", default=None, help="table-structure.json 路径（缺省取包内 references/）")
    ap.add_argument("--no-validate", action="store_true", help="跳过 schema 一致性校验（不建议）")
    ap.add_argument("--export-csv", default=None, help="同时导出标准实战目标流转表 targets.csv 路径")
    args = ap.parse_args()

    schema = load_schema(args.schema)
    with open(args.input, encoding="utf-8") as f:
        raw = json.load(f)
    mapped = convert(raw, schema, validate=not args.no_validate)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(mapped, f, ensure_ascii=False, indent=2)

    c = counts(mapped)
    print(f"[+] mapped 已生成: {args.output}")
    print(f"[+] 各表条数: {c}")
    print(f"[+] 合计: {sum(c.values())} 条（不含概览）")

    if args.export_csv:
        csv_rows = export_targets_csv(raw, args.export_csv)
        print(f"[+] targets.csv 已导出: {args.export_csv}（共 {len(csv_rows)} 条实战目标）")


if __name__ == "__main__":
    main()
