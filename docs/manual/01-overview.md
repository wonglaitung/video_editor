# 第 1 章 先看成品

## 本章目标

在动手之前，先知道这套工具的输出长什么样、哪些环节自动、哪些环节必须人工。

## 1.1 一条视频的完整旅程

```text
你的文字
  ↓
分镜 JSON（每段旁白 + 画面）
  ↓
TTS 配音（每段一个 wav）
  ↓
画面渲染（PNG / 动画帧 / ComfyUI 片段）
  ↓
按配音时长合成每段视频
  ↓
拼接 + 配音 + 字幕 + 进度条
  ↓
MP4 + SRT + 封面 + YouTube 描述
```

对应到项目里的脚本：

| 环节 | 文件 |
|---|---|
| 编排 | `.claude/skills/video-explainer/scripts/generate.py` |
| 文字转分镜 | `.claude/skills/video-explainer/scripts/storyboard.py` |
| 配音 | `.claude/skills/video-explainer/scripts/tts.py` |
| 静态图文 | `.claude/skills/video-explainer/scripts/render_pillow.py` |
| UI 动效 | `.claude/skills/video-explainer/scripts/render_ui.py` |
| 轻量动画 | `.claude/skills/video-explainer/scripts/render_animated.py` |
| 图表 | `.claude/skills/video-explainer/scripts/render_mpl.py` |
| 合成 | `.claude/skills/video-explainer/scripts/compose.py` |
| YouTube 素材 | `.claude/skills/video-explainer/scripts/youtube.py` |
| ComfyUI | `.claude/skills/video-explainer/scripts/comfy.py` |

你不需要记住这些文件名。只需要知道：**入口是 `generate.py`，输入是分镜 JSON，输出是一个文件夹。**

## 1.2 三种典型成品

### 类型 A：纯图文/图表

- 适合：教程、课程、产品说明、内部培训
- 画面：标题、要点、对比、步骤、图表、示意图
- 不需要 ComfyUI
- 出片快、可控、最容易批量生产

### 类型 B：UI motion

- 适合：知识科普、方法论、流程拆解
- 画面：浅灰网格、白卡片、彩色便签、浏览器、节点图、看板
- 纯 Pillow 逐帧绘制，不需要 ComfyUI
- 比纯图文更有“动效感”，但仍然高度可控

### 类型 C：混合电影感

- 适合：希望有片头、章节转场和封面的知识视频
- 画面：UI motion 正片 + ComfyUI 章节 b-roll + hero 片头/封面
- 需要 ComfyUI 和显卡
- 风格一致性最关键：写实 b-roll 就配写实 hero，不要写实 b-roll 配动漫 hero

## 1.3 哪些是自动的

- 按旁白时长决定画面长度
- 每段配音
- 画面渲染
- 拼接
- SRT 字幕
- 字幕烧录
- 顶部进度条
- 封面和 YouTube 描述
- 章节时间计算
- ComfyUI 片段缓存

## 1.4 哪些必须人工

- 文案是否准确
- 事实是否核查
- 标题是否夸大
- 画面是否有歧义
- 是否有版权风险
- 是否泄露隐私或内部信息
- 字幕是否错字
- 封面是否有点击欲
- 最终是否发布

## 1.5 一条视频的成本

| 项目 | 纯图文 | UI motion | 混合 ComfyUI |
|---|---|---|---|
| 环境 | 低 | 低 | 中高 |
| 出片速度 | 快 | 中 | 慢 |
| 可控性 | 高 | 高 | 中 |
| 风格上限 | 中 | 中高 | 高 |
| 适合批量 | 很适合 | 适合 | 一般 |

第一次不要选最复杂的路线。

## 1.6 常见误区

### 误区一：以为一条命令就能出好片

命令只负责执行。文案结构、画面选择、节奏仍然需要你判断。

### 误区二：一开始就上 ComfyUI

ComfyUI 会引入连接、显存、模型、缓存、风格一致性等变量。先用 `--comfy off` 把主流程跑通，再逐步加入。

### 误区三：画面越多越好

知识视频最重要的是**信息清晰**。一屏一个观点，比堆满卡片更有效。

### 误区四：忽略字幕和封面

很多视频不是内容不好，而是标题、封面、字幕劝退了观众。

## 本章检查清单

- [ ] 我知道这套工具的输入是分镜 JSON
- [ ] 我知道输出包含 MP4、SRT、封面和 YouTube 描述
- [ ] 我知道纯图文、UI motion、ComfyUI 混合是三条不同路线
- [ ] 我接受“关键一步留给人”
- [ ] 我准备先从最小可用路线开始

下一章开始准备环境。
