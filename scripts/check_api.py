#!/usr/bin/env python3
"""API 端点排查工具 — 验证所有 API 返回正确的 JSON 响应。

用法:
  python scripts/check_api.py              # 检查所有端点
  python scripts/check_api.py --base http://localhost:8000  # 指定地址
"""
import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

BASE = "http://localhost:8000"

ENDPOINTS = [
    # 歌曲 API
    ("GET", "/api/songs/"),
    ("GET", "/api/songs/?keyword=十年"),
    ("GET", "/api/songs/?popularity_min=80"),
    ("GET", "/api/songs/?style=抒情"),
    ("GET", "/api/albums/"),
    ("GET", "/api/styles/"),
    # 推荐 API
    ("GET", "/api/recommend/daily/"),
    # 统计 API
    ("GET", "/api/stats/wordcloud/"),
    ("GET", "/api/stats/timeline/"),
    ("GET", "/api/stats/styles/"),
    ("GET", "/api/stats/album-popularity/"),
    # 游戏 API
    ("GET", "/api/game/leaderboard/"),
    # 认证 API
    ("POST", "/api/auth/register/", {"username": "_test_curl_", "password": "test123456"}),
]

def check_endpoint(base, method, path, body=None):
    url = f"{base}{path}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            return True, resp.status, result
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read())
        except Exception:
            body = str(e)
        return False, e.code, body
    except Exception as e:
        return False, 0, str(e)

def main():
    base = sys.argv[1] if len(sys.argv) > 1 else BASE
    if base.startswith("--base"):
        base = sys.argv[2] if len(sys.argv) > 2 else BASE

    print(f"🔍 EasonRecommendation API 检查")
    print(f"   目标: {base}")
    print(f"   端点: {len(ENDPOINTS)} 个")
    print()

    passed = 0
    failed = 0
    for method, path, *rest in ENDPOINTS:
        body = rest[0] if rest else None
        ok, status, result = check_endpoint(base, method, path, body)
        label = f"{method} {path}"
        if ok:
            passed += 1
            # 提取摘要
            if isinstance(result, dict):
                keys = list(result.keys())[:3]
                summary = ", ".join(keys)
            elif isinstance(result, list):
                summary = f"[{len(result)} items]"
            else:
                summary = str(result)[:40]
            print(f"  ✅ {label} → {status} ({summary})")
        else:
            failed += 1
            err = str(result)[:80] if result else "no response"
            print(f"  ❌ {label} → {status} {err}")

    print()
    print(f"  结果: {passed} 通过, {failed} 失败, {len(ENDPOINTS)} 总计")
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
