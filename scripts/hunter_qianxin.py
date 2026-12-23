#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hunter-qianxin — 奇安信鹰图平台(Hunter) 资产测绘 API 客户端
============================================================
实测可用的 REST 端点（2026-09-12 验证）：
  GET https://hunter.qianxin.com/openApi/search
      ?api-key=<KEY>&search=<base64url(查询语法)>&page=1&page_size=10&is_web=1

要点（与 FOFA/Quake 不同）：
  - `search` 必须是「查询语法」经 RFC4648 base64url 编码后的字符串，不是明文。
  - `is_web`: 1=web资产, 2=非web资产, 3=全部。
  - `page_size` 必须 >=1（实测 3 以下/异常值会返回「页大小不合法」）。
  - 响应: {"code":200,"msg":"success","data":{"total":N,"arr":[...],"rest_quota":"今日剩余积分: ..."}}

鉴权：命令行 --key > 环境变量 HUNTER_API_KEY（无内置 Key）。
依赖: Python 3.8+, 仅标准库(urllib/base64)。
"""

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# ============================================================
# 配置
# ============================================================

# 鉴权只走 --key 或环境变量 HUNTER_API_KEY（无内置 Key）。

BASE_URL = "https://hunter.qianxin.com/openApi/search"

BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# 请求间隔（鹰图有积分/频控，保守 1.2s）
REQUEST_INTERVAL = 1.2

EXPORT_DIR = Path.home() / "Desktop" / "hunter_export"


# ============================================================
# Hunter API 客户端
# ============================================================

class HunterAPI:
    """奇安信鹰图(Hunter) 资产测绘 API 客户端"""

    def __init__(self, key=None, request_interval=None):
        """
        Args:
            key: API Key；缺省顺序 = --key > 环境变量 HUNTER_API_KEY
            request_interval: 请求间隔秒数
        """
        self.key = key or os.environ.get("HUNTER_API_KEY")
        if not self.key:
            raise ValueError("请设置 HUNTER_API_KEY 环境变量或传 --key")
        self.request_interval = REQUEST_INTERVAL if request_interval is None else float(request_interval)
        self._last_request_time = 0

    @staticmethod
    def encode_query(query: str) -> str:
        """查询语法 → base64url（RFC4648，无 padding 亦可，实测带 padding 也通过）"""
        return base64.urlsafe_b64encode(query.encode("utf-8")).decode("ascii")

    def _rate_limit(self):
        elapsed = time.time() - self._last_request_time
        if elapsed < self.request_interval:
            time.sleep(self.request_interval - elapsed)

    def _request(self, params: dict) -> dict:
        url = f"{BASE_URL}?{urllib.parse.urlencode(params)}"
        self._rate_limit()
        req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                self._last_request_time = time.time()
                return json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            try:
                return json.loads(e.read().decode("utf-8", "replace"))
            except Exception:
                return {"code": e.code, "msg": f"HTTP {e.code}: {e.reason}", "data": None}
        except Exception as e:
            return {"code": -1, "msg": f"网络/解析错误: {e}", "data": None}

    # ---- 开放接口 ----

    def validate(self) -> dict:
        """验证 Key 可用性（使用最小合法 page_size=3 做无害查询探测）"""
        return self.search('domain="example.com"', page=1, page_size=3, is_web=1)

    def search(self, query: str, page: int = 1, page_size: int = 10, is_web: int = 1) -> dict:
        """
        资产搜索（核心接口）

        Args:
            query: Hunter 查询语法，如 'domain="example.com"' / 'ip="203.0.113.1"' / 'cert="example.com"'
                   注意：原生 OpenAPI 实测不接受 domain.suffix=，请使用 domain=
            page: 页码
            page_size: 每页条数（建议 3~100）
            is_web: 1=web资产, 2=非web, 3=全部
        Returns:
            {"code":200,"msg":"success","data":{"total":N,"arr":[...],"rest_quota":"..."}}
        """
        params = {
            "api-key": self.key,
            "search": self.encode_query(query),
            "page": str(page),
            "page_size": str(page_size),
            "is_web": str(is_web),
        }
        return self._request(params)

    @staticmethod
    def format_results(data: dict) -> str:
        """格式化搜索结果成易读文本"""
        if not isinstance(data, dict):
            return f"❌ 非法响应: {data}"
        if data.get("code") != 200:
            return f"❌ 错误 code={data.get('code')} msg={data.get('msg')}"

        d = data.get("data") or {}
        total = d.get("total", 0)
        rest = d.get("rest_quota", "-")
        arr = d.get("arr", []) or []
        lines = [f"📊 总计 {total} 条 | 剩余积分: {rest}", ""]
        for i, item in enumerate(arr, 1):
            ip = item.get("ip", "-")
            port = item.get("port", "-")
            domain = item.get("domain", "-")
            title = (item.get("web_title") or "-")
            company = item.get("company") or "-"
            comps = ",".join(c.get("name", "") for c in (item.get("component") or []) if isinstance(c, dict))
            lines.append(f"  #{i}  {ip}:{port}  {domain}  标题={title}  主体={company}  组件={comps or '-'}")
        return "\n".join(lines)


# ============================================================
# 工具函数
# ============================================================

def export_to_file(data: dict, filename: str = None) -> str:
    """搜索结果导出为 JSON 文件（桌面）"""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    if not filename:
        filename = f"hunter_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = EXPORT_DIR / filename
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return str(filepath)


# ============================================================
# CLI 入口
# ============================================================

def print_usage():
    print("Hunter(鹰图) 资产测绘 API 工具")
    print()
    print("用法:")
    print("  python hunter_qianxin.py validate [--key xxx]                  # 验证 Key")
    print("  python hunter_qianxin.py search <查询语法> [options]           # 资产搜索")
    print()
    print("参数:")
    print("  --key xxx       API Key（也可设环境变量 HUNTER_API_KEY）")
    print("  --size N        每页条数（默认 10，建议 3~100）")
    print("  --page N        页码（默认 1）")
    print("  --web 1|2|3     1=web, 2=非web, 3=全部（默认 1）")
    print("  --export        导出 JSON 到桌面")
    print()
    print("示例:")
    print('  python hunter_qianxin.py validate')
    print('  python hunter_qianxin.py search \'domain="example.com"\' --size 20')
    print('  python hunter_qianxin.py search \'cert="example.com"\' --web 3 --export')
    print('  python hunter_qianxin.py search \'icp.name="示例科技有限公司"\' --web 3')


def main():
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    key_from_args = None
    filtered = []
    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--key" and i + 1 < len(sys.argv):
            key_from_args = sys.argv[i + 1]
            i += 2
        else:
            filtered.append(sys.argv[i])
            i += 1

    if len(filtered) < 1:
        print_usage()
        sys.exit(1)

    command = filtered[0]
    try:
        api = HunterAPI(key=key_from_args)

        if command == "validate":
            res = api.validate()
            if res.get("code") == 200:
                d = res.get("data") or {}
                print("✅ Key 有效，可调用测绘")
                print(f"   探测 total={d.get('total')}  剩余积分={d.get('rest_quota', '-')}")
            else:
                print(f"❌ Key 不可用: code={res.get('code')} msg={res.get('msg')}")

        elif command == "search":
            if len(filtered) < 2:
                print("错误: 请提供查询语法")
                sys.exit(1)
            query = filtered[1]
            size = 10
            page = 1
            web = 1
            do_export = False
            extra = filtered[2:] if len(filtered) > 2 else []
            j = 0
            while j < len(extra):
                if extra[j] == "--size" and j + 1 < len(extra):
                    size = int(extra[j + 1]); j += 2
                elif extra[j] == "--page" and j + 1 < len(extra):
                    page = int(extra[j + 1]); j += 2
                elif extra[j] == "--web" and j + 1 < len(extra):
                    web = int(extra[j + 1]); j += 2
                elif extra[j] == "--export":
                    do_export = True; j += 1
                else:
                    j += 1
            res = api.search(query, page=page, page_size=size, is_web=web)
            print(api.format_results(res))
            if do_export and res.get("code") == 200:
                print("\n导出:", export_to_file(res))
        else:
            print(f"❌ 未知命令: {command}")
            print_usage()
            sys.exit(1)

    except ValueError as e:
        print(f"❌ 配置错误: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 异常: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
