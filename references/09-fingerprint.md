# 认指纹（阶段 2）

> 目标：把"找到的资产"识别成可研判的技术栈，为后续端口探测、同款站点扩散提供输入。

## 1. 识别对象

| 类型(type) | 含义 | 典型来源 |
|---|---|---|
| CMS | 内容管理系统 | WordPress / Discuz / 通达 OA / 致远 A8 |
| 框架 | 开发框架 | Spring / ThinkPHP / Vue / React |
| 组件 | 中间件/库 | Nginx / Tomcat / Apache / jQuery |
| 中间件 | 服务总线/消息 | Redis / RabbitMQ / Nacos |
| OS | 操作系统 | Linux / Windows / 设备固件 |
| 证书 | TLS 证书颁发者 | Let's Encrypt / 自签 |

## 2. 工具与命令

> 同皮合并要用到 favicon 哈希：把每次算出的 hash 一并写进 `指纹识别` sheet 的 `favicon_hash` 列（见 `table-structure.json`）。

```bash
# 通用技术栈（httpx，速度快；见 00-tools-manual.md §2.4）
httpx -u https://target.com -tech-detect -status-code -title -web-server

# 重点系统指纹（EHole：OA/VPN/Weblogic 等；见 00-tools-manual.md §2.5）
EHole_windows_amd64.exe finger -u https://target.com

# favicon 同款比对（MMH3 hash）
# 计算：python -c "import mmh3,codecs,base64; print(mmh3.hash(base64.b64decode(...)))"
# 拿 hash 去 Quake/FOFA/Hunter 反查同类站点：icon_hash="xxxx"

# 响应头与报错页
curl -sI https://target.com          # Server / X-Powered-By / Set-Cookie
# 4xx/5xx 报错页常暴露框架与路径特征
```

## 3. 落到报告

`指纹识别` sheet：`target / ip / type / system / fingerprint / favicon_hash / note`
- `target`：域名或 URL
- `fingerprint`：识别依据（如 `<meta name="generator" content="WordPress">`、响应头 `Server: nginx/1.21`）
- `favicon_hash`：favicon 的 MMH3/md5 哈希，同皮判定四要素之一
- `source`：httpx / EHole / favicon / 响应头（写进 `note`，schema 无独立 source 列）

## 4. 注意事项

- 版本探测保持低强度，避免触发 WAF/态势感知。
- favicon hash 跨站同款比对是发现"同套系统影子资产"的高效手段（见 `references/05-edge-asset-six-dimensions.md`）。
- 浏览器 UA / 自定义 Header 常被用于设备区分，记录到 `evidence` 以便复现。
