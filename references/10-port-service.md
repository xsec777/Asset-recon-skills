# 扫端口 / 摸服务（阶段 3）

> 目标：在授权范围内，对关键 IP / 域名开展分级端口探测与服务版本指纹识别，补全暴露面。

## 1. 🔴 分级端口探测决策矩阵（防扫描卡死与超时）

严禁对成百上千个 IP 无差别盲目执行 1-65535 全端口扫描。按目标类型实施三级调度：

| 资产层级 | 判定标准 | 扫描策略 | 常用端口 / 参数 |
|---|---|---|---|
| **Tier 0：CDN/虚IP** | 已确认 CDN、高防节点 | **禁止主动端口扫描** | 仅继承空间测绘已发现的 80/443 |
| **Tier 1：批量外围** | 公网暴露面较大（IP > 10） | **精细化 Web + 高危管控端口** | tscanplus MCP `ip_scan`（ports="80,443,8000-9999,7001,8080,8443,8888,9000,5000,3000,8081,6379,3306,5432,9200,27017,22,3389"） |
| **Tier 2：核心IDC** | 确认真实源站、自建机房（IP ≤ 5） | **1-65535 全端口探活** | tscanplus MCP `ip_scan`（ports="1-65535"）➔ `nmap -sV -Pn` 针对 open 端口指纹提取 |

---

## 2. 工具与执行命令

```bash
# Tier 1：批量目标高危端口快速探活（tscanplus MCP）
mcp__tscanplus__ip_scan(target="<targets>", ports="80,443,7001,8000-9000,8080,8443,8888,9000,6379,3306,9200,27017", thread=600, timeout=3)

# Tier 2：核心目标全端口探活（tscanplus MCP）➔ nmap 服务版本提取
mcp__tscanplus__ip_scan(target="1.2.3.4", ports="1-65535", thread=600, timeout=3, ip_finger=true)
<TOOLS_ROOT>/nmap/nmap.exe -sV -Pn -T3 -p <开放端口> 1.2.3.4 -oX nmap_out.xml

# 单机高精度指纹探测（nmap）
<TOOLS_ROOT>/nmap/nmap.exe -sV -Pn -T3 -p 80,443,8080,8443,9000 1.2.3.4
```

## 3. 落到报告

`端口服务` sheet：`ip / port / protocol / service / version / state / source`
- `state`：open / filtered / closed
- `service`：nmap 识别的服务名（http-alt / ssl/http / mysql ...）
- `version`：识别到的版本（识别不出留空，勿臆测）
- `source`：tscanplus / nmap

## 4. 注意事项

- 🔴 **仅限授权范围主动扫描**；未授权目标只做被动测绘（阶段 1）。
- 速率（`--rate` / `-T3`）与并发要克制，避免触发目标防御或造成可用性影响。
- SYN 扫描（`-sS`）通常需要管理员权限；无权限时退化为 `-sT` 全连接扫描。
- 扫描发现的未授权管控面（如 6379 Redis / 27017 Mongo / 9200 ES / 8848 Nacos）作为高价值线索写入 `备注` 并转入 MD「待深入」。
