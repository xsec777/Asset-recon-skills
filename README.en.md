# Asset-recon-skills

<div align="center">

[![CI](https://github.com/xsec777/Asset-recon-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/xsec777/Asset-recon-skills/actions/workflows/ci.yml)
[![Scope](https://img.shields.io/badge/Scope-Recon%20Only-10B981?style=flat-square)](./SECURITY.md)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](./requirements.txt)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)](./LICENSE)

**[中文](./README.md) · [English](./README.en.md)**

</div>

A **recon-only** attack-surface mapping skill suite and schema-driven asset reporting pipeline for authorized security assessments.

## Highlights

- **Strict Recon-Only Boundary**: Asset discovery, passive mapping, fingerprinting, port/service inventory, and ledger generation — no vulnerability exploitation or credential attacks.
- **Standard 3-Piece Deliverables**:
  1. `report.xlsx` — 11-sheet asset ledger driven by [`references/table-structure.json`](./references/table-structure.json) (with Excel formula-injection neutralization).
  2. `report.targets.csv` — Normalized 13-column atomic target table (`target_id`, `host`, `port`, `scheme`, `url`, `ip`, `domain`, `service`, `title`, `stack`, `accessible`, `priority`, `source`).
  3. `report.md` — Concise executive summary with derived queue counts and priority breakdown.
- **Automated Toolkit Deployment**: [`install.ps1`](./install.ps1) installs **9 core CLI tools** (`subfinder`, `httpx`, `naabu`, `crt.sh`, `EHole`, `ffuf`, `dirsearch`, `OneForAll`, `nmap`) plus `dict/common.txt`. [`references/toolGuide.md`](./references/toolGuide.md) documents the extended **14-entry tool guide** including optional static extractors and MCP adapters.
- **Environment-Injected Credentials**: Zero hardcoded API keys or private proxies. Configure `FOFA_API_KEY`, `FOFA_API_BASE_URLS`, `HUNTER_API_KEY`, and `QUAKE_API_KEY` via environment variables.

## Quick Start

```bash
git clone https://github.com/xsec777/Asset-recon-skills.git
cd Asset-recon-skills
pip install -r requirements.txt

# Generate the 3-piece deliverable from the fully synthetic RFC 2606/5737 fixture
python scripts/infogather_report.py \
  --target "Example Tech Corp" \
  --input examples/sample_input.json \
  --output out/sample_report.xlsx \
  --tools "Hunter,FOFA,crt.sh,httpx,nmap"

# Run pipeline unit tests
python -m unittest discover -s tests -v
```

See the full Chinese documentation in [`README.md`](./README.md), orchestration guide in [`SKILL.md`](./SKILL.md), [`SECURITY.md`](./SECURITY.md), [`CONTRIBUTING.md`](./CONTRIBUTING.md), and [`CHANGELOG.md`](./CHANGELOG.md).

## License

[MIT License](./LICENSE)
