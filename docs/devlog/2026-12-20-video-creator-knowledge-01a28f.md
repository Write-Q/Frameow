# 视频创作四库：可复用的短视频知识底座（01a28f）

## 需求与已确认取舍

用户先准备演示用知识库，随后明确目标是**可跨项目复用、有高复杂度的视频创作知识底座**，不只是为冬至一条片子找资料。经多轮讨论确认：

- 生产形态：**无真人出镜的 AI 画面 + 旁白或字幕**。数字人口播、口型同步、声音克隆放后续扩展。
- 四库同时为一套、各管一层：`视频创作 01 · 岁时考据库`、`视频创作 02 · 电影叙事与视听语言库`、`视频创作 03 · 东方美学库`、`视频创作 04 · 通用 AIGC 库`。
- 主题领域库是需要的（曾讨论的范围收缩不代表去掉它）；「冬至」只做岁时库的一个验收主题，不另建一次性库。
- 电影语言和东方美学分开；通用 AIGC 库扩大到文本、图像、视频、音频、Agent、RAG、评测与工程，但仍以短视频自媒体的高频任务排序、以无真人出镜为主线。
- 单项目可选独立库上限由 **3 调到 4**。原有整轮最多 **5 段、合计 3000 字**的取用预算本轮不改；先验证检索是否仍可用，不静默扩大上下文。
- 独立合规库、运营传播库不做；引用边界、AI 标识和版权只作为库内卡片或发布检查，不冒充法律意见。

## 实际改动

### 代码与说明

- `app/domain.py` 的 `WriterKnowledge.library_ids` 的 `max_length` 从 3 改为 4。
- `app/static/writer-knowledge.js` 放开第 4 个勾选，提示和「最多选择四个」错误文案同步。
- `docs/writer-module.md` 改为「最多四个独立库」；根 `README.md` 增加四库入口；新增规格、实施计划和本记录。
- 新增 `tests/test_writer_retrieval.py::test_four_libraries_allowed_and_five_rejected`：五库 422；四库创建的首次编剧历史按选库顺序各取到 1 段，仍不超过 5 段/3000 字。

### 可复用四库源稿

源稿在 `docs/knowledge/short-video-creator/`：`manifest.json`、四组每篇 `# 标题` + 正文的 Markdown、`queries.json`、`import_creator_kit.py`、`verify_kit.py`、`README.md`。共 **82 篇**：

| 库 | 篇数 | 覆盖摘要 |
| --- | ---: | --- |
| 视频创作 01 · 岁时考据库 | 18 | 节气定义、2026 冬至时刻、三候、数九与消寒图、饮食与地域差异、诗文、误传辨析、来源清单 |
| 视频创作 02 · 电影叙事与视听语言库 | 20 | 短片结构、钩子、铺垫回收、旁白、分镜表、景别、构图、光线、色彩、剪辑、声音、无真人人物表演、竖屏、验收 |
| 视频创作 03 · 东方美学库 | 20 | 意境、留白、计白当黑、虚实、气韵六法、诗画关系、三远、园林、墨色与朱砂、意象、高级感、伪古风、镜头转译 |
| 视频创作 04 · 通用 AIGC 库 | 24 | 生成式 AI 基础、脚本/提示词、首帧、图生视频、人物一致性、TTS、字幕、声音、剪辑、成本、失败档案、评测、版权标识、Agent/RAG、工具时效、术语 |

文档以单主题卡为主，标明适用、结论、做法、边界与依据/核对日期（2026-12-20）；稳定知识、时效信息与经验判断分开。四组文档由并行子任务起草后，主代理复核了结构、篇数、字数、标题唯一性与关键内容，并实际导入检索；未声称逐条独立复验所有引文。

## 验证证据

- 源稿结构：`tests/test_creator_kit.py` 2 passed（四库可加载、每库 ≥14 篇、标题唯一、正文含依据与日期、验收题指向已有标题）。四库实际篇数为 18/20/20/24。
- 回归：`pytest tests/test_writer_module.py tests/test_writer_retrieval.py tests/test_board_knowledge.py tests/test_creator_kit.py` → **24 passed, 1 warning**（36.02s）。`TEST_DATABASE_URL` 由 8011 同源 pgvector 服务的维护库 `postgres` 派生，用例仍由夹具创建/清理随机 `fp_test_` 库，不写业务库。
- 说明：首轮误用 5433 的普通 `postgres:17` 服务时，一条历史混合检索用例因该测试库没有 pgvector 而失败；换到 8011 同源 pgvector 服后为 6/6 passed，再合并跑得 24 passed。该环境差异不是本轮代码回归，也没有为此改业务库。
- 浏览器：设置本机 `NODE_PATH=.runtime/browser-tests/node_modules` 与 Edge 路径后，`tests/test_writer_browser.py` **1 passed**（20.71s）。它验证原编剧交互未回退，不单独证明四选一 UI 的点击路径。
- 8011 实机：导入前 3 个「栖湾演示」库各 4 篇；导入后新四库依次 18/20/20/24 篇，全部 V1 且 `indexed=true`，嵌入为 `qwen3-embedding:0.6b`。原三库仍各 4 篇，未改动；未创建项目、未改选库/偏好。
- 导入幂等：第二次 `import_creator_kit.py --port 8011 --apply` 输出「新增 0 篇」，逐篇回读原文一致。
- 检索验收：`verify_kit.py --port 8011` 输出 **27/27 题首条命中期望主题**（20 题 bm25、7 题 hybrid），覆盖四库。只是检索命中，不等于模型采纳或生成质量。
- 重启 8011 的 web 进程加载代码（只重启 web，未启动 worker）：`/openapi.json` 的 `WriterKnowledge.library_ids.maxItems=4`，服务端返回的 `writer-knowledge.js` 已含「最多选 4 个」。旧库仍可读取，`/api/knowledge/libraries` 返回 7 个库。
- 凭证与临时文件未提交；导入前后快照、幂等日志和 `verify.log` 在忽略目录 `.runtime/video-creator-01a28f/`。没有调用付费模型或发送真实编剧/视频生成请求。

## 未完成与下一步

- 尚未新建/运行「冬至 · 候光」项目，不验证真实编剧/视频模型对四库资料的采纳效果、最终镜头效果或平台发布结果。
- 四库同时选时的 5 段/3000 字预算只是通过检索题和既有单元测试验证，未做真实长对话/多轮效果对比；若后续证明不足，再按实测调整。
- 各库内容为 v1；模型价格/平台规则等时效信息需使用前复核。现有研发资料 `docs/knowledge/aigc-video/` 仍是参考索引，未完全迁入运行时库。
- 更新库内容的流程：工作台按同标题导入新版本后同步源稿；当前导入脚本对同名不同正文会停止，不强行覆盖。
- 下一步：在 8011 为冬至样片新建项目，同时勾选四库并填写偏好，先看编剧/分镜检索快照，再决定是否生成图片与视频。

## 相关文件与提交

- 规格：`docs/superpowers/specs/2026-12-20-video-creator-knowledge-design.md`
- 计划：`docs/superpowers/plans/2026-12-20-video-creator-knowledge.md`（检查项已勾）
- 源稿与工具：`docs/knowledge/short-video-creator/README.md`
- 提交：`6893e05` 四库选择上限与设计/计划；`50d4f63` 四库源稿、导入检索脚本与测试。已推到 `origin/codex/database-foundation` 并核对远程 SHA；未合并 main。
