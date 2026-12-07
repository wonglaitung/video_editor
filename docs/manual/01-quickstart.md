# 第 1 章 快速通道：30 分钟出第一条片

## 本章目标

不追求好看，只追求**第一次成功**。

完成本章后，你会得到：

- 一支能播放的 MP4
- 一份 SRT 字幕
- 一张封面
- 一份 YouTube 描述

## 1.1 前提

- 项目已经在本地
- 智能体能读取项目、执行命令
- 环境已经可用；如果还没装好，先看[第 2 章](02-environment.md)

## 效果预览

用本章示例生成的第一支视频大概是这样：

![第一条视频标题页](assets/images/quickstart-title.png)
*标题页：一个观点，一句副标题。*

![第一条视频要点页](assets/images/quickstart-bullets.png)
*要点页：旁白读什么，画面就强调什么。*

![第一条视频引用页](assets/images/quickstart-quote.png)
*结尾页：用一句话收束。*

[去我的 YouTube 频道看完整视频](https://youtube.com/@marcowong8675?si=uik93eFnwPAZTVEy)

## 1.2 对话版：按顺序说这四段话

### 第一步：检查环境

```text
请用 video-explainer 技能检查环境：
Python、ffmpeg、中文字体、edge-tts 是否正常，
并跑一次 bash tests/smoke.sh。
先不要生成新视频。
```

如果冒烟测试没通过，先停下来修环境。

### 第二步：让智能体先给分镜

```text
把 docs/manual/examples/storyboard.min.json 作为参考，
帮我生成一支 1 分钟的视频分镜。
主题：三个要点：从想法到行动。
要求：
- 3–4 段
- 每段旁白不超过 40 字
- 先给我分镜，不要生成视频
```

### 第三步：生成视频

```text
按确认后的分镜生成视频：
- 输出 output/first_video.mp4
- 使用 edge-tts，中文女声
- 第一版 --comfy off
生成后告诉我文件列表、时长、分辨率、字幕路径，并抽 3 帧给我看。
```

### 第四步：质检

```text
检查成片：
- 有没有声音
- 字幕是否清晰
- 有没有黑屏
- 结尾是否完整
先列问题，不要直接改。
```

## 1.3 手工版：自己执行

创建输出目录：

```bash
mkdir -p output
```

运行最小示例：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard docs/manual/examples/storyboard.min.json \
  --out output/first_video.mp4 \
  --tts edge \
  --voice zh-CN-XiaoxiaoNeural \
  --comfy off
```

你会看到逐段日志：

```text
segments=3 1920x1080@30 theme=dark mode=explainer work=/tmp/explainer_xxx
seg  1/3 tts=edge audio= 2.34s total= 2.59s
...
youtube -> output/youtube_description.md, output/thumbnail.png
done -> output/first_video.mp4 (12.22s), srt -> output/first_video.srt
```

## 1.4 检查输出

```bash
ls -lh output/
```

应该看到：

- `first_video.mp4`
- `first_video.srt`
- `thumbnail.png`
- `youtube_description.md`

检查视频信息：

```bash
ffprobe -v error \
  -show_entries format=duration,size \
  -show_entries stream=width,height,codec_name,pix_fmt \
  -of default=nw=1 output/first_video.mp4
```

正常结果：

- H.264
- AAC
- `yuv420p`
- 1920×1080

然后播放一遍。**不要只看文件存在。**

## 1.5 改成你的内容

复制示例：

```bash
cp docs/manual/examples/storyboard.min.json my_first_video.json
```

只改这些字段：

- `youtube.title`
- 每段 `narration`
- 每段 `visual.title` / `text` / `items`
- `youtube.tags`

不要改结构，不要删引号。

重新生成：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard my_first_video.json \
  --out output/my_first_video.mp4 \
  --tts edge \
  --voice zh-CN-XiaoxiaoNeural \
  --comfy off
```

## 1.6 常见第一次失败

### JSON 解析失败

- 最后一项多了逗号
- 用了中文引号
- 少了括号
- JSON 里写了注释

用 VS Code 打开，错误行会标红。

### TTS 没声音

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

网络不稳定时，先用静音命令验证主流程：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard docs/manual/examples/storyboard.min.json \
  --out output/silent_test.mp4 \
  --tts command \
  --tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 1.0 {out}" \
  --comfy off
```

### 输出目录不存在

先 `mkdir -p output`。

### 字体方块

安装 Noto Sans CJK SC，详见第 2 章。

### ComfyUI 报错

第一次请加 `--comfy off`。

## 1.7 小练习

做一支 60–90 秒视频：

- 一个标题页
- 三个要点
- 一句总结

要求：

- 每段旁白不超过 40 字
- 标题不超过 12 字
- 播放检查两遍
- SRT 能正常打开

## 本章检查清单

- [ ] 已跑通环境检查
- [ ] 已用示例生成 MP4
- [ ] 已确认 MP4、SRT、缩略图、描述都存在
- [ ] 已播放检查
- [ ] 已改成自己的内容
- [ ] 知道 JSON 报错先查逗号和引号
- [ ] 知道 TTS 失败可以先用静音命令

下一章系统准备环境。
