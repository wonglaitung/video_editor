---
name: video-explainer
description: 从分镜 JSON 从头生成教程/知识讲解视频，本地或在线 TTS 配音，Pillow 渲染图文/图表，自动字幕与进度条
---

# 教程视频生成

从零生成"图文/图表/动画 + 旁白"的教程视频。输入一份分镜 JSON，自动完成配音、画面渲染、字幕、进度条与合成。适合知识讲解、产品介绍、内部培训。

## ⚠️ 保密红线（最高优先级，不可违背）

生成视频时**绝对不能出现**以下保密标识，任何字段（旁白、标题、条目、字幕、画面文字）都不允许：

- `ICBC (Asia) · Financial Technology Department`
- `Industry Exchange · 2026`
- `ICBC`、`ICBC (Asia)`、`工银亚洲`、`金融科技部`
- `Financial Technology Department`、`Industry Exchange`

同时必须：

- 将公司名、部门名、活动名一律泛化或匿名化（如"某银行""某金融机构"）。
- 删除或泛化内部运营指标（部门数量、成本降幅、处理时长等）。
- 生成前扫描分镜/文案，生成后扫描 SRT；**一旦命中黑名单立即中止，不得输出成片**。
- 需要追加黑名单时设置环境变量 `VIDEO_EXPLAINER_FORBIDDEN`（逗号分隔）。

## 用法

```
/video-explainer --storyboard 分镜.json --out 成片.mp4
/video-explainer --storyboard 分镜.json --out 成片.mp4 --tts edge
```

默认 1920×1080、30fps、深色主题、自动叠加顶部进度条，并自动生成同名 `.srt`、`youtube_description.md`、`thumbnail.png`。需要浅灰网格 + 白卡片 + 便签的 UI 动效风格时，把 `theme` 设为 `ui`（或 `viz`），画面用 `type: "ui"`。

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
| `--resolution` / `--fps` / `--theme` | 覆盖分镜里的分辨率/帧率/主题（`dark`/`light`/`ui`/`viz`） |
| `--bgm` / `--bgm-volume` | 背景音乐与音量 |
| `--bgm-fade` / `--no-duck` | 背景乐淡入淡出秒数（默认 1） / 关闭按旁白自动闪避 |
| `--transition` | 段落转场：`auto`(轮换)/`fade`(默认)/`wipeleft`/`wiperight`/`wipeup`/`wipedown`/`dissolve`/`none` |
| `--transition-duration` | 转场时长，默认 0.2 秒 |
| `--require-sources` | 出处门禁：含数据段落必须提供 `source` |
| `--variant` | 每期变体：`auto`/`azure`/`teal`/`violet`/`amber`/`rose` |
| `--no-progress` | 不叠加顶部进度条 |
| `--no-youtube` | 不生成 `youtube_description.md` 与 `thumbnail.png` |
| `--youtube-title` / `--youtube-tags` | 覆盖 YouTube 标题 / 标签（逗号分隔） |
| `--comfy` | ComfyUI 画面总开关：`auto`(默认，失败回退)/`on`(强制)/`off`(关闭)；同时控制 `youtube.hero` 封面 |
| `--mode` | 项目模式：`explainer`(默认)/`aroll`；也可在分镜根节点写 `mode` |
| `--aroll` / `--no-aroll` | 显式开启/关闭叙述段主画面，覆盖 `mode` |
| `--aroll-duration` / `--aroll-megapixels` | 单段最长秒数（默认 10）/ 分辨率（默认 0.35MP） |
| `--comfy-workflow` | ComfyUI API 工作流（默认 MiniMax H3 T2V） |
| `--comfy-timeout` / `--no-comfy-cache` | 生成超时秒数 / 关闭片段缓存 |

## 从脚本生成分镜

没有现成分镜时，可直接写 Markdown 脚本再转换：

```bash
python3 .claude/skills/video-explainer/scripts/storyboard.py \
  --script 脚本.md --out 分镜.json
```

规则：`# 标题` 生成标题页；`## 小节` 作为后续内容标题；`- 条目` 生成要点页（自动逐条出现）；普通段落生成段落页；空行分段。示例见 `templates/script.example.md`。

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
    {"narration": "旁白文本", "visual": {"type": "compare", "title": "对比", "left": {"title": "改前", "items": ["慢", "易错"]}, "right": {"title": "改后", "items": ["快", "稳定"]}}},
    {"narration": "旁白文本", "visual": {"type": "steps", "title": "步骤", "steps": ["定边界", "写流程", "看数据"]}},
    {"narration": "旁白文本", "visual": {"type": "quote", "text": "一句话观点", "author": "作者"}},
    {"narration": "旁白文本", "visual": {"type": "image_grid", "title": "图集", "images": [{"path": "a.png", "caption": "A"}, {"path": "b.png", "caption": "B"}]}},
    {"narration": "旁白文本", "visual": {"type": "chart", "engine": "matplotlib", "title": "对比", "chart": "bar", "data": [1, 3, 5], "labels": ["x", "y", "z"], "animate": true}},
    {"narration": "旁白文本", "visual": {"type": "chart", "title": "对比", "chart": "bar", "data": [1, 3, 5], "labels": ["x", "y", "z"]}},
    {"narration": "旁白文本", "visual": {"type": "image", "title": "图", "path": "图片.png"}},
    {"narration": "旁白文本", "visual": {"type": "code", "title": "代码", "code": "print('hi')"}}
  ]
}
```

支持的 `visual.type`：`title` / `agenda`（目录）/ `section`（章节分隔）/ `text` / `bullets` / `compare` / `steps` / `quote` / `image_grid` / `image` / `chart`（bar/line）/ `code` / `diagram` / `ui` / `video` / `timeline`（时间轴）/ `kpi`（数字卡）/ `funnel`（漏斗）/ `pyramid`（金字塔）/ `table`（表格）/ `mindmap`（思维导图）/ `matrix`（四象限）。

### UI motion 矢量动效

`ui` 用于复刻浅灰网格、白卡片、便签、浏览器、节点流程、看板这类 2D 动效科普风格。纯 Pillow 逐帧绘制，不依赖 ComfyUI；完整示例见 `templates/ui_motion.example.json`。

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

- `layout`：`desk`（浮动卡片 + 便签）/ `browser`（浏览器窗口 + 侧栏）/ `nodes`（节点工作流 + 虚线箭头）/ `flow`（横向流程）/ `kanban`（三列看板）/ `compare`（改前改后）/ `hero`（全出血图片 + 标题，需 `path`）。
- 通用字段：`eyebrow`、`title`、`subtitle`、`cards`、`notes`、`anim_fps`（默认 12）。
- 专用字段：`browser` 用 `url` / `items`；`nodes` 用 `nodes`；`kanban` 用 `columns`；`compare` 用 `left` / `right`。
- `cards` 支持 `title` / `desc` / `icon` / `color`；`icon` 可选 `doc` / `folder` / `browser` / `check` / `chart` / `lock` / `bot` / `node` / `spark`。
- `color` 可选 `pink` / `blue` / `green` / `orange` / `purple` / `yellow`。
- 动画包含卡片错峰弹入、便签浮动、节点连线生长、聚焦卡片高亮；`anim_fps` 控制逐帧采样率，最终仍输出项目 `fps`。
- 画面内部按 1920×1080 排版后缩放到目标分辨率，1280×720 / 4K 均可直接使用。

`diagram` 用于原生重绘示意图，`layout` 支持：

- `cards`：2 列卡片，`{"cards":[{"title","desc"}]}`
- `matrix`：2×2 矩阵，`{"cells":[{"title","desc"}]}`
- `layers`：分层图，`{"layers":[{"tag","label","desc"}]}`
- `flow`：横向流程，`{"nodes":[{"title","desc"}]}`
 - `tracks`：双轨 + 底部横切层，`{"left":{...},"right":{...},"bottom":{"title","items"}}`

### 常见信息图版式

新增 7 种常用信息图，均支持静态渲染；设 `"animate": true` 可逐条出现。

```json
{"type":"timeline","title":"产品演进","events":[{"date":"2024","title":"起步","desc":"验证需求"},{"date":"2025","title":"扩张","desc":"标准化流程"}]}
{"type":"timeline","orientation":"vertical","title":"里程碑","items":[{"title":"立项"},{"title":"上线"}]}
{"type":"kpi","title":"核心指标","cards":[{"value":"92%","label":"准确率","desc":"抽检样本"},{"value":"3.1x","label":"效率提升"}]}
{"type":"funnel","title":"转化漏斗","stages":[{"label":"访问","desc":"10,000"},{"label":"付费","desc":"320"}]}
{"type":"pyramid","title":"能力层级","levels":[{"label":"目标","desc":"定义结果"},{"label":"数据","desc":"验证与迭代"}]}
{"type":"table","title":"方案对照","headers":["维度","方案A","方案B"],"rows":[["成本","低","高"],["速度","快","慢"]]}
{"type":"mindmap","title":"知识体系","center":"提问哲学","branches":[{"title":"提问","items":["约束","上下文"]},{"title":"验证","items":["可执行","多源"]}]}
{"type":"matrix","title":"优先级矩阵","x_label":"影响","y_label":"紧迫","cells":[{"title":"立即做","desc":"高影响·高紧迫"},{"title":"少做","desc":"低影响·低紧迫"}]}
```

字段说明：

- `timeline`：`events` 或 `items`，每项支持 `date`/`time`、`title`/`label`、`desc`；超过 6 项或 `orientation: "vertical"` 自动改竖排。
- `kpi`：`cards` 或 `items`，每项支持 `value`、`label`、`desc`。
- `funnel` / `pyramid`：`stages` / `levels` 或 `items`，每项支持 `label`/`title` 与 `desc`。
- `table`：`headers` 与 `rows`；行可为数组或 `{表头: 值}` 字典。
- `mindmap`：`center` 与 `branches`，分支支持 `items`。
- `matrix`：`cells` / `items` / `quadrants`（最多 4 项）+ `x_label` / `y_label`。
- 逐条动画：`timeline` / `kpi` / `funnel` / `pyramid` / `table` / `mindmap` / `matrix` 同样支持 `animate: true`。

章节页示例：`{"type":"section","number":"02","title":"四类缺口与框架","subtitle":"两轨七控","part":"PART 02 / 05"}`。

- `chart` 默认用 Pillow 绘制；加 `"engine": "matplotlib"` 使用 matplotlib（更精细，支持 `animate`）。
- `bullets` / `chart` / `timeline` / `kpi` / `funnel` / `pyramid` / `table` / `mindmap` / `matrix` 设 `"animate": true` 启用动画。
- `image_grid` 的 `images` 支持字符串或 `{path, caption}`。

## 转场、出处与安全区

- **转场轮换**：`--transition auto`（或分镜根 `"transition": "auto"`）按段轮换 `fade / wipeleft / wiperight / wipeup / wipedown / dissolve`，也可指定单一类型或 `none`；单段可用 `{"transition": "wipeleft"}` 覆盖。转场用 `xfade` 与黑场衔接，时长精确不变。
- **出处门禁**：`--require-sources`（或根 `"require_sources": true`）开启后，含数据的版式（`kpi`/`chart`/`table`/`timeline`/`funnel`/`pyramid`/`matrix`）必须在段落、`visual` 或根节点提供 `source`，否则拒绝出片；提供后在画面左下角显示「来源：…」页脚。
- **安全区不裁头**：全出血封面与 `ui` hero 默认用 `fit_safe`（完整主体 + 模糊底衬，不裁头），`video` 段默认等比缩放加黑边而不居中裁切；需要旧版裁切可在根设 `"allow_crop_hero": true` 或在段设 `safe_area: false`。
- **每期变体**：`--variant auto`（或根 `"variant"`）按分镜自动选定配色/动效档/转场起点，可选 `azure / teal / violet / amber / rose`；根 `section_backgrounds: [路径...]` 提供时，章节页按变体轮转背景，使每期配色、动画与章节画面有变化。

## 执行步骤

1. 写分镜 JSON，或用 `storyboard.py` 从 Markdown 脚本转换（也可由本地 LLM 生成）。
2. 运行：
   ```bash
   python3 .claude/skills/video-explainer/scripts/generate.py \
     --storyboard 分镜.json --out 成片.mp4
   ```
3. 脚本会：逐段 TTS → 以配音时长渲染画面 → 拼接 → 生成 SRT → 烧录字幕 → 叠加进度条 → 混音导出。
4. 抽帧与试听检查，必要时调整分镜文案或 `--tail`。

## 读音纠偏

中文 TTS 的多音字偶尔读错（如「行」在银行/行业/行号/行级应读 háng）。`tts.py` 默认在**合成前**把易错词替换为同音字（如「银行→银航」），**字幕仍用原文**；缓存 key 纳入纠偏表，改表即自动重合成。可用环境变量 `VIDEO_EDITOR_PRONUNCIATION=<json路径>` 覆盖或追加自定义映射（格式 `{"错读词": "同音字"}`），无需改代码。

## TTS 引擎

- `auto`：优先本地 CosyVoice2（需 `--tts-model`），其次 Piper（需模型），最后 edge-tts（联网）。
- 24GB GPU 建议安装 CosyVoice2 获得更自然的中文旁白；无 GPU 可用 Piper（CPU）。
- 其他引擎可用 `--tts command` 接入自定义命令。

## YouTube 素材

每次出片会在输出目录自动生成：

- `<out>.srt`：字幕（可上传 YouTube）
- `youtube_description.md`：标题、简介、章节、标签与上传建议
- `thumbnail.png`：1280×720 缩略图

章节时间自动取自分镜里的 `section` 段（`video` / `ui` 带 `part` 也计入）；缩略图优先用 `youtube.hero` 生成的动漫插画，否则选用 `ui` / `diagram` 里的示意页。可在分镜根节点用 `youtube` 覆盖文案：

```json
"youtube": {
  "title": "视频标题",
  "title_alternatives": ["备选标题一", "备选标题二"],
  "thumbnail_title": "缩略图短标题（可含换行）",
  "subtitle": "缩略图副标题",
  "description": "视频简介正文",
  "tags": ["教程", "AI", "语音识别"],
  "notes": "免责声明或补充说明",
  "hero": {
    "prompt": "anime style illustration, engineer onboarding a robot colleague, no text, no logos",
    "duration": 3,
    "megapixels": 0.5,
    "seed": 42,
    "full_bleed": true
  }
}
```

- `hero.prompt`：用 ComfyUI MiniMax H3 生成动漫风格封面，取首帧作为 `thumbnail.png`。
- `full_bleed: true`：插画铺满 1280×720，左侧叠加深色渐变与大标题；不写则退回普通左右分栏缩略图。
- 也可用 `"hero": {"path": "封面.png"}` 直接引用本地插画。
- `--comfy off` 时不会调用 ComfyUI；`auto` 失败自动回退静态缩略图。

标题写法：**用大白话说清"谁在什么场景遇到什么问题"**，不要用行业黑话。例如用"会议里中英粤混说，字幕总跟不上？"，而不是"三语语音转写"。建议同时给 2 条备选标题。

不需要素材时加 `--no-youtube`。

## ComfyUI 文生视频（实验）

已内置 MiniMax H3 T2V / I2V 的 API 工作流：`templates/minimax_h3_t2v_api.json`。分两种项目模式：

```bash
# 默认 explainer：章节 b-roll + 静态图文/图表
python3 .claude/skills/video-explainer/scripts/generate.py --storyboard story.json --out final.mp4

# aroll：叙述段默认生成 I2V 连续主画面
python3 .claude/skills/video-explainer/scripts/generate.py --storyboard story.json --out final.mp4 --mode aroll
```

**混合风格推荐**：正片用 `theme: "ui"` + `type: "ui"` 做矢量动效，封面用 `youtube.hero.prompt` 让 ComfyUI 生成动漫插画；两种能力互不干扰。`ui` 不会走 a-roll，也不消耗 ComfyUI 生成时间。

也可以在分镜根节点固定项目模式：

```json
{"mode": "aroll", "segments": [...]}
```

- `explainer`（默认）：`section` 章节页生成 b-roll 并叠加章节标题；图文/图表/代码保留静态版式。
- `aroll`：`text` / `paragraph` / `bullets` / `compare` / `steps` / `quote` 默认生成 I2V 主画面，上一段末帧接下一段首帧；`title` / `agenda` / `chart` / `diagram` / `code` / `image` 仍保留静态。
- 单段可写 `"aroll": true` 强制生成，或 `"aroll": false` 跳过。
- `--comfy auto`（默认）：失败自动回退静态页；`--comfy on`：强制，失败即报错；`--comfy off`：全部关闭。
- `--aroll` / `--no-aroll` 显式覆盖项目模式；`--mode` 优先级高于分镜根节点。
- 每段可用 `comfy_prompt` 指定画面，`comfy_duration` / `comfy_megapixels` 调时长与分辨率；不写则用通用抽象科技背景 + 按旁白固定 seed。

```json
{"type": "section", "number": "01", "title": "真实教训", "subtitle": "四类事件，同一组缺口", "part": "PART 01 / 05", "comfy_prompt": "dark security operations center, slow push-in, no text, no logos"}
```

需要完全自定义时仍可显式写 `video`：

```json
{"type": "video", "prompt": "sunlight through office window blinds, slow push-in, realistic, no text", "duration": 3, "seed": 42, "megapixels": 0.2}
```

也支持直接引用已有片段：`{"type": "video", "path": "clips/broll.mp4"}`。

- 生成片段会按旁白时长缩放/裁切/循环，**丢弃自带音频**，只保留画面；字幕与进度条仍由本技能叠加。
- `video` / 自动章节页都可带 `number` / `title` / `subtitle` / `part`，渲染时叠加章节标题，并把该段计入 YouTube 章节。
- `video` 可带 `keyword`，在顶部叠加 4–8 字关键词；支持 `\n` 换行。
- 片段按 prompt+duration+seed+分辨率缓存到 `~/.cache/video_editor/comfy`，重复渲染不会重复生成。
- 连接地址优先读 `COMFYUI_URL`，否则依次尝试 `127.0.0.1:8188` 与 WSL 网关；可用 `comfy_client.py --check` 自检。
- 自定义工作流需在 ComfyUI 中用 **Export (API)** 导出，再通过 `--comfy-workflow` 指定。

## 输出

- `<out>.mp4`：成片（含字幕与进度条）
- `<out>.srt`：字幕
- `youtube_description.md` / `thumbnail.png`：YouTube 发布素材

## 依赖

- `ffmpeg` / `ffprobe`
- `python3`、`Pillow`、`numpy`、`soundfile`
- `matplotlib`（`chart` 的 `engine: matplotlib`）
- TTS 其一：`edge-tts`（联网）、`piper`（CPU）、或 CosyVoice2（GPU）
- 中文字体（如 `Noto Sans CJK SC`）
- 可选：本地 ComfyUI + MiniMax H3 模型（`video` 类型）

安装：

```bash
pip install -r requirements.txt
pip install edge-tts                 # 在线/轻量 TTS
pip install piper-tts                # 或本地 Piper（CPU）
# CosyVoice2 按官方仓库安装，并准备模型目录
```

TTS 预检与缓存：

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check --tts-model <模型目录>
```

合成结果会缓存到 `~/.cache/video_editor/tts`（可用 `VIDEO_EDITOR_TTS_CACHE` 覆盖），重复渲染同一文案不再重复合成。

## 说明

- 动画由 Pillow 实现（要点逐条出现、图表生长）；`chart` 可切 matplotlib。
- Manim 需要系统 cairo/pango 依赖，暂未内置；需要矢量数学动画时可通过自定义脚本另行接入。
- 画面按"配音时长"决定，保证音画字幕同步；每段末尾默认留白 0.25s。
- 字幕复用 `video-subtitle/scripts/subtitle_tools.py` 的阈值与格式规范。
