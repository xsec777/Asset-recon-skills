# 本地工具速查（本机已装·信息搜集类）

> 本机工具根目录 `<TOOLS_ROOT>/`，与 SKILL.md 管线各阶段一一对应。
> 本文是**速查卡**：路径 + 一条常用命令 + 关键坑。完整决策表（全跑原则/任务导向选型/13 张工具卡片·信息搜集版）
> 以同目录 `references/toolGuide.md` 为正本（2026-10-01 起随本包维护），冲突以正本为准。
> 生成日期 2026-09-28，工具升级后先核对路径再执行。

## 0. 范围边界（先读）

- **JS 深度分析（转子女神）不在本包管线内**——JS 深度分析属后续针对具体站点
  渗透时的动作（下游渗透链路），本包只做到"资产清单 + 存活 + 指纹 + 端口 + 目录"为止；
  URLFinder / LinkFinder 作 URL/接口静态提取保留在本包（见 `toolGuide.md` §2 E2 / E3）。
- **fscan**（`fscan/ori/fscan-nolocal.exe`）为内网横向工具，属渗透阶段，本包不调用。
- **webfinder / ICPquery** 为 GUI/Web 服务程序，无 CLI，AI 勿尝试调度（需人工）。

## 1. 子域收集（SKILL.md 阶段 1）

| 工具 | 路径 | 一句话 |
|---|---|---|
| subfinder | `<TOOLS_ROOT>/subfinder/subfinder.exe` | 被动源聚合 |
| OneForAll | `<TOOLS_ROOT>/OneForAll/oneforall.py` | 字典爆破+聚合源 |
| crt.sh | `<TOOLS_ROOT>/crt.sh/crt.sh.exe` | 证书透明日志，4 源并行 |

```bash
subfinder.exe -d example.com -all -o out/subs.txt          # -dL 列表批量；纯被动
# OneForAll 必须 cd 到目录、且只能用系统 python（见下方坑 1）
cd <TOOLS_ROOT>/OneForAll
NO_PROXY=127.0.0.1,localhost HTTP_PROXY= HTTPS_PROXY= \
  python oneforall.py --target example.com --port small run
# 批量（--targets 接列表文件）
python oneforall.py --targets domains.txt --port small run
# 或直接用封装好的包装脚本（已固化下方全部坑，路径 <TOOLS_ROOT>/OneForAll/ofa.sh）
./ofa.sh -d example.com        # 单域（含爆破）
./ofa.sh -f domains.txt        # 批量
./ofa.sh check                # 环境自检（依赖 / fofa key 是否就绪）
crt.sh.exe -d example.com -f json -o out/crtsh.json        # -q 静默可管道 httpx；-O "组织名" 按主体搜
```

**坑（OneForAll 必看，漏一条就跑不通 / 跑不完）**：
1. **解释器只能用系统 python `python`**：全部依赖装在该环境 site-packages（`__pycache__` 印记 `cpython-310`）。**绝不能用 managed python 3.13**（干净环境缺 `dnspython`/`bs4`/`requests` → 直接 ModuleNotFoundError）。探测依赖时要认**导入名**而非 pip 包名：`dnspython`→`dns`、`beautifulsoup4`→`bs4`、`PyYAML`→`yaml`、`pillow`→`PIL`，否则会误报"缺依赖"。
2. **必须 `cd` 到工具目录再跑**：脚本用相对路径加载 `config/`、写 `results/`，不在目录内会找不到配置 / 导出。
3. **`--port` 只接受 `small|medium|large`**：传 `none` 会报 "The specified request port range is incorrect" 并回退只扫 80；想跳端口扫描应省略该参数，不要传 `none`。
4. **国内不可达模块会拖死任务（最关键性能坑）**：默认 `config/setting.py` 里 `enable_all_module=True`，google/yahoo/ask/yandex 等模块逐个连接超时——实测 **GoogleQuery 单模块空耗 ~130s、0 结果**，单域 180s 都跑不完被 timeout 杀（EXIT 124）。修复：设 `enable_all_module=False` + `enable_partial_module=[27 个国内可达模块]`（crtsh/certspotter/chinaz/ip138/百度云观测/360 千寻/rapiddns/hackertarget/riddler/dnsdumpster/netcraft/sitedossier/anubis/robtex/sublist3r/fullhunt + baidu/bing/360/sogou/gitee + **fofa_api（`config/api.py` 内 `fofa_api_key` 已内置）** + dnsquery 5 个）；超时 `(13,27)`→`(5,10)`；`enable_check_version=False`。改后单域 **EXIT:0、~2 分钟**、子域数翻倍，且 CSV `source=Brute` 证明**爆破模块生效**——这是 OneForAll 相对 subfinder 的核心增量（subfinder 纯被动、不含爆破）。
5. **产出是 `results/<domain>.csv`**（非 sqlite3，`result.sqlite3` 只是内部中间库）。**合并入库前务必按根域白名单过滤** `results/`：目录里混有大量历史无关结果（xpeng/zhihu/alipay…），不过滤会污染本次台账。
6. **通配符 / wildcard 塌缩**：`Brute`/`Altdns` 对 `*.xxx.cn` 统一门户会产出上千个同标题子域（如 `087.sjsedu.net.cn` 序列），实际只映射到极少数 IP。入库时**按去重 IP 塌缩**（保留真实攻击面节点 + 标注"通配符"），**不要展开成上千条噪声**——否则单单位台账被撑爆、排名失真。
7. 三者（subfinder / OneForAll / crt.sh）为**互补**数据源，**全跑取并集**；护网期若不想激进出站爆破可加 `--brute False`，但会损失爆破增量（坑 4 的 fofa_api 被动源仍保留）。

## 2. 存活探测 + 指纹（阶段 1 收口 / 阶段 2）

| 工具 | 路径 | 一句话 |
|---|---|---|
| httpx | `<TOOLS_ROOT>/httpx/httpx.exe` | 批量探活+HTTP 指纹 |
| EHole | `<TOOLS_ROOT>/EHole/EHole_windows_amd64.exe` | 重点系统识别（OA/VPN/Weblogic） |

```bash
httpx.exe -l out/subs.txt -title -status-code -tech-detect -content-length -t 30 -rl 100 -o out/alive.txt
EHole_windows_amd64.exe finger -l out/alive.txt -t 30 -o out/ehole.json
```

**坑**：httpx 默认 50 线程太猛，务必 `-t 30 -rl 100`；EHole `-o` 仅支持 .json/.xlsx，后缀写错**静默失败**。

## 3. 端口 / 服务（阶段 3，仅授权范围）

| 工具 | 路径 | 一句话 |
|---|---|---|
| tscanplus ip_scan | 宿主 MCP（无本地二进制） | 快速端口发现，已替代删除的 naabu |
| nmap | `<TOOLS_ROOT>/nmap/nmap.exe` | 服务/版本精识别（流水线后半段） |

```bash
# 端口发现走 tscanplus MCP：mcp__tscanplus__ip_scan(target="1.2.3.4", ports="1-65535")
nmap.exe -sV -sS -Pn -T3 -p 1-65535 --open 1.2.3.4 -oX out/nmap.xml
```

**坑**：naabu 已从本机删除（2026-10-22），端口发现改用 tscanplus MCP `ip_scan`；端口发现→服务识别是**同一流水线两段**，不是二选一；nmap 用 `-T3`，`-T4/T5` 漏端口易被封。

## 4. 目录爆破（阶段 1 三件套之一，仅一级）

| 工具 | 路径 | 一句话 |
|---|---|---|
| dirsearch | `<TOOLS_ROOT>/dirsearch/dirsearch-v0.5.0-windows-x64-threaded.exe` | 内置 12296 条字典，零依赖 |
| ffuf | `<TOOLS_ROOT>/ffuf/ffuf.exe` | 自定义字典+复杂过滤 |

```bash
dirsearch-v0.5.0-windows-x64-threaded.exe -u http://target.com -e php,html,js,asp,aspx,jsp,json -t 20 -x 400,403,404,429 -O json -o out/dirsearch.json
ffuf.exe -noninteractive -u http://target.com/FUZZ -w E:/dict/common.txt -t 20 -mc 200,301,302 -fs 0 -o out/ffuf.json -of json
```

**坑**：dirsearch 务必 `-x` 过滤 404 噪声；ffuf **不带内置字典**（`-w` 必填，本机暂无通用目录字典，无字典就跳过并记录），
`-noninteractive` 不加会卡死，`-t` 默认 40 必调低。

## 5. 无影（TscanPlus）一体化平台（跨阶段）

无影 GUI 与 TscanPlus CLI/MCP **同源**（共享 `config.yaml`/`config.db`），一条链顶多件散装工具。
操作手册：`<TOOLS_ROOT>\A-Resouces\skills\TscanPlus-skill`（宿主已注册 `tscanplus` 技能，MCP 工具直接可用）。

| 管线阶段 | MCP 工具 | 对应能力 |
|---|---|---|
| 企业资产四源（§0.1） | `info_scan` | 域名/公司名 → 备案、子域、历史 IP、企业信息 |
| 测绘聚合 | `cyber_search` | Hunter/FOFA 等空间测绘（引擎在 config.yaml） |
| 子域合查 | `subdomain_scan` | 字典 + 可选 API |
| 端口/服务 | `ip_scan` | IP/CIDR、存活、端口、服务指纹 |
| 探活+指纹 | `url_scan` | 批量 URL 指纹、Title |
| 目录爆破 | `dir_scan` | 路径爆破，可自定义字典 |

**纪律**：无影 MCP 为**单项目单任务**——多目标合并进一次调用，不并行多任务（闸门等 15 秒超时）；
`poc_scan`/`pwd_crack`/`js_scan`/`ak_verify`/`jwt_*` 属渗透阶段能力，**不在本包管线内**。

## 6. 全局规则（Python 系工具通用）

```bash
# 清代理再跑（本会话注入的 HTTP_PROXY 会让 Python 系工具请求发往代理而失败）
NO_PROXY=127.0.0.1,localhost HTTP_PROXY= HTTPS_PROXY= <命令>
```

- Python 运行时统一用 `python`；OneForAll 等自含相对依赖的工具必须 cd 到工具目录再跑。
- 中文 CLI 输出多为 **GBK**，读取转码：`iconv -f GBK -t UTF-8`。
- 同类工具互补不互替：决策表列出几个就跑几个，结果取并集去重；跳过必须留痕（报错/依赖缺失/无场景）。
