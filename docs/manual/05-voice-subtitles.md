# 第 5 章 声音主线：TTS、字幕、进度条

## 本章目标

让视频听起来自然、字幕看起来清楚，并且时间轴对得上。

## 5.1 对话版

```text
请检查这支视频的配音和字幕：
- TTS 是否正常
- 音色和语速是否合适
- SRT 是否有错字或过长
- CPS 是否过高
- 字幕是否挡住画面
先列问题，不要直接重做。
```

调整时：

```text
把语速改成 -5%，重新生成音频和字幕；
第 2 段旁白太长，拆成两段；
字幕不要超过 28 个字一行。
```

## 5.2 TTS 引擎

| 引擎 | 优点 | 缺点 | 适合 |
|---|---|---|---|
| `edge` | 免费、自然、简单 | 需要联网 | 大多数中文视频 |
| `piper` | 本地、CPU 可跑 | 需要模型 | 离线/批量 |
| `cosyvoice2` | 中文自然 | 需要 GPU | 高质量长期项目 |
| `command` | 完全自定义 | 需要自己接命令 | 测试/特殊场景 |
| `auto` | 自动选择 | 依赖环境 | 默认 |

小白先用：

```bash
--tts edge --voice zh-CN-XiaoxiaoNeural
```

## 5.3 预检

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

关注 `edge-tts: ok`。

## 5.4 音色和语速

女声：

```bash
--voice zh-CN-XiaoxiaoNeural
```

男声：

```bash
--voice zh-CN-YunxiNeural
```

语速：

```bash
--tts-rate="+10%"
--tts-rate="-5%"
```

建议：

- 知识讲解：`-5%` 到 `+5%`
- 快节奏：`+5%` 到 `+15%`
- 不要超过 `+20%`

也可以写在分镜里：

```json
"voice": "zh-CN-XiaoxiaoNeural"
```

## 5.5 缓存

TTS 缓存：

```text
~/.cache/video_editor/tts
```

同样文字、音色、语速，第二次不会重复合成。

## 5.6 字幕

每段旁白会按配音时长切成字幕块，写入 SRT。

输出：

- `成片.mp4`：已烧录字幕
- `成片.srt`：可上传 YouTube

生成后的字幕效果（已烧录）：

![字幕效果](assets/images/subtitle-frame.png)

## 5.7 检查 CPS

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  cps output/first_video.srt
```

中文建议 **4–5 字/秒**。

如果提示“太短”或 CPS 过高：

- 合并碎句
- 减少字数
- 调整语速
- 重新生成

## 5.8 优化 SRT

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  optimize output/first_video.srt output/first_video_优化.srt
```

优化会：

- 合并碎句
- 限制行宽
- 保证最短显示时长

注意：优化后的 SRT 和已烧录视频可能不再完全一致。

## 5.9 手动烧录

一般不需要，`generate.py` 会自动烧录。

已有视频和 SRT 时：

```bash
ffmpeg -y -i input.mp4 \
  -vf "subtitles=input.srt:force_style='FontName=Noto Sans CJK SC,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1,Shadow=1,MarginV=18'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy output.mp4
```

## 5.10 进度条

默认叠加。关闭：

```bash
--no-progress
```

单独叠加：

```bash
python3 .claude/skills/video-subtitle/scripts/progress_bar.py \
  input.mp4 output.mp4
```

## 5.11 音画同步

正常流程按配音时长决定画面，所以自动同步。

不同步常见原因：

- 手动替换音频
- 手动改 SRT
- 视频变速后没有重定时字幕
- 外部剪辑软件拼接

变速后重定时：

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  retime input.srt output.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

## 5.12 常见问题

### 没有声音

- 检查 TTS
- 检查音频流
- 检查播放器

### 声音断断续续

- 网络不稳定
- 换本地 TTS
- 检查磁盘空间

### 字幕方块

字体缺失。

### 字幕和声音对不上

不要手动改 SRT 后再和旧视频混用。重新生成最稳。

## 5.13 小练习

- [ ] 用 `edge` 生成 30 秒配音
- [ ] 换成男声
- [ ] 用 `cps` 检查
- [ ] 用 `optimize` 优化一次
- [ ] 对比优化前后

## 本章检查清单

- [ ] 我知道 `edge` 适合大多数视频
- [ ] 我会设置音色和语速
- [ ] 我知道 TTS 有缓存
- [ ] 我会用 `cps`
- [ ] 我知道字幕默认已烧录
- [ ] 我知道变速后要重定时字幕

下一章讲质检。
