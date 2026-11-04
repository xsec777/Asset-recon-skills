# 种子采集方法链（三件套）

本文是 SKILL.md「阶段 1：种子采集」的完整展开，把子域名、端口、目录三件套的采集方法、
工具与数据源落到可操作层面。三件套产出的是"种子"，阶段 2 降噪、阶段 3 判断、阶段 4–5 展开
都建立在种子之上。基础采集做不扎实，后面展开再花哨也是巧妇难为无米之炊。

---

## 0. 目标类型与采集入口

不同种子类型决定后续打法，采集前先明确手里有哪类目标：

| 目标类型 | 例子 | 直接产出 | 后续入口 |
|---|---|---|---|
| 主域名 | `target.com` | 子域 + 证书 SAN | 子域名探测 → 端口扫描 |
| 单域名/IP | `api.target.com` / `1.2.3.4` | 端口 + Web 服务 | 端口扫描 → 目录爆破 → 展开 |
| IP 段/CIDR | `10.0.0.0/16` | 存活 IP + 端口 | 端口扫描 → 服务指纹 |
| 证书/指纹 | 某 SAN / favicon / 自研框架指纹 | 同源资产族 | 网空引擎反查 → 展开 |
| 组织名 | "目标科技" | 备案域名 + 公众号/小程序 | 备案查询 → 子域 + 客户端硬编码 |

多数实战从「主域名」或「单域名/IP」起步，CIDR 多见于内网/攻防演练授权段。

---

## 0.1 组织名起步：企业资产收集四源（公司名 → 域名/IP 种子）

拿到的是公司官网/公司名而不是一串子域时，先把"组织"铺成"资产"再进三件套。四源并行，最后汇总去重：

**① 工商资产平台双开：爱企查 + 风鸟**
- 爱企查（aiqicha.baidu.com）：资产数据全，部分功能收费；风鸟（riskbird.com）：免费，两者搭配互补。
- 风鸟额外支持**搜索 APP 资产**——移动端是官网之外最容易被漏掉的资产面。

**② ICP 备案系统（beian.miit.gov.cn）**
- 公司名 → 查出**备案号** + 备案域名/网站，顺带覆盖**小程序、APP** 备案记录。
- 拿到备案号后再反查搜索引擎（备案号是强关联键，比公司名搜索噪声小得多），导出域名。

**③ 无影（TscanPlus，含 MCP）**
- **多搜索引擎聚合**功能：一次跑多个搜索引擎并统一导出域名资产，省去逐平台手工查询，覆盖面与效率双收。
- 企业关联资产爬取（备案、子公司、微信公众号、小程序等）统一走**无影 MCP**（`info_scan`：域名/公司名 →
  备案、子域、历史 IP、企业信息），不必另装 ENScan。
- 无影 = TscanPlus 体系（GUI 与 MCP/CLI 共享 `config.yaml`/`config.db`），MCP/CLI 操作手册：
  `<TOOLS_ROOT>\A-Resouces\skills\TscanPlus-skill`（宿主已注册 `tscanplus` 技能）。

**④ 汇总去重**
- 各源结果整理后与本节后续收集到的站点域名**合并去重**，形成初始主域清单，再喂给 §1 子域名合查与三平台测绘。

---

## 1. 子域名探测

### 1.1 被动收集（优先，零发包、不触发 WAF）

被动源利用别人已经扫过/存过的数据，速度快、隐蔽、常能捞出主动爆破找不到的内部域名。

**证书透明度日志（CT Log）**
- crt.sh（`https://crt.sh/?q=%.target.com`）、Censys、Google CT、Entrust 等。
- **本机已装本地版 crt.sh**：`<TOOLS_ROOT>/crt.sh/crt.sh.exe`（4 源并行、无 key、单二进制，比网页查询更快且可管道给 httpx）。优先用本地版，网页查询作兜底。
  ```bash
  <TOOLS_ROOT>/crt.sh/crt.sh.exe -d target.com -f json -o crtsh.json
  <TOOLS_ROOT>/crt.sh/crt.sh.exe -d target.com -q | <TOOLS_ROOT>/httpx/httpx.exe -silent
  <TOOLS_ROOT>/crt.sh/crt.sh.exe -O "Target Technology Co., Ltd"
  ```
- 价值：一张证书 SAN 字段常列一堆内部域名（`grafana.internal`、`test-api`、`jenkins-ci`），
  直接暴露内部拓扑，且 CT 日志全网可查——开发者申请证书时主动暴露。
- 用法：拉全量 SAN → 去重 → 区分外部可达与内部域名（内部域名进展开维度 3，作为影子资产线索）。

**网空 / 搜索引擎（Fofa / Hunter / Shodan / ZoomEye / Quake）**
- 语法差异大但核心两类：
  - 按域名：`domain="target.com"`（Fofa/Hunter 会列出该域下所有已知子域与 IP）。
  - 按证书：`cert="target.com"`（覆盖那些没用主域做域名的资产，常捞出边缘系统）。
  - 按 ICP/组织：Fofa `org="目标科技"`、Hunter 备案查询，反查同组织名下其他域名。
- 价值：不仅能拿子域，还能直接拿"开放 Web 服务 + 端口 + title + 指纹"，是连接三件套的捷径。

**被动 DNS / 威胁情报**
- SecurityTrails、PassiveDNS、Virustotal、DNSDB、RiskIQ。
- 价值：历史解析记录——现在指向 CDN 的域名，半年前可能直连过内网 IP，那个 IP 现在可能还开着
  （见展开维度 3 被动 DNS）。

**第三方聚合源**
- subfinder 内置数十个数据源（alienvault、github、fullhunt、netlas、threatcrowd 等），
  一条命令聚合，是被动收集的省力入口。

### 1.2 主动爆破（补被动源漏掉的冷门子域）

被动源覆盖不到新起/冷门/未入索引的子域，靠字典枚举补全。

- **工具**
  - `subfinder`：被动聚合为主，速度快。
  - `amass`：主动（字典+暴力+排列组合）+ 被动，覆盖最全但慢。
  - `oneforall`：综合型，内置大量接口。
  - `dnsx` / `puredns`：解析验证、去泛解析、通配符识别。
  - 本机已装工具的路径与命令速查见 `12-local-tools.md`。
- **字典策略（质量决定上限）**
  - 通用字典（开源大词表：dimensions、dnspop、shubs 等）。
  - 行业/目标定制字典：从已发现子域的命名规律反推（如 `env.service`、`region-app`、`app-XX`）。
  - 词根来自泄漏源：源码/配置/JS 里出现的子域词根（见展开维度 3/5，开发活动痕迹是词根金矿）。
- **排列组合**：已发现子域的前缀/后缀做交叉变异（`test-`、`api-`、`old-`、`v2-`）。

### 1.3 后处理（必须做，否则带噪声进阶段 2）

1. **解析验证**：只保留能解析到 IP 的子域（dnsx），剔除空响。
2. **泛解析处理**：对随机子域（如 `asdfzxcv.target.com`）探活，若也解析成功即存在通配符，
   需把"任意子域都返回同一 IP"的噪声剔除，避免误判真实资产。
3. **IP 集合收集**：每个子域解析出的 A/AAAA 记录汇总成 IP 清单，进入端口扫描阶段。
4. **分层标注**：外部可达（公网 IP）/ 内部（私有段 IP）/ CDN 后（需找真实源站）三类分开标。

### 1.4 合查（OneForAll + 空间引擎）

实战主用组合——两路独立数据面，取并集后去重，单路漏的另一路兜底：

1. **OneForAll**：主域名批量跑（`--targets domains.txt`），字典爆破 + 聚合源一起出。
2. **空间引擎**：FOFA/Quake/Hunter 按主域查询的子域结果（`domain="target.com"`）。
3. **两路合并去重**后再进 §1.3 后处理（解析验证/去泛解析/IP 集合）。

> 也可用无影（TscanPlus）`subdomain_scan`（字典+可选 API）作为补充路数，操作见 `<TOOLS_ROOT>\A-Resouces\skills\TscanPlus-skill`。

---

## 2. 端口扫描

### 2.1 全端口原则

**只扫 Top 1000 会漏掉大部分藏起来的东西。** 管控台类（Nacos 8848、Apollo 8070）、
调试监控类（pprof 6060、ES 9200、JMX 1099）、业务自起的高位端口 HTTP 服务（8000–65535 任意端口），
全在 Top 1000 之外。默认打 **1–65535 全端口 TCP**，关键主机补 UDP。

### 2.2 工具链与流程

- **全端口高速扫描**：tscanplus MCP `ip_scan` 先打全端口，快速拿到"开放端口列表"（naabu 已从本机删除）。
  - 示例：`mcp__tscanplus__ip_scan(target="<target>", ports="1-65535", thread=600)`
- **服务/版本识别**：对端口发现结果用 `nmap -sV -sC` 做精细识别，拿 banner 与中间件类型。
  - 示例：`nmap -sV -sC -p <open_ports> <target> -oA nmap_out`
- **UDP 补扫**：对关键主机（尤其是内网/攻防演练段）补 `nmap -sU`，重点 SNMP 161、mDNS 5353、服务发现端口。
- **HTTP 探测**：对每个开放端口跑 `httpx`，识别是否 Web 服务、拿 title/server/技术栈，
  产出"开放 Web 端口清单"（URL 种子）直接喂给阶段 2 降噪与阶段 4 展开。
  - 示例：`httpx -l open_ports.txt -title -tech-detect -status-code -o web_services.txt`

### 2.3 速率与隐蔽

- 授权攻防演练 / 内网：可调高速率，尽快出结果。
- SRC / 公网未授权目标：注意速率限制与分块，避免触发封禁；必要时降速、换源 IP、错峰。
- 大目标（超大型 SRC）先做 Top 1000 粗筛，再对重点资产全端口精扫，平衡效率与覆盖。

### 2.4 产出

- 每 IP 的「开放端口 → 服务/版本/是否 Web」映射表。
- 开放 Web 服务清单（scheme://host:port，含 title 与技术栈），这是后续展开的核心 URL 种子。

### 2.5 IP 网段归并与空间引擎反哺

端口/测绘拿到的零散 IP 资产不要止于点，先归并成段、再反哺回空间引擎扩面：

1. **归并网段**：把各手法收集到的 IP 资产丢进无影等工具的"资产整理"功能，自动聚合成 IP 网段（C 段/20 段）。
2. **空间引擎按段扩面**——目标在网段里往往不止一台暴露资产，FOFA 示例：
   ```
   ip="69.197.157.0/24" && is_domain=true
   ip="69.197.157.1/20"
   ```
   `is_domain=true` 只留有域名解析的存活资产，直接捞出同段更多域名资产。
   ⚠️ `is_domain` 仅官方 FOFA 支持，**第三方 fofoapi 主用线不支持**——本线直接 `ip="x.x.x.0/24"`，
   存活过滤交给 httpx 后处理（差异清单见 `platform-skills/fofoapi/README.md`）。
3. **归属闸（轻量快筛，默认同靶标）**：同段资产大概率同靶标——反查结果**默认收账**（source 记 `ip-reverse`），
   只做一眼级轻校验（ICP / 证书主体 / 标题指纹）：命中目标主体或无明显反证 → 直接进台账照测；
   仅**明显第三方**（云厂商控制台、无关大厂、公共组件）→ 标「疑似-待确认」只记录不探测。
4. 新捞到的域名回流 §1 子域名清单，形成"IP → 段 → 域名"的反哺闭环。

---

## 3. 目录 / 路径爆破

### 3.1 定位：只爆一级技术目录 + 框架默认路径

**这是三件套里最易被误解的一环。** 一级目录是技术结构（命名通用、字典能爆），二级及以下目录是业务逻辑
（命名企业自定义、爆破命中率趋零，靠"读不爆"，见展开维度 1）。所以目录爆破的定位是：
**捞出技术骨架与框架默认暴露面，不指望它命中业务接口。**

### 3.2 工具与字典

- 工具：`ffuf`（快、灵活）、`feroxbuster`（递归友好）、`gobuster`（稳定）、`dirsearch`（老牌）。
  - 示例：`ffuf -u https://target.com/FUZZ -w dict.txt -t 50 -mc 200,201,204,301,302,307,403,405,500`
- 字典分层：
  - 通用技术字典：admin / login / test / api / upload / static / assets / .git / .env / backup 等。
  - 框架默认路径字典：
    - Spring：`/actuator`、`/swagger-ui.html`、`/v2/api-docs`、`/v3/api-docs`、`/druid`
    - PHP：`/phpinfo.php`、`/admin`、`/index.php`
    - 通用：`/console`、`/manage`、`/robots.txt`、`/crossdomain.xml`、`/.well-known/`
- 递归：对命中一级目录适度递归（深度 1–2），不深爆业务路径（深爆交给读 JS）。

### 3.3 敏感文件配套探测

目录爆破同时探常见"白送"敏感文件：
- 代码仓库泄漏：`.git/`、`.svn/`、`.hg/`
- 配置泄漏：`.env`、`.env.backup`、`config.php`、`web.config`、`application.yml`
- 备份/临时：`*.bak`、`*.sql`、`*.zip`、`~`、`.swp`
- 文档/接口：`robots.txt`、`sitemap.xml`、`crossdomain.xml`、`/api/docs`

### 3.4 切换信号（关键）

探测到现代前后端分离架构——首页是单 div 挂载点 + 一堆 JS bundle，API 是 `/api/v1/xxx` REST 风格——
**业务接口字典命中率趋零，立即切"读 JS"模式（展开维度 1/2），别在目录爆破上耗。**
目录爆破仅在老系统/经典架构（PHP/JSP 单体、早期 SSH）下对业务接口有实际命中率。

---

## 4. 三件套的串联与产出格式

### 4.1 单域名目标的标准流水线

```
主域名 target.com
  └─ 子域名探测（被动+主动）→ 子域清单
       └─ 解析验证 + 去泛解析 → 子域:IP 映射
            └─ 端口扫描（全端口）→ 每 IP 开放端口
                 └─ 服务指纹 + HTTP 探测 → 开放 Web 服务清单（URL 种子）
                      └─ 目录爆破（一级技术目录）→ 路径种子
                           └─ 进入阶段 2 降噪
```

### 4.2 单 IP / CIDR 目标的标准流水线

```
IP / CIDR
  └─ 存活探测（ICMP/TCP）→ 存活 IP
       └─ 全端口扫描 → 开放端口
            └─ 服务指纹 + HTTP 探测 → Web 服务清单 + 非 Web 服务（中间件/数据库/管控台）
                 └─ 目录爆破（Web 服务）→ 路径种子
                      └─ 反查 PTR / 证书 SAN → 关联域名（进子域维度闭环）
                           └─ 进入阶段 2 降噪
```

### 4.3 建议产出格式

三件套结果统一成结构化清单，便于阶段 2 降噪与阶段 5 编排关联：

```csv
asset_id,type,host,port,service,version,title,tech,fingerprint,source
# type: subdomain | ip | url | path
# source: crtsh,fofa,subfinder,tscanplus-ip_scan,nmap,httpx,ffuf,...
```

- `fingerprint` 字段（title + favicon hash + 响应头组合 + 报错页特征）是阶段 2.3 去重与
  阶段 5 供应链同指纹关联的关键，采集阶段就要开始记。
- `source` 字段保留线索来源，便于后续判断哪些资产是"被动发现的影子资产"，优先进展开维度 3。

---

## 5. 常见坑

- **只扫 Top 1000**：漏掉高位端口 HTTP 服务与管控台类，攻击面直接砍半。务必全端口。
- **只做主动爆破不做被动**：冷门/内部子域漏掉，且发包易触发 WAF。被动优先、主动补充。
- **不做泛解析处理**：把 `*.target.com` 误判为真实资产，噪声进后续阶段。
- **目录爆破深爆业务路径**：在现代架构下命中率趋零，纯耗时间。确认架构后切读 JS。
- **采集完不解析验证**：带大量空响进降噪，浪费阶段 2 的判断精力。
- **丢了指纹与来源**：去重（阶段 2.3）和供应链关联（阶段 5）依赖这两个字段，采集阶段就要落。
