# 视频创作知识库四库 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建好可跨项目复用的四个视频创作知识库并把单项目选库上限调到 4，不把冬至限定成一次性资料。

**Architecture:** 四个独立库各管一个知识层：岁时事实、电影方法、东方审美、通用 AIGC。稿件是可检索的 Markdown 单主题卡，放在 `docs/knowledge/short-video-creator/`；通过本机独立知识库 HTTP 接口幂等导入 8011 专用库。代码只改选库上限与提示，不调用付费生成模型。

**Tech Stack:** FastAPI/Pydantic 后端，Vanilla JS 前端，PostgreSQL 18 迁移链上的独立知识库表，pytest + Node 测试，Python 标准库导入脚本。

---

### Task 1: 单项目选库上限由 3 调到 4

**Files:**
- Modify: `app/domain.py:12-15`
- Modify: `app/static/writer-knowledge.js:46,118-121`
- Modify: `docs/writer-module.md:11`
- Test: `tests/test_writer_retrieval.py`

- [x] **Step 1: 写失败测试。** 在 `tests/test_writer_retrieval.py` 末尾加入：

```python
def test_four_libraries_allowed_and_five_rejected(database_url):
    writer = CreativeModel()
    with session(database_url, writer) as client:
        keys = [library(client, '四库-' + str(i), 'witness token unique' + str(i)) for i in range(5)]
        five = client.post('/api/projects', json=dict(story='witness token', knowledge=dict(library_ids=keys)))
        assert five.status_code == 422
        p = client.post('/api/projects', json=dict(story='witness token', knowledge=dict(library_ids=keys[:4]))).json()
        refs = p['state']['writer_history'][0]['references']
        assert [r['library_id'] for r in refs] == keys[:4]
        assert len(refs) <= 5
        assert sum(len(r['quote']) for r in refs) <= 3000
```

- [x] **Step 2: 跑测试确认失败。** 用 `.venv/Scripts/python.exe` 在进程内将 `TEST_DATABASE_URL` 设为由 `app.database.database_url()` 派生的 `postgres` 维护库（随机库由夹具创建/删除），运行 `pytest tests/test_writer_retrieval.py::test_four_libraries_allowed_and_five_rejected -q`。期望四库请求为 422（当前上限 3）而失败。
- [x] **Step 3: 实现上限。** `WriterKnowledge.library_ids` 的 `max_length=3` 改为 `4`；`writer-knowledge.js` 的提示改为“最多选 4 个”，判定 `selected.size >= 3` 改为 `>= 4`，错误文案改为“最多选择四个独立知识库。”；`docs/writer-module.md` 写“最多四个独立库”。
- [x] **Step 4: 复跑测试。** 上述测试应为 1 passed；再跑 `tests/test_writer_retrieval.py` 全文件与 Node 相关测试。
- [x] **Step 5: 提交。** 只暂存本任务 4 个文件；不要带其他未跟踪文件。

### Task 2: 四库清单、Markdown 源文件与导入脚本

**Files:**
- Create: `docs/knowledge/short-video-creator/manifest.json`
- Create: `docs/knowledge/short-video-creator/libraries/01-seasonal-scholarship/*.md`
- Create: `docs/knowledge/short-video-creator/libraries/02-film-language/*.md`
- Create: `docs/knowledge/short-video-creator/libraries/03-eastern-aesthetics/*.md`
- Create: `docs/knowledge/short-video-creator/libraries/04-general-aigc/*.md`
- Create: `docs/knowledge/short-video-creator/import_creator_kit.py`
- Create: `docs/knowledge/short-video-creator/README.md`
- Create: `docs/knowledge/short-video-creator/queries.json`
- Create: `docs/knowledge/short-video-creator/verify_kit.py`

- [x] **Step 1: 写 manifest。** `manifest.json` 有 `notice` 与 4 个 `{name, dir}`；库名依次为 `视频创作 01 · 岁时考据库`、`视频创作 02 · 电影叙事与视听语言库`、`视频创作 03 · 东方美学库`、`视频创作 04 · 通用 AIGC 库`。目录名用 `01-seasonal-scholarship`、`02-film-language`、`03-eastern-aesthetics`、`04-general-aigc`。
- [x] **Step 2: 写文档。** 每库 14–20 篇，首行 `# 标题`，其余正文；每篇一个可检索问题，300–900 中文字符，写明适用、结论、做法、边界与依据/核对日期。详见设计文档的边界表。不得编造出处；古籍短引、现代归纳、项目实测分开标。
- [x] **Step 3: 写导入脚本。** 参照 `docs/knowledge/harbor-demo/import_demo.py`，但读取 manifest 与 Markdown。`load_kit()` 校验库名不重复、目录存在、每篇首行 `# `、标题 ≤160、正文 ≤50000、无重复标题、每库非空；默认打印预览，`--apply` 才调用 `GET/POST /api/knowledge/libraries`，发现同名库但正文不同则停止，不覆盖；导入后逐篇回读 `versions/{vid}/chunks/1` 的 `body` 核对全文，再打印新增数。直连 127.0.0.1 且不跟代理。
- [x] **Step 4: 写查询与验证。** `queries.json` 至少 16 题（每库 ≥4），`verify_kit.py --port 8011` 按库名找 id、POST `/{id}/search`（bm25 为主，另至少 4 题 hybrid），核对首条标题是否在期望集中，输出命中标题与位次。不得写“全通过”除非实际跑出。
- [x] **Step 5: 离线预览并验证。** 运行 `.venv/Scripts/python.exe docs/knowledge/short-video-creator/import_creator_kit.py`（只预览无写入）；运行 Python 语法检查与 JSON 解析；检查篇数、字数、重复标题。

### Task 3: 写入 8011 并回读

**Files:**
- 不修改旧 `docs/knowledge/harbor-demo/`；数据库写入仅通过 8011 独立知识库 HTTP 接口。

- [x] **Step 1: 记录导入前状态。** GET `http://127.0.0.1:8011/api/knowledge/libraries` 记录原 3 个演示库、文档数（各 4）、数据库升级版本；可在 `.runtime/video-creator-01a28f/` 留记录，不提交。
- [x] **Step 2: 导入。** 运行 `.venv/Scripts/python.exe docs/knowledge/short-video-creator/import_creator_kit.py --port 8011 --apply`。如果同名库已存在而正文不同，停止并人工检查，不得强制覆盖。
- [x] **Step 3: 回读与检索验证。** 检查 4 个新库文档数、所有文档 V1 与原文一致、索引状态；运行 `verify_kit.py --port 8011` 记录每库首条命中。确认原 3 个演示库未变；不新建项目、不改项目选库和偏好、不启动 worker、不调用付费模型。
- [x] **Step 4: 重启 8011 web（只加载新代码，不启动 worker）。** 仅重启 uvicorn 进程；如使用 `scripts.start_data` 需要本机 docker 权限，按需申请审批。若无法安全重启，记录阻塞并保持数据库导入结果。

### Task 4: 文档、设计记录与推送

**Files:**
- Create: `docs/devlog/2026-12-20-video-creator-knowledge-01a28f.md`
- Create: `README` under `docs/knowledge/short-video-creator/README.md`（Task 2）
- Modify: `docs/writer-module.md`（Task 1）
- 已有规格：`docs/superpowers/specs/2026-12-20-video-creator-knowledge-design.md`
- 已有计划：本文件

- [x] **Step 1: 写开发记录。** 记录用户需求与决策、四库边界、实际文件与数量、检索命中、测试结果、选库上限变更、未重启/未实测项、提交/推送状态。
- [x] **Step 2: 最终检查。** `git diff --check`；只核对本任务文件；确认没有把 `.runtime`、`.env`、日志、临时数据库写进提交；检查旧演示库仍在。
- [x] **Step 3: 分阶段提交并尝试推送。** 只暂存本任务文件，提交主题建议 `feat: add reusable video-creation knowledge libraries and allow four-library selection`；`git push origin codex/database-foundation` 后核对远程 SHA；失败则如实记录。
