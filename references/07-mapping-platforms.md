# 阶段 3：三平台网络测绘 — 选型与精度分级

> 本文件整合 C 线（自动化信息收集Skills）三平台实测数据。是整套流程里**最易错、最值钱**的判定规则。

## 1. 三平台选择对照

| 维度 | Quake（360） | FOFA | Hunter（奇安信） |
|---|---|---|---|
| 操作方式 | Chrome MCP 导航 / 页面内 JS fetch | 第三方 API / MCP（fofoapi.com） | Chrome MCP 导航 |
| 认证 | 浏览器 Cookie（自动继承） | Key（单参数免 email） | 浏览器登录态 |
| 数据量限制 | API 最大 100 条/次；导航页不限 | 最大 10000 条/次 | 500 积分/天，页面查看不限 |
| 核心特色 | **cert 反查数据全**；导航页可见非 HTTP 端口 | 可全量导出；Web 指纹领先 | **ICP 备案信息**；域名资产聚合 |
| 非 HTTP 端口 | ✅ 导航可见（Redis/MongoDB/SSH） | ❌ | ❌ |
| 推荐顺序 | 补充（证书/非 HTTP 面） | ⭐ **主用（先跑）** | 交叉验证 |

> 单工具必有遗漏，**FOFA + Quake + Hunter 三源互补最佳**。Subfinder / DNSDumpster 免费工具先跑。

## 2. Quake 精度分级（A/B/C/D，实战验证）

| 级别 | 搜索方式 | data[] 返回 | 可信度 | 误报率 |
|---|---|---|---|---|
| **A** | `domain:"xxx.com"` | ✅ IP 列表 | 🟢 可信 | ~0% |
| **B** | `"精确短名"` | ⚠️ 部分返回 | 🟡 部分可信 | 中 |
| **C** | `"精确公司全名"`（聚合） | ❌ data[] 空 | 🟡 知有资产但拿不到 IP | — |
| **D** | `body:"关键词"` / 无引号搜索 | ✅ 能返回 | 🔴 不可信 | 70–99% |

**唯一可信来源只有两类**：`domain:xxx.com`（DNS 在目标手内）+ `"精确短名"` 且 data[] 有返回（仅部分公司）。
**body 搜索 / 无引号搜索的 IP 绝混入可信集。**

### 中小企业 / 特有产品名例外（关键）
大公司 body 搜出一堆无关 IP（关键词太常见）；但**体量小、品牌名独特**的公司，body 搜索反而比
`domain:` 更准（Quake 可能没收录其 DNS）。
```
判断标准：
  命中 IP 数 ≤ 10 且 标题全部指向目标  → body 结果可信 ✅
  命中 IP 数 > 50 且 标题混杂无关内容   → body 结果误报 ❌
实战：domain:"portal.example.org"=0条；body:"example-portal"=168条/198.51.100.105（单IP承载27+系统）✅
```

## 3. Quake API 硬限制（实测）
- 单次最大返回 **100 条**（`size>100` 返回空；网页报错"最大允许查询100条数据"）。
- 分页**有限支持**：`start=0/30/60` 有效；`start+size>100` 返回空（如 `start=90,size=30`）。
- 数据总上限严格 **100 条/每查询**，无论 total 多大最多拿 100。
- `quake_host` 索引**对中文无效**。
- API 只返回 HTTP/HTTPS；**非 HTTP 端口（Redis/MongoDB/SSH）只有导航页能看到**。

### 突破 100 条上限的细分拼凑策略
```
问题：total=811 时一次搜主域名只能拿 100 条。
思路：拆成多个不重叠的细分查询，每个 <100 条，分别拉满后合并去重。
策略 A（推荐）：子域名逐个查
  先导航搜主域名拿 hostname 列表 → 逐个 domain:"sub.xxx.com" size=100 查 → merge 去重
  （<目标企业> <目标主域名>：17 个子域逐个查可覆盖 811 条中的绝大部分）
策略 C（补充）：IP 段细分
  cert 搜索获 IP 列表 → 按 C 段 ip:"x.x.x.0/24" 逐个查 → merge 去重
合并：python scripts/quake_export.py --merge d1.json d2.json cert.json --target "目标名" --output report.xlsx
```

## 4. 三平台语法速查（同一目标不同语法）

| 目标 | Quake | FOFA | Hunter |
|---|---|---|---|
| 主域名 | `domain:"xxx.com"` | `domain="xxx.com"` | `domain.suffix="xxx.com"` |
| 证书全文 | `cert:"xxx"` | `cert="xxx"` | `cert="xxx"` ✅ |
| 证书使用者 | `cert:"xxx"` | `cert.subject="xxx"` | `cert.subject="xxx"` ✅ |
| 标题 | `title:"xxx"` | `title="xxx"` | `title="xxx"` |
| IP | `ip:"1.2.3.4"` | `ip="1.2.3.4"` | `ip="1.2.3.4"` |
| IP 网段 | `ip:"x.x.x.0/24"` | `ip="x.x.x.0/24"` | `ip="x.x.x.0/24"` |
| ICP | — | `icp="xxx"` | `icp.name="xxx"` |
| 图标 | — | `icon_hash="xxx"` | `web.icon="md5hash"` |
| 端口 | URL 参数 | `port=443` | `port=443` |

**网段扩面打法**（IP 资产归并成段后反哺，见 `02-seed-collection.md` §2.5）：把收集到的 IP 用无影等工具
聚合成网段，再按段查空间引擎捞同段存活域名资产，FOFA 加 `is_domain=true` 只留域名解析资产：

```
ip="198.51.100.0/24" && is_domain=true
ip="198.51.100.0/24"
```

> ⚠️ **语法注意**：第三方 fofoapi 统一线不支持 `is_domain`；
> 网段查询直接 `ip="x.x.x.0/24"`，存活过滤交给 httpx 后处理。完整说明见
> `platform-skills/fofoapi/README.md`（Key 由环境变量注入，亦可由宿主环境变量注入）。

## 5. 操作铁律（三平台共用）
```
1. 所有调用必须在已登录浏览器页面执行（API 方式除外）
2. 绝不用裸网络请求（不带 Cookie，返回空）；浏览器内取证用 `list_network_requests` / `get_network_request`
3. 绝不用硬编码 Authorization（每会话 token 不同，写死必失败）
4. JS fetch 必须 credentials:'include'
5. 先 `list_pages` 找已有标签页，避免重复开
6. FOFA 第三方线按量扣费：先 title!="-" 过滤再搜，禁对大公司 body 搜
7. Hunter 500 积分/天：搜索不限次，导出消耗积分；search 参数 base64，直接搜索框输入更简单
8. Quake 导航方案最稳（看全端口）；JS fetch 仅作结构化 JSON 补充
```

> 各平台完整操作手册见 `platform-skills/fofoapi`、`platform-skills/hunter-qianxin`、`platform-skills/quake360`。
