<div align="center">

<img src="assets/banner.svg" alt="asset-recon — 全量信息搜集与攻击面测绘" width="100%">

<br>

[![CI](https://github.com/xsec777/Asset-recon-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/xsec777/Asset-recon-skills/actions/workflows/ci.yml)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-0078D6?style=flat-square)](./install.ps1)
[![Installer](https://img.shields.io/badge/Auto%20Deploy-9%20Core%20CLI%20Tools-3B82F6?style=flat-square)](./references/00-tools-manual.md)
[![Guide](https://img.shields.io/badge/Tool%20Guide-14%20Entries-6366F1?style=flat-square)](./references/toolGuide.md)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](./requirements.txt)
[![Scope](https://img.shields.io/badge/Scope-Recon%20Only-10B981?style=flat-square)](./SECURITY.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)](./LICENSE)

<br>

**[中文](./README.md) · [English](./README.en.md)**

<br>

<b>只做信息搜集，不做漏洞验证与利用。</b><br>
把「公司名 / 组织名 / 主域名 → 攻击面全景台账」固化为高可复现、schema 驱动的自动化工作流。

</div>

---

## 项目定位

一套面向授权安全评估与资产治理的 **Skill 编排体系 + 资产管线自动化工具链**。核心原则：**同类工具互补取并集、资产精度严格分级、严格守住 Recon-Only 边界、交付标准三件套**。

| 维度 | 说明 |
| --- | --- |
| **输入** | 公司名 / 组织名 / 主域名（须取得明确书面授权） |
| **交付三件套** | `report.xlsx`（11-Sheet 全景台账）+ `report.targets.csv`（13 列原子目标流转表）+ `report.md`（执行摘要） |
| **仓库组成** | [`SKILL.md`](./SKILL.md) 总编排 + [`references/`](./references/)（15 篇方法论与手册 + 2 份配置/Schema 模板）+ [`platform-skills/`](./platform-skills/)（4 个平台 Skill）+ [`scripts/`](./scripts/)（9 个管线脚本） |
| **安全边界** | 仅覆盖被动测绘、授权资产发现、指纹/端口识别与台账汇总；不含漏洞利用、弱口令爆破或破坏性测试 |

---

## 执行管线与覆盖范围

### 8 阶段执行管线
<img src="assets/pipeline.svg" alt="8 阶段执行管线" width="100%">

### 覆盖范围与排除项
<img src="assets/scope.svg" alt="覆盖范围与排除项" width="100%">

---

## 快速上手

### 1. 前置依赖

| 组件 | 要求 | 用途说明 |
| --- | --- | --- |
| **Python** | 3.9+ | 运行报告转换与渲染管线（`pip install -r requirements.txt`）及 OneForAll |
| **PowerShell** | 5.1+ | 运行 [`install.ps1`](./install.ps1) 与 [`scripts/infogather_dns.ps1`](./scripts/infogather_dns.ps1)（均使用 UTF-8 BOM） |
| **Git** | 任意版本 | 克隆本仓库与 `OneForAll` |
| **Npcap**（可选） | 最新版 | `naabu` SYN 高速扫描底层依赖；未安装时自动降级 CONNECT 模式 |

### 2. 部署工具箱（9 件套自动安装 + `dict/common.txt`）

```powershell
git clone https://github.com/xsec777/Asset-recon-skills.git
cd Asset-recon-skills
pip install -r requirements.txt

# 默认部署至 %USERPROFILE%\asset-recon-tools（或通过 ASSET_RECON_TOOLS 指定）
powershell -ExecutionPolicy Bypass -File install.ps1

# 自定义目录 / 按需安装（支持 -Only dict 与可选 -PyPIMirror）
powershell -ExecutionPolicy Bypass -File install.ps1 -Root "D:\Tools\asset-recon" -Only subfinder,httpx,nmap,dict
```

### 3. 运行示例与三件套交付

仓库内置 100% 合成的 RFC 2606/5737 示例数据 [`examples/sample_input.json`](./examples/sample_input.json)（覆盖全部 11 个 Sheet 与非 HTTP 端口）：

```bash
python scripts/infogather_report.py \
  --target "示例科技有限公司" \
  --input examples/sample_input.json \
  --output out/sample_report.xlsx \
  --tools "Hunter,FOFA,crt.sh,httpx,nmap"
```

产出：`out/sample_report.xlsx`（11 Sheet）、`out/sample_report.targets.csv`（13 列）、`out/sample_report.md`（执行摘要）。

### 4. 运行单元测试

```bash
python -m py_compile scripts/*.py references/oneforall_setting.py
python -m unittest discover -s tests -v
```

---

## 工具体系说明（口径统一）

- **`install.ps1` 自动部署（9 件套 + 字典）**：`subfinder`、`httpx`、`naabu`、`crt.sh`、`EHole`、`ffuf`、`dirsearch`、`OneForAll`、`nmap` 及 `dict/common.txt`。
- **[`references/toolGuide.md`](./references/toolGuide.md) 覆盖 14 项工具手册**：包含上述核心 CLI、按需手动配置的辅助 CLI（`masscan`、`waybackurls`、`URLFinder`、`LinkFinder`、`katana` 等）以及可选 `tscanplus` MCP 调用说明；详见 [`references/00-tools-manual.md`](./references/00-tools-manual.md) 与 [`references/toolGuide.md`](./references/toolGuide.md)。

| 类别 | 工具 | 平台 / 备注 | 手册索引 |
| --- | --- | --- | --- |
| **子域挖掘** | `subfinder` · `OneForAll` · `crt.sh` | 自动部署（被动 + 爆破 + CT 日志） | [`02-seed-collection.md`](./references/02-seed-collection.md) |
| **探活与指纹** | `httpx` · `EHole` | 自动部署 | [`09-fingerprint.md`](./references/09-fingerprint.md) |
| **端口与服务** | `naabu` · `nmap` | 自动部署（`naabu` SYN 需 Npcap） | [`10-port-service.md`](./references/10-port-service.md) |
| **目录与路径** | `dirsearch` · `ffuf` | 自动部署（配套 `dict/common.txt`） | [`00-tools-manual.md`](./references/00-tools-manual.md) |
| **URL/JS 静态提取** | `URLFinder` · `LinkFinder` · `katana` | 手动按需部署 | [`toolGuide.md`](./references/toolGuide.md) |
| **空间测绘平台** | FOFA · 360 Quake · 奇安信 Hunter | 仅通过环境变量注入 API Key | [`platform-skills/`](./platform-skills/) |

---

## 仓库目录与脚本总览

| 路径 | 职责 |
| --- | --- |
| [`SKILL.md`](./SKILL.md) | 总编排工作流、精度分级铁律、目录与交付契约 |
| [`references/table-structure.json`](./references/table-structure.json) | 11-Sheet 台账单一真源 Schema（v2.1） |
| [`references/oneforall_setting.py`](./references/oneforall_setting.py) | OneForAll 超时与模块白名单配置模板 |
| [`scripts/infogather_report.py`](./scripts/infogather_report.py) | 三件套报告编排器（`xlsx` + `targets.csv` + `md`） |
| [`scripts/convert_to_std_v2.py`](./scripts/convert_to_std_v2.py) | 原始/中文映射 JSON 标准化、队列派生、Schema 校验与 `targets.csv` 导出（纯标准库） |
| [`scripts/gen_ledger_v2.py`](./scripts/gen_ledger_v2.py) | Schema 驱动 11-Sheet Excel 渲染器（含公式注入转义，依赖 `openpyxl`） |
| [`scripts/fofa_api.py`](./scripts/fofa_api.py) | FOFA 兼容 API 客户端（端点经 `FOFA_API_BASE_URLS` 配置，密钥经 `FOFA_API_KEY`） |
| [`scripts/hunter_qianxin.py`](./scripts/hunter_qianxin.py) | Hunter OpenAPI 客户端（密钥经 `HUNTER_API_KEY`） |
| [`scripts/quake_export.py`](./scripts/quake_export.py) | Quake 原始 JSON 解析、多源合并与三件套导出管线 |
| [`scripts/infogather_quake.py`](./scripts/infogather_quake.py) | Quake 分类、body 置信度质检与 v2.1 格式转换 |
| [`scripts/infogather_dns.ps1`](./scripts/infogather_dns.ps1) | Windows PowerShell 5.1+ 批量 DNS 记录解析（UTF-8 BOM） |
| [`scripts/ofa.sh`](./scripts/ofa.sh) | OneForAll 便捷调用包装脚本（支持 `OFA_DIR` 与 `PYTHON_PATH`） |
| [`examples/sample_input.json`](./examples/sample_input.json) | 合成 RFC 2606/5737 11-Sheet 测试输入样例 |
| [`tests/test_pipeline.py`](./tests/test_pipeline.py) | 标准库 `unittest` 管线回归测试 |

---

## 安全原则与治理文档

- **密钥零硬编码**：所有商业测绘 API Key 与代理端点一律经环境变量注入（`FOFA_API_KEY`、`FOFA_API_BASE_URLS`、`HUNTER_API_KEY`、`QUAKE_API_KEY`）。
- **严格 Recon-Only**：参见 [`SECURITY.md`](./SECURITY.md)。
- **贡献与变更记录**：[`CONTRIBUTING.md`](./CONTRIBUTING.md) · [`CHANGELOG.md`](./CHANGELOG.md)。
- **许可协议**：[MIT License](./LICENSE)。
