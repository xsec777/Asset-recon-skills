---
description: "资产搜集工具链手册（9 件套）——子域 / 存活 / 指纹 / 端口 / 目录。核心原则：同类工具必须全跑、结果取并集，不做二选一。用法：§1 决策表定位任务 → §2 抄命令 → §3 守规则。"
scope: "只收可全自动调用的资产搜集类工具（9 个）。JS 提取类、漏洞验证类、内网横向类工具均不在本版。"
usage_policy: "仅限授权范围内的安全测试、攻防演练与自有靶场学习。禁止用于未授权目标。"
---

# §0 总则

**用法**：§1 决策表定位任务 → 拿到该任务的全部工具 → §2 抄对应编号的命令 → 开工前必读 §3。

**⚠️ 全跑原则（最重要）**：工具之间是**互补**关系，不是替代关系——探测角度、数据源、字典互不重叠，只跑一个必然漏。**决策表列出几个就跑几个，结果取并集去重。**

- 找子域：subfinder（被动源）+ OneForAll（爆破源）+ crt.sh（证书透明）
- 扫端口：naabu（主动 SYN，无权限时自动降级 CONNECT）+ nmap（服务版本）
- 扫目录：dirsearch（内置字典）+ ffuf（自定义字典/复杂过滤）

**跳过必须留痕**：只有①工具报错 ②依赖缺失 ③确无适用场景 时才可跳过，且必须在产出里写明跳过哪个、为什么。

**收录边界**：只收可全自动编排的**资产搜集类**工具（9 个）。JS 提取类（转子女神 / URLFinder / LinkFinder）、漏洞验证类（nuclei / sqlmap / jwt_tool）、内网横向类（fscan）**均不在本版**，勿调度。

**安装**：9 件套的仓库链接与一键部署命令见项目根 `README.md` 的「工具箱安装」表；一键脚本 `install.ps1`。

---

# §1 决策表

> 「必跑」列出的工具**全部都要执行**，无优先级、无替代。执行顺序按编号从小到大：先被动后主动、先轻后重。

| 我现在有 | 我想要 | 必跑（全部） |
|---|---|---|
| 一个域名 | 完整子域清单 | 2.1 subfinder + 2.2 OneForAll + 2.3 crt.sh |
| 一批域名 | 批量子域 | 2.1 subfinder `-dL` + 2.2 OneForAll `--targets` |
| 一批域名/IP | 存活清单 + 技术栈 | 2.4 httpx |
| 存活资产 | 重点系统识别 | 2.5 EHole |
| 一小批 IP / 单目标 | 端口 + 服务版本 | 2.6 naabu + 2.7 nmap |
| 大批量 IP / 网段 | 端口发现 → 服务识别 | 2.6 naabu → 2.7 nmap |
| 存活站点 | 目录 / 文件发现 | 2.8 dirsearch + 2.9 ffuf |

> 分工说明：subfinder 走被动源、OneForAll 走字典爆破+聚合、crt.sh 走证书透明日志，三者并集才是完整攻击面。
> naabu 只答"端口开没开"，**服务版本必须交 nmap**——它们是同一流水线的两段，不是二选一。

---

# §2 工具卡片

> 固定五段：**用途 → 必跑场景 → 安装 → 命令 → 参数 → 坑**。命令可直接改参数执行。
> 占位符：`<TOOLS_ROOT>` 工具根目录、`<OUT>` 输出目录、`<PYTHON>` Python 解释器（见 §4）。

## 2.1 subfinder

**用途**：被动子域名枚举（证书透明日志 + 多引擎被动源）。

**必跑场景**：找子域第一步，与 OneForAll / crt.sh 同时跑。

**安装**：`https://github.com/projectdiscovery/subfinder` — 下载 Releases 最新 `subfinder_*_windows_amd64.zip` 解压即用。

**怎么用**：

```bash
<TOOLS_ROOT>/subfinder/subfinder.exe -d example.com -all -o <OUT>/subs.txt
<TOOLS_ROOT>/subfinder/subfinder.exe -dL domains.txt -o <OUT>/subs.txt
```

| 参数 | 含义 |
|---|---|
| `-d` / `-dL` | 单域名 / 域名列表文件 |
| `-all` | 启用全部数据源（默认只用免费源） |
| `-o` / `-silent` | 输出文件 / 只输出子域便于管道 |

**坑**：纯被动、不接触目标，安全但会漏——漏的部分由 OneForAll 补，不是跳过它的理由。走系统代理（§3.2）。

---

## 2.2 OneForAll

**用途**：子域收集聚合（证书 + 字典爆破 + 搜索引擎）。

**必跑场景**：与 subfinder 并行跑，不是"结果太少才补跑"。它走字典爆破+聚合源，与 subfinder 的被动源不重叠。

**安装**：`https://github.com/shmilylty/OneForAll` — `git clone` 后 `pip install -r requirements.txt`（Python 依赖装进 `<PYTHON>` 对应环境）。

**怎么用**：

```bash
cd <TOOLS_ROOT>/OneForAll
<PYTHON> oneforall.py --target example.com run
<PYTHON> oneforall.py --targets domains.txt run
```

| 参数 | 含义 |
|---|---|
| `--target` / `--targets` | 单域名 / 域名列表文件 |
| `--brute` | 是否开启爆破（默认 True，噪声大） |
| `--alive` / `--port` / `--fmt` | 存活验证 / 端口扫描强度 / 导出格式 |

**坑**：
1. **必须 `cd` 到工具目录再跑**：脚本用相对路径加载 `config/`、写 `results/`。
2. **`--port` 只接受 `small|medium|large`**：传 `none` 会报错并回退只扫 80。
3. **国内不可达模块会拖死任务**：默认 `config/setting.py` 里 `enable_all_module=True`，google/yahoo 等模块逐个连接超时（单模块可空耗百余秒）。修复：`enable_all_module=False` + `enable_partial_module=[国内可达模块]`、超时改小、`enable_check_version=False`。
4. **产出是 `results/<domain>.csv`**（非 sqlite3）。合并入库前**务必按根域白名单过滤**，目录里混有历史无关结果。
5. **通配符塌缩**：`Brute` 对 `*.xxx.cn` 统一门户会产出上千同标题子域，入库时按去重 IP 塌缩，不要展开成噪声。
6. 护网目标可加 `--brute False` 降噪，但会损失爆破增量（被动聚合源仍有价值）。

---

## 2.3 crt.sh

**用途**：基于证书透明日志（CT Log）的子域枚举——4 源并行（crt.sh / certspotter / crt.name / shodan-ctl），无 API key、无依赖、单二进制。

**必跑场景**：与 subfinder / OneForAll 同时跑。它走证书透明日志，能捞出搜索引擎未索引的子域（含内部域名）。

**安装**：`https://github.com/az7rb/crt.sh` — 下载 Releases 最新 `crt.sh_*_windows_amd64.zip` 解压即用。

**怎么用**：

```bash
<TOOLS_ROOT>/crt.sh/crt.sh.exe -d example.com -f json -o <OUT>/crtsh.json
<TOOLS_ROOT>/crt.sh/crt.sh.exe -d example.com,example.org -q | <TOOLS_ROOT>/httpx/httpx.exe -silent
<TOOLS_ROOT>/crt.sh/crt.sh.exe -l domains.txt -f txt -o <OUT>/crtsh.txt
<TOOLS_ROOT>/crt.sh/crt.sh.exe -O "Example Technology Co., Ltd"
```

| 参数 | 含义 |
|---|---|
| `-d` / `-l` | 单域名（逗号多域）/ 域名列表文件 |
| `-O` | 按组织名搜（crt.sh 组织检索） |
| `-f` | 输出格式：txt（默认）/ json / burp |
| `-o` / `-a` | 输出文件 / 追加而非覆盖 |
| `-s` | 跳过某些源（crt.sh,certspotter,crt.name,shodan-ctl） |
| `-t` | 每源 HTTP 超时秒（默认 30） |
| `-q` | 静默，只输出子域，便于管道 |

**坑**：纯被动、不碰目标，安全但**仅覆盖有公网证书的主机**（漏纯 HTTP / 自签 / 内网 CA）。访问境外源可能受代理影响，必要时清代理。与 subfinder 互补，不是替代。

---

## 2.4 httpx

**用途**：批量探测存活 + HTTP 指纹（标题、状态码、技术栈、长度）。

**必跑场景**：存活过滤 + 通用技术栈识别。

**安装**：`https://github.com/projectdiscovery/httpx` — 下载 Releases 最新 `httpx_*_windows_amd64.zip` 解压即用。

**怎么用**：

```bash
<TOOLS_ROOT>/httpx/httpx.exe -l <OUT>/subs.txt -title -status-code -tech-detect -content-length -t 30 -rl 100 -o <OUT>/alive.txt
```

| 参数 | 含义 |
|---|---|
| `-l` / `-u` | 目标列表文件 / 单个 |
| `-title -status-code -tech-detect -content-length` | 常用输出字段 |
| `-t` / `-rl` | 线程（默认 50，调低）/ 每秒限速 |
| `-silent` | 只输出结果行，便于 AI 解析 |
| `-o` | 输出文件 |

**坑**：默认 50 线程对护网目标太猛，务必 `-t 30 -rl 100`；默认 banner 会吃掉结果行，解析时加 `-silent`。只给 HTTP 层信息，服务版本归 nmap。

---

## 2.5 EHole

**用途**：从大量资产里精准定位 OA / VPN / Weblogic 等**重点系统**。

**必跑场景**：与 httpx 并行跑。重点系统识别**只有 EHole 做**，不能因为"httpx 已标了技术栈"就跳过。

**安装**：`https://github.com/EdgeSecurityTeam/EHole` — 下载 Releases 最新 `EHole_windows_amd64.zip` 解压即用。

**怎么用**：

```bash
<TOOLS_ROOT>/EHole/EHole_windows_amd64.exe finger -l <OUT>/urls.txt -t 30 -o <OUT>/ehole.json
<TOOLS_ROOT>/EHole/EHole_windows_amd64.exe finger -u http://1.2.3.4:8080
```

| 参数 | 含义 |
|---|---|
| `finger` | 子命令，指纹识别模块 |
| `-l` / `-u` | 本地资产文件（支持 `192.168.1.1:9090` 无协议格式）/ 单目标 |
| `-s` / `-f` | FOFA 语法拉资产 / 按 IP 段拉资产（需已配 FOFA key） |
| `-o` | 输出，**仅支持 .json / .xlsx** |
| `-t` / `-p` | 线程（默认 100，调低）/ 代理 |

**坑**：`-o` 后缀写错会**静默失败**。产出含系统名 + URL。

---

## 2.6 naabu

**用途**：快速端口扫描（Go，SYN/CONNECT/UDP），支持主机/IP/列表/CIDR/ASN 输入、Shodan 被动枚举、CDN/WAF 排除，并可 `-nmap-cli` 一段出服务版本。

**必跑场景**：小批 IP / 单目标 / 网段的端口发现（无管理员权限时自动降级 CONNECT）。

**安装**：`https://github.com/projectdiscovery/naabu` — 下载 Releases 最新 `naabu_*_windows_amd64.zip` 解压即用。

**怎么用**：

```bash
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.4 -p - -rate 500 -o <OUT>/naabu.txt
<TOOLS_ROOT>/naabu/naabu.exe -list hosts.txt -top-ports 1000 -rate 500 -j -o <OUT>/naabu.jsonl
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.4 -nmap-cli "<TOOLS_ROOT>/nmap/nmap.exe -sV -oX <OUT>/naabu_nmap.xml"
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.4 -passive
```

| 参数 | 含义 |
|---|---|
| `-host` / `-list` | 单/多主机（逗号）/ 主机列表文件 |
| `-p` | 端口：`80,443` / `100-200` / `u:53`（UDP）/ `-` 全端口 1-65535 |
| `-top-ports` | 常用端口集：100 / 1000 / full |
| `-rate` / `-c` | 每秒发包数（默认 1000，太猛）/ 内部 worker 线程（默认 25） |
| `-exclude-cdn` | 跳过 CDN/WAF 全端口扫描（仅扫 80/443） |
| `-passive` | 用 Shodan internetdb 被动枚举开放端口（零发包） |
| `-nmap-cli` | 对发现端口直接调 nmap 做服务识别（需 nmap 已装） |
| `-j` / `-o` | JSONL 输出 / 输出文件 |

**坑**：SYN 扫描依赖 **Npcap**且需**管理员权限**，无权限自动降级 CONNECT（慢）。默认 `-rate 1000` 对实战太猛，务必 `-rate 500` 起。⚠️ **`-auth` 默认连 ProjectDiscovery 云**——离线/沙箱环境加 `-auth=false`。IPv6 无环境用 `-ip-version 4` 关掉。

---

## 2.7 nmap

**用途**：端口扫描 + 服务版本识别 + NSE 脚本。

**必跑场景**：小范围目标的精确服务版本探测；也是 naabu 的后半段。

**安装**：`https://nmap.org/download.html` — 下载官方 Windows 安装包（`nmap-*-setup.exe`），或解压 zip 版免安装使用。

**怎么用**：

```bash
<TOOLS_ROOT>/nmap/nmap.exe -sV -sS -Pn -T3 -p 1-65535 --open 1.2.3.4 -oX <OUT>/nmap.xml
<TOOLS_ROOT>/nmap/nmap.exe -sV --script "default and safe" 1.2.3.4
```

**坑**：`-T4/-T5` 在防护严格的目标上会漏端口且易被封，用 `-T3`。产出 `-oX` XML（推荐，便于解析）。

---

## 2.8 dirsearch

**用途**：Web 路径/目录爆破（**内置字典，零外部依赖**）。

**必跑场景**：与 ffuf 同时跑，两套字典命中结果不重叠。

**安装**：`https://github.com/maurosoria/dirsearch` — 下载 Releases 最新 `dirsearch-windows-x64.exe`（独立二进制，含内置字典）即用；或 `git clone` 后 `pip install -r requirements.txt` 以 Python 运行。

**怎么用**：

```bash
<TOOLS_ROOT>/dirsearch/dirsearch-windows-x64.exe -u http://target.com -e php,html,js,asp,aspx,jsp,json -t 20 -x 400,403,404,429 -O json -o <OUT>/dirsearch.json
```

| 参数 | 含义 |
|---|---|
| `-u` | 目标 URL（`-l` 列表文件 / `--stdin` 管道 / `--cidr` 扫段） |
| `-e` | 后缀，逗号分隔 |
| `-w` | 自定义字典（默认用内置） |
| `--wordlist-categories` | 内置字典分类：`common,conf,web`，`all` 为全部 |
| `--wordlist-status` | 只看字典解析结果与条目数后退出（探活用） |
| `-t` / `-x` | 线程 / 排除状态码 |
| `-O FORMAT` / `-o PATH` | 报告格式（…/**json**/…）/ 输出文件 |
| `--nmap-report` | 直接读 nmap 报告当目标 |

**坑**：默认带一批 404 噪声，务必加 `-x` 过滤。走系统代理（§3.2）。

---

## 2.9 ffuf

**用途**：极速 Web Fuzz（目录、参数、Host、POST 数据）。

**必跑场景**：与 dirsearch 同时跑，负责自定义字典与复杂响应过滤。

**安装**：`https://github.com/ffuf/ffuf` — 下载 Releases 最新 `ffuf_*_windows_amd64.zip` 解压即用。

**怎么用**：

```bash
<TOOLS_ROOT>/ffuf/ffuf.exe -noninteractive -u http://target.com/FUZZ -w <TOOLS_ROOT>/dict/common.txt -t 20 -mc 200,301,302 -fs 0 -o <OUT>/ffuf.json -of json
```

| 参数 | 含义 |
|---|---|
| `-u ...FUZZ...` | 占位符替换点 |
| `-w` | 字典（**必填**；可 `-w list:W2` 多字典） |
| `-t` | 并发（**默认 40，太高，必须调低**） |
| `-mc` / `-fc` | 匹配 / 排除状态码 |
| `-fs` / `-fw` | 按响应大小 / 字数过滤 |
| `-mr` / `-fr` | 正则匹配 / 排除 |
| `-noninteractive` | **AI 调用必须加**，否则卡在交互提示 |
| `-o` + `-of json` | JSON 输出 |

**坑**：⚠️ **ffuf 不带内置字典**，必须 `-w` 指定（无通用字典时先造小字典或跳过并记录）。不加 `-noninteractive` 会挂住。默认 `-t 40` 易触发 WAF。

---

# §3 全局规则（必读）

## 3.1 限速与并发

所有扫描工具默认值都是"打靶场"量级，实战必须调低：

| 工具 | 默认 | 建议 |
|---|---|---|
| httpx | `-t 50` | `-t 20~30` + `-rl 100` |
| ffuf | `-t 40` | `-t 10~20` |
| EHole | `-t 100` | `-t 30` |
| dirsearch | 适中 | `-t 20` |
| naabu | `-rate 1000` | `-rate 500` 起（护网更低） |
| OneForAll | — | 护网加 `--brute False` |

## 3.2 代理陷阱 ★

**运行环境可能注入全局代理 `HTTP_PROXY`（形如 `http://127.0.0.1:<端口>`）。** 端口号按会话动态分配，**不要依赖任何写死的端口**。判断是否注入了代理：

```bash
echo "$HTTP_PROXY"          # 有值 = 当前注入了代理；空 = 未注入
```

Python 系工具（OneForAll）会继承它，扫内网 / `127.0.0.1` / 访问境外源时请求会被发往代理导致失败。调用前清代理（不依赖端口号，通杀）：

```bash
NO_PROXY=127.0.0.1,localhost HTTP_PROXY= HTTPS_PROXY= <命令>
```

## 3.3 编码

Windows 中文 CLI 工具输出可能为 **GBK**。读取时转码：`iconv -f GBK -t UTF-8`，或 Python `open(..., encoding='gbk', errors='replace')`。按 UTF-8 直读会乱码或抛异常。

## 3.4 红线

- 仅限**书面授权**目标；`.gov` / `.mil.cn` 一律不碰。
- 禁止对目标造成可用性破坏（DoS、删除数据、破坏性 payload）。
- 禁止跨靶标复用凭据/弱口令/攻击路径经验。
- 数据外发前脱敏；报告中的目标单位名称一律模糊化。

---

# §4 路径与运行时

占位符约定（命令中按实际环境替换）：

| 占位符 | 含义 |
|---|---|
| `<TOOLS_ROOT>` | 工具箱根目录（`install.ps1` 默认安装位置） |
| `<OUT>` | 本次任务的输出目录 |
| `<PYTHON>` | Python 解释器（OneForAll 需 Python 3.6+，建议独立虚拟环境） |
| `<TOOLS_ROOT>/dict/` | 自备字典目录（ffuf 用；dirsearch 用内置字典） |

**运行方式速查**：

| 工具 | 运行方式 |
|---|---|
| subfinder / httpx / EHole / crt.sh / naabu / nmap / dirsearch / ffuf | 直跑 exe |
| OneForAll | 需 `cd` 到工具目录，用 `<PYTHON>` 运行 |

---

# §5 合规声明

本手册所列工具仅限用于：**书面授权的安全评估**、**攻防演练**、**自有靶场学习**。

使用方须确保对每个目标具有明确授权，并对自身行为承担全部法律责任。禁止用于任何未授权系统；禁止 `.gov` / `.mil.cn` 目标；禁止造成业务中断或数据破坏。
