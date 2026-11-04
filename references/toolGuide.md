---
description: "任务导向的信息搜集工具手册（信息搜集版，14 个）——子域/存活/指纹/端口/目录/URL 提取。核心原则：同类工具全跑取并集。用法：§1 查该任务要跑哪些工具 → §2 抄命令 → §3 守规则。"
tool_root: "<TOOLS_ROOT>"
verified: "2026-10-15 · example.com（自述为网络安全靶场）"
scope: "信息搜集版：只收信息搜集类全自动工具（14 个）。漏洞验证类（sqlmap/jwt_tool/JWTCrack）、内网横向（fscan）、JS 深度分析、利用工具集均不在本版，本手册保持纯净的信息搜集边界。"
usage_policy: "仅限书面授权目标、攻防演练、自有靶场学习。"
---

# 信息搜集工具手册

**用法**：§1 决策表选工具 → §2 抄命令 → 开工前读 §3 规则。

**全跑原则**：同类工具是互补不是替代，数据源/字典/探测角度互不重叠，**决策表列几个就跑几个，结果取并集去重**。

**跳过必须留痕**：仅当①工具报错 ②依赖缺失 ③确无适用场景 才可跳过，且须写明跳过哪个、为什么。

**命令纪律**：① 工具一律绝对路径调用，Python 系先 `cd` 到其目录 ② 非交互开关必加（`-silent`/`-noninteractive`）③ 探测目标前清代理：
```powershell
$env:NO_PROXY='127.0.0.1,localhost'; Remove-Item Env:HTTP_PROXY,Env:HTTPS_PROXY -ErrorAction SilentlyContinue
```
命令统一按 PowerShell 写，可直接复制。

---

# §1 决策表

## 1.1 找资产

| 我有 | 我要 | 必跑 |
|---|---|---|
| 一个域名 | 子域清单 | **A1** subfinder + **A2** OneForAll + **A5** crt.sh |
| 一批域名 | 批量子域 | **A1** `-dL` + **A2** `--targets` |
| 一批域名/IP | 存活清单 | **A3** httpx |
| 历史/已下线资产 | 历史 URL | **A4** waybackurls |

subfinder 走被动源，OneForAll 走字典+聚合源，crt.sh 走证书透明日志——三者并集才是完整攻击面。本机实测三者都因数据源缺 key/被墙而产出偏少，这是网络侧现状，**不是跳过的理由**。

## 1.2 认指纹

| 场景 | 必跑 |
|---|---|
| 技术栈 + 重点系统识别 | **A3** httpx `-tech-detect` + **B2** EHole |

## 1.3 扫端口

| 我有 | 必跑 |
|---|---|
| 单目标 / 小批 IP | **B1** nmap（`-sV` 必带） |
| C 段 / B 段 / 大批量 | tscanplus MCP `ip_scan` 全端口快筛 → **B1** nmap 服务版本 |
| 只需端口列表 | **B4** masscan（授权内网/自有网段） |

公网单目标精细测试**不用 masscan**（动静大、易告警），须留痕跳过。

## 1.4 找目录和接口

| 场景 | 必跑 |
|---|---|
| 目录/文件发现 | **C1** dirsearch + **C2** ffuf |
| URL / 接口 / 端点提取 | **C3** URLFinder + **E2** LinkFinder |
| 爬虫式全站遍历 | + **E3** katana |

---

# §2 工具卡

## A · 资产发现与存活

### A1 subfinder
**用途**：被动子域名枚举。

**命令**
```powershell
<TOOLS_ROOT>\subfinder\subfinder.exe -d example.com -silent -t 20
<TOOLS_ROOT>\subfinder\subfinder.exe -dL domains.txt -all -o out\subs.txt
```

**参数**：`-d` 单域 / `-dL` 域列表 / `-all` 全数据源 / `-silent` 仅结果（**必加**）/ `-t` 并发 / `-o` 输出。

**坑**：不加 `-silent` 时 banner 会污染输出。多源需 key，无 key 报 `no API key` 属正常。实测 `-all -v` 跑 51.6s 得 0 子域，`-v` 日志显示原因是 `submd` HTTP 523、`commoncrawl` 404、`waybackarchive` 超时、`netlas` 401——数据源侧问题，非工具故障。

### A2 OneForAll
**用途**：子域聚合（证书 + 字典爆破 + 搜索引擎 + 第三方 API）。

**命令**
```powershell
cd <TOOLS_ROOT>\OneForAll
python oneforall.py --target example.com --brute False run
python oneforall.py --targets domains.txt run
```

**参数**：`--target`/`--targets` 单/多域；`--brute False` 关爆破降噪；`--alive` 存活验证；`--port` 端口强度；`--fmt` 导出格式。

**坑**：**必须先 cd 到工具目录**（依赖相对路径）。产物落 `results\result.sqlite3` 与 `results\<域名>.csv`。实测 RC=0 / 43.7s，分源结果 IP138 3 个、Chinaz 1 个、HackerTarget 1 个，其余源 0 或报错（fullhunt 401、ce.baidu.com 与 riddler.io 连接失败）。

### A3 httpx
**用途**：批量存活探测 + HTTP 指纹。

**命令**
```powershell
<TOOLS_ROOT>\httpx\httpx.exe -u "http://target/" -title -status-code -tech-detect -content-length -web-server -silent -t 10 -rl 30
<TOOLS_ROOT>\httpx\httpx.exe -l out\subs.txt -title -status-code -tech-detect -silent -o out\alive.txt
```

**参数**：`-l`/`-u` 列表/单目标；`-title -status-code -tech-detect -content-length -web-server` 输出字段；`-t` 线程；`-rl` 限速；`-silent` 仅结果行。

**坑**：默认 50 线程对护网目标太猛，用 `-t 20~30 -rl 100`。不加 `-silent` banner 会吃掉结果行。实测一行产出：`[200] [102948] [网络安全靶场-好靶场平台-安全靶场] [] [Bootstrap,Django,Python,jQuery]`（尾字段为空的是 web-server）。

### A4 waybackurls
**用途**：从 Wayback Machine 拉历史 URL（纯被动）。

**命令**：`<TOOLS_ROOT>\waybackurls\waybackurls.exe example.com`

**坑**：需公网可达 `web.archive.org`，国内直连常年超时。实测 RC=0 / 21.2s / 0 行（不可达导致空结果，非工具故障）——历史端点改用 crt.sh + 搜索引擎语法补。

### A5 crt.sh
**用途**：证书透明日志子域枚举，4 源并行（crt.sh / certspotter / crt.name / shodan-ctl），无 API key。

**命令**
```powershell
<TOOLS_ROOT>\crt.sh\crt.sh.exe -d example.com -q
<TOOLS_ROOT>\crt.sh\crt.sh.exe -d example.com -f json -o out\crtsh.json
<TOOLS_ROOT>\crt.sh\crt.sh.exe -O "Target Technology Co., Ltd"
```

**参数**：`-d`/`-l` 单/多域；`-O` 按组织名搜；`-f` txt/json/burp；`-o`/`-a` 输出/追加；`-q` 静默；`-t` 每源超时。

**坑**：只覆盖有公网证书的主机（漏纯 HTTP/自签/内网 CA）。`-f json` 才带各源统计。实测 `crt.name` 源 2.1s 命中 1 条。

---

## B · 端口服务与指纹

### B1 nmap
**用途**：端口扫描 + 服务版本 + NSE。

**命令**
```powershell
<TOOLS_ROOT>\nmap\nmap.exe -sV -Pn -T3 --top-ports 100 --open example.com -oN out\nmap.txt
<TOOLS_ROOT>\nmap\nmap.exe -sV -sS -Pn -T3 -p 1-65535 --open 1.2.3.4 -oX out\nmap.xml
```

**坑**：`-T4/-T5` 在防护严格目标上会漏端口且易被封，用 `-T3`。**`-sV` 会触发 NSE 指纹产生大量多行输出，必须 `-oN`/`-oX` 落盘再过滤**，直读 stdout 会被淹没。实测 26.7s 得 `22/tcp OpenSSH 9.2p1 Debian 2+deb12u10`、`80/tcp http`。

### B2 EHole
**用途**：定位 OA / VPN / Weblogic 等重点系统指纹。

**命令**
```powershell
<TOOLS_ROOT>\EHole\EHole_windows_amd64.exe finger -u http://target/ -t 10
<TOOLS_ROOT>\EHole\EHole_windows_amd64.exe finger -l out\urls.txt -t 30 -o out\ehole.json
```

**参数**：`finger` 子命令；`-u`/`-l` 单/列表；`-s` FOFA 语法；`-f` IP 段；`-o` **仅支持 .json/.xlsx**；`-t` 线程；`-p` 代理。

**坑**：`-o` 后缀写错会**静默失败**。重点系统识别只有它做，不能因 httpx 已标技术栈就跳过。实测无命中时 RC=1（非故障）。

### B3 端口发现（tscanplus MCP `ip_scan`）
**用途**：快速端口发现与存活探测（naabu 已于 2026-10-22 从本机移除，勿再调用旧路径）。

**用法**
```text
mcp__tscanplus__ip_scan(target="1.2.3.4", ports="1-65535", thread=600, timeout=3, ip_finger=true)
mcp__tscanplus__ip_scan(target="10.0.0.0/24", ports="80,443,7001,8080-8090", ping_scan=true)
```

**坑**：MCP 为同步阻塞，大网段先缩小 `ports`；大范围 CIDR 用 `tscan_scan`（`smart_scan`）承担；结果写 `config.db`，需回写本地台账。

### B4 masscan
**用途**：超高速端口扫描，大网段快筛。

**命令**：`<TOOLS_ROOT>\masscan\masscan.exe -p1-65535 --rate 1000 <target>`

**坑**：公网单目标禁用（动静大、易告警）。需管理员权限，`--rate` 过高会打满带宽。

---

## C · 目录与 URL 提取

### C1 dirsearch
**用途**：Web 路径爆破，**内置 12296 条字典，零外部依赖**。

**命令**
```powershell
<TOOLS_ROOT>\dirsearch\dirsearch-v0.5.0-windows-x64-threaded.exe -u http://target `
  -e html,js,json,txt,py -t 15 -x 400,404,429 --timeout=8 -O json -o out\dirsearch.json
```

**参数**：`-u`/`-l`/`--cidr` 目标；`-e` 后缀；`-w` 自定义字典；`--wordlist-status` 查字典条目数；`-t`/`-x` 线程/排除码；`-O` 报告格式（simple/plain/**json**/xml/md/csv/html）；`--nmap-report` 读 nmap 报告。

**坑**：默认带 404 噪声，**必须 `-x` 过滤**。**JSON 结果字段是 `url`（不是 `path`）、长度字段是 `contentLength`（驼峰）**，解析时按此取否则全 None。

### C2 ffuf
**用途**：极速 Web Fuzz。

**命令**
```powershell
<TOOLS_ROOT>\ffuf\ffuf.exe -noninteractive -u "http://target/FUZZ" `
  -w <TOOLS_ROOT>\wordlists\网站目录字典\Web-Content\common.txt -t 10 -mc 200,301,302,403 `
  -timeout 8 -o out\ffuf.json -of json
```

**参数**：`-u ...FUZZ...` 占位；`-w` 字典（**必填**）；`-t` 并发；`-mc`/`-fc` 匹配/排除码；`-fs`/`-fw` 按大小/字数过滤；`-noninteractive` **必加**；`-o`+`-of json` 输出。

**坑**：不带内置字典，**必须 `-w`**。不加 `-noninteractive` 会挂住。默认 `-t 40` 易触发 WAF。**进度条以 `\r` 刷屏，必须 `-o json` 落盘后读文件，不要直读 stdout**。

### C3 URLFinder
**用途**：从页面 + JS 抓取 URL / 接口 / 敏感路径，支持 404 fuzz。

**命令**
```powershell
<TOOLS_ROOT>\URLFinder\URLFinder.exe -u http://target -m 2 -s 200,403 -t 10 -time 10 -o out\urlfinder
```

**参数**：`-u` 目标（`-f` 批量）；`-m` `1`正常/`2`深入/`3`安全深入；`-s` 显示状态码；`-t`/`-time` 线程/超时；`-o` 输出**目录**；`-z` 404 fuzz。

**坑**：**产物收尾才统一落盘**——大站 `-m 2` 极易超时零产物，**外部 timeout 必须 ≥600s**。

---

## E · URL / JS 提取

### E2 LinkFinder
**用途**：从 JS 静态正则提取 endpoint。

**命令**
```powershell
cd <TOOLS_ROOT>\LinkFinder
python linkfinder.py -i http://target -d -o cli
python linkfinder.py -i out\js\app.js -o out\eps.html
```

**参数**：`-i` URL/文件/文件夹（`/*.js` 通配）；`-d` 递归解析页面内所有 JS；`-o` 输出文件（`cli` 为纯文本）；`-r` 正则过滤；`-c` Cookie；`-t` 超时。

**坑**：**必须 cd 到目录**。纯静态正则、漏报率高，但机制与他人不同，能捞出别人漏的。实测 RC=0 / 1.9s。

### E3 katana
**用途**：Go 爬虫，支持 JS 解析、深度控制、表单填充。

**命令**
```powershell
<TOOLS_ROOT>\katana\katana.exe -u http://target -jc -d 2 -c 5 -rl 30 -silent -o out\katana_urls.txt
```

**参数**：`-u` 目标；`-jc` 解析 JS；`-d` 深度；`-c` 并发；`-rl` 限速；`-silent` 仅输出 URL；`-o` 输出。

**坑**：默认并发偏高，配 `-c 5 -rl 30`。实测 RC=0 / 32.2s / 895 行 → 去重 55 条 URL / 47 条站内路径。

**⚠️ 必须补的一步**：JS 采集工具只能找到"被引用/被字典覆盖"的资源。实测 hbc 目标主力包 `/static/js/index.js`（1.82 MB）**未被页面 `<script>` 引用**，上述工具全都没发现它，是靠 dirsearch/ffuf 命中静态目录后**按常见文件名（index/main/app/login/site…）主动直探**才拿到的。见到 `/static/js/` 这类目录必须主动直探。

---

# §3 全局规则

## 3.1 限速

| 工具 | 默认 | 建议 |
|---|---|---|
| httpx | `-t 50` | `-t 20~30` + `-rl 100` |
| ffuf | `-t 40` | `-t 10~20` |
| URLFinder | `-t 50` | `-t 20`（外部超时 ≥600s） |
| EHole | `-t 100` | `-t 30` |
| katana | 高 | `-c 5 -rl 30` |
| dirsearch | 适中 | `-t 15~20` |


## 3.2 代理

本机**无 HTTP_PROXY 注入**；存在本地代理 `127.0.0.1:7890`（新加坡出口），但注册表 `ProxyEnable=0`，系统级不启用。

- **不要用 `curl.exe`**：走 Schannel 会报 `schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS`。下载改用 `python + urllib`（设 `all_proxy=http://127.0.0.1:7890`）或 `git clone`。
- **探测目标前清代理**（OneForAll / LinkFinder 通用）：见文首命令纪律第 3 条。
- **访问境外源**（wayback / ct logs）时应**保留**代理——本机 `waybackurls` 直连超时即属此类。

## 3.3 输出纪律

三个工具会把结果以 `\r` 进度条或超长输出刷满 stdout，直读会淹没关键行：

| 工具 | 症状 | 正确做法 |
|---|---|---|
| ffuf | `Progress: [n/m]` 覆盖 | `-o x.json -of json` 后只读结果文件 |
| nmap | `-sV` 触发 NSE 多行文本 | `-oN`/`-oX` 落盘再过滤 `^\d+/tcp` |
| URLFinder | 收尾突发写入 | 落盘 + 超时 ≥600s |

## 3.4 红线

- 仅限**书面授权**目标；`.gov` / `.mil.cn` 一律不碰。
- 禁止造成可用性破坏：DoS、删数据。
- 数据外发前脱敏；报告中的单位名称模糊化。
- **本册只做信息搜集**：不执行注入/爆破/漏洞验证，不做利用。

---

# §4 路径速查

## 4.1 运行时环境说明

| 运行时 | 建议配置 / 默认调用方式 |
|---|---|
| Python 3.9+ | `python`（需配置在系统 PATH） |
| Java 8+ / 21 | `java` |
| Go | `go` |
| Node.js | `node` |
| Git | `git` |
| .NET | `dotnet` |

## 4.2 工具路径

| 编号 | 工具 | 路径 | 运行方式 |
|---|---|---|---|
| A1 | subfinder | `<TOOLS_ROOT>\subfinder\subfinder.exe` | 直跑 + `-silent` |
| A2 | OneForAll | `<TOOLS_ROOT>\OneForAll\oneforall.py` | python，**需 cd** |
| A3 | httpx | `<TOOLS_ROOT>\httpx\httpx.exe` | 直跑 + `-silent` |
| A4 | waybackurls | `<TOOLS_ROOT>\waybackurls\waybackurls.exe` | 直跑（需可达 web.archive.org） |
| A5 | crt.sh | `<TOOLS_ROOT>\crt.sh\crt.sh.exe` | 直跑 |
| B1 | nmap | `<TOOLS_ROOT>\nmap\nmap.exe` | 直跑（`-oN` 落盘） |
| B2 | EHole | `<TOOLS_ROOT>\EHole\EHole_windows_amd64.exe` | 直跑 |
| B3 | tscanplus ip_scan | 宿主 MCP `mcp__tscanplus__ip_scan` | MCP 调用，无需本地二进制 |
| B4 | masscan | `<TOOLS_ROOT>\masscan\masscan.exe` | 直跑（公网单目标禁用） |
| C1 | dirsearch | `<TOOLS_ROOT>\dirsearch\dirsearch-v0.5.0-windows-x64-threaded.exe` | 直跑（内置字典） |
| C2 | ffuf | `<TOOLS_ROOT>\ffuf\ffuf.exe` | 直跑 + `-w` + `-noninteractive` |
| C3 | URLFinder | `<TOOLS_ROOT>\URLFinder\URLFinder.exe` | 直跑（超时 ≥600s） |
| E2 | LinkFinder | `<TOOLS_ROOT>\LinkFinder\linkfinder.py` | python，**需 cd** |
| E3 | katana | `<TOOLS_ROOT>\katana\katana.exe` | 直跑 |

## 4.3 字典

| 用途 | 路径 | 规模 |
|---|---|---|
| dirsearch 内置 | 无需指定（`--wordlist-status` 可查） | 12296 条 |
| 通用目录（ffuf 首选） | `<TOOLS_ROOT>\wordlists\网站目录字典\Web-Content\common.txt` | 4715 条 |
| 大目录集合 | `...\网站目录字典\Filenames_or_Directories_All.txt` | 402 KB |
| API 端点 | `<TOOLS_ROOT>\wordlists\api字典\api-endpoints-res.txt` | 199 KB |
| JS 路径 | `<TOOLS_ROOT>\wordlists\js路径字典\jsFileDict.txt` | 1.6 KB |
| 参数 | `<TOOLS_ROOT>\wordlists\参数字典\dir.txt` | 82 KB |
| 子域 | `<TOOLS_ROOT>\wordlists\子域名字典\` | 目录 |
| 社工（TscanPlus） | `<TOOLS_ROOT>\TscanPlus\dict\Dict-Social-*.txt` | 1.6K / 71K / 568K |

---

# §5 未收录工具（需人工介入）

## 5.1 纯 GUI，无 CLI

| 工具 | 路径 | 原因 |
|---|---|---|
| webfinder | `02_AssetScan\webfinder\webfinder2.9.jar` | JavaFX GUI |
| xxe_tool | `03_Exploit\xxe\xxe_tool.py` | Tkinter GUI |
| netdiag | `02_AssetScan\fscan\二版*\netdiag-*.exe` | 网络诊断 GUI |

## 5.2 有 CLI 但形态特殊

| 工具 | 路径 | 特殊点 |
|---|---|---|
| ICPquery | `02_AssetScan\ICPquery\icpApi.exe` | 起 Web 服务（16181），无 REST API |
| TscanPlus | `04_Tools\TscanPlus\` | GUI；部分能力已由 tscanplus MCP 覆盖 |

## 5.3 本册之外（漏洞验证与渗透利用类工具）

JS 深度分析、nuclei（漏洞面挖掘）、sqlmap/jwt_tool/JWTCrack（漏洞验证）、fscan（内网横向扫描）、03_Exploit 利用工具集等，属下游漏洞验证与渗透利用阶段工具，不在本信息搜集手册收录范围内。

---

# §6 授权与作战边界声明

本手册所列工具仅限用于：**书面授权的安全评估**、**攻防演练**、**自有靶场学习**。

使用方须确保对每个目标具有明确授权，严格遵循作战边界；禁止未授权测试；严禁业务中断、数据破坏与持久化后门。

> 本册命令与事实均于 2026-10-15 在 `example.com`（该站点自述为网络安全靶场）实测校验：27 个工具 CLI 探针 + 15 个工具实跑，含路径修正与工具坑位记录。
