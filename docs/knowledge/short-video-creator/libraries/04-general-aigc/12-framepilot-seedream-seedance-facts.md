# FramePilot 接入 Seedream 与 Seedance 能力事实卡

适用任务：查 FramePilot 中 Seedance 单首帧视频的时长、720p 分辨率与声音限制，或确认 Seedream 生图和参考图重做能力。

结论：Seedance 常规视频用单首帧，默认 720p、关闭声音、保留水印。2.0 接收 4–15 秒，2.5 接收 4–30 秒，时长须为整秒。分镜要求对白或声音时，须启用生成声音。视频语义审核发现动作、人物、道具、状态或空间偏差后，可用当前分镜版本已选用的静态图做定向重做。

做法或要点：
- 图片生成使用 Seedream 4.0、4.5、5.0 Pro/Flash/Lite 完整 Model ID，单张静态文生图，base64 返回后本地入库。图片工具未接入参考图编辑、组图、图层拆分和流式输出。
- 常规视频使用 Seedance 2.0 系列或 2.5 的完整 Model ID，提交时保留分镜时长。
- 定向重做须选同版本的成功候选和已完成的语义审核报告，再选一条偏差。可选择场景、服装、人物参考并可加入本镜首帧，去重后合计最多 4 张、45 MB，接口以参考图角色提交。相邻镜头需已有选片，才可用于重做后的连续性复审。

480p/720p 可选。项目只对 2.0 标准版开放 1080p。2.5 的 1080p 采用 HEVC，项目在提交前拒绝，现有验收链路使用 H.264。4K 未开放。生成声音的效果需人工核验。首帧本地限静态 PNG/JPEG/WebP、≤20MiB、各边 300–6000 像素、宽高比 0.4–2.5。

做法：先核对当前工程保存的模型配置、完整 Model ID、账号已开通与余额，再逐项检查镜号、首帧、时长、分辨率、声音选项；先做一条最短试片，核对实际输出与账单后，才决定是否批量。

边界与反例：证据等级是“项目文档记载，经模拟 HTTP、隔离数据库与浏览器测试”，不是真实账户生成、画质或声音实测。API 接入不等于已开通模型；地区、权限、余额与价格以用户控制台为准。不要从以 `ep-` 开头的 Endpoint ID 推断能力，也不要把这张卡当作外部工具、数字人或声音克隆已接入的证明。

依据与核对：项目实现 `app/production/ark.py`、`app/production/shot_redo.py` 与 `app/production/video_runtime.py`。常规接入见 `docs/volcengine-ark.md` 与来源 S018。[图片生成 API](https://console.volcengine.com/ark/region:cn-beijing/docs/image-generation-api)、[创建视频任务](https://console.volcengine.com/ark/region:cn-beijing/docs/create-video-generation-task-api)。核对日期：2026-12-20。
