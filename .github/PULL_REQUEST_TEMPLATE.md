## 变更摘要
-

## 自查清单
- [ ] 已保持严格 Recon-Only 边界（不含漏洞利用 / 弱口令爆破逻辑）
- [ ] 示例均使用 RFC 2606/5737 占位数据，无真实目标/密钥/本机路径
- [ ] 若改动 `.ps1` 文件，已保留 UTF-8 BOM
- [ ] 本地已通过 `python -m unittest discover -s tests -v`
