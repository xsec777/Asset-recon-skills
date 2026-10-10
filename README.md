<div align="center">

<img src="assets/banner.svg" alt="asset-recon — 全量信息搜集与攻击面测绘" width="100%">

<br>

<img alt="Platform" src="https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&amp;logo=windows11&amp;logoColor=white">
<img alt="Toolkit" src="https://img.shields.io/badge/Toolkit-9%20CLI-3B82F6?style=flat-square">
<img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white">
<img alt="PowerShell" src="https://img.shields.io/badge/PowerShell-5.1%2B-5391FE?style=flat-square&amp;logo=powershell&amp;logoColor=white">
<img alt="Scope" src="https://img.shields.io/badge/Scope-Recon%20only-10B981?style=flat-square">

<br><br>

<b>只做信息搜集，不做漏洞验证与利用。</b><br>
把「公司名 / 组织名 / 主域名 → 攻击面决策」固化为可复现的 AI 工作流。

</div>

---

## 这是什么

一套可独立使用的 **Skill 文档 + 工具编排脚本**。核心思想：**同类工具互补不互替，全跑取并集** —— 用固定管线把分散的搜集动作固化成可复现流程。

| | |
|---|---|
| **输入** | 公司名 / 组织名 / 主域名（+ 授权范围） |
| **输出** | 一份 MD 摘要报告 + 一张 XLSX 资产台账（11 Sheet） |
| **形态** | `SKILL.md` 总编排 + `references/` 方法论文档 + `scripts/` 报告链路 |
| **不含** | 漏洞验证 / 利用、JS 与接口提取、代码审计 |

## 执行管线

<img src="assets/pipeline.svg" alt="8 阶段执行管线" width="100%">

## 覆盖边界

<img src="assets/scope.svg" alt="覆盖范围与排除项" width="100%">

---

## 快速开始

### 1. 前置要求

| 项 | 要求 | 说明 |
|---|---|---|
| 操作系统 | Windows | 工具链为 Windows 预编译包；Linux / macOS 替换为对应二进制即可 |
| PowerShell | 5.1+ | 运行 `install.ps1` |
| Python | 3.9+ | 报告脚本（`pip install openpyxl`）、OneForAll |
| Git | 任意版本 | `install.ps1` 克隆 OneForAll |
| Npcap | 最新版 | naabu 的 SYN 扫描依赖（<https://npcap.com/#download>） |
| 权限 | 管理员 | naabu SYN 扫描需要；无管理员时自动降级 CONNECT 模式，仍可用 |

### 2. 拉取本项目

```bash
git clone https://github.com/xsec777/Asset-recon-skills.git
cd Asset-recon-skills
```

### 3. 一键安装工具箱（9 件套）

```powershell
# 默认安装到 %USERPROFILE%\asset-recon-tools
powershell -ExecutionPolicy Bypass -File install.ps1

# 自定义安装目录
powershell -ExecutionPolicy Bypass -File install.ps1 -Root "D:\Tools\asset-recon"

# 只装指定工具
powershell -ExecutionPolicy Bypass -File install.ps1 -Only subfinder,httpx,nmap
```

脚本会解析各仓库最新 Release 资产，自动下载解压到统一的 `<TOOLS_ROOT>`，并额外拉取一份通用目录字典到 `<TOOLS_ROOT>\dict\common.txt`。

### 4. 交给 AI 执行

把本仓库作为 Skill 使用（`SKILL.md` 为总编排），告诉 AI 目标信息与授权范围即可。产出一份 MD 摘要报告 + 一张 XLSX 资产台账。

## 工具箱（资产搜集 9 件套）

| 工具 | 用途 | 仓库 | 单独安装 |
|---|---|---|---|
| subfinder | 被动子域枚举 | [projectdiscovery/subfinder](https://github.com/projectdiscovery/subfinder) | `.\install.ps1 -Only subfinder` |
| OneForAll | 子域聚合 + 爆破 | [shmilylty/OneForAll](https://github.com/shmilylty/OneForAll) | `.\install.ps1 -Only OneForAll` |
| crt.sh | 证书透明子域（4 源并行） | [az7rb/crt.sh](https://github.com/az7rb/crt.sh) | `.\install.ps1 -Only crt.sh` |
| httpx | 存活探测 + HTTP 指纹 | [projectdiscovery/httpx](https://github.com/projectdiscovery/httpx) | `.\install.ps1 -Only httpx` |
| EHole | 重点系统指纹（OA / VPN / Weblogic） | [EdgeSecurityTeam/EHole](https://github.com/EdgeSecurityTeam/EHole) | `.\install.ps1 -Only EHole` |
| naabu | 快速端口发现（可一段出服务） | [projectdiscovery/naabu](https://github.com/projectdiscovery/naabu) | `.\install.ps1 -Only naabu` |
| nmap | 端口 + 服务版本识别 | [nmap.org](https://nmap.org/download.html) | `.\install.ps1 -Only nmap` |
| dirsearch | 目录爆破（内置字典） | [maurosoria/dirsearch](https://github.com/maurosoria/dirsearch) | `.\install.ps1 -Only dirsearch` |
| ffuf | Web Fuzz（自定义字典） | [ffuf/ffuf](https://github.com/ffuf/ffuf) | `.\install.ps1 -Only ffuf` |

> 各工具的**用途 / 命令 / 参数 / 坑**见 [`references/00-tools-manual.md`](references/00-tools-manual.md)。
> 平台测绘（Quake / FOFA / Hunter）走 API 脚本与浏览器，无需本地工具，见 [`platform-skills/`](platform-skills/)。

---

## 使用要点

### 三条最高优先级铁律

1. **精度分级** —— Quake 只有 `domain:"xxx.com"` 可信；`body` / 无引号搜索大公司误报 70–99%，绝不混入可信集。
2. **密钥管理** —— 所有平台 Key 一律走环境变量，**禁止写死明文、禁止提交进仓库**；浏览器调用须在已登录会话内执行。
3. **Quake 100 条硬上限** —— 单次最多 100 条；`total > 100` 需用「子域名细分 / C 段细分」拼凑全量。

### 平台密钥（可选）

| 平台 | 环境变量 | 说明 |
|---|---|---|
| FOFA（官方日卡） | `FOFA_API_KEY` + `FOFA_ROUTE=3` | [`platform-skills/fofa-api/`](platform-skills/fofa-api/) |
| FOFA（第三方兼容代理） | `FOFOA_API_KEY` | [`platform-skills/fofoapi/`](platform-skills/fofoapi/)，需自备 Key |
| 奇安信 Hunter | `HUNTER_API_KEY` | [`platform-skills/hunter-qianxin/`](platform-skills/hunter-qianxin/) |
| 360 Quake | 浏览器登录态 | [`platform-skills/quake360/`](platform-skills/quake360/) |

### 报告生成

```bash
pip install openpyxl
python scripts/infogather_report.py --target "目标名" --input data.json --output report.xlsx \
    --tools "Hunter鹰图,crt.sh,naabu,nmap"
```

---

## 目录结构

```
Asset-recon-skills/
├── SKILL.md                          总编排（全量管线 + 精度铁律 + 执行铁律 + 各维度要点）
├── README.md                         本文件
├── install.ps1                       工具箱一键部署脚本（9 件套 → <TOOLS_ROOT>）
├── assets/                           README 配图（SVG，明暗自适应）
├── references/
│   ├── 00-tools-manual.md            ★ 工具链手册（9 件套：用途 / 命令 / 参数 / 坑）
│   ├── 01-distill-notes.md           蒸馏取舍与来源记录
│   ├── 02-seed-collection.md         三件套采集（子域 / 端口 / 目录）
│   ├── 03-expansion-methodology.md   资产展开 9 维度 + 六阶段
│   ├── 04-equity-penetration.md      股权穿透
│   ├── 05-edge-asset-six-dimensions.md 边缘资产六维关联
│   ├── 06-supply-chain.md            供应链发散打法
│   ├── 07-mapping-platforms.md       三平台选型 + 精度分级
│   ├── 08-report-format.md           报告格式（MD 摘要 + xlsx 台账）
│   ├── 09-fingerprint.md             认指纹方法
│   ├── 10-port-service.md            扫端口 / 摸服务方法
│   ├── 11-search-engine-dorks.md     搜索引擎 dork 速查
│   ├── 13-multitype-assets.md        全资产类型覆盖方法 + 自检清单
│   ├── table-structure.json          SRC 综合资产台账结构模板（机读 Schema）
│   └── oneforall_setting.py          OneForAll 国内可达模块配置参考
├── platform-skills/                  测绘平台接入（Quake / FOFA / Hunter）
└── scripts/                          报告链路 + 平台 API 封装 + DNS 解析
```

---

## 免责声明

本仓库**只做信息搜集（攻击面测绘）**，**不做漏洞验证与利用**。

仅用于**书面授权**的渗透测试与红队演练；禁止对未授权目标实施任何探测；主动扫描（端口 / 服务）务必在授权范围内进行；禁止 `.gov` / `.mil.cn` 目标。使用者须对自身行为承担全部法律责任。
