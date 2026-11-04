#!/usr/bin/env bash
# OneForAll 便捷调用包装脚本
# ---------------------------------------------------------------
# 修复要点（踩过的坑）：
#   1. 必须用系统 Python 3.10（python）——
#      OneForAll 全部依赖装在这个环境里（__pycache__ 为 cpython-310）。
#      用其他 Python（如 3.13 干净环境）会报 ModuleNotFoundError: fire/dns 等。
#   2. --port 只接受 'small'|'medium'|'large'，传 'none' 会报
#      "The specified request port range is incorrect" 并回退到只扫 80。
#   3. 已在 config/setting.py 中禁用 google/yahoo/ask/yandex 等国内不可达模块
#      并把超时从 (13,27) 收到 (5,10)；否则单模块可空耗 130s+ 拖死任务。
# ---------------------------------------------------------------
set -uo pipefail

PY="${PYTHON_PATH:-python}"
if [[ -f "$(dirname "${BASH_SOURCE[0]}")/oneforall.py" ]]; then
    OFA_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
else
    OFA_DIR="${OFA_DIR:-$(dirname "$0")}"
fi
cd "$OFA_DIR" || exit 1

usage() {
    cat <<'EOF'
用法:
  ./ofa.sh -d <单域名>              # 单域枚举（含爆破）
  ./ofa.sh -f <域名列表文件>         # 批量枚举（一行一个域名）
  ./ofa.sh -d example.com --nobrute # 跳过爆破（快，但少了 OneForAll 的核心增量）
  ./ofa.sh check                   # 环境自检

可选参数:
  --nobrute    不使用爆破模块
  --port small|medium|large   HTTP 请求端口范围（默认 small = 80,443）
EOF
}

BRUTE_ARGS=()
PORT="small"
MODE=""
TARGET=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        -d) MODE="single"; TARGET="$2"; shift 2;;
        -f) MODE="file";   TARGET="$2"; shift 2;;
        --nobrute) BRUTE_ARGS=(--brute False); shift;;
        --port) PORT="$2"; shift 2;;
        check) "$PY" oneforall.py check; exit $?;;
        -h|--help) usage; exit 0;;
        *) echo "未知参数: $1"; usage; exit 1;;
    esac
done

if [[ -z "$MODE" ]]; then usage; exit 1; fi

if [[ "$MODE" == "single" ]]; then
    echo "[*] 单域枚举: $TARGET  (port=$PORT, brute=${BRUTE_ARGS[*]:-True})"
    "$PY" oneforall.py --target "$TARGET" --port "$PORT" "${BRUTE_ARGS[@]}" run
else
    if [[ ! -f "$TARGET" ]]; then echo "[!] 文件不存在: $TARGET"; exit 1; fi
    n=$(grep -cve '^\s*$' "$TARGET")
    echo "[*] 批量枚举: $TARGET ($n 个域名, port=$PORT, brute=${BRUTE_ARGS[*]:-True})"
    "$PY" oneforall.py --targets "$TARGET" --port "$PORT" "${BRUTE_ARGS[@]}" run
fi

echo
echo "[*] 结果目录: $OFA_DIR/results/"
