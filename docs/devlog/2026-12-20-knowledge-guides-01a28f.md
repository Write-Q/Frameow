# 知识库导览与一键推荐偏好（01a28f）

## 需求与取舍

四库建好后，列表只有库名和篇数，新使用者不知道每个库讲什么，也不一定会写三栏偏好。用户同意补「库简介与示例问题 + 选库后一键套用推荐偏好」。

继续坚持上一轮的边界：**推荐值可以跟库/方案走，真正生效的偏好仍保存在项目里**。导览只帮助选库，不进入检索、不作事实依据；套用方案只改当前表单，不自动提交创作；完全不填偏好仍可按所选库做默认关键词检索。

## 实际改动

- 迁移 `0019_library_guides`：`fp_data_libraries` 新增可空 JSONB 列 `guide`；`app/data_schema.py` 同步。旧库没有 guide 时不变，界面只显示名称与篇数。
- `app/data_agent.py`：`LibraryGuide`（简介 1–200 字、主题 ≤8、示例问题 ≤5、每条 ≤160 字，多余字段/空条目拒绝）；`GET /api/knowledge/libraries` 返回 guide；`PUT /api/knowledge/libraries/{id}/guide` 写入；新增 `GET /api/knowledge/presets`。
- 新增 `app/knowledge_presets.py`：3 套人工整理推荐方案（新中式冬日电影：四库；节气知识解说：岁时+电影+AIGC；东方诗意短片：电影+美学+AIGC）和 4 个风格快捷项（新中式电影感、诗意旁白、知识科普、故事解说）。
- `app/domain.py`：`WriterKnowledge.preset_id`（默认空，≤80 字）只记录最近套用的方案；三个偏好与选库不变。手改选库、检索方式、偏好字段或点风格快捷时，前端清空该标记。
- `app/static/writer-knowledge.js` / `.css`：知识库行显示简介、主题标签、折叠的示例问题；新增推荐方案按钮与风格快捷按钮；`refresh` 同时读取库清单和 `/api/knowledge/presets`，推荐读取失败不阻塞库清单。
- `manifest.json` 给四库补 guide；`import_creator_kit.py` 支持 PUT guide 并再次回读四库原文和篇数。
- 更新 `docs/writer-module.md`、`docs/postgresql.md`、知识库 README；新增设计文档 `docs/superpowers/specs/2026-12-20-knowledge-guides-design.md`。
- 静态资源版本号在 `index.html` 更新为 `20261220a`，避免缓存旧 JS/CSS。

## 验证

- `pytest tests/test_knowledge_guides.py tests/test_board_knowledge.py tests/test_writer_retrieval.py tests/test_creator_kit.py tests/test_domain_schema.py tests/test_data_agent.py -q` → **34 passed, 1 skipped**（47.48s）。其中 `test_knowledge_guides.py` 覆盖导览往返/校验、预设上限与接口、`preset_id` 校验。
- 另：`tests/test_data_video.py` 2 passed、`tests/test_writer_module.py` 10 passed、`tests/test_writer_browser.py` 1 passed（12.91s，Playwright + Edge）。本轮共记录到 47 passed、1 skipped；未跑仓库全量。
- 8011：重启后 `alembic_version=0019_library_guides`，四库 guide 已写入并可经列表接口回读；`/api/knowledge/presets` 返回 3 个方案、4 个风格；`/openapi.json` 中 `WriterKnowledge.preset_id` 存在、选库上限仍为 4。
- 无头 Edge（390×844，真实 8011 页面）：4 条导览简介、3 个推荐按钮、4 个风格快捷均出现；点「新中式冬日电影」后 4 个库被勾选，priority/style/checks 填入；拦截并中止的提交请求体含 `library_ids` 4 个与 `preset_id=new-chinese-winter-film`；点「诗意旁白」只替换 style，库选择仍 4 个。页面无横向溢出、无 pageerror。临时验证脚本在忽略目录 `.runtime/knowledge-guides-01a28f/check-ui.cjs`，未提交。
- 四库检索验收复跑仍为 **27/27** 首条命中。未调用付费模型、未提交 8011 创作请求（浏览器验收的请求已中止）、未改现有项目选择/偏好。四库正文与篇数未变。

## 局限与下一步

- 推荐方案是代码内人工配置（`app/knowledge_presets.py`），没有管理界面或用户自建方案；方案靠库名匹配，改库名需同步改代码。
- `preset_id` 只记录最近套用的方案；没有单独保存「用户改了什么」的 diff 报告，最终三栏与选库字段本身就是实际提交值。
- 用 `guide` 写入/覆盖需要 PUT 接口；没有单独的导览编辑界面，主要靠导入清单和脚本维护。旧库/默认可无 guide。
- 未做真实模型对「导览/推荐」的理解效果或转化测试；下一步可在 8011 新建冬至演示项目，真实套用方案，再看编剧和分镜的检索快照。

## 相关提交

- 本轮功能提交：`96caedd`（知识库导览、一键推荐方案、0019 迁移、四库分镜 RAG 用例）；基线 `96a369d`。分支 `codex/database-foundation`。
