<div align="center">

<img src="assets/banner.svg" alt="asset-recon — 全量信息搜集与攻击面测绘" width="100%">

<br>

<img alt="Platform" src="https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&amp;logo=windows11&amp;logoColor=white">
<img alt="Toolkit" src="https://img.shields.io/badge/Toolkit-14%20CLI%20Tools-3B82F6?style=flat-square">
<img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white">
<img alt="PowerShell" src="https://img.shields.io/badge/PowerShell-5.1%2B-5391FE?style=flat-square&amp;logo=powershell&amp;logoColor=white">
<img alt="Scope" src="https://img.shields.io/badge/Scope-Recon%20only-10B981?style=flat-square">

<br><br>

<b>只做信息搜集，不做漏洞验证与利用。</b><br>
把「公司名 / 组织名 / 主域名 → 攻击面决策」固化为高可复现的自动化工作流。

</div>

---

## 📌 项目定位

一套工业级实战导向的 **Skill 编排体系 + 资产管线自动化工具链**。核心思想：**同类工具互补不互替，全跑取并集；精度严格分级；闭环生成结构化台账**。

| 维度 | 说明 |
|---|---|
| **输入** | 公司名 / 组织名 / 主域名（+ 书面授权范围） |
| **产出** | **实战交付三件套**：`report.xlsx`（11-Sheet 全景资产台账）+ `report.targets.csv`（标准目标流转表）+ `report.md`（执行摘要） |
| **形态** | `SKILL.md` 总编排 + `references/` 深度方法论库（14篇）+ `scripts/` 自动化处理管线 |
| **边界** | 只做全量资产测绘与攻击面盘点，严格不含漏洞利用、越权测试与破坏性扫描 |

---

## 🏗️ 执行管线与边界

### 8 阶段执行管线
<img src="assets/pipeline.svg" alt="8 阶段执行管线" width="100%">

### 覆盖范围与排除项
<img src="assets/scope.svg" alt="覆盖范围与排除项" width="100%">

---

## 🚀 快速上手

### 1. 前置依赖

| 组件 | 要求 | 用途说明 |
|---|---|---|
| **Windows / Linux** | 跨平台 | 脚本默认提供 Windows 自动化安装；Linux 替换对应 CLI 二进制即可 |
| **PowerShell** | 5.1+ | 运行 `install.ps1` 一键部署工具包 |
| **Python** | 3.9+ | 运行报告生成管线（`pip install openpyxl`）及 OneForAll |
| **Git** | 任意版本 | 克隆仓库与辅助工具 |
| **Npcap** | 最新版 | `naabu` SYN 高速扫描底层依赖（未安装时自动平滑降级至 CONNECT 模式） |

### 2. 拉取项目与部署

```bash
git clone https://github.com/xsec777/Asset-recon-skills.git
cd Asset-recon-skills
```

### 3. 一键安装工具箱

```powershell
# 默认部署至 %USERPROFILE%\asset-recon-tools
powershell -ExecutionPolicy Bypass -File install.ps1

# 自定义安装目录
powershell -ExecutionPolicy Bypass -File install.ps1 -Root "D:\Tools\asset-recon"

# 按需安装指定核心工具
powershell -ExecutionPolicy Bypass -File install.ps1 -Only subfinder,httpx,nmap
```

---

## 🧰 资产搜集工具矩阵

| 分类 | 核心工具 | 角色与实战定位 | 手册索引 |
|---|---|---|---|
| **子域挖掘** | `subfinder` · `OneForAll` · `crt.sh` | 被动源聚合 + 暴力枚举 + 证书透明日志（四源并行） | [`references/02-seed-collection.md`](references/02-seed-collection.md) |
| **探活与指纹** | `httpx` · `EHole` | 存活识别、HTTP Title/CDN、OA/VPN/WebLogic 等重点资产指纹 | [`references/09-fingerprint.md`](references/09-fingerprint.md) |
| **端口与服务** | `naabu` · `nmap` | 高速 SYN 端口发现 + 核心服务/版本精细指纹 | [`references/10-port-service.md`](references/10-port-service.md) |
| **目录与路径** | `dirsearch` · `ffuf` | 内置 1.2w 字典爆破 + 自定义词典高速 Web Fuzz | [`references/00-tools-manual.md`](references/00-tools-manual.md) |
| **URL与接口提取** | `URLFinder` · `LinkFinder` · `katana` | 静态页面与 JS 接口路径提取、全量 URL 溯源 | [`references/toolGuide.md`](references/toolGuide.md) |
| **空间测绘平台** | 360 Quake · FOFA · 奇安信 Hunter | 网络空间资产测绘，支持 API 调用与浏览器登录态提取 | [`platform-skills/`](platform-skills/) |

> 详细参数对照、避坑要点与决策流程见 [`references/toolGuide.md`](references/toolGuide.md) 与 [`references/00-tools-manual.md`](references/00-tools-manual.md)。

---

## ⚡ 实战方法论与铁律

1. **精度分级铁律**：平台测绘只有 `domain:"xxx.com"` 为强可信资产；模糊搜索在大型企业场景存在 70%~99% 误报，严格做隔离降噪。
2. **密钥安全隔离**：所有商业测绘 API Key 一律走系统环境变量（`HUNTER_API_KEY`、`FOFA_API_KEY` 等），严禁明文入库。
3. **Quake 硬上限拆解**：针对单次最多 100 条限制，管线通过子域分段与 C 段划分拼接实现全量获取。
4. **全资产类型盘点**：不仅限于 Web 与 IP，覆盖小程序、APP、公众号、企业微信、开放接口、云存储 Bucket 与证书资产。

---

## 📊 自动化报告产出

```bash
# 依赖准备
pip install openpyxl

# 运行报告渲染管线
python scripts/infogather_report.py \
    --target "目标单位" \
    --input data.json \
    --output report.xlsx \
    --tools "Hunter,crt.sh,naabu,nmap"
```

产出物为规范的 **11-Sheet Excel 资产台账**（符合 `references/table-structure.json` 架构规范）及配套 Markdown 决策简报。

---

## ⚖️ 免责声明

本仓库所有文档、工具脚本与流程规范仅用于**受合法书面授权的安全测试与资产治理**。严禁针对非授权目标实施主动扫描与数据嗅探。使用者应自行遵守所在司法辖区的网络安全法规并承担相应法律责任。
