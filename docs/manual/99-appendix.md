# 附录

## A. 命令速查

### 环境

```bash
git clone https://github.com/wonglaitung/video_editor.git
cd video_editor
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -U pip
pip install -r requirements.txt
pip install edge-tts
```

### 自检

```bash
ffmpeg -version
fc-list :lang=zh | head
python3 .claude/skills/video-explainer/scripts/tts.py --check
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
bash tests/smoke.sh
```

### 生成视频

```bash
mkdir -p output

python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard docs/manual/examples/storyboard.min.json \
  --out output/first_video.mp4 \
  --tts edge \
  --voice zh-CN-XiaoxiaoNeural \
  --comfy off
```

### Markdown 转分镜

```bash
python3 .claude/skills/video-explainer/scripts/storyboard.py \
  --script my_script.md --out my_storyboard.json
```

### 字幕

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  cps output/first_video.srt

python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  optimize output/first_video.srt output/first_video_优化.srt

python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  retime input.srt output.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

### 进度条

```bash
python3 .claude/skills/video-subtitle/scripts/progress_bar.py \
  input.mp4 output.mp4

python3 .claude/skills/video-subtitle/scripts/progress_bar.py \
  input.mp4 output.mp4 --color FF7A45 --height 6
```

### 静音测试

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard story.json --out output/silent.mp4 \
  --tts command \
  --tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 1.0 {out}" \
  --comfy off
```

### 压缩

```bash
python3 .claude/skills/video-compress/scripts/video_compressor.py input.mp4 -s 50m
python3 .claude/skills/video-compress/scripts/video_compressor.py input.mp4 -b 500k
```

### 剪辑

```bash
python3 .claude/skills/video-clip/scripts/video_clipper.py input.mp4 \
  -c 0:10-0:30 -c 1:00-1:30 -o output.mp4
```

## B. 常用参数

| 参数 | 说明 |
|---|---|
| `--storyboard` | 分镜 JSON |
| `--out` | 输出 MP4 |
| `--tts` | `auto` / `edge` / `piper` / `cosyvoice2` / `command` |
| `--voice` | 音色 |
| `--tts-rate` | 语速，如 `+10%` / `-5%` |
| `--theme` | `dark` / `light` / `ui` / `viz` |
| `--resolution` | 如 `1920x1080` |
| `--fps` | 帧率 |
| `--transition` | `fade` / `none` |
| `--bgm` | 背景音乐 |
| `--no-progress` | 关闭顶部进度条 |
| `--no-youtube` | 不生成 YouTube 素材 |
| `--comfy` | `auto` / `on` / `off` |
| `--mode` | `explainer` / `aroll` |
| `--no-aroll` | 关闭叙述段主画面 |
| `--aroll-duration` | 单段最长秒数 |
| `--aroll-megapixels` | a-roll 分辨率 |
| `--comfy-workflow` | 自定义 ComfyUI 工作流 |
| `--comfy-timeout` | ComfyUI 超时 |
| `--no-comfy-cache` | 关闭 ComfyUI 缓存 |

## C. 分镜字段

### 顶层

```json
{
  "resolution": [1920, 1080],
  "fps": 30,
  "theme": "ui",
  "voice": "zh-CN-XiaoxiaoNeural",
  "mode": "explainer",
  "youtube": {},
  "segments": []
}
```

### segment

```json
{
  "narration": "旁白",
  "visual": {}
}
```

### visual 通用

```json
{
  "type": "ui",
  "title": "标题",
  "subtitle": "副标题",
  "number": "01",
  "part": "PART 01 / 05",
  "animate": true,
  "transition": "fade"
}
```

### ui

```json
{
  "type": "ui",
  "layout": "desk",
  "eyebrow": "PART 01 / 05",
  "title": "标题",
  "subtitle": "副标题",
  "cards": [],
  "notes": [],
  "nodes": [],
  "columns": [],
  "left": {},
  "right": {},
  "url": "",
  "items": [],
  "anim_fps": 12,
  "path": "assets/hero.png"
}
```

### video

```json
{
  "type": "video",
  "prompt": "cinematic ... no text, no logos",
  "path": "broll/part01.mp4",
  "duration": 4,
  "seed": 101,
  "megapixels": 0.35,
  "aspect": "16:9 (Widescreen)",
  "keyword": "关键点",
  "number": "01",
  "title": "章节标题",
  "subtitle": "章节副标题",
  "part": "PART 01 / 05",
  "first_frame": "frame.png",
  "last_frame": "frame.png"
}
```

### diagram

```json
{
  "type": "diagram",
  "layout": "cards",
  "title": "标题",
  "cards": [{"title": "A", "desc": "说明"}],
  "cells": [{"title": "A", "desc": "说明"}],
  "nodes": [{"title": "A", "desc": "说明"}],
  "layers": [{"tag": "L0", "label": "层", "desc": "说明"}],
  "left": {"title": "左", "items": []},
  "right": {"title": "右", "items": []},
  "bottom": {"title": "底部", "items": []}
}
```

## D. UI 图标与颜色

图标：

```text
doc / folder / browser / check / chart / lock / bot / node / spark
```

颜色：

```text
pink / blue / green / orange / purple / yellow
```

## E. Prompt 模板库

### 写实章节 b-roll

```text
dark security operations center, rows of monitors with blurred data,
slow push-in, cinematic, realistic, no text, no logos, no people
```

### 写实 hero

```text
cinematic photorealistic corporate photograph,
one Chinese bank engineer with glasses and one white humanoid robot,
reviewing a document together at a modern office desk,
warm desk lamp, dark server room bokeh,
shallow depth of field, premium corporate,
no text, no logos, no watermark
```

### 动漫 b-roll

```text
anime style illustration, a young engineer onboarding a friendly robot,
modern office, warm light, cel shading, clean line art,
no text, no logos
```

### 抽象科技背景

```text
abstract glass architecture, dark blue and charcoal,
volumetric light, slow camera move,
cinematic, realistic, no text, no logos
```

### 通用禁止项

```text
no text, no logos, no watermark
```

## F. 发布前检查清单

### 内容

- [ ] 标题准确
- [ ] 开头 10 秒说清主题
- [ ] 每段一个观点
- [ ] 结论清楚
- [ ] 事实核查

### 画面

- [ ] 文字不溢出
- [ ] 字幕不挡内容
- [ ] 风格统一
- [ ] 封面手机可读
- [ ] hero 与 b-roll 风格一致

### 声音

- [ ] 音量一致
- [ ] 无爆音
- [ ] 无长静音
- [ ] 多音字正确

### 合规

- [ ] 无客户数据
- [ ] 无内部指标
- [ ] 机构名/部门名已泛化
- [ ] 版权确认
- [ ] AI 生成内容已标注（如需要）

### 上传

- [ ] 标题/描述/标签
- [ ] 章节
- [ ] 字幕
- [ ] 封面
- [ ] 播放列表
- [ ] 结束画面

## G. 术语表

| 术语 | 解释 |
|---|---|
| 分镜 | 一段旁白 + 一段画面的组合 |
| 旁白 | 视频里读出来的文字 |
| TTS | 文字转语音 |
| SRT | 字幕文件格式 |
| CPS | 每秒阅读字数 |
| b-roll | 辅助画面/转场画面 |
| hero | 片头主视觉/封面图 |
| a-roll | 叙述主画面 |
| seed | 生成随机种子 |
| megapixels | 生成分辨率规模 |
| UI motion | 卡片/便签/节点风格的 2D 动效 |
| yuv420p | 常用视频像素格式 |

## H. 常见错误索引

| 错误 | 章节 |
|---|---|
| JSON 解析失败 | 第 3、10 章 |
| TTS 没声音 | 第 6、10 章 |
| 字体方块 | 第 2、10 章 |
| ComfyUI 连不上 | 第 7、10 章 |
| 显存不足 | 第 7、10 章 |
| 字幕不同步 | 第 6、10 章 |
| 封面被裁 | 第 8 章 |
| 没有章节 | 第 4、8 章 |

## I. 下一步

- 用最小示例做第一条视频
- 把一篇自己的文章拆成分镜
- 尝试 UI motion
- 需要电影感时再上 ComfyUI
- 发布前按清单检查
- 用数据改进下一支视频
