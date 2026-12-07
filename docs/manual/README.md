# 从一份文字到 YouTube 成片

**对话优先的 AI 视频操作手册**

这套工具可以把一份文字稿变成带配音、字幕、画面和 YouTube 发布素材的视频。你不需要会剪辑，也不需要会编程。

本手册按一条主线组织：

```text
文字 → 分镜 → 画面 → 声音 → 质检 → 发布
```

每一章都提供两条路径：

- **对话版（推荐）**：把提示词发给能读项目、能执行命令的智能体
- **手工版（兜底）**：自己执行命令，理解原理、排查问题、精细控制

> 对话版负责“快”，手工版负责“懂”。先用对话版跑通，再用手工版理解。

## 效果预览

下面是用最小示例真实生成的一支 14 秒视频，含配音、字幕、进度条和 YouTube 素材：

![快速通道演示](assets/clips/quickstart-demo.gif)

[去我的 YouTube 频道看完整视频](https://youtube.com/@marcowong8675?si=uik93eFnwPAZTVEy)

UI motion 风格的知识讲解画面：

![UI flow 示例](assets/images/ui-flow.png)


## 先读哪一章

| 你的目标 | 阅读顺序 |
|---|---|
| 第一次出片 | [快速通道](01-quickstart.md) |
| 环境还没装好 | [环境准备](02-environment.md) |
| 有文章，想拆视频 | [内容主线](03-storyboard.md) |
| 想让画面好看 | [画面主线](04-visuals.md) |
| 声音/字幕有问题 | [声音主线](05-voice-subtitles.md) |
| 发布前检查 | [质检与合规](06-quality-review.md) |
| 想要电影感 | [ComfyUI](07-comfyui.md) |
| 准备上传 YouTube | [发布](08-youtube.md) |
| 出错了 | [排错](09-troubleshooting.md) |
| 想看真实案例 | [案例拆解](10-case-studies.md) |
| 想批量生产 | [自动化](11-automation.md) |

## 三条能力路线

| 路线 | 你会得到 | 需要 ComfyUI |
|---|---|---|
| L1 最小可用 | 图文 + 配音 + 字幕 + 封面 | 不需要 |
| L2 风格化 | UI motion、便签、流程图、看板 | 不需要 |
| L3 电影感 | 章节 b-roll + hero 片头/封面 | 需要 |

第一次建议走 L1。先成功出片，再逐层加能力。

## 本书约定

- 命令默认在项目根目录执行。
- 代码块里的路径、标题、旁白都可以替换成你的内容。
- 第一次运行建议加 `--comfy off`，先排除 ComfyUI 变量。
- 不要直接使用真实客户数据、内部指标或未脱敏机构名。
- 每章末尾都有检查清单；卡住时先看清单，再看[排错](09-troubleshooting.md)。

## 目录

- [前言](00-preface.md)
- [第 1 章 快速通道：30 分钟出第一条片](01-quickstart.md)
- [第 2 章 环境准备](02-environment.md)
- [第 3 章 内容主线：文字 → 分镜](03-storyboard.md)
- [第 4 章 画面主线：版式与 UI motion](04-visuals.md)
- [第 5 章 声音主线：TTS、字幕、进度条](05-voice-subtitles.md)
- [第 6 章 质检与合规](06-quality-review.md)
- [第 7 章 电影感：ComfyUI b-roll 与 hero](07-comfyui.md)
- [第 8 章 发布：YouTube 包装](08-youtube.md)
- [第 9 章 排错：按流水线定位](09-troubleshooting.md)
- [第 10 章 案例拆解](10-case-studies.md)
- [第 11 章 自动化与扩展](11-automation.md)
- [附录](99-appendix.md)

## 配套示例

- [最小分镜](examples/storyboard.min.json)
- [最小 Markdown 脚本](examples/script.min.md)
- [对话提示词模板](examples/conversation-prompts.md)
- 项目内置模板：`.claude/skills/video-explainer/templates/`

## 统一章节结构

每章都按同一逻辑组织：

1. 本章目标
2. 对话版：直接复制给智能体
3. 手工版：自己执行时怎么做
4. 原理与规则
5. 检查清单
6. 常见问题
7. 小练习

这样你可以随时在“让智能体做”和“自己控制”之间切换。
