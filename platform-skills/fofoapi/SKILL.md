---
name: fofoapi
description: 🛰️ FOFA 第三方兼容代理（fofoapi.com）资产测绘 — key 单参数免 email，官方 API 完全兼容，量大可选线
metadata:
  type: skill
---

# fofoapi — FOFA 第三方兼容代理测绘线（可选）

> **定位**：fofoapi.com 是 FOFA 官方 API 的第三方兼容代理——调用方式与官网**完全一致**，
> base 换成 `https://fofoapi.com`、**只传 `key`（无需 email）** 即可。
> 量大、扣费按返回条数计；`fofa-api`（fafaapi 日卡，200 次/日）与官方直连（≥15s 间隔风控）可作替代线。

## Key（自备，环境变量注入）

```
环境变量：FOFA_API_KEY（必填，使用者在自己的环境里提供）
说明：本包不内置任何密钥；key 由使用者自备并通过环境变量注入，切勿写死进文档 / 脚本 / 仓库。
```

## 端点与鉴权

| 项 | 值 |
|---|---|
| Base | `https://fofoapi.com` |
| 鉴权 | `key` 单参数，**无需 email** |
| 余量（免费） | `GET /api/v1/info/my?key=...` → `remain_api_query` / `remain_api_data` / `fofa_point` / `expiration` |
| 搜索 | `GET /api/v1/search/all?key=...&qbase64=<b64查询>&size=...&page=...&fields=...` |
| 翻页 | `GET /api/v1/search/next`（用上次响应 `next` token，参数需与上次一致） |
| 聚合 | `GET /api/v1/search/stats`（⚠️ 每次扣 1000，大面先看形状再决定拉量） |
| Host 聚合 | `GET /api/v1/host/<host>`（⚠️ 每次扣 1000） |

**直连配方**（本包无 fofoa MCP 时；宿主若注册了 `mcp__fofoa__*` 工具则直接用，key 在宿主 config）：

```bash
KEY="$FOFA_API_KEY"   # 自备，勿写死
# 余量（免费，开工/收口各查一次）
curl -s "https://fofoapi.com/api/v1/info/my?key=$KEY"
# 搜索（query 自动 base64；默认字段 ip,port,host,title,domain,protocol,server,icp）
QB=$(printf '%s' 'domain="target.com"' | base64 -w0)
curl -s "https://fofoapi.com/api/v1/search/all?key=$KEY&qbase64=$QB&size=500"
```

- 响应结构与官方一致：`{"error":false,"size":<当天命中总数>,"results":[...]}`；带 `next` 可续翻。
- `size` ≤ **10000**；`fields` 含 `header/banner/cert` 时单次上限 **2000** 行。
- 无硬性频率限制，但**单线程顺序查**，别并发轰炸。

## 配额纪律

1. **开工先查余量**（info/my 免费），记下 `remain_api_query` 与 `remain_api_data`。
2. 扣费 = **返回条数**（搜索/翻页）；stats 与 host 聚合每次 **1000**——确认值得再调。
3. 余量尽（`remain_api_query`=0）即停本线，切 `fofa-api` 日卡线或已入库资产展开，**禁止空撞**。

## 语法差异与坑（第三方线实测，与官方 FOFA 的差异必读）

- ⚠️ **不支持 `is_domain`**——官方线的网段语法 `ip="x.x.x.0/24" && is_domain=true` 在本线**打不过去**；
  本线网段查询直接 `ip="x.x.x.0/24"`，存活过滤交给 httpx 后处理（见 `references/02-seed-collection.md` §2.5）。
- 不支持：`*=` 模糊、`port_size`、`ip_ports`、`after && before` 组合、`is_fraud`。
- 不可展示字段（传了拿不到值）：`body/icon/fid/structinfo` 等 10 个。
- 报「**账号无效**」= 打了官方 fofa.info 没换 fofoapi.com；报「**key 不存在**」= key 错。
- 精度铁律与本包 §3 一致：只信 `domain=`/`cert=`，`body:` 搜大公司误报 70-99%。

## 与本包其他 FOFA 线的关系

| 线 | 文件 | 额度 | 定位 |
|---|---|---|---|
| **fofoapi 第三方**（本文件） | 直连/MCP | 每日次数 + 总数据余量 | 可选，量大（需自备 key） |
| fafaapi 日卡 | `platform-skills/fofa-api` + `scripts/fofa_api.py` | 200 次/日 | 后备/切换 |
| 官方直连 | —（未注册） | 官方配额，≥15s 间隔 | 交叉验证/代理故障切换 |
