"""离线预览 harbor.json。仅 --apply 会通过本机 Frameow 接口补齐演示资料。"""

import argparse
import json
from functools import partial
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from uuid import UUID


def field(row, key, limit):
    value = row[key]
    if not isinstance(value, str) or not value.strip() or "\0" in value or len(value) > limit:
        raise ValueError(f"无效的 {key}，须为 1 至 {limit} 字的非空文本")
    return value if key == "body" else value.strip()


def load_demo():
    data = json.loads(Path(__file__).with_name("harbor.json").read_text(encoding="utf-8-sig"))
    libraries = {}
    for item in data["libraries"]:
        name = field(item, "name", 80)
        if name in libraries:
            raise ValueError(f"演示包内库名重复「{name}」")
        docs = libraries[name] = {}
        for doc in item["documents"]:
            title = field(doc, "title", 160)
            if title in docs:
                raise ValueError(f"「{name}」内标题重复「{title}」")
            docs[title] = field(doc, "body", 50000)
        if not docs:
            raise ValueError(f"「{name}」没有文档")
    if not libraries:
        raise ValueError("演示包没有知识库")
    return libraries


def request(port, suffix="", payload=None):
    # 直连回环地址，不使用系统代理，不跟随重定向。
    conn = HTTPConnection("127.0.0.1", port, timeout=180)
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


def inspect_library(api, name, library_id, docs):
    existing = set()
    for row in api(f"/{library_id}/sources"):
        title = row["title"]
        if title not in docs:
            raise ValueError(f"同名库「{name}」含演示包以外的文档「{title}」，停止导入")
        # 第一段引用同时返回整篇原文，不能只对比第一段 quote。
        ref = api(f"/{library_id}/versions/{UUID(row['id'])}/chunks/1")
        if ref["body"] != docs[title]:
            raise ValueError(f"「{name}」中「{title}」正文不同，已保留原文并停止导入")
        existing.add(title)
    return existing


def apply_demo(api, libraries):
    ids = {row["name"]: UUID(row["id"]) for row in api()}
    # 写入前检查所有同名库，避免后面的冲突导致前面的库只导入了一部分。
    for name, docs in libraries.items():
        if name in ids:
            inspect_library(api, name, ids[name], docs)

    added = 0
    for name, docs in libraries.items():
        library_id = ids.get(name) or UUID(api("", {"name": name})["id"])
        path = f"/{library_id}/sources"
        for title, body in docs.items():
            # 服务端同标题 POST 会创建新版，提交前再次查询。导入期间请勿并行编辑同名库。
            if any(row["title"] == title for row in api(path)):
                continue
            print(f"导入「{name}」的「{title}」", flush=True)
            api(path, {"title": title, "body": body})
            added += 1
        missing = docs.keys() - inspect_library(api, name, library_id, docs)
        if missing:
            raise ValueError(f"「{name}」回读缺少 {', '.join(sorted(missing))}")
        print(f"「{name}」已核对 {len(docs)} 篇原文")
    print(f"导入完成，新增 {added} 篇")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8011, help="本机 Frameow 端口，默认 8011")
    parser.add_argument("--apply", action="store_true", help="导入缺少的文档并回读核对")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("端口应在 1 至 65535 之间")
    try:
        libraries = load_demo()
        for name, docs in libraries.items():
            print(f"「{name}」{len(docs)} 篇")
            for title, body in docs.items():
                print(f"  {title}（{len(body)} 字）")
        if args.apply:
            apply_demo(partial(request, args.port), libraries)
        else:
            print("离线预览完成。加 --apply 可导入，导入期间请勿同时编辑这些库。")
    except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"操作已停止。{exc}") from None


if __name__ == "__main__":
    main()
