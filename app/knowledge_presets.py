"""Curated starting points for the writer's knowledge preferences.

Presets are suggestions only: the UI copies them into the project fields and
saves those values with the project. They never turn into facts or citations.
"""

KNOWLEDGE_PRESETS = (
    {
        "id": "new-chinese-winter-film",
        "name": "新中式冬日电影",
        "description": "四库联动：岁时考据给依据，电影库讲叙事，美学库定气质，AIGC 库管生成。",
        "library_names": (
            "视频创作 01 · 岁时考据库",
            "视频创作 02 · 电影叙事与视听语言库",
            "视频创作 03 · 东方美学库",
            "视频创作 04 · 通用 AIGC 库",
        ),
        "mode": "bm25",
        "priority": "冬至三候 水泉动 冬至一阳生 白昼渐长 留白 提灯旅人 背影 首帧",
        "style": "30–45 秒竖屏新中式冬日电影短片：风景为尺度，提灯旅人为情绪主体，以背影、侧影和局部动作表现；冷蓝灰为底，只在日出段落给一点暖金；慢推慢移和固定镜头为主，大面积留白，旁白与字幕克制。",
        "checks": "查证水泉动是冬至第三候、冬至一阳生的传统含义和北半球白昼渐长。区分古代物候、传统观念与天文事实。画面不生成中文，发布时声明 AI 生成，保持人物服装、道具与色调连续。",
    },
    {
        "id": "solar-term-explainer",
        "name": "节气知识解说",
        "description": "三库联动：岁时考据、电影叙事与通用 AIGC。把事实讲清楚，用画面带节奏。",
        "library_names": (
            "视频创作 01 · 岁时考据库",
            "视频创作 02 · 电影叙事与视听语言库",
            "视频创作 04 · 通用 AIGC 库",
        ),
        "mode": "bm25",
        "priority": "节气定义 冬至 三候 数九 诗词 常见误传 景别 节奏 字幕",
        "style": "30–60 秒竖屏节气知识解说：开头用一个反常识问题，以一条清晰主线讲清一个节气事实；用景别与细节镜头辅助理解，不堆术语，重点压字幕。",
        "checks": "每个关键事实有出处；区分古籍物候、传统说法和现代气象；不编造习俗适用地区；画面不生成中文。",
    },
    {
        "id": "oriental-poetic-short",
        "name": "东方诗意短片",
        "description": "三库联动：电影叙事、东方美学与通用 AIGC。以一句诗或一个东方意象为主线。",
        "library_names": (
            "视频创作 02 · 电影叙事与视听语言库",
            "视频创作 03 · 东方美学库",
            "视频创作 04 · 通用 AIGC 库",
        ),
        "mode": "bm25",
        "priority": "意境 留白 虚实 气韵 意象 诗句 光线 镜头 背影",
        "style": "20–35 秒竖屏诗意短片：以一句诗或一个东方意象为核，慢节奏、大面积留白；冷色为底、一点暖色；环境声与静默为主，最多一两句旁白。",
        "checks": "诗名和原文准确；意象不堆砌；不自称实拍；字幕不遮挡主体；画面不生成中文。",
    },
)

# Quick style phrases only replace the "倾向怎么拍" field; they do not change
# selected libraries, mode, retrieval priority, or checks.
STYLE_PRESETS = (
    {
        "id": "cinematic",
        "name": "新中式电影感",
        "style": "电影感短片：先定一个主色和一处暖色焦点；以慢推慢移、固定镜头与大面积留白为主；旁白与字幕克制，用环境声与静默留出余韵。",
    },
    {
        "id": "poetic",
        "name": "诗意旁白",
        "style": "诗意旁白短片：文案短句、含蓄，不把画面解释完；镜头多留白与停顿，以环境声和稀疏音乐托住情绪。",
    },
    {
        "id": "explainer",
        "name": "知识科普",
        "style": "知识科普短片：开头用一个明确问题，按一条逻辑线讲清楚一件事；镜头服务于理解，字幕清楚，少用形容词，不堆术语。",
    },
    {
        "id": "story",
        "name": "故事解说",
        "style": "故事解说短片：先建立人物愿望与阻力，再给转折和结果；用画面交代细节，旁白补足因果，结尾留一句回扣或余味。",
    },
)
