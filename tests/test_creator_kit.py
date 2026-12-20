"""Source-level checks for the reusable four-library video-creation kit."""
import importlib.util
import json
from pathlib import Path

from app.knowledge_presets import KNOWLEDGE_PRESETS

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "docs" / "knowledge" / "short-video-creator"
EXPECTED = [
    "视频创作 01 · 岁时考据库",
    "视频创作 02 · 电影叙事与视听语言库",
    "视频创作 03 · 东方美学库",
    "视频创作 04 · 通用 AIGC 库",
]


def load_importer():
    spec = importlib.util.spec_from_file_location("creator_kit_import", KIT / "import_creator_kit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kit_loads_four_complete_libraries():
    libraries = load_importer().load_kit(KIT)
    assert [library["name"] for library in libraries] == EXPECTED
    assert all(len(library["docs"]) >= 14 for library in libraries)
    for library in libraries:
        guide = library["guide"]
        assert guide and guide["summary"] and len(guide["topics"]) >= 3
        assert len(guide["questions"]) >= 3
    assert all(set(preset["library_names"]) <= set(EXPECTED) for preset in KNOWLEDGE_PRESETS)
    all_titles = set()
    for library in libraries:
        titles = [doc["title"] for doc in library["docs"]]
        assert len(titles) == len(set(titles))
        for doc in library["docs"]:
            assert len(doc["body"]) >= 300, doc["path"]
            assert "2026-12-20" in doc["body"], doc["path"]
            assert "依据" in doc["body"], doc["path"]
            assert "TODO" not in doc["body"] and "TBD" not in doc["body"], doc["path"]
        assert not all_titles.intersection(titles)
        all_titles.update(titles)


def test_queries_cover_every_library_and_reference_known_titles():
    libraries = load_importer().load_kit(KIT)
    by_name = {library["name"]: library for library in libraries}
    queries = json.loads((KIT / "queries.json").read_text(encoding="utf-8-sig"))
    assert set(queries) == set(EXPECTED)
    assert sum(len(items) for items in queries.values()) >= 16
    for name, items in queries.items():
        titles = [doc["title"] for doc in by_name[name]["docs"]]
        assert len(items) >= 4
        for item in items:
            assert item["query"].strip()
            assert item["mode"] in {"bm25", "hybrid"}
            assert item["expect_first_any"]
            assert any(any(token in title for token in item["expect_first_any"]) for title in titles), (name, item)
