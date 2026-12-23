#!/usr/bin/env bash
# OneForAll 便捷调用包装脚本
# ---------------------------------------------------------------
# 使用说明:
#   - 建议将本脚本与 OneForAll 的 oneforall.py 放在同一目录，或通过环境变量
#     OFA_DIR=/path/to/OneForAll 指定安装目录；PYTHON_PATH 指定 Python 解释器。
#   - --port 仅接受 'small' | 'medium' | 'large'。
#   - 若需适配国内网络环境，可参考 references/oneforall_setting.py 调整超时与模块白名单。
# ---------------------------------------------------------------
set -uo pipefail

PY="${PYTHON_PATH:-python}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "${SCRIPT_DIR}/oneforall.py" ]]; then
    OFA_DIR="${SCRIPT_DIR}"
elif [[ -n "${OFA_DIR:-}" && -f "${OFA_DIR}/oneforall.py" ]]; then
    OFA_DIR="$(cd "${OFA_DIR}" && pwd)"
else
    echo "[!] 未找到 oneforall.py。请通过 OFA_DIR=/path/to/OneForAll 指定目录。" >&2
    exit 1
fi
cd "$OFA_DIR" || exit 1

usage() {
    cat <<'EOF'
用法:
  ./ofa.sh -d <单域名>                  # 单域枚举（含爆破）
  ./ofa.sh -f <域名列表文件>            # 批量枚举（一行一个域名）
  ./ofa.sh -d example.com --nobrute     # 跳过爆破
  ./ofa.sh check                        # 环境自检

可选参数:
  --nobrute                    不使用爆破模块
  --port small|medium|large    HTTP 请求端口范围（默认 small = 80,443）

环境变量:
  OFA_DIR      OneForAll 根目录（包含 oneforall.py）
  PYTHON_PATH  Python 解释器路径（默认 python）
EOF
}

BRUTE_ARGS=()
PORT="small"
MODE=""
TARGET=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        -d)
            if [[ $# -lt 2 ]]; then echo "[!] -d 缺少参数" >&2; usage; exit 1; fi
            MODE="single"; TARGET="$2"; shift 2;;
        -f)
            if [[ $# -lt 2 ]]; then echo "[!] -f 缺少参数" >&2; usage; exit 1; fi
            MODE="file"; TARGET="$2"; shift 2;;
        --nobrute)
            BRUTE_ARGS=(--brute False); shift;;
        --port)
            if [[ $# -lt 2 ]]; then echo "[!] --port 缺少参数" >&2; usage; exit 1; fi
            case "$2" in
                small|medium|large) PORT="$2";;
                *) echo "[!] 无效端口范围: $2（仅允许 small|medium|large）" >&2; exit 1;;
            esac
            shift 2;;
        check)
            "$PY" oneforall.py check; exit $?;;
        -h|--help)
            usage; exit 0;;
        *)
            echo "未知参数: $1" >&2; usage; exit 1;;
    esac
done

if [[ -z "$MODE" ]]; then usage; exit 1; fi

if [[ "$MODE" == "single" ]]; then
    echo "[*] 单域枚举: $TARGET  (port=$PORT, brute=${BRUTE_ARGS[*]:-True})"
    "$PY" oneforall.py --target "$TARGET" --port "$PORT" ${BRUTE_ARGS[@]+"${BRUTE_ARGS[@]}"} run
else
    if [[ ! -f "$TARGET" ]]; then echo "[!] 文件不存在: $TARGET" >&2; exit 1; fi
    n=$(grep -cve '^[[:space:]]*$' "$TARGET" || true)
    echo "[*] 批量枚举: $TARGET ($n 个域名, port=$PORT, brute=${BRUTE_ARGS[*]:-True})"
    "$PY" oneforall.py --targets "$TARGET" --port "$PORT" ${BRUTE_ARGS[@]+"${BRUTE_ARGS[@]}"} run
fi

echo
echo "[*] 结果目录: $OFA_DIR/results/"
