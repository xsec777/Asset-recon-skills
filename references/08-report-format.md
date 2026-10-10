# 阶段 7：报告格式（MD 摘要报告 + 11 sheet 表格文件）

> 🔴 铁律：**xlsx 由 `scripts/gen_ledger_v2.py`（schema 驱动）渲染**，其上游是 `scripts/convert_to_std_v2.py`（标准化）；
> `scripts/infogather_report.py` 只是编排器（convert → gen_ledger_v2 → xlsx + MD 摘要）。
> 表格结构严格遵循 `references/table-structure.json`（SRC 综合资产台账模板），**渲染脚本不硬编码任何列名**。
> 字段名**大小写敏感、必须严格匹配**，多余字段被静默忽略，缺失字段写空。
> ⚠️ 本包只做信息搜集，**不含任何漏洞验证 / 利用字段**。

最终交付两份文件（同名、同目录，`report.xlsx` + `report.md`）：
1. **表格文件 `report.xlsx`**：10 个 Sheet 的资产台账。
2. **MD 摘要报告 `report.md`**：简洁直观，说明用了哪些工具、统计资产数量与类型、引用表格文件。

---

## 一、MD 摘要报告内容（脚本自动生成）

`infogather_report.py` 在生成 xlsx 的同时写出同名 `.md`，结构固定：

```markdown
# 资产侦察报告：<目标名>
> 生成时间：<datetime>　|　表格文件：`report.xlsx`

## 一、使用的工具
- Hunter鹰图（API）
- crt.sh
- naabu / nmap
  …（来自 --tools / meta.tools；缺省按非空 sheet 推断）

## 二、资产搜集统计
| 资产类型 | 数量 |
|---|---|
| 股权结构 | 0 |
| 域名资产 | 403 |
| IP资产 | 179 |
| URL资产 | 401 |
| 系统资产 | 0 |
| 应用资产 | `apps` | `type,name,app_id,unit,domains,channel,source,note`（中文名：类型/名称/标识/归属单位/关联域名-接口/分发渠道/来源/备注） | 非 web 资产：小程序/APP/公众号/服务号/企业微信/快应用/H5；后端/接口域名回流 域名资产 与 种子队列 |
| 指纹识别 | 0 |
| 端口服务 | 0 |
| 种子队列 | 401 |
| 社工线索 | 0 |
| **合计** | 1384 |

## 三、表格文件
完整资产清单见表格文件 `report.xlsx`（结构遵循 references/table-structure.json），含 10 个 Sheet：
- 概览 / 股权结构 / 域名资产 / IP资产 / URL资产 / 系统资产 / 指纹识别 / 端口服务 / 种子队列 / 社工线索

## 四、待深入
- ⭐⭐⭐ 测试目标系统弱口令
  …（仅当 JSON 含 todos 时生成）
```

> `todos`（下一步建议）**只进 MD 报告**，不进资产台账表格——它是行动项，不是资产条目。

---

## 二、表格文件（xlsx）字段映射

表格 10 个 Sheet 与 `table-structure.json` 的 `sheets` 一一对应。下表为 JSON → xlsx 的字段映射。

| sheet | JSON key | 字段（顺序任意，名必须一致） | 说明 |
|---|---|---|---|
| 概览 | _(自动)_ | 生成时间 / 工具 / 各 sheet 条数 | key-value 双列，脚本自动汇总 |
| 股权结构 | `equity` | `level, company, share, capital, person, date, insured, website, icp, emails, address, source` | 层级树：`level`=母公司/├─子公司/│ └─孙公司 |
| 域名资产 | `domains` | `root, sub, unit, ip, source, note, port` | 根域名/子域名/所属单位/IP/来源/备注/端口（默认 443，用于按 host:port 与 URL资产 合并） |
| IP资产 | `ips` | `ip, domain, location, isp, type, source` | IP/关联域名/地理位置/运营商/类型/来源 |
| URL资产 | `urls` | `url, status, system_id, accessible, ip, source, note` | URL/响应状态(旧键 `system` 兼容)/系统ID/可访问性/IP/来源/备注 |
| 系统资产 | `systems` | `system_id, group, name, host_port, members, title, server, stack, login, unit, evidence, src_sheet, src_row` | 同皮聚类：系统ID/同皮组/系统名/host:port/成员数/标题/Server/技术栈/登录页/归属单位/聚类依据/来源 |
| 指纹识别 | `fingerprints` | `target, ip, type, system, fingerprint, favicon_hash, note` | 认指纹：目标URL/IP/类型(组件·CMS·框架·OS)/系统/指纹详情/favicon哈希/备注 |
| 端口服务 | `ports` | `url, ip, port, protocol, service, version, state, source` | 扫端口摸服务：URL/IP/端口/协议/服务/版本/状态/来源 |
| 种子队列 | `queue` | `host_port, system_id, group, src_sheet, src_row, accessible, state, reject_reason, found, last_op` | 四态台账：host:port/系统ID/同皮组/来源sheet/来源行号/可访问性/终态/判废原因/已出漏洞数/最后操作时间 |
| 社工线索 | `social` | `dim, type, name, role, related, source` | 查人查组织：维度(人/组织)/类型/名称/角色/关联/来源 |

> `accessible`（URL资产）、`protocol`/`state`（端口服务）取值受限，候选集合见 `table-structure.json` 的 `enumerations`。

## JSON 示例

```json
{
  "meta": {"tools": ["Hunter鹰图", "crt.sh", "naabu", "nmap -sV"]},
  "equity": [
    {"level": "母公司", "company": "示例（中国）有限公司", "share": "—", "capital": "1.281亿USD",
     "person": "张三", "date": "1999-06-01", "insured": "10人", "website": "target.org",
     "icp": "", "emails": "admin@example.com", "address": "上海徐汇区...", "source": "爱企查"}
  ],
  "domains": [{"root": "example.com", "sub": "admin.example.com", "unit": "目标公司", "ip": "1.2.3.4", "source": "Hunter鹰图", "note": "官网", "port": 443}],
  "ips": [{"ip": "1.2.3.4", "domain": "example.com", "location": "北京", "isp": "电信", "type": "Hunter发现", "source": "Hunter鹰图"}],
  "urls": [{"url": "https://admin.example.com", "status": "200 OK", "system_id": "S-001", "accessible": "公网可达", "ip": "1.2.3.4", "source": "DNS爆破", "note": "⭐可深入"}],
  "fingerprints": [{"target": "admin.example.com", "ip": "1.2.3.4", "type": "CMS", "system": "WordPress", "fingerprint": "6.2", "favicon_hash": "a3f5c1d2", "note": "<meta generator>", "source": "httpx"}],
  "ports": [{"url": "https://admin.example.com", "ip": "1.2.3.4", "port": 443, "protocol": "tcp", "service": "https", "version": "", "state": "open", "source": "nmap -sV"}],
  "systems": [{"system_id": "S-001", "group": "G-01", "name": "后台管理", "host_port": "admin.example.com:443", "members": 3, "title": "管理后台", "server": "nginx", "stack": "Vue + SpringBoot", "login": "表单", "unit": "目标公司", "evidence": "title+Server", "src_sheet": "URL资产", "src_row": 2}],
  "queue": [{"host_port": "admin.example.com:443", "system_id": "S-001", "group": "G-01", "src_sheet": "URL资产", "src_row": 2, "accessible": "公网可达", "state": "待办", "reject_reason": "", "found": 0, "last_op": ""}],
  "social": [{"dim": "组织", "type": "子公司", "name": "示例供应链", "role": "", "related": "示例中国", "source": "爱企查"}],
  "todos": [{"priority": "⭐⭐⭐", "action": "对发现的资产做资产展开与指纹聚类归组（台账全量保留，一条不删）"}]
}
```

## 调用方式

```bash
# 【推荐】一步出两份文件（编排：convert → gen_ledger_v2 → xlsx + md）
python scripts/infogather_report.py --target "目标名" --input data.json --output report.xlsx

# 显式标注工具清单（否则按非空 sheet 推断）
python scripts/infogather_report.py --target "目标名" --input data.json --output report.xlsx \
    --tools "Hunter鹰图,crt.sh,naabu,nmap"

# 分步调用（调试 / 复用中间产物）
python scripts/convert_to_std_v2.py --input data.json --output mapped.json     # 原始 → mapped（含派生队列）
python scripts/gen_ledger_v2.py --schema references/table-structure.json \
    --input mapped.json --output report.xlsx --target "目标名"                  # mapped → xlsx

# Quake 多个细分查询合并去重后导出
python scripts/quake_export.py --merge domain_raw.json cert_raw.json --target "目标名" --output report.xlsx

# Quake 原始记录质检（body 搜索可信度判断）
python scripts/infogather_quake.py check quake_records.json "目标名"
```

## 写入铁律

1. 明细 sheet 的 JSON key 必须是 `equity/domains/ips/urls/apps/systems/fingerprints/ports/queue/social`，不能自定义（`systems`/`queue` 可省略，脚本会自行派生 `queue`）。
2. `equity` 的 `level` 用层级树标识（母公司/├─子公司/│ └─孙公司），脚本原样写入。
3. 字段名必须与上表完全一致（如 `unit` 不是 `belong_to`，`system` 不是 `name`；`fingerprints` 用 `fingerprint` 不是 `evidence`）。
4. 多余字段静默忽略；缺失字段不报错（写空）。
5. `todos` 只进 MD 报告『待深入』，不进表格——保持资产台账口径纯净。
6. 本包**不产出、也不识别任何漏洞字段**（无 `vulns` /「漏洞验证」sheet）；这是信息搜集包，漏洞相关工作属下游渗透阶段。
   `种子队列.已出漏洞数` 是**下游容器列**：asset-recon 恒写 0，由下游渗透阶段回填。
7. 数据量 >1000 条建议分多个 JSON 分别导入，避免 xlsx 打开缓慢。
8. 想改表格结构（增删 sheet / 字段），**只改 `references/table-structure.json` 一处**——`gen_ledger_v2.py` 完全由 schema 驱动，无需改动。
   若新增/改名了**英文字段**，再同步 `convert_to_std_v2.py` 的 `SHEET_ALIASES`；该脚本启动即校验映射表与 schema 逐字一致，漂移会直接报错拦截。
9. `种子队列` 未显式提供 `queue` 时由脚本派生（urls + domains → host:port 去重；不可达即 `判废`+原因）；
   想保留空白队列就显式传 `"queue": []`。`系统资产` 不会被派生——同皮聚类需实测指纹，请自行写入或留空壳。

## 依赖
- `infogather_report.py` / `convert_to_std_v2.py` / `gen_ledger_v2.py` / `quake_export.py`：`pip install openpyxl`
- `infogather_quake.py` / `infogather_dns.ps1`：纯标准库，无额外依赖
