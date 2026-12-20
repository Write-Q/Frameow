# FramePilot 接入 Seedream 与 Seedance 能力事实卡

适用任务：确认 FramePilot 当前能用火山方舟的哪些图片、视频能力，以及哪些参数不能写错。

结论：以下为项目文档记载，未验证真实账户效果。据 `docs/volcengine-ark.md`（2026-10-26，引自资料库 S018 的官方接口文档），图片接入 Seedream 4.0、4.5、5.0 Pro/Flash/Lite 的完整 Model ID，单张静态文生图，base64 返回后本地入库；不支持参考图编辑、组图、图层拆分与流式输出。视频接入 Seedance 2.0 系列与 2.5：只接受单首帧；2.0 为 4–15 秒，2.5 为 4–30 秒，时长为整秒，不会自动取整或更改分镜。

视频默认 720p、无声、保留水印；480p/720p 可选；1080p 仅开放 2.0 标准版，2.5 的 1080p 采用 HEVC，与当前 H.264 验收链路冲突而在提交前拒绝；4K 未开放。分镜有对白或声音要求而无声音配置时会拒绝提交，开启声音后的效果仍需人工核验。首帧本地限静态 PNG/JPEG/WebP、≤20MiB、各边 300–6000 像素、宽高比 0.4–2.5。

做法：先核对当前工程保存的模型配置、完整 Model ID、账号已开通与余额，再逐项检查镜号、首帧、时长、分辨率、声音选项；先做一条最短试片，核对实际输出与账单后，才决定是否批量。

边界与反例：证据等级是“项目文档记载，经模拟 HTTP、隔离数据库与浏览器测试”，不是真实账户生成、画质或声音实测。API 接入不等于已开通模型；地区、权限、余额与价格以用户控制台为准。不要从以 `ep-` 开头的 Endpoint ID 推断能力，也不要把这张卡当作外部工具、数字人或声音克隆已接入的证明。

依据与核对：`docs/volcengine-ark.md`（2026-10-26）；`docs/knowledge/aigc-video/README.md`（证据状态）；官方入口（据项目文档核对）：[图片生成 API](https://console.volcengine.com/ark/region:cn-beijing/docs/image-generation-api)、[创建视频任务](https://console.volcengine.com/ark/region:cn-beijing/docs/create-video-generation-task-api)、[模型列表](https://console.volcengine.com/ark/region:cn-beijing/docs/model-list)；核对日期：2026-12-20。
