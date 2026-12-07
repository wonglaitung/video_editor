# 从一份文字到 YouTube 成片

**零基础 AI 视频自动化操作手册**

这是一份写给内容创作者的操作手册。你不需要会剪辑，也不需要会编程，只要会复制命令、会改几段文字，就能把一份文字稿变成一支带配音、字幕、画面和 YouTube 发布素材的视频。

> 本手册基于 `video_editor` 项目。所有命令默认在项目根目录执行。

## 这套工具能做什么

一条完整的流水线：

```text
文字稿
  → 分镜 JSON
  → TTS 配音
  → 画面渲染（UI 动效 / 图表 / 示意图 / ComfyUI b-roll）
  → 字幕与进度条
  → 合成 MP4
  → YouTube 标题、描述、章节、封面
```

适合：

- 知识科普、产品介绍、内部培训
- 没有剪辑团队，但需要稳定出片
- 希望把长文、脚本、课程内容快速视频化
- 想保留人工审核，而不是完全放任 AI

不适合：

- 要求电影级真人实拍
- 完全不想改文字、不想检查成片
- 需要复杂转场、特效包装的传统剪辑项目

## 三条学习路线

| 路线 | 你会得到 | 需要 ComfyUI | 建议章节 |
|---|---|---|---|
| L1 最小可用 | 图文 + 配音 + 字幕 + 封面 | 不需要 | 前言、1–6、8 |
| L2 风格化 | UI motion 卡片、便签、流程图、对比页 | 不需要 | 1–6、8、11 |
| L3 电影感 | 章节 b-roll + hero 片头 + 风格一致性 | 需要 | 全部 |

**建议第一次先走 L1。** 先成功出片，再考虑风格和 ComfyUI。

## 目录

- [前言](00-preface.md)
- [第 1 章 先看成品](01-overview.md)
- [第 2 章 环境准备](02-environment.md)
- [第 3 章 10 分钟做出第一条视频](03-first-video.md)
- [第 4 章 把文字变成分镜](04-script-to-storyboard.md)
- [第 5 章 画面系统](05-visuals.md)
- [第 6 章 配音与字幕](06-voice-subtitles.md)
- [第 7 章 ComfyUI 进阶](07-comfyui.md)
- [第 8 章 YouTube 发布](08-youtube.md)
- [第 9 章 质量与合规](09-quality-compliance.md)
- [第 10 章 故障排查](10-troubleshooting.md)
- [第 11 章 案例拆解](11-case-studies.md)
- [第 12 章 进阶扩展](12-advanced.md)
- [附录](99-appendix.md)

## 本书约定

- 命令都在项目根目录执行。
- `python3` 指你的 Python 3 解释器；Windows 原生环境可能是 `python`。
- 代码块里的路径、标题、旁白都可以替换成你自己的内容。
- **不要直接照抄示例里的公司名、客户数据或内部指标。**
- 第一次运行建议加 `--comfy off`，先排除 ComfyUI 变量。
- 每个章节末尾都有检查清单；卡住时先看清单，再看[故障排查](10-troubleshooting.md)。

## 配套示例

- [最小分镜示例](examples/storyboard.min.json)
- [最小 Markdown 脚本](examples/script.min.md)
- 项目内置模板：`.claude/skills/video-explainer/templates/`
  - `storyboard.example.json`
  - `ui_motion.example.json`
  - `storyboard.video.example.json`
  - `script.example.md`

## 建议阅读方式

1. 先读前言和第 1 章，确认这套流程适合你。
2. 按第 2 章把环境跑通，执行一次 `bash tests/smoke.sh`。
3. 按第 3 章做出第一支视频。
4. 再按第 4–6 章优化文案、画面、声音和字幕。
5. 需要电影感时再进入第 7 章。
6. 发布前务必看第 8、9 章。

## 截图与素材

手册中的截图占位和拍摄建议见 [assets/screenshots/README.md](assets/screenshots/README.md)。后续可以把实际截图放进同一目录，并在章节中替换占位说明。
