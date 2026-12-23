---
name: fofa-api
description: 🔍 FOFA 高级会员日卡 API 调用 — 资产搜索/统计聚合/IP详情/数据导出
metadata:
  type: skill
---

# FOFA API — 高级会员日卡查询 Skill

> **高级会员日卡**（Key: `<YOUR_FOFA_API_KEY>`）
> 配额: **200次/日** | 有效期: 24小时（首次使用起算）
> 查看剩余次数: `python scripts/fofa_api.py validate`

---

## 准备

### 方式 A：设环境变量（推荐，反复调用用）

```powershell
# 开新会话先执行一次
$env:FOFA_API_KEY = "<YOUR_FOFA_API_KEY>"
$env:FOFA_DOMAIN_INDEX = "0"      # 0=fofa-proxy-1.example.com  1=fofa-proxy-2.example.com
$env:FOFA_ROUTE = "3"              # 线路 1-4（高级版，默认 3）
```

### 方式 B：每次传 --key（偶尔调用用）

```powershell
python scripts/fofa_api.py --key <YOUR_FOFA_API_KEY> validate
python scripts/fofa_api.py --key <YOUR_FOFA_API_KEY> search 'title="博客"'
```

---

## 调用

### 📍 验证 Key / 查看剩余配额

```powershell
python scripts/fofa_api.py validate
```

输出示例：
```
✅ Key 有效
   首次使用: 2026-07-18 19:37:49
   过期时间: 2026-07-19 19:37:49
   今日剩余: 184
   总量剩余: 184
```

### 🔍 资产搜索（核心）

```powershell
# 基础搜索（默认字段: ip,port,host,title,server,country,city）
python scripts/fofa_api.py search 'title="博客"'

# 指定字段
python scripts/fofa_api.py search 'port=443 && country=CN' ip,port,host,title,server,org

# 指定条数（最多 10000 条直接返回）
python scripts/fofa_api.py search 'app="Apache"' ip,port,host --size 100

# 翻页
python scripts/fofa_api.py search 'body="后台管理"' ip,port,host,title --page 2 --size 20

# 导出为 CSV（保存到桌面 fofa_export 目录）
python scripts/fofa_api.py search 'title="博客"' ip,port,host,title,server --size 100 --export

# 切换线路
python scripts/fofa_api.py search 'title="博客"' --route 3

# 全量数据
python scripts/fofa_api.py search 'port=443' ip,port,host --size 50 --full
```

### 📊 统计聚合

```powershell
# 端口/服务/协议分布
python scripts/fofa_api.py stats 'country="CN" && port=443' port,server

# 自定义统计字段
python scripts/fofa_api.py stats 'title="后台管理"' ip,port,title,org
```

### 🖥️ IP 详情

```powershell
python scripts/fofa_api.py host 8.8.8.8
```

---

## 在 Python 脚本中调用（跨 Skill 复用）

```python
import sys
sys.path.insert(0, r".\scripts")  # 从仓库根目录执行
from fofa_api import FofaAPI, export_to_file

api = FofaAPI(
    key="<YOUR_FOFA_API_KEY>",
    route="3"
)

# 验证
info = api.validate()
print(f"剩余: {info['todayRemaining']}")

# 搜索
result = api.search('title="后台管理"', fields="ip,port,host,title,server")
if not result.get("error"):
    for item in result["finalResults"]:
        f = item["fields"]
        print(f"{f['ip']}:{f['port']}  {f.get('title','-')}")

# 统计
stats = api.stats('country="CN"', fields="port,server")
for item in stats["aggs"]["port"]:
    print(f"端口 {item['name']}: {item['count']}")

# 导出
csv_path = export_to_file(result["finalResults"], "ip,port,host,title,server")
print(f"导出到: {csv_path}")
```

---

## API 参数速查

| 参数 | search | stats | host | 说明 |
|------|--------|-------|------|------|
| `queryStr` / `q` | ✅ | ✅ | — | FOFA 语法，自动 Base64 |
| `fields` | ✅ | ✅ | — | 逗号分隔字段名 |
| `page` | ✅ | — | — | 页码，默认1 |
| `size` | ✅ | — | — | 每页条数 ≤10000 |
| `full` | ✅ | — | — | true/false 全量数据 |
| `route` | ✅ | ✅ | — | 线路 1-4（高级版，默认 3） |
| `detail` | — | — | ✅ | true/false IP 详情 |

## 字段参考

`ip,port,protocol,host,domain,title,server,country,city,region,asn,org,os,icp,header,banner,cert,link,status_code,product,product_category`

## 规格约束

| 项目 | 限制 |
|------|------|
| 日配额 | 200 条（总计消耗） |
| 单次 size | ≤ 10000 直接 JSON 返回 |
| > 10000 | 异步下载模式 |
| 速率限制 | 约 3.5 秒/次（脚本已内置等待） |
| UA 校验 | 必须使用浏览器 User-Agent |
| 缓存 | 相同查询命中 `fromCache=true` 不计配额 |

## 故障处理

| 现象 | 原因 | 处理 |
|------|------|------|
| `请求过于频繁` | 速率超限 | 脚本已内置 3.5s 间隔 |
| 无响应 / 403 | UA 被拦截 | 脚本已自带浏览器 UA |
| `次数已用完` | 日配额耗尽 | 等待次日或换 Key |
| 超时 | 网络或服务端忙 | 自动切换备用域名重试 |
| Key 无效 | 已过期 | 检查有效期，重新购买 |
