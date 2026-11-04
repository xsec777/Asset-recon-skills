---
name: recon
description: >-
  全量信息搜集与攻击面测绘总编排。覆盖被动测绘（FOFA/Quake/Hunter）、主动探测、股权穿透、供应链拓线、全资产类型盘点（Web/小程序/APP/公众号等）与结构化台账交付。不做漏洞验证与利用。
---

# 全量信息搜集与攻击面测绘（总编排）

## 0. 本 Skill 的定位

> ⚠️ **范围声明**：本 Skill **只做信息搜集（攻击面测绘）**，**不包含、也不执行任何漏洞验证或利用**。
> 漏洞验证 / 利用不在本包职责内——本包产出的是"有哪些资产"，
> 不是"这些资产有什么漏洞"。**JS 深度分析（转子女神）不在本包管线内**——
> 那是后续针对具体站点渗透时才做的动作，本包只交付到"资产清单 + 存活 + 指纹 + 端口 + 目录"为止；
> URLFinder / LinkFinder 作 URL/接口静态提取保留（见 `references/toolGuide.md` §2 E2 / E3）。

本 Skill 覆盖"公司名 / 组织名 / 主域名 → 攻击面决策"的**全量信息搜集**管线，覆盖以下能力：

- **找资产**：被动测绘（三平台 Quake/FOFA/Hunter、证书/图标/ICP/WhoIS/C段）+ 主动探测（子域爆破、三件套）+ 股权穿透 + 边缘资产六维关联。
- **认指纹**：技术栈 / 组件 / CMS / 框架 / 中间件 / 操作系统识别（whatweb、favicon hash、httpx、响应头）。
- **扫端口 / 摸服务**：全端口扫描 + 服务与版本探测（nmap -sV、tscanplus MCP `ip_scan`）。
- **查人 / 查组织**：工商股权（天眼查/爱企查/小蓝本）、人员/邮箱/组织关系核查。
- **供应链发散**：支撑单位、招标挖掘、同类站点、源码获取链。
- **资产展开 + 降噪闭环**：把种子铺成攻击面网络、404/403 判读、指纹去重、每次响应追问"还告诉我什么"。
- **报告交付**：多源结果汇聚为标准实战交付三件套（`report.xlsx` 11-Sheet 全景台账 + `report.targets.csv` 标准实战目标流转表 + `report.md` 执行摘要）。

本文件是总指挥：定义"按什么顺序打、每类能力用什么工具、拿到结果怎么展开、怎么落地成报告"，细节下沉到 `references/` 与 `platform-skills/`。

> 来源：本 Skill 由多套原始资料（一篇实战文章 + 资产展开方法论 + 自动化信息收集脚本集；2026-09-28 增量融入
> 神农Sec 攻防演练实战复盘的信息搜集部分）整合内联而成，可独立使用。取舍见 `references/01-distill-notes.md`。

## 1. 何时使用

- 用户给出**公司名 / 组织名 / 主域名**，要求做信息收集、攻击面测绘、暴露面盘点。
- 红队 / SRC / 攻防演练**前期侦察**：从目标名拓展出别人没发现的资产、建立信息不对称优势。
- 需要做**全量覆盖**：找资产 → 认指纹 → 扫端口 → 查人/组织 → 供应链。
- 需要把多源结果汇成一份结构化台账（最终交付：**MD 摘要报告 + 表格文件**）。

## 2. 总体工作流（全量管线）

```
阶段 0  输入与目标确认
  └─ 公司名/组织名/主域名；明确授权范围、输出路径、是否含主动扫描

阶段 1  找资产（被动优先，主动兜底）        → references/02, 03, 05, 07, 11, 12, 13 + platform-skills/
  ├─ 种子采集（三件套）：子域(被动+主动) / 核心端口 / 一级目录爆破
  ├─ 三平台测绘：FOFA（fofoapi 线主用，大批量）→ Quake（补证书与非 HTTP 面）→ Hunter（交叉 ICP）
  ├─ 非 web 全类型（🔴 见 §2.5）：ICP备案主体(域名/网站/APP/小程序) + 微信搜一搜 + 应用商店 + 云原生Bucket → 应用资产 sheet
  ├─ 边缘资产六维：ICP / 证书 / 图标hash / Body / WhoIS / C段 交叉关联
  └─ 股权穿透防膨胀（🔴 见 04）：爱企查/天眼查 → 递归深度≤3；持股≥51%进核心面，20-49%仅作参考锁定，<20%排除

阶段 2  认指纹                                → references/09-fingerprint.md
  └─ whatweb / httpx / favicon hash / 响应头 → 技术栈/组件/CMS/框架/OS

阶段 3  扫端口 / 摸服务（分级探测矩阵）         → references/10-port-service.md
  ├─ Tier 0 (CDN/高防)：严禁主动扫描，继承测绘 80/443
  ├─ Tier 1 (公网批量 IP>10)：精细化 Web + 高危管控端口快速探活（80/443/7001/8000-9000/6379/3306等）
  └─ Tier 2 (核心源站/自建IDC IP≤5)：tscanplus MCP `ip_scan` 全端口（或 nmap -p 1-65535） → nmap -sV 精细指纹识别（仅限授权内）

阶段 4  查人 / 查组织                         → references/04-equity-penetration.md + 爱企查/天眼查网页
  └─ 天眼查/爱企查/小蓝本 股权与人员；邮箱/泄露/组织关系核查

阶段 5  供应链发散                           → references/06-supply-chain.md
  └─ 支撑单位识别 → 招标挖掘 → 同类站点 → 源码获取链

阶段 6  资产展开 + CDN熔断防污染             → references/03-expansion-methodology.md
  ├─ CDN熔断铁律：CNAME/多地解析/Header 判定 CDN 节点，严禁对 CDN IP 开展 C段(/24) 扩展！
  ├─ 真实源站穿透：历史 DNS 回溯 / 证书 SAN 交叉 / 未套 CDN 边缘子域 / 邮件头反查
  ├─ 云原生存储桶：主流云 OSS/COS/OBS 正则匹配与公开状态码探测（200公开/403私有/404不存在）
  └─ 指纹聚类归组：只加视角、明细全量保留进台账

阶段 7  报告生成（MD 摘要 + 表格文件）       → references/08-report-format.md + scripts/
  └─ 三脚本链路：convert_to_std_v2.py(标准化/字段映射/派生队列) → gen_ledger_v2.py(schema 驱动渲染 11-sheet 表格)
     └─ infogather_report.py 编排上述两步并写简洁 MD 报告（工具清单 + 资产统计 + 表格文件引用）
```

**执行顺序要点**（来自一线实战）：
1. 免费工具先跑（Subfinder / DNSDumpster / crt.sh），零成本拿基础子域。
2. 三平台组合拳：FOFA 主用（fofoapi 线，先 title 过滤）→ Quake 补证书与非 HTTP 面 → Hunter 交叉验证（拿 ICP 主体）。
3. 测绘完必做股权穿透：只看到 IP 不知道归属 = 半截工作。
4. 被动拿到的资产 → 认指纹 → 对关键 IP/域名做端口服务探测 → 查人/组织收口。
5. 所有结果先整理为 Markdown 表格给用户确认，再生成 xlsx 落地。

## 2.5 🔴 全资产类型覆盖铁律（web 只是其中一类）

> **一个单位的资产 ≠ 只有网站。** 只收「域名 / IP / URL」= 漏掉同样可打、且最常被忽视的
> 一整类资产。**web / 小程序 / APP / 公众号 / 服务号 / 企业微信 / 开放接口 / 邮箱 / 云存储 /
> 证书 / IP-ASN / 其他——凡归属该单位，一律搜集入账。** 缺任一类 = 搜集不完整。

**资产类型全集（8 大类）**：
Web/HTTP · 微信生态（小程序·公众号·企业微信）· 移动 APP（Android/iOS/快应用）·
非微信小程序（支付宝/抖音/钉钉）· 开放接口与后端 · 邮箱与协作/云存储 · 证书/IP/ASN ·
其他（政务新媒体·自助终端…）。

**强制动作（任一缺失即视为不完整）**：
1. **ICP 备案主体反查（首选）**：以**单位全称 / 备案号**在工信部备案系统查 → 主体名下
   **域名 / 网站 / APP / 小程序** 四类一次拿全（政府 / 高校 / 企业最全官方口径）。
2. **微信生态**：微信搜一搜 / 搜狗微信搜单位名 → 小程序(appid)、公众号；看「关联小程序」
   与自定义菜单跳转域名；找企业微信入口。
3. **应用商店**：应用宝 / 华为 / 小米 / OPPO·vivo / 豌豆荚 / App Store 按**开发者**搜 → 该主体全部 APP。
4. **产品库**：企查查 / 爱企查「产品·APP」字段。
5. **邮箱 / 云存储**：`dig MX` → 邮件服务商；`单位名 + oss/obs/cos/s3/bucket` 关键词。

**落地口径**：
- 非 web 资产 → 台账 **「应用资产」sheet**（`类型 / 名称 / 标识 / 归属单位 / 关联域名·接口 / 分发渠道 / 来源 / 备注`）。
- 可访问的小程序后端 / H5 域名 → **同样进 种子队列**（与 web 公平参与后续）。
- **来源**列标注发现渠道（ICP备案主体 / 微信搜一搜 / 应用商店 / 产品库[企查查·爱企查] / 小程序聚合平台 / 人工补充）。
- **授权边界**：只搜集登记，**不得**以真实用户信息注册 / 登录 / 抓取用户数据。

> 方法细目（各类型怎么搜）+ 交付前自检清单见 `references/13-multitype-assets.md`。

## 3. 🔴 跨源精度铁律（最高优先级，违反即产出误报）

来自三平台实测，是整套流程里最容易被忽略、最值钱的判定规则：

**Quake 搜索精度分级**（A/B/C/D，详见 `references/07-mapping-platforms.md`）：
- **A 级 `domain:"xxx.com"`** → 🟢 可信，~0% 误报，唯一可靠 IP 来源。
- **B 级 `"精确短名"`** → 🟡 部分可信（仅中小企业特例）。
- **C 级 `"精确公司全名"`(聚合)** → 🟡 知有资产但 data[] 空，拿不到 IP。
- **D 级 `body:"关键词"` / 无引号搜索** → 🔴 不可信，大公司误报 70–99%，绝混入可信集。

**唯一可信来源只有两类**：`domain:xxx.com`（DNS 在目标手内）+ `"精确短名"` 且 data[] 有返回（仅部分公司）。
**body 搜索中小企业例外**：命中 IP ≤10 且标题全指向目标才可采信。

**FOFA / Hunter 同样适用**：大公司绝不用 `body` 搜拿资产；FOFA 先 `domain` 再 `title!="-"` 过滤再 `cert` 反查；Hunter 用 `domain=`/`cert=` 语法（注意：Web 界面的 `domain.suffix=` 不被原始 API 接受，脚本 `hunter_qianxin.py` 已按 `domain=` 实现）。

## 4. 🔴 通用执行铁律（Chrome MCP / 三平台共用）

```
1. 所有 Quake/FOFA/Hunter 调用，必须在已登录的浏览器页面中执行（API 方式除外）
2. 绝不用裸网络请求（不带 Cookie，返回空）；浏览器内取证用 `list_network_requests` / `get_network_request`
3. 绝不用硬编码 Authorization（每个会话 token 不同，写死必失败）
4. JS fetch 必须加 credentials: 'include'（继承浏览器登录态）
5. 先 `list_pages` 找已有标签页，避免重复打开
6. body 搜索大公司误报率 70-99%，仅限中小企业/特有产品名使用
7. FOFA 双线配额：**第三方 fofoapi 线主用**（`remain_api_query` 每日重置 + `remain_api_data` 总数据余量，
   开工先查 `info/my` 余量，扣费=返回条数，stats/host 聚合每次扣 1000）；日卡线 200 次/日省着用。
   两线共同纪律：先 title 过滤再搜、不 body 搜；第三方线⚠️不支持 `is_domain`（网段查询直接 `ip="x.x.x.0/24"`）。
8. Quake API 硬上限 100 条/次（size>100 返回空）；total>100 用"子域名细分"或"C段细分"拼凑全量
9. Hunter 500 积分/天，搜索不限次、导出消耗积分；API 有严格频控，请求需间隔（脚本已内置 1.2s）
```

## 5. 资产展开铁律（拿到种子后必做）

这是"信息收集"区别于"枚举"的关键：

- **三件套只是种子**：子域/端口/目录爆破产出的是点，真正值钱的暴露面在每个种子背后的网里。
- **二级业务目录"读不爆"**：现代前后端分离架构下，业务接口字典命中率趋零，立即切"读 JS"模式（提取 API 全表 / 鉴权白名单 / 多环境地址 / Source Map）。
  **范围边界**：JS 提取的执行动作不在本包管线（属渗透阶段，见第 0 节）——本包以"确认前后端分离架构、目录爆破到此为止并记种子"为界，读 JS 方法论仅作判层依据与交接说明。
- **指纹聚类归组（🔴 全量铁律）**：按 favicon hash / 标题 / 响应头 / 报错页把资产归组成"同皮系统"，
  便于人读与下游交接——**归组只是加视角，绝不允许删条目**。几千条资产归组成几十个真实系统后，
  原始明细一条不落全部进台账（域名/IP/URL 各 sheet 全量），归组结果另写 `系统资产` sheet。
  **"压缩"去重 = 丢攻击面 = 违反本铁律。**
- **边缘/影子资产最值钱**：证书 SAN、JS 残留、客户端硬编码、被动 DNS 历史交叉点是影子资产最密集处。
- **闭环习惯**：每次拿到响应问"它还告诉我什么没注意到的？"——404 谁返回、403 哪层拦、证书 SAN 列了什么。

## 6. 各维度工具与要点

> 本机已装工具的**路径 + 常用命令 + 关键坑**速查见 `references/12-local-tools.md`；完整决策表以
> `references/toolGuide.md` 为正本（14 工具全量手册，2026-10-01 移入本包）。

### 6.1 找资产
- 被动：Subfinder / OneForAll / crt.sh（证书子域，本机 `<TOOLS_ROOT>/crt.sh/crt.sh.exe`）/ DNSDumpster / 三平台（Quake/FOFA/Hunter）。**OneForAll 运行坑（必须用系统 python `python`、模块白名单、通配符塌缩）见 `references/12-local-tools.md` §1，漏一条就跑不通 / 跑不完。**
- 组织名起步（企业资产四源，`references/02` §0.1）：爱企查+风鸟双平台（风鸟可搜 APP 资产）→ ICP 备案系统
  （公司名→备案号+域名/网站/小程序/APP，备案号再反查搜索引擎导出域名）→
  无影多搜索引擎聚合导出 + 企业关联资产爬取走**无影 MCP**（无影=TscanPlus 体系，MCP/CLI 操作手册
  `<TOOLS_ROOT>\A-Resouces\skills\TscanPlus-skill`）→ 全部汇总去重成初始主域清单。
- 子域名合查（`references/02` §1.4）：OneForAll + 空间引擎两路并跑，合并去重后进后处理。
- IP 网段反哺（`references/02` §2.5）：零散 IP 用无影资产整理归并成网段 → FOFA
  `ip="x.x.x.0/24" && is_domain=true` 捞同段存活域名资产，回流子域清单。
- 搜索引擎 dork（`references/11-search-engine-dorks.md`）：报错站 `site:域名` 救活 + 按漏洞类型组织的倾向参数速查，零发包被动面。
- 主动：子域爆破（仅授权）、全端口扫描（阶段 3）、目录爆破（仅一级）。
- 边缘六维交叉：`references/05-edge-asset-six-dimensions.md`。
- 股权穿透：`references/04-equity-penetration.md`（爱企查优先于小蓝本，递归深度 3-4、持股≥51%）。

### 6.2 认指纹
- 无影 web 指纹识别（TscanPlus `url_scan`，操作手册 `<TOOLS_ROOT>\A-Resouces\skills\TscanPlus-skill`）：
  导入域名/IP 清单批量**探活+指纹检测**一步完成，存活与技术栈直接进台账。
- `whatweb -a 3 <url>` 组件/CMS/框架；`httpx -tech-detect`；favicon hash（MMH3）跨站同款比对。
- 响应头 `Server` / `X-Powered-By` / `Set-Cookie`；报错页特征；JS 依赖栈。
- 落到 `指纹识别` sheet（结构见 `references/table-structure.json`）：`target/ip/type/system/fingerprint/favicon_hash/note`。

### 6.3 扫端口 / 摸服务
- 全端口：tscanplus MCP `ip_scan`（`ports="1-65535"`）；本机 naabu 已删除，勿再调用；无 MCP 时退回 `nmap -p 1-65535 -sV`（慢）。
- 服务版本：`nmap -sV -Pn -T3 --top-ports 1000 <ip>`（仅授权范围；`-T3` 避免漏端口/被封）。
- 落到 `端口服务` sheet（结构见 `references/table-structure.json`）：`url/ip/port/protocol/service/version/state/source`。

### 6.4 查人 / 查组织
- 组织：爱企查 / 天眼查网页 / 小蓝本 → 股权树、子公司、ICP 主体（`tyc-mcp` 未在本机注册，不可用）。
- 人员：目标官网/招聘/备案邮箱；授权内的泄露核查；落到 `社工线索` sheet（结构见 `references/table-structure.json`）：`dim/type/name/role/related/source`。

### 6.5 供应链发散
- `references/06-supply-chain.md`：支撑单位、招标公告、同类站点、源码获取链。

## 7. 输出格式（实战交付三件套）

阶段 7 的最终交付是**三件套产物**（`report.xlsx` + `report.targets.csv` + `report.md`），由**统一管线链路**产出——**xlsx 的唯一渲染引擎是 `gen_ledger_v2.py`（schema 驱动）**：

```
原始结果.json ──convert_to_std_v2.py──┬──▶ mapped.json ──gen_ledger_v2.py──▶ 全景台账.xlsx (11 sheets)
   (英文 key)                          │      (中文 sheet 名)                  (唯一 xlsx 正路)
                                       └──▶ targets.csv (原子 13 列实战目标流转表，面向自动化调度)
                    └──── infogather_report.py：一键编排以上全流程 + 输出 report.md 摘要 ────┘
```

1. **全景资产台账（xlsx）**：结构严格遵循 `references/table-structure.json`，共 11 个 Sheet——
   `概览`(key-value 汇总) / `股权结构` / `域名资产` / `IP资产` / `URL资产` / `系统资产` / `应用资产`(小程序·APP·公众号等非 web 资产) / `指纹识别` / `端口服务` / `种子队列` / `社工线索`。
   **列名 / 列序 / Sheet 顺序全部由 schema 决定，渲染脚本不硬编码**——改结构只动 JSON 一处。
   渲染时对 `enum_ref` 列做枚举合规校验（越界只告警、不阻断）。
   `系统资产` / `种子队列` 是**给下游阶段的交接容器**：系统资产 按同皮聚类回填，
   种子队列 由 `convert_to_std_v2.py` 从 urls+domains 派生（host:port 去重，不可达即判废）。
   字段映射见 `references/08-report-format.md`，**字段名大小写敏感、必须严格匹配**。
2. **标准实战目标流转表（targets.csv）**：原子级、零依赖、扁平化清单（13 列标准字段：`target_id`, `host`, `port`, `scheme`, `url`, `ip`, `domain`, `service`, `title`, `stack`, `accessible`, `priority`, `source`）。内置核心资产判定 (`P0-核心业务`) 与同皮泛解析集群抑制机制 (`P3-同皮已覆盖`)，采用 `utf-8-sig` 编码，面向下游任务调度流水线与自动化测试直接消费，支持单系统独立闭环。
3. **MD 摘要报告（report.md）**：简洁直观，包含（a）使用的工具清单、（b）资产搜集统计（各类型数量 + 合计）、（c）交付三件套说明、（d）实战目标流转概况、（e）"待深入"——下一步建议（来自 `todos`）。

JSON 顶层 key 必须严格匹配：`equity` / `domains` / `ips` / `urls` / `systems` / `apps` / `fingerprints` / `ports` / `queue` / `social`
（`systems`/`apps`/`queue` 可省略，脚本会自行派生 `queue`）；`meta.tools` 记录工具清单；`todos` 仅进 MD 报告，不进表格。

```bash
# 【推荐】一键产出三件套文件：infogather_report.py 编排 convert + gen_ledger_v2 并生成 targets.csv + MD
python scripts/infogather_report.py --target "目标名" --input data.json --output report.xlsx \
    --tools "Hunter鹰图,crt.sh,tscanplus-ip_scan,nmap"
#   自动生成同名 report.xlsx、report.targets.csv 与 report.md
#   加 --dump-mapped 可落盘中间产物 report.mapped.json（排障/复现）

# 分步调用（调试或复用中间产物时）
python scripts/convert_to_std_v2.py --input data.json --output mapped.json --export-csv targets.csv  # 原始 → mapped + targets.csv
python scripts/gen_ledger_v2.py --schema references/table-structure.json \
    --input mapped.json --output report.xlsx --target "目标名"                  # mapped → xlsx

# Quake 多个细分查询合并去重后导出
python scripts/quake_export.py --merge domain_raw.json cert_raw.json --target "目标名" --output report.xlsx

# Hunter API 直接测绘（通过环境变量 HUNTER_API_KEY 或 --key 参数鉴权）
python scripts/hunter_qianxin.py search 'domain="xxx.com"' --size 20 --export
```

## 8. 参考文件与子技能

```
references/
  01-distill-notes.md            蒸馏取舍与来源记录
  02-seed-collection.md          三件套采集方法链（子域/端口/目录）
  03-expansion-methodology.md    资产展开 9 维度 + 六阶段
  04-equity-penetration.md       股权穿透（爱企查优先于小蓝本）
  05-edge-asset-six-dimensions.md 边缘资产六维关联
  06-supply-chain.md             供应链发散打法
  07-mapping-platforms.md        三平台选型 + 精度分级（含中小企业 body 例外）
  08-report-format.md            报告格式（MD 摘要 + 11 sheet 表格，结构见 table-structure.json）
  table-structure.json           SRC 综合资产台账结构模板（11 sheet，机读 Schema）
  09-fingerprint.md              认指纹方法与工具
  10-port-service.md             扫端口 / 摸服务方法
  11-search-engine-dorks.md      搜索引擎 dork 速查（报错站救活 + 倾向参数）
  12-local-tools.md              本地工具速查（<TOOLS_ROOT>/02_AssetScan 路径+命令+坑）
  13-multitype-assets.md         🔴 全资产类型覆盖（web/小程序/APP/公众号/开放接口/邮箱/云存储… 各类型搜集方法 + 自检清单）

platform-skills/
  fofoapi/README.md               FOFA 第三方兼容代理 fofoapi.com（主用线，Key 已内置）
  hunter-qianxin/README.md       奇安信 Hunter（API 脚本 + Chrome MCP 导航）
  quake360/README.md              360Quake（导航/JS fetch/细分拼凑/导出）

scripts/
  hunter_qianxin.py / quake_export.py
  convert_to_std_v2.py          原始结果 JSON → mapped JSON（中英字段映射 + 派生队列 + schema 漂移校验）
  gen_ledger_v2.py              mapped JSON → xlsx（schema 驱动，**唯一 xlsx 渲染正路**）
  infogather_report.py          编排器：convert_to_std_v2 → gen_ledger_v2 → xlsx + MD 摘要
  infogather_quake.py / infogather_dns.ps1
```

## 9. 免责声明

本文所有技术仅用于**授权**的渗透测试与红队演练。请勿对未授权目标实施任何扫描或探测；主动扫描（端口/服务）务必在授权范围内进行。本包只做信息搜集，**不涉及漏洞验证与利用**。
