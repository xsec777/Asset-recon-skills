# Contributing Guide

欢迎贡献侦察脚本修复、方法论补充、测试样例与文档优化。

## 基本准则

1. **严格保持 Recon-Only**：不要在脚本、待办模板或方法论中引入漏洞利用、弱口令爆破或越权验证逻辑。
2. **单一事实源**：
   - 台账表结构以 [`references/table-structure.json`](./references/table-structure.json) 为唯一真源，变更后须同步更新 [`scripts/convert_to_std_v2.py`](./scripts/convert_to_std_v2.py) 并通过 `validate_against_schema()`。
   - 每个 `platform-skills/<name>/` 以 `SKILL.md` 为唯一权威文档，`README.md` 仅作精简导航指针。
3. **100% 脱敏**：示例统一使用 RFC 2606/5737 占位域名与网段（`example.com`、`203.0.113.0/24`、`198.51.100.0/24`、`192.0.2.0/24`）及通用名称（`示例科技有限公司`）。
4. **编码规范**：
   - `.py` / `.md` / `.json` / `.sh`：UTF-8（无 BOM）+ LF 行尾；
   - `.ps1`：UTF-8 **带 BOM** + CRLF（保证 Windows PowerShell 5.1 正确解析中文）。

## 提交前验证

```powershell
python -m py_compile scripts/*.py references/oneforall_setting.py
python -m unittest discover -s tests -v
```
