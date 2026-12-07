# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

视频编辑工具集，基于 MoviePy 与 ffmpeg，提供剪辑、压缩、转 GIF、字幕生成/烧录、TTS 配音等能力（以 Claude Code 技能形式组织）。

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 视频剪辑
python3 .claude/skills/video-clip/scripts/video_clipper.py input.mp4 -c 0:10-0:30 -c 1:00-1:30 -o output.mp4

# 视频压缩 (指定目标大小)
python3 .claude/skills/video-compress/scripts/video_compressor.py input.mp4 -s 50m

# 视频压缩 (指定码率)
python3 .claude/skills/video-compress/scripts/video_compressor.py input.mp4 -b 500k
```

## 架构

```
video_editor/
├── README.md             # 技能与用法说明
├── requirements.txt      # 依赖：moviepy、Pillow、numpy、soundfile、matplotlib
├── .gitignore            # 忽略媒体与生成产物
├── tests/
│   ├── smoke.sh
│   └── fixtures/storyboard.smoke.json
└── .claude/skills/       # Claude Code 技能定义（目录 + SKILL.md + scripts）
    ├── video-clip/
    │   ├── SKILL.md
    │   └── scripts/video_clipper.py    # 剪辑/拼接
    ├── video-compress/
    │   ├── SKILL.md
    │   └── scripts/video_compressor.py # 压缩
    ├── video-to-gif/
    │   └── SKILL.md                    # 转 GIF
    ├── video-subtitle/                 # 字幕
    │   ├── SKILL.md
    │   ├── scripts/subtitle_tools.py   # 优化/评估/重定时
    │   ├── scripts/progress_bar.py     # 顶部进度条
    │   └── references/pitfalls.md      # 经验与踩坑
    ├── video-dub/                      # TTS 配音 + 按配音重排画面
    │   ├── SKILL.md
    │   └── scripts/dub.py
    └── video-explainer/                # 从分镜生成教程视频
        ├── SKILL.md
        ├── scripts/generate.py         # 编排
        ├── scripts/storyboard.py       # Markdown 脚本转分镜
        ├── scripts/tts.py              # TTS 引擎抽象
        ├── scripts/render_pillow.py    # 图文/图表渲染
        ├── scripts/render_ui.py        # UI motion 矢量动效
        ├── scripts/render_animated.py  # 逐条/生长动画
        ├── scripts/render_mpl.py       # matplotlib 图表
        ├── scripts/compose.py          # 合成
        ├── scripts/youtube.py          # YouTube 描述/缩略图
        ├── scripts/comfy_client.py     # ComfyUI API 客户端
        ├── scripts/comfy.py            # MiniMax H3 文生视频
        ├── templates/storyboard.example.json
        ├── templates/storyboard.video.example.json
        ├── templates/ui_motion.example.json
        ├── templates/minimax_h3_t2v_api.json
        └── templates/script.example.md
```

## 核心功能

### .claude/skills/video-clip/scripts/video_clipper.py
- `parse_time()`: 解析时间字符串（支持秒、分:秒、时:分:秒）
- `parse_clip()`: 解析时间段字符串（格式：开始-结束）
- `clip_video()`: 剪辑并合并多个片段

### .claude/skills/video-compress/scripts/video_compressor.py
- `parse_size()`: 解析大小字符串（支持 KB、MB、GB）
- `calculate_bitrate()`: 根据目标大小计算视频码率
- `calculate_optimal_resolution()`: 根据码率计算最佳分辨率
- `compress_video()`: 压缩视频，支持画质优化

### .claude/skills/video-subtitle/scripts/subtitle_tools.py
- `optimize`: 合并碎句、限制行宽、保证最短显示时长
- `cps`: 评估字幕阅读速度（字/秒），超标返回非零
- `retime`: 按变速分段将字幕迁移到新时间轴

### .claude/skills/video-subtitle/scripts/progress_bar.py
- 顶部进度条叠加，强制 `yuv420p`，支持 `--audio copy|none|<path>`

### .claude/skills/video-dub/scripts/dub.py
- TTS 统一语速配音，按配音时长重排画面，重建字幕/进度条并混音

### .claude/skills/video-explainer/scripts/generate.py
- 读取分镜 JSON，调用 `tts.py` 配音、`render_pillow.py`/`render_ui.py`/`render_animated.py`/`render_mpl.py` 渲染画面、`compose.py` 合成输出；默认 explainer 模式用 ComfyUI 生成章节 b-roll，`aroll` 模式再让叙述段生成 I2V 主画面，失败回退静态页
- `ui` 类型渲染浅灰网格/白卡片/便签/浏览器/节点看板，适合复刻 2D 矢量科普风格；`youtube.hero.prompt` 可用 ComfyUI 生成动漫全出血封面

### .claude/skills/video-explainer/scripts/storyboard.py
- Markdown 脚本转分镜 JSON：标题/小节/要点/段落

### .claude/skills/video-explainer/scripts/tts.py
- TTS 引擎抽象与缓存；`--check` 预检 edge/piper/CosyVoice2 可用性

### .claude/skills/video-explainer/scripts/youtube.py
- 自动生成 `youtube_description.md`（含章节）与 1280×720 `thumbnail.png`
- `full_bleed=True` 时把 `youtube.hero` 插画铺满并叠加大标题，适合动漫封面

### .claude/skills/video-explainer/scripts/render_ui.py
- `ui` 类型逐帧渲染：`desk`/`browser`/`nodes`/`flow`/`kanban`/`compare`/`hero`
- 浅灰网格背景、白卡片、彩色便签、虚线箭头、卡片错峰弹入与聚焦高亮
- 内部按 1920×1080 排版，输出前缩放到目标分辨率；`anim_fps` 控制逐帧采样率

### .claude/skills/video-explainer/scripts/comfy_client.py
- ComfyUI API：`--check`、提交 API 工作流、轮询与下载产物

### .claude/skills/video-explainer/scripts/comfy.py
- 调用 MiniMax H3 T2V / I2V 工作流生成片段，支持首帧接龙，按 prompt/seed/时长/首帧缓存

## 技能调用

用户可通过 `/video-clip`、`/video-compress`、`/video-to-gif`、`/video-subtitle`、`/video-dub`、`/video-explainer` 技能直接调用功能，详见 `.claude/skills/` 目录与 `README.md`。
