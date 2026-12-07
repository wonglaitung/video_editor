# 第 3 章 10 分钟做出第一条视频

## 本章目标

用现成的最小分镜，完整跑通一次生成流程，得到一支能播放的 MP4。

这一章不追求好看，只追求**成功**。

## 3.1 先看最小分镜

打开 `docs/manual/examples/storyboard.min.json`，你会看到：

```json
{
  "resolution": [1920, 1080],
  "fps": 30,
  "theme": "dark",
  "voice": "zh-CN-XiaoxiaoNeural",
  "youtube": {
    "title": "三个要点：从想法到行动",
    "tags": ["教程", "效率", "AI"]
  },
  "segments": [
    {
      "narration": "今天用一分钟讲清楚三个要点。",
      "visual": {
        "type": "title",
        "text": "三个要点",
        "subtitle": "从想法到行动"
      }
    }
  ]
}
```

先理解四件事：

- `narration`：这一段要读出来的旁白
- `visual`：这一段显示什么画面
- `segments`：按顺序排列的场景
- `youtube`：标题、描述、标签等发布信息

## 3.2 创建输出目录

```bash
mkdir -p output
```

`generate.py` 会把 YouTube 素材写到输出文件所在目录，所以先确保目录存在。

## 3.3 运行第一条命令

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard docs/manual/examples/storyboard.min.json \
  --out output/first_video.mp4 \
  --tts edge \
  --voice zh-CN-XiaoxiaoNeural \
  --comfy off
```

参数说明：

| 参数 | 作用 |
|---|---|
| `--storyboard` | 输入分镜 |
| `--out` | 输出 MP4 |
| `--tts edge` | 使用在线 edge-tts |
| `--voice` | 中文女声 |
| `--comfy off` | 第一次先关闭 ComfyUI |

第一次运行需要联网下载语音，可能比之后慢。

## 3.4 你会看到什么

终端会逐段打印类似：

```text
segments=3 1920x1080@30 theme=dark mode=explainer work=/tmp/explainer_xxx
seg  1/3 tts=edge audio= 2.34s total= 2.59s
seg  2/3 tts=edge audio= 5.12s total= 5.37s
seg  3/3 tts=edge audio= 4.01s total= 4.26s
youtube -> output/youtube_description.md, output/thumbnail.png
done -> output/first_video.mp4 (12.22s), srt -> output/first_video.srt
```

`work=/tmp/explainer_xxx` 是临时工作目录，正常结束后会自动删除。

## 3.5 检查输出

```bash
ls -lh output/
```

你应该看到：

- `first_video.mp4`：成片
- `first_video.srt`：字幕
- `thumbnail.png`：YouTube 缩略图
- `youtube_description.md`：标题、简介、章节、标签

检查视频信息：

```bash
ffprobe -v error \
  -show_entries format=duration,size \
  -show_entries stream=width,height,codec_name,pix_fmt \
  -of default=nw=1 output/first_video.mp4
```

正常应该看到：

- H.264 视频
- AAC 音频
- `yuv420p`
- 1920×1080

然后播放一遍，检查：

- 有没有声音
- 字幕是否清晰
- 画面有没有黑屏
- 结尾有没有被截断

## 3.6 修改成你的内容

复制一份示例：

```bash
cp docs/manual/examples/storyboard.min.json my_first_video.json
```

用文本编辑器打开 `my_first_video.json`，只改这些字段：

1. `youtube.title`
2. 每段 `narration`
3. 每段 `visual.title` / `text` / `items`
4. `youtube.tags`

不要改结构，不要删引号。

然后运行：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard my_first_video.json \
  --out output/my_first_video.mp4 \
  --tts edge \
  --voice zh-CN-XiaoxiaoNeural \
  --comfy off
```

## 3.7 把 Markdown 变成分镜

如果你不想手写 JSON，可以先写 Markdown：

```bash
cp docs/manual/examples/script.min.md my_script.md
```

编辑后转换：

```bash
python3 .claude/skills/video-explainer/scripts/storyboard.py \
  --script my_script.md --out my_storyboard.json
```

再生成：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard my_storyboard.json \
  --out output/my_storyboard.mp4 \
  --tts edge --comfy off
```

转换规则：

- `# 标题` 生成标题页
- `## 小节` 作为后续内容标题
- `- 条目` 生成要点页
- 普通段落生成段落页

## 3.8 第一次常见错误

### JSON 解析失败

常见原因：

- 最后一项多了逗号
- 用了中文引号 `“ ”`
- 少了括号
- 注释写进了 JSON（JSON 不支持注释）

建议用 VS Code 打开，错误行会直接标红。

### TTS 没声音 / 网络失败

先确认：

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

如果网络不稳定，可以先用静音音频验证主流程：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard docs/manual/examples/storyboard.min.json \
  --out output/silent_test.mp4 \
  --tts command \
  --tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 1.0 {out}" \
  --comfy off
```

这条命令只验证画面、字幕、编码，不验证配音。

### 提示找不到字体

安装 Noto Sans CJK SC 后重跑：

```bash
sudo apt install fonts-noto-cjk
```

### 输出目录不存在

先 `mkdir -p output`。

### 视频很长或很短

画面长度由配音时长决定。旁白越长，视频越长。先控制每段旁白字数。

### ComfyUI 报错

第一次请加 `--comfy off`。ComfyUI 的问题留到第 7 章。

## 3.9 小练习

做一支 60–90 秒的视频，包含：

1. 一个标题页
2. 三个要点
3. 一句总结

要求：

- 每段旁白不超过 40 字
- 标题不超过 12 字
- 至少播放检查两遍
- 确认 SRT 能正常打开

## 3.10 本章检查清单

- [ ] 已创建输出目录
- [ ] 已用示例分镜成功生成 MP4
- [ ] 已看到 `done -> output/first_video.mp4`
- [ ] 已确认有 MP4、SRT、缩略图、描述
- [ ] 已播放检查
- [ ] 已把示例改成自己的内容
- [ ] 知道 JSON 报错先检查逗号和引号
- [ ] 知道 TTS 失败可以先用静音命令验证流程

下一章开始系统讲分镜。
