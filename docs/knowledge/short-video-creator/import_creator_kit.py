"""预览或导入视频创作知识库。默认只读；仅 --apply 会通过本机接口写入。"""

import argparse
import json
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parent


def field(value, label, limit):
    if not isinstance(value, str) or not value.strip() or "\0" in value or len(value) > limit:
        raise ValueError(f"无效的 {label}，须为 1 至 {limit} 字的非空文本")
    return value.strip()


def load_kit(root=ROOT):
    """Return ordered [{name, guide, docs: [{title, body, path}]}] and validate every source file."""
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8-sig"))
    libraries = []
    names = set()
    for entry in manifest["libraries"]:
        name = field(entry.get("name"), "库名", 80)
        if name in names:
            raise ValueError(f"清单内库名重复「{name}」")
        names.add(name)
        directory = (root / field(entry.get("dir"), "目录", 300)).resolve()
        if root.resolve() not in directory.parents:
            raise ValueError(f"「{name}」目录不在知识库目录内")
        if not directory.is_dir():
            raise ValueError(f"「{name}」目录不存在：{directory}")
        docs = []
        titles = set()
        for path in sorted(directory.glob("*.md")):
            raw = path.read_text(encoding="utf-8-sig").strip()
            lines = raw.splitlines()
            if not lines or not lines[0].startswith("# "):
                raise ValueError(f"{path.name} 首行须为「# 标题」")
            title = field(lines[0][2:], f"{path.name} 的标题", 160)
            body = "\n".join(lines[1:]).strip()
            if not body:
                raise ValueError(f"{path.name} 没有正文")
            field(body, f"{path.name} 的正文", 50000)
            if title in titles:
                raise ValueError(f"「{name}」内标题重复「{title}」")
            titles.add(title)
            docs.append(dict(title=title, body=body, path=path.name))
        if not docs:
            raise ValueError(f"「{name}」没有 Markdown 文档")
        guide = entry.get("guide")
        if guide is not None and not isinstance(guide, dict):
            raise ValueError(f"「{name}」的 guide 须为对象或省略")
        libraries.append(dict(name=name, guide=guide, docs=docs))
    if not libraries:
        raise ValueError("清单没有知识库")
    return libraries


def request(port, suffix="", payload=None, method=None):
    """Call only the loopback knowledge-library API, without proxies or redirects."""
    conn = HTTPConnection("127.0.0.1", port, timeout=300)
    path = "/api/knowledge/libraries" + suffix
    try:
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        verb = method or ("GET" if body is None else "POST")
        conn.request(verb, path, body, {"Content-Type": "application/json"})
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
            raise ValueError(f"同名库「{name}」含本包以外的文档「{title}」，停止导入")
        # 第一段引用的接口同时返回整篇原文；不能只比较第一段 quote。
        ref = api(f"/{library_id}/versions/{UUID(row['id'])}/chunks/1")
        if ref["body"] != docs[title]:
            raise ValueError(f"「{name}」中「{title}」正文不同，已保留原文并停止导入")
        existing.add(title)
    return existing


def apply_kit(api, libraries):
    ids = {row["name"]: UUID(row["id"]) for row in api()}
    # 写入前先检查全部同名库，避免前面已写入、后面的冲突才中止。
    for library in libraries:
        if library["name"] in ids:
            inspect_library(api, library["name"], ids[library["name"]],
                            {doc["title"]: doc["body"] for doc in library["docs"]})

    added = 0
    for library in libraries:
        name = library["name"]
        docs = {doc["title"]: doc["body"] for doc in library["docs"]}
        library_id = ids.get(name) or UUID(api("", {"name": name})["id"])
        path = f"/{library_id}/sources"
        for doc in library["docs"]:
            if any(row["title"] == doc["title"] for row in api(path)):
                continue
            print(f"导入「{name}」的「{doc['title']}」", flush=True)
            api(path, {"title": doc["title"], "body": doc["body"]})
            added += 1
        missing = set(docs) - inspect_library(api, name, library_id, docs)
        if missing:
            raise ValueError(f"「{name}」回读缺少 {', '.join(sorted(missing))}")
        if library.get("guide") is not None:
            api(f"/{library_id}/guide", library["guide"], "PUT")
            print(f"「{name}」已写入说明与示例问题")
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
        libraries = load_kit()
        for library in libraries:
            print(f"「{library['name']}」{len(library['docs'])} 篇")
            for doc in library["docs"]:
                print(f"  {doc['title']}（{len(doc['body'])} 字）")
        if args.apply:
            apply_kit(lambda suffix="", payload=None, method=None: request(args.port, suffix, payload, method), libraries)
        else:
            print("离线预览完成。加 --apply 可导入，导入期间请勿同时编辑这些库。")
    except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"操作已停止。{exc}") from None


if __name__ == "__main__":
    main()
