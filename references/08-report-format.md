# 阶段 7：交付规范（MD 摘要报告 + 11 sheet 全景台账 + 标准实战目标流转表 targets.csv）

> 🔴 铁律：**xlsx 由 `scripts/gen_ledger_v2.py`（schema 驱动）渲染**，其上游是 `scripts/convert_to_std_v2.py`（标准化与流转表生成）；
> `scripts/infogather_report.py` 是统一编排器（convert → gen_ledger_v2 → xlsx + targets.csv + MD 摘要）。
> 表格结构严格遵循 `references/table-structure.json`（SRC 综合资产台账模板），**渲染脚本不硬编码任何列名**。
> 字段名**大小写敏感、必须严格匹配**，多余字段被静默忽略，缺失字段写空。
> ⚠️ 本包只做信息搜集，**不含任何漏洞验证 / 利用字段**。

最终交付标准化产物三件套（同名、同目录，`report.xlsx` + `report.targets.csv` + `report.md`）：
1. **全景资产台账 `report.xlsx`**：11 个 Sheet 的全景测绘台账（schema 驱动，供人工全面审阅、综合汇报与离线归档）。
2. **标准实战目标流转表 `report.targets.csv`**：原子级、零依赖、扁平化的机器可读 CSV 清单（13 列标准字段，面向下游任务调度、自动化流水线与安全审计直接消费）。
3. **执行摘要报告 `report.md`**：轻量级 Markdown 执行摘要（包含工具清单、资产分类统计、目标流转概况及待深入行动项）。

---

## 一、MD 摘要报告内容（脚本自动生成）

`infogather_report.py` 在生成 xlsx 的同时写出同名 `.targets.csv` 与 `.md`，结构固定：

```markdown
# 资产侦察报告：<目标名>
> 生成时间：<datetime>　|　全景台账：`report.xlsx`　|　目标流转表：`report.targets.csv`

## 一、使用的工具
- Hunter鹰图（API）
- crt.sh
- tscanplus ip_scan / nmap
  …（来自 --tools / meta.tools；缺省按非空 sheet 推断）

## 二、资产搜集统计
| 资产类型 | 数量 |
|---|---|
| 股权结构 | 0 |
| 域名资产 | 403 |
| IP资产 | 179 |
| URL资产 | 401 |
| 系统资产 | 0 |
| 应用资产 | 0 |
| 指纹识别 | 0 |
| 端口服务 | 0 |
| 种子队列 | 401 |
| 社工线索 | 0 |
| **合计** | 1384 |

## 三、交付产物说明
本项目提供标准实战交付三件套：
1. **全景资产台账 (`report.xlsx`)**：遵循 table-structure.json 架构，含 11 个标准 Sheet...
2. **标准实战目标流转表 (`report.targets.csv`)**：原子级 13 列 CSV，面向自动化流水线与下游任务调度...
3. **执行摘要报告 (`report.md`)**：轻量级执行综述、资产宏观分布与待深入建议。

## 四、实战目标流转概况
- **总原子目标数**：380 个独立系统 (`sys_<host>_<port>`)
- **P0 核心业务**：42 个（包含管理后台、SSO、API、网关等高价值系统，优先调度）
- **P1 常规系统**：280 个（公网可达的独立业务系统）
- **P2 边缘资产**：18 个（内网隔离或当前不可达系统）
- **P3 同皮已覆盖**：40 个（泛解析/模板集群站点，已由主系统覆盖，避免下游重复测试）

## 五、待深入
- ⭐⭐⭐ 核验目标系统的指纹、认证入口与暴露面
  …（仅当 JSON 含 todos 时生成）
```

> `todos`（下一步建议）**只进 MD 报告**，不进资产台账表格——它是行动项，不是资产条目。

---

## 二、表格文件（xlsx）字段映射

表格 11 个 Sheet 与 `table-structure.json` 的 `sheets` 一一对应。下表为 JSON → xlsx 的字段映射。

| sheet | JSON key | 字段（顺序任意，名必须一致） | 说明 |
|---|---|---|---|
| 概览 | _(自动)_ | 生成时间 / 工具 / 各 sheet 条数 | key-value 双列，脚本自动汇总 |
| 股权结构 | `equity` | `level, company, share, capital, person, date, insured, website, icp, emails, address, source` | 层级树：`level`=母公司/├─子公司/│ └─孙公司 |
| 域名资产 | `domains` | `root, sub, unit, ip, source, note, port` | 根域名/子域名/所属单位/IP/来源/备注/端口（默认 443，用于按 host:port 与 URL资产 合并） |
| IP资产 | `ips` | `ip, domain, location, isp, type, source` | IP/关联域名/地理位置/运营商/类型/来源 |
| URL资产 | `urls` | `url, status, system_id, accessible, ip, source, note` | URL/响应状态(旧键 `system` 兼容)/系统ID/可访问性/IP/来源/备注 |
| 系统资产 | `systems` | `system_id, group, name, host_port, members, title, server, stack, login, unit, evidence, src_sheet, src_row` | 同皮聚类：系统ID/同皮组/系统名/host:port/成员数/标题/Server/技术栈/登录页/归属单位/聚类依据/来源 |
| 应用资产 | `apps` | `type, name, app_id, unit, domains, channel, source, note` | 非 web 资产：类型/名称/标识/归属单位/关联域名-接口/分发渠道/来源/备注 |
| 指纹识别 | `fingerprints` | `target, ip, type, system, fingerprint, favicon_hash, note` | 认指纹：目标URL/IP/类型(组件·CMS·框架·OS)/系统/指纹详情/favicon哈希/备注 |
| 端口服务 | `ports` | `url, ip, port, protocol, service, version, state, source` | 扫端口摸服务：URL/IP/端口/协议/服务/版本/状态/来源 |
| 种子队列 | `queue` | `host_port, system_id, group, src_sheet, src_row, accessible, state, reject_reason, found, last_op` | 五态台账：host:port/系统ID/同皮组/来源sheet/来源行号/可访问性/终态/判废原因/已出漏洞数/最后操作时间 |
| 社工线索 | `social` | `dim, type, name, role, related, source` | 查人查组织：维度(人/组织)/类型/名称/角色/关联/来源 |

> `accessible`（URL资产）、`protocol`/`state`（端口服务）取值受限，候选集合见 `table-structure.json` 的 `enumerations`。

---

## 三、标准实战目标流转表 (targets.csv) 规范

`report.targets.csv` 是信息搜集阶段向下游任务调度、自动化流水线与安全审计系统交接的**法定原子清单**。

### 1. 设计原则
- **扁平化与零依赖**：单层 CSV 格式，无需解析复杂的 multi-sheet Excel 文件，标准库或 CLI 工具（`awk`, `cut`, `xargs`, `csv.DictReader`）均可秒级解析。
- **单系统物理对齐**：一行对应一个独立的原子系统沙箱（`host:port`），天然对应单系统独立审计边界。
- **编码通用**：采用 `utf-8-sig`（带 BOM）存储，Windows Excel 双击打开保证无乱码，Linux / macOS 脚本正常读取。

### 2. 标准 13 列定义

| 序号 | 字段名 | 类型 | 示例 | 业务说明 |
|:---:|---|---|---|---|
| 1 | `target_id` | String | `sys_crm_target_com_443` | 系统唯一标识，命名规则 `sys_<HOST>_<PORT>`，点号及特殊字符全转为下划线，全小写 |
| 2 | `host` | String | `crm.target.com` | 主机名、子域名或独立 IP |
| 3 | `port` | Integer | `443` | 开放服务端口 |
| 4 | `scheme` | String | `https` | 访问协议（https / http） |
| 5 | `url` | String | `https://crm.target.com/` | 规范化入口根 URL（标准末尾带斜杠，非标端口带 `:port`） |
| 6 | `ip` | String | `1.2.3.4` | 解析出的实际公网 IP（由多源数据交叉反哺填充） |
| 7 | `domain` | String | `target.com` | 根域名（支持 `.com.cn`, `.gov.cn` 等多级顶级域识别） |
| 8 | `service` | String | `https` | 应用层服务协议（https / http / ssh 等） |
| 9 | `title` | String | `CRM 客户关系管理后台` | 网页标题或系统名称，供认知与快速归类 |
| 10 | `stack` | String | `Spring Boot / nginx` | 综合技术栈与组件指纹，多源自动去重拼接 |
| 11 | `accessible` | String | `公网可达` | 可访问性：`公网可达` / `需授权内网` / `公网不可达` |
| 12 | `priority` | String | `P0-核心业务` | 实战优先级（见下方研判机制） |
| 13 | `source` | String | `Hunter鹰图; OneForAll` | 溯源链：记录本目标是由哪些阶段与工具发现 |

### 3. 优先级研判与集群折叠机制

1. **P0-核心业务（高价值优先级）**：
   - 规则：当 `title`、`host`、`note` 或 `name` 中包含关键业务特征（如 `管理`、`admin`、`crm`、`oa`、`sso`、`portal`、`vpn`、`api`、`登录`、`auth`、`平台`、`后台`、`中心`、`user`、`login`、`gateway`、`认证`、`控制台` 等）时，判定为 P0。
   - 调度策略：排序最前，下游优先调度闭环。
2. **P1-常规系统**：
   - 规则：公网可达且非边缘资产的独立业务系统。
3. **P2-边缘资产**：
   - 规则：`accessible` 明确为 `公网不可达` 或 `需授权内网`。
4. **P3-同皮已覆盖（泛解析与模板抑制）**：
   - 规则：当检测到大规模泛解析或统一模板建站集群（相同的 `IP` + `Title` 出现 3 个及以上）时，保留最短 host 的主系统作为 `P1`（或 `P0`），其余冗余节点自动收敛为 `P3-同皮已覆盖`。
   - 价值：彻底消除泛解析与冗余镜像导致的下游测试爆炸与资源损耗。

### 4. 下游消费示例

- **Bash 管道快速切片**：
  ```bash
  # 提取所有 P0 核心业务的入口 URL
  awk -F',' '$12 ~ "P0" {print $5}' report.targets.csv
  
  # 提取所有非 P3 的有效 target_id
  awk -F',' '$12 !~ "P3" {print $1}' report.targets.csv | tail -n +2
  ```
- **Python / 自动化流水线快速消费**：
  ```python
  import csv

  with open("report.targets.csv", "r", encoding="utf-8-sig") as f:
      reader = csv.DictReader(f)
      for row in reader:
          if row["priority"] == "P3-同皮已覆盖":
              continue  # 跳过同皮冗余
          print(f"调度系统: {row['target_id']} -> {row['url']}")
  ```

## JSON 示例

```json
{
  "meta": {"tools": ["Hunter鹰图", "crt.sh", "tscanplus-ip_scan", "nmap -sV"]},
  "equity": [
    {"level": "母公司", "company": "示例集团（中国）投资有限公司", "share": "—", "capital": "1.281亿USD",
     "person": "张某", "date": "1999-06-01", "insured": "10人", "website": "example.com",
     "icp": "", "emails": "contact@example.com", "address": "上海徐汇区...", "source": "爱企查"}
  ],
  "domains": [{"root": "example.com", "sub": "admin.example.com", "unit": "目标公司", "ip": "1.2.3.4", "source": "Hunter鹰图", "note": "官网", "port": 443}],
  "ips": [{"ip": "1.2.3.4", "domain": "example.com", "location": "北京", "isp": "电信", "type": "Hunter发现", "source": "Hunter鹰图"}],
  "urls": [{"url": "https://admin.example.com", "status": "200 OK", "system_id": "S-001", "accessible": "公网可达", "ip": "1.2.3.4", "source": "DNS爆破", "note": "⭐可深入"}],
  "fingerprints": [{"target": "admin.example.com", "ip": "1.2.3.4", "type": "CMS", "system": "WordPress", "fingerprint": "6.2", "favicon_hash": "a3f5c1d2", "note": "<meta generator>", "note": "来源: whatweb"}],
  "ports": [{"url": "https://admin.example.com", "ip": "1.2.3.4", "port": 443, "protocol": "tcp", "service": "https", "version": "", "state": "open", "source": "nmap -sV"}],
  "systems": [{"system_id": "S-001", "group": "G-01", "name": "后台管理", "host_port": "admin.example.com:443", "members": 3, "title": "管理后台", "server": "nginx", "stack": "Vue + SpringBoot", "login": "表单", "unit": "目标公司", "evidence": "title+Server", "src_sheet": "URL资产", "src_row": 2}],
  "queue": [{"host_port": "admin.example.com:443", "system_id": "S-001", "group": "G-01", "src_sheet": "URL资产", "src_row": 2, "accessible": "公网可达", "state": "待办", "reject_reason": "", "found": 0, "last_op": ""}],
  "social": [{"dim": "组织", "type": "子公司", "name": "示例供应链有限公司", "role": "", "related": "示例集团", "source": "爱企查"}],
  "todos": [{"priority": "⭐⭐⭐", "action": "对发现的资产做资产展开与指纹聚类归组（台账全量保留，一条不删）"}]
}
```

## 调用方式

```bash
# 【推荐】一键出三件套文件（编排：convert → gen_ledger_v2 → xlsx + targets.csv + md）
python scripts/infogather_report.py --target "目标名" --input data.json --output report.xlsx

# 显式标注工具清单（否则按非空 sheet 推断）
python scripts/infogather_report.py --target "目标名" --input data.json --output report.xlsx \
    --tools "Hunter鹰图,crt.sh,tscanplus-ip_scan,nmap"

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

1. 明细 sheet 的 JSON key 必须是 `equity/domains/ips/urls/apps/systems/fingerprints/ports/queue/social`，不能自定义（`systems`/`apps`/`queue` 可省略，脚本会自行派生 `queue`）。
2. `equity` 的 `level` 用层级树标识（母公司/├─子公司/│ └─孙公司），脚本原样写入。
3. 字段名必须与上表完全一致（如 `unit` 不是 `belong_to`，`system` 不是 `name`；`fingerprints` 用 `fingerprint` 不是 `evidence`）。
4. 多余字段静默忽略；缺失字段不报错（写空）。
5. `todos` 只进 MD 报告『待深入』，不进表格——保持资产台账口径纯净。
6. 本包**不产出、也不识别任何漏洞字段**（无 `vulns` /「漏洞验证」sheet）；这是信息搜集包，漏洞相关工作属下游渗透阶段。
   `种子队列.已出漏洞数` 是**下游容器列**：recon 恒写 0，由下游渗透阶段回填。
7. 数据量 >1000 条建议分多个 JSON 分别导入，避免 xlsx 打开缓慢。
8. 想改表格结构（增删 sheet / 字段），**只改 `references/table-structure.json` 一处**——`gen_ledger_v2.py` 完全由 schema 驱动，无需改动。
   若新增/改名了**英文字段**，再同步 `convert_to_std_v2.py` 的 `SHEET_ALIASES`；该脚本启动即校验映射表与 schema 逐字一致，漂移会直接报错拦截。
9. `种子队列` 未显式提供 `queue` 时由脚本派生（urls + domains → host:port 去重；不可达即 `判废`+原因）；
   想保留空白队列就显式传 `"queue": []`。`系统资产` 不会被派生——同皮聚类需实测指纹，请自行写入或留空壳。

## 依赖
- `infogather_report.py` / `convert_to_std_v2.py` / `gen_ledger_v2.py` / `quake_export.py`：依赖 Python `openpyxl` 库
- `infogather_quake.py` / `infogather_dns.ps1`：纯标准库，无额外依赖
