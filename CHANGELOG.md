# Changelog

All notable changes to this repository will be documented in this file.

## [2.1.0] - 2026-12-21

### Security
- 完成全仓库脱敏治理：清除历史文档中的明文 API Key、私有代理地址、真实企业/域名/ICP/IP/CIDR/邮箱/手机号/哈希/配额信息及本机路径，统一替换为 RFC 2606/5737 占位示例。
- 将 `platform-skills/*/README.md` 重构为指向权威 `SKILL.md` 的轻量指针，消除双份文档漂移与未脱敏草稿风险。
- 严格收口 Recon-Only 边界：移除 `quake_export.py`、`infogather_quake.py` 及 `08-report-format.md` 中的弱口令测试待办模板。
- `gen_ledger_v2.py` 增加 Excel 公式注入转义防护（`=`/`+`/`-`/`@`/`\t`/`\r` 前置单引号）。
- 新增 CI 敏感信息与占位规范扫描。

### Fixed
- `scripts/infogather_dns.ps1`：补齐 UTF-8 BOM（修复 Windows PowerShell 5.1 中文解析报错），修复 `-RecordType` 非 `A` 仍触发 `GetHostEntry`、缺少 `-InputFile` 存在性校验及输出父目录创建逻辑。
- `scripts/fofa_api.py`：修复 CSV 导出双 UTF-8 BOM 问题，统一 `route` 默认值，补全 `urllib.error` 导入、`request_interval is not None` 及索引越界保护，端点域名改为 `FOFA_API_BASE_URLS` 环境变量注入。
- `scripts/convert_to_std_v2.py`：修复 `export_targets_csv()` 中文列名回退（与 `SHEET_ALIASES` 完全对齐），修复非 HTTP 知名端口（如 `22`/`3306`/`6379`）被错误拼为 `http://` URL、指纹缺省端口匹配与多域名 IP 回填问题，改用上下文管理器读写文件。
- `scripts/quake_export.py`：修复 `high_items` 标签匹配及潜在 `KeyError: 'system'`，修复 `merge_datasets()` 丢弃 `social` 与未汇总 `members`/重编号 `system_id` 问题，复用 `convert_to_std_v2._root_domain`，修正输出 JSON 扩展名与父目录创建逻辑。
- `scripts/infogather_quake.py`：将 `quake_to_report()` 升级为兼容 v2.1 schema 的规范字段，修正 `to-report` CLI 用法与 GBK 输出编码兼容及拼写笔误。
- `scripts/infogather_report.py`：修复 `generate_md()` 未反映自动派生 `种子队列` 行数、硬编码 `report.md`、`--no-csv` 序号跳转及 Windows 非法文件名字符问题。
- `scripts/hunter_qianxin.py`：修正 `validate()` `page_size=3` 及 `domain=` 语法示例一致性，补全 `urllib.error` 导入。
- `scripts/ofa.sh`：补齐参数数量校验、空数组 `set -u` 兼容与 POSIX `grep` 写法。
- `install.ps1`：使用 `[version]` 排序 Nmap 版本、支持 `-Only dict`、增加 `git` 预检、单工具 `try/catch` 隔离与可选 `-PyPIMirror` 参数。

### Added
- 新增 `LICENSE` (MIT)、`SECURITY.md`、`CONTRIBUTING.md`、`CHANGELOG.md`、`requirements.txt`、`README.en.md`、`.github/ISSUE_TEMPLATE/bug_report.md`、`.github/PULL_REQUEST_TEMPLATE.md`、`.github/workflows/ci.yml`。
- 新增全合成 11-Sheet 示例数据 `examples/sample_input.json` 与标准库单元测试 `tests/test_pipeline.py`。

### Changed
- 统一工具口径：`install.ps1` 自动部署 **9 件套核心 CLI + `dict/common.txt`**；`references/toolGuide.md` 覆盖 **14 项工具手册**（含自动部署、可选静态提取与可选 MCP）。
- 修正 `README.md`、`assets/banner.svg`、`assets/scope.svg` 与 `SKILL.md` 的文件计数、工具范围及三件套交付说明。
- 修正 `references/table-structure.json` 中 `四态` → `五态` 表述。

## [2.0.0] - 2026-11-04
- 升级为 11-Sheet 全景台账 + 13 列 `targets.csv` + `report.md` 三件套交付体系，补充 14 项工具调用指南。

## [1.0.0] - 2026-10-10
- 初始发布 `SKILL.md`、`install.ps1` 及基础资产搜集参考资料与脚本。
