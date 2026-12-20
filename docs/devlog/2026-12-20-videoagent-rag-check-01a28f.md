# VideoAgent RAG 接入检查（01a28f）

用户要求确认整个 VideoAgent 的 RAG 调用是否正常。本轮为只读审查 + 既有/新增自动化测试 + 8011 数据核对；没有为检查调用付费模型或创建真实项目/分镜运行。

## 接入点（代码与行为）

| VideoAgent 环节 | 是否用知识库 | 现状 |
| --- | --- | --- |
| 编剧构思/写稿/复审 | 是 | 项目 `writer_knowledge` 选 1–4 个独立库，可加本项目私有资料；每轮按 priority 加权检索，最多 5 段/3000 字；结果和选库/偏好快照写入 `writer_history`，偏好只作软约束 |
| 分镜规划 storyboard-run | 是 | `knowledge_mode='writer'` 沿用编剧选库与偏好，按剧本+镜头要求重新检索（不沿用旧原文，快照仍保留旧原文）；`project` 只查当前项目私有资料；`manual` 只用手选 data_refs。手选优先、自动候补，共 5 段/3000 字上限 |
| 文字审核 review-run | 是（快照） | `use_generation_knowledge=true` 时复用原分镜 run 的 `project_evidence` 与 `writer_preferences`，不重新检索、不跟随资料新版；未勾选则不带 |
| 图片提示词/首帧、视频输入与视频生成、视频语义审核、后期剪辑 | 否 | 消费确认后的分镜/选中素材，不调用知识库检索；静态技能提示词不算 RAG |

补充边界：当前没有「生成后按需补查」「审核自主选库」「逐镜引用归因」；`docs/knowledge/aigc-video/` 是研发参考索引，不是运行时的第五个库。文档、分镜和审核都不会因为资料更新自动改写。

## 关键用例

- `tests/test_board_knowledge.py::test_writer_to_board_and_review_use_distinct_snapshots`：编剧选库进入分镜，未选库不泄漏；手选优先；旧快照可复用；资料更新后同幂等键只回放、不重检索；新运行取新版。
- `test_four_libraries_flow_to_storyboard_evidence`（本轮新增）：四库作为编剧选择 → 确认剧本 → `knowledge_mode=writer` 生成分镜；4 库均命中，5 段/3000 字以内，分镜模型收到同一份 `project_evidence` 和 `writer_preferences`，运行 manifest 保存 `knowledge.preferences`。
- 其余既有用例：项目隔离与手选优先；检索中改资料/模型配置触发 409 且不生成；同键并发仅一次生成；无关键词支持/超预算在调用规划器前停止；只填偏好不得发起检索；文字审核复用/关闭快照。
- `tests/test_data_video.py::test_qa_to_video`：DataAgent 问答命中 → 手选依据加入 → 分镜 → 首帧/视频 → 选用的资料到视频链路（替身供应商）。
- 检索侧：四库 82 篇、27/27 条验收查询首条命中；8011 当前离线可用。

## 验证结果与 8011 现状

- 当天合并回归：`test_knowledge_guides.py`、`test_board_knowledge.py`、`test_writer_retrieval.py`、`test_creator_kit.py`、`test_domain_schema.py`、`test_data_agent.py` → **34 passed, 1 skipped**（47.48s）；`test_data_video.py` → **2 passed**；`test_writer_module.py` → **10 passed**；`test_writer_browser.py` → **1 passed**（12.91s）。真实 PostgreSQL/pgvector + BM25/CharacterEmbedding 替身 + 编剧/分镜/审核/供应商替身；未证明真实模型采纳或审美效果。
- 8011 数据库：1 个项目（`608a011d…`，`mode=direct`，`status=ready_for_production`，`writer_knowledge=NULL`，`writer_history=0`）；`fp_storyboard_runs=0`。因此 **现有 8011 唯一项目没有选库，也不能证明自动 RAG**；需新建一个 collaboration/free 项目并选中四库，才能看到运行记录里的 `project_evidence`。没有替用户创建或改动它。
- 当前 8011 已有 4 个新视频创作库（18/20/20/24 篇，V1 索引齐）与 3 个旧演示库；导览迁移 0019 已生效。

## 结论

**已接入且测试正常的是「编剧 → 分镜规划 → 文字审核复用快照」这一段 VideoAgent RAG；不是整个 VideoAgent 全流程都检索。** 后续若要扩成真正的全流程，可评估生成后补查、逐镜证据引用、视频审核引用证据，以及为在线演示创建带四库选择的真实项目。
