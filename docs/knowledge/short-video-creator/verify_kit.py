"""按 queries.json 对本机 8011 的四库做检索验收。只读，不调用生成模型。"""

import argparse
import json
from http.client import HTTPConnection, HTTPException
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def api(port, suffix="", payload=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=300)
    path = "/api/knowledge/libraries" + suffix
    try:
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        conn.request("GET" if body is None else "POST", path, body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read()
        if not 200 <= response.status < 300:
            raise ValueError(f"{path} 返回 HTTP {response.status} {raw.decode(errors='replace')[:200]}")
        return json.loads(raw)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8011, help="本机 Frameow 端口，默认 8011")
    args = parser.parse_args()
    try:
        libraries = {row["name"]: row for row in api(args.port)}
        queries = json.loads((ROOT / "queries.json").read_text(encoding="utf-8-sig"))
        total = passed = 0
        for name, items in queries.items():
            library = libraries.get(name)
            if not library:
                print(f"缺少知识库：{name}")
                total += len(items)
                continue
            print(f"\n== {name} ==")
            for item in items:
                total += 1
                mode = item.get("mode", "bm25")
                hits = api(args.port, f"/{library['id']}/search",
                           {"query": item["query"], "mode": mode, "limit": 5})
                titles = [hit["title"] for hit in hits]
                expected = item["expect_first_any"]
                ok = bool(titles) and any(word in titles[0] for word in expected)
                passed += ok
                print(f"{'PASS' if ok else 'FAIL'} [{mode}] {item['query']} -> {titles[0] if titles else '无命中'}")
                if not ok:
                    print(f"  期望首条包含: {expected}; 实际 TOP5: {titles}")
        print(f"\n合计 {passed}/{total} 题首条命中期望主题")
        raise SystemExit(0 if passed == total else 1)
    except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"验收已停止。{exc}") from None


if __name__ == "__main__":
    main()
