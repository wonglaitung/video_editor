# 视频编辑工具集

> ⭐ 如果这些工具帮你省下了时间，欢迎去 [GitHub](https://github.com/wonglaitung/video_editor) 点个 Star。你的一个 Star，就是我继续维护、添新功能的最大动力。

基于 MoviePy 与 ffmpeg 的视频处理工具，提供剪辑、压缩、转 GIF、字幕生成/烧录、变速、顶部进度条、TTS 配音等能力。功能以 **Claude Code 技能**（`.claude/skills/`）和命令行脚本两种方式提供。

> 想从零开始做第一条视频？看 [小白操作手册](docs/manual/README.md)。

## 环境依赖

必需：

- `ffmpeg` / `ffprobe`（需在 PATH 中）
- `python3`

安装基础依赖：

```bash
pip install -r requirements.txt   # moviepy>=2.0.0、Pillow
```

按需安装：

```bash
# 字幕识别（较大，含 torch）
pip install openai-whisper

# TTS 配音（在线，需联网）
pip install edge-tts numpy soundfile

# GIF 有损压缩（可选）
sudo apt install gifsicle          # Debian/Ubuntu
brew install gifsicle              # macOS
mkdir -p /tmp/gifsicle && cd /tmp/gifsicle && npm init -y && npm i gifsicle  # 无 sudo
```

中文字幕需要中文字体（如 `Noto Sans CJK SC`），可用 `fc-list :lang=zh family` 查看。

## 目录结构

```
video_editor/
├── README.md
├── requirements.txt
├── .gitignore
├── tests/
│   ├── smoke.sh
│   └── fixtures/storyboard.smoke.json
└── .claude/skills/
    ├── video-clip/          # 剪辑/拼接
    │   ├── SKILL.md
    │   └── scripts/video_clipper.py
    ├── video-compress/      # 压缩
    │   ├── SKILL.md
    │   └── scripts/video_compressor.py
    ├── video-to-gif/        # 转 GIF
    │   └── SKILL.md
    ├── video-subtitle/      # 字幕识别/优化/烧录/变速/进度条
    │   ├── SKILL.md
    │   ├── scripts/subtitle_tools.py
    │   ├── scripts/progress_bar.py
    │   └── references/pitfalls.md
    ├── video-dub/           # TTS 配音 + 按配音重排画面
    │   ├── SKILL.md
    │   └── scripts/dub.py
    └── video-explainer/     # 从分镜生成教程视频
        ├── SKILL.md
        ├── scripts/generate.py
        ├── scripts/storyboard.py
        ├── scripts/tts.py
        ├── scripts/render_pillow.py
        ├── scripts/render_ui.py
        ├── scripts/render_animated.py
        ├── scripts/render_mpl.py
        ├── scripts/compose.py
        ├── scripts/youtube.py
        ├── scripts/comfy_client.py
        ├── scripts/comfy.py
        ├── templates/storyboard.example.json
        ├── templates/storyboard.video.example.json
        ├── templates/ui_motion.example.json
        ├── templates/minimax_h3_t2v_api.json
        └── templates/script.example.md
```

## 技能一览

| 技能 | 用途 | 触发示例 |
|---|---|---|
| `/video-clip` | 剪辑多个片段并合并；整段无损拼接 | `/video-clip in.mp4 -c 0:10-0:30` |
| `/video-compress` | 压缩到目标大小或指定码率 | `/video-compress in.mp4 -s 50m` |
| `/video-to-gif` | 视频转 GIF，控制体积 | `/video-to-gif in.mp4 -w 480 -r 10` |
| `/video-subtitle` | 语音识别生成字幕、优化、烧录、变速重定时、进度条 | `/video-subtitle in.mp4` |
| `/video-dub` | TTS 统一语速配音并按配音重排画面 | `/video-dub --video in.mp4 --srt in.srt --output out.mp4` |
| `/video-explainer` | 从分镜 JSON 生成教程/UI 动效视频，支持 22 种画面版式（含时间轴、KPI、漏斗、金字塔、表格、思维导图、四象限）、ComfyUI 章节 b-roll 与 hero 封面 | `/video-explainer --storyboard story.json --out out.mp4` |

## 命令行用法

### 剪辑

```bash
python3 .claude/skills/video-clip/scripts/video_clipper.py input.mp4 -c 0:10-0:30 -c 1:00-1:30 -o output.mp4
```

时间格式支持 `30`、`1:30`、`0:01:30`。

### 压缩

```bash
python3 .claude/skills/video-compress/scripts/video_compressor.py input.mp4 -s 50m      # 目标 50MB
python3 .claude/skills/video-compress/scripts/video_compressor.py input.mp4 -b 500k     # 指定码率
```

### 拼接（无裁剪）

```bash
printf "file '1.mp4'\nfile '2.mp4'\nfile '3.mp4'\n" > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy 合集.mp4
```

各段分辨率、编码、帧率需一致。

### 转 GIF

```bash
# 两遍调色板法（画质/体积更优）
ffmpeg -y -i in.mp4 -vf "fps=10,scale=480:-1:flags=lanczos,palettegen=max_colors=128:stats_mode=diff" /tmp/pal.png
ffmpeg -y -i in.mp4 -i /tmp/pal.png -lavfi "fps=10,scale=480:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=none" -gifflags +transdiff -loop 0 out.gif
gifsicle -O3 --lossy=80 -o out.gif out.gif     # 可选
```

### 字幕

```bash
# 1. 识别
whisper in.mp4 --language Chinese --model medium --task transcribe --output_format srt --output_dir . --fp16 False

# 2. 优化 + 评估阅读速度
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py optimize in.srt in_优化.srt
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py cps in_优化.srt

# 3. 烧录
ffmpeg -y -i in.mp4 -vf "subtitles=in_优化.srt:force_style='FontName=Noto Sans CJK SC,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1,Shadow=1,MarginV=18'" -c:v libx264 -crf 20 -preset medium -c:a copy in_字幕.mp4
```

### 变速后重定时字幕

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py retime in.srt out.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

`--segments` 使用原始时间轴，`speed<1` 放慢、`1.0` 原速、`end` 表示到字幕结尾。

### 顶部进度条

```bash
python3 .claude/skills/video-subtitle/scripts/progress_bar.py in.mp4 out.mp4
python3 .claude/skills/video-subtitle/scripts/progress_bar.py in.mp4 out.mp4 --color FF7A45 --height 6
```

默认 4px、蓝色 #3EA6FF、半透明底轨；输出强制 `yuv420p` 以兼容播放器。

### TTS 配音

```bash
python3 .claude/skills/video-dub/scripts/dub.py --video 合集_原.mp4 --srt 合集_原.srt --output 合集_配音版.mp4
```

会以统一语速合成配音，按每条配音时长重排画面，重建字幕、叠加进度条并混音。语速用 `--rate "+45%"` 调整，音色用 `--voice`。

### 从分镜生成教程视频

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard .claude/skills/video-explainer/templates/storyboard.example.json --out 成片.mp4
```

也可以先写 Markdown 脚本再转分镜（`# 标题`、`## 小节`、`- 条目`、普通段落）：

```bash
python3 .claude/skills/video-explainer/scripts/storyboard.py \
  --script .claude/skills/video-explainer/templates/script.example.md --out 分镜.json
python3 .claude/skills/video-explainer/scripts/generate.py --storyboard 分镜.json --out 成片.mp4
```

分镜 JSON 的每段包含 `narration`（旁白）和 `visual`（`title`/`agenda`/`section`/`text`/`bullets`/`compare`/`steps`/`quote`/`image_grid`/`image`/`chart`/`code`/`diagram`/`ui`/`video`）。`diagram` 原生重绘示意图（`cards`/`matrix`/`layers`/`flow`/`tracks`）；`chart` 可加 `"engine": "matplotlib"`；`ui` 渲染 2D 矢量动效；`video` 调用 ComfyUI 生成 b-roll。脚本按旁白时长渲染画面，自动完成配音、字幕、进度条与合成。`bullets`/`chart` 加 `"animate": true` 可启用逐条出现/图表生长；`--transition fade|none` 控制段落淡入淡出；`--bgm` 加背景乐并自动循环/淡入淡出/按旁白闪避。TTS 用 `--tts auto|cosyvoice2|piper|edge` 切换。

### UI motion 版式

`ui` 用纯 Pillow 逐帧绘制，适合浅灰网格、白卡片、便签、浏览器、节点流程、看板这类 2D 科普风格。`layout` 支持：

- `desk`：浮动卡片 + 便签
- `browser`：浏览器窗口 + 侧栏
- `nodes`：节点工作流 + 虚线箭头
- `flow`：横向流程
- `kanban`：三列看板
- `compare`：改前/改后对比
- `hero`：全出血图片 + 标题，需 `path`，适合把 ComfyUI hero 图用作片头

```json
{
  "type": "ui",
  "layout": "desk",
  "eyebrow": "PART 02 / 05",
  "title": "把 AI 当新员工来带",
  "subtitle": "定边界 · 发手册 · 卡流程 · 看对比",
  "cards": [
    {"title": "岗位说明书", "desc": "写初稿 / 查资料", "icon": "doc", "color": "pink"},
    {"title": "关键卡点", "desc": "发布前等审核", "icon": "lock", "color": "orange"}
  ],
  "notes": ["人说了算", "先定边界"]
}
```

完整示例见 `templates/ui_motion.example.json`：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard .claude/skills/video-explainer/templates/ui_motion.example.json --out ui_motion.mp4
```

### ComfyUI b-roll 与 hero

- **章节转场 b-roll**：用 `type: "video"`，带 `number` / `title` / `subtitle` / `part`；ComfyUI 生成片段后自动叠加章节标题，并计入 YouTube 章节。
- **片头/封面 hero**：在 `youtube.hero` 里写 `prompt`、`duration`、`megapixels`、`seed`；生成后取首帧作为封面。`full_bleed: true` 时铺满 1280×720 并叠加大标题。
- **风格一致**：hero 要和 b-roll 保持同一风格。写实 b-roll 用 `cinematic photorealistic photograph...`；动漫 b-roll 才用 `anime style illustration...`。
- `--comfy off` 关闭所有 ComfyUI；`auto`（默认）失败回退静态页；`on` 强制。先用 `python3 .claude/skills/video-explainer/scripts/comfy_client.py --check` 确认连接。

```json
{
  "type": "video",
  "prompt": "dark security operations center, slow push-in, cinematic, no text, no logos",
  "duration": 4,
  "seed": 101,
  "number": "01",
  "title": "真实教训",
  "subtitle": "四类事件，同一组缺口",
  "part": "PART 01 / 05"
}
```

```json
"youtube": {
  "hero": {
    "prompt": "cinematic photorealistic corporate photograph, one bank engineer and one white humanoid robot reviewing a document, no text, no logos",
    "duration": 3,
    "megapixels": 0.5,
    "seed": 5253,
    "full_bleed": true
  }
}
```

每次出片还会在输出目录自动生成 `youtube_description.md` 和 `thumbnail.png`；章节取自分镜里的 `section` 段（`video`/`ui` 带 `part` 也计入），缩略图优先用 `youtube.hero` 的 hero 图，否则选用 `ui`/`diagram` 示意图。可在分镜根节点加 `youtube` 对象覆盖标题、简介、标签与说明；不需要时加 `--no-youtube`。

默认接入本地 ComfyUI，但分两种模式：`explainer`（默认）只给 `section` 章节页和显式 `video` 段生成 b-roll，图文/图表/代码/`ui` 保留本地渲染；`aroll` 模式让叙述段默认生成 I2V 连续主画面。用分镜根节点 `"mode": "aroll"` 或 CLI `--mode aroll` 切换；`--no-aroll` 只保留章节 b-roll，`--comfy off` 全部关闭，`--comfy on` 强制。ComfyUI 不可用时自动回退静态页；每段可用 `comfy_prompt` 定制画面，`keyword` 叠加顶部关键词。

**混合复刻推荐**：正片用 `theme: "ui"` + `type: "ui"` 做矢量动效；章节转场用 ComfyUI b-roll；封面/片头用 `youtube.hero.prompt` 生成同风格 hero 并 `full_bleed: true` 铺满。写实、动漫都可以，关键是 hero 与 b-roll 保持一致。

## 典型流程

- **从头生成教程**：写分镜 JSON → `video-explainer` 配音+渲染+合成。
- **教程字幕**：拼接 → Whisper 识别 → 校对/优化 → 烧录 → 抽帧验证。
- **节奏太赶**：局部放慢视频 → `retime` 字幕 → 重新烧录。
- **重新配音**：准备干净视频与同时间轴字幕 → `dub.py` 统一语速配音并重排画面。
- **做动图**：确定分辨率/帧率 → 两遍调色板 → 可选 gifsicle 有损。

## 测试

```bash
bash tests/smoke.sh
```

用内置静音 TTS 跑一遍 `video-explainer`，校验输出视频、`yuv420p`、时长、字幕与完整解码。无需联网。

## 保密红线

`video-explainer` 内置禁止词校验：分镜或字幕一旦命中 `ICBC (Asia) · Financial Technology Department`、`Industry Exchange · 2026`、`ICBC`、`工银亚洲`、`金融科技部` 等，会**立即中止且不输出成片**。公司名、部门名、活动名需泛化/匿名化，内部运营指标需删除或泛化。可用环境变量 `VIDEO_EXPLAINER_FORBIDDEN` 追加黑名单（逗号分隔）。

## 注意事项

- 叠加透明 PNG（进度条等）必须 `format=yuv420p` / `-pix_fmt yuv420p`，否则可能变成 `yuv444p` 导致播放器报编码错误。
- `drawbox` 的宽度不随时间变化，动画用 `overlay` 的逐帧 `x/y` 表达式。
- Whisper 可能漏段或错断句，务必检查时间轴空白并交叉核对。
- 变速会改变其后所有时间点，字幕必须用 `retime` 同步。
- 更多经验见 `.claude/skills/video-subtitle/references/pitfalls.md`。
