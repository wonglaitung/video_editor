---
name: video-explainer
description: 从分镜 JSON 从头生成教程/知识讲解视频，本地或在线 TTS 配音，Pillow 渲染图文/图表，自动字幕与进度条
---

# 教程视频生成

从零生成"图文/图表/动画 + 旁白"的教程视频。输入一份分镜 JSON，自动完成配音、画面渲染、字幕、进度条与合成。适合知识讲解、产品介绍、内部培训。

## 用法

```
/video-explainer --storyboard 分镜.json --out 成片.mp4
/video-explainer --storyboard 分镜.json --out 成片.mp4 --tts edge
```

默认 1920×1080、30fps、深色主题、自动叠加顶部进度条、自动生成同名 `.srt`。

## 参数说明

| 参数 | 说明 |
|---|---|
| `--storyboard` | 分镜 JSON（必需） |
| `--out` | 输出视频（必需） |
| `--tts` | `auto`(默认)/`cosyvoice2`/`piper`/`edge`/`command` |
| `--voice` | edge 音色（如 `zh-CN-XiaoxiaoNeural`）或 CosyVoice 说话人 |
| `--tts-model` | 本地 TTS 模型路径（CosyVoice2 目录或 Piper `.onnx`） |
| `--tts-rate` | edge 语速，如 `+10%` |
| `--speaker` | CosyVoice2 说话人（如 `中文女`） |
| `--tts-command` | 自定义 TTS 命令模板（`{text}`/`{text_file}`/`{out}`） |
| `--resolution` / `--fps` / `--theme` | 覆盖分镜里的分辨率/帧率/主题（`dark`/`light`） |
| `--bgm` / `--bgm-volume` | 背景音乐与音量 |
| `--transition` | 段落转场：`fade`(默认)/`none` |
| `--transition-duration` | 淡入淡出时长，默认 0.2 秒 |
| `--no-progress` | 不叠加顶部进度条 |

## 分镜格式

见 `templates/storyboard.example.json`：

```json
{
  "resolution": [1920, 1080],
  "fps": 30,
  "theme": "dark",
  "voice": "zh-CN-XiaoxiaoNeural",
  "segments": [
    {"narration": "旁白文本", "visual": {"type": "title", "text": "标题", "subtitle": "副标题"}},
    {"narration": "旁白文本", "visual": {"type": "bullets", "title": "要点", "items": ["A", "B"], "animate": true}},
    {"narration": "旁白文本", "visual": {"type": "chart", "title": "对比", "chart": "bar", "data": [1, 3, 5], "labels": ["x", "y", "z"], "animate": true}},
    {"narration": "旁白文本", "visual": {"type": "image", "title": "图", "path": "图片.png"}},
    {"narration": "旁白文本", "visual": {"type": "code", "title": "代码", "code": "print('hi')"}}
  ]
}
```

支持的 `visual.type`：`title` / `bullets` / `image` / `chart`（bar/line）/ `code`。
对 `bullets` 或 `chart` 设 `"animate": true` 即启用动画（要点逐条出现、图表生长）。

## 执行步骤

1. 写分镜 JSON（可由人工或本地 LLM 生成）。
2. 运行：
   ```bash
   python3 .claude/skills/video-explainer/scripts/generate.py \
     --storyboard 分镜.json --out 成片.mp4
   ```
3. 脚本会：逐段 TTS → 以配音时长渲染画面 → 拼接 → 生成 SRT → 烧录字幕 → 叠加进度条 → 混音导出。
4. 抽帧与试听检查，必要时调整分镜文案或 `--tail`。

## TTS 引擎

- `auto`：优先本地 CosyVoice2（需 `--tts-model`），其次 Piper（需模型），最后 edge-tts（联网）。
- 24GB GPU 建议安装 CosyVoice2 获得更自然的中文旁白；无 GPU 可用 Piper（CPU）。
- 其他引擎可用 `--tts command` 接入自定义命令。

## 输出

- `<out>.mp4`：成片（含字幕与进度条）
- `<out>.srt`：字幕

## 依赖

- `ffmpeg` / `ffprobe`
- `python3`、`Pillow`、`numpy`、`soundfile`
- TTS 其一：`edge-tts`（联网）、`piper`（CPU）、或 CosyVoice2（GPU）
- 中文字体（如 `Noto Sans CJK SC`）

安装：

```bash
pip install -r requirements.txt
pip install numpy soundfile edge-tts   # 在线/轻量方案
```

## 说明

- 动画由 Pillow 实现（要点逐条出现、图表生长），并配段落淡入淡出转场；全部纯 Python，无需浏览器。
- Manim 需要系统 cairo/pango 依赖，暂未内置；需要矢量数学动画时可通过自定义脚本另行接入。
- 画面按"配音时长"决定，保证音画字幕同步；每段末尾默认留白 0.25s。
- 字幕复用 `video-subtitle/scripts/subtitle_tools.py` 的阈值与格式规范。
