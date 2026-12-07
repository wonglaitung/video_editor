# 第 6 章 配音与字幕

## 本章目标

让视频听起来自然、字幕看起来清楚，并且时间轴对得上。

## 6.1 TTS 引擎怎么选

| 引擎 | 优点 | 缺点 | 适合 |
|---|---|---|---|
| `edge` | 免费、自然、安装简单 | 需要联网 | 大多数中文视频 |
| `piper` | 本地、CPU 可跑 | 需要模型、音色一般 | 离线/批量 |
| `cosyvoice2` | 中文自然、可定制 | 需要 GPU、模型 | 高质量长期项目 |
| `command` | 完全自定义 | 需要自己接命令 | 测试/特殊场景 |
| `auto` | 自动选择 | 结果依赖环境 | 默认 |

小白先用：

```bash
--tts edge --voice zh-CN-XiaoxiaoNeural
```

## 6.2 预检

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

关注：

- `ffmpeg` 是否存在
- `edge-tts` 是否 `ok`
- `auto order` 是否符合预期

## 6.3 音色和语速

常用中文女声：

```bash
--voice zh-CN-XiaoxiaoNeural
```

常用中文男声：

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
- 不要超过 `+20%`，否则容易听不清

也可以把默认音色写在分镜里：

```json
"voice": "zh-CN-XiaoxiaoNeural"
```

## 6.4 缓存

TTS 会缓存到：

```text
~/.cache/video_editor/tts
```

同样的文字、音色、语速，第二次不会重复合成。

想强制重做：

```bash
# 删缓存前先确认你知道自己在做什么
rm -rf ~/.cache/video_editor/tts
```

或者换音色/语速，缓存键也会变化。

## 6.5 字幕是怎么生成的

每段旁白会按配音时长切成字幕块，写入 SRT。

最终输出：

- `成片.mp4`：已经烧录字幕
- `成片.srt`：可上传 YouTube 的字幕文件

字幕切分逻辑会尽量在标点处断开，并限制每行长度。

## 6.6 检查字幕阅读速度

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  cps output/first_video.srt
```

CPS 表示“字/秒”。中文建议控制在 **4–5 字/秒** 左右。

如果提示“太短”或 CPS 过高：

- 合并相邻碎句
- 减少每段旁白字数
- 调整语速
- 重新生成

## 6.7 优化 SRT

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  optimize output/first_video.srt output/first_video_优化.srt
```

优化会做：

- 合并碎句
- 限制行宽
- 保证最短显示时长

注意：优化后的 SRT 和已经烧录字幕的视频可能不再完全一致。如果要替换，需要重新烧录。

## 6.8 烧录字幕

一般情况下，`generate.py` 已经自动烧录，不需要手动操作。

如果已有视频和 SRT，想单独烧录：

```bash
ffmpeg -y -i input.mp4 \
  -vf "subtitles=input.srt:force_style='FontName=Noto Sans CJK SC,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1,Shadow=1,MarginV=18'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy output.mp4
```

## 6.9 顶部进度条

`generate.py` 默认叠加顶部进度条。

关闭：

```bash
--no-progress
```

单独给已有视频叠加：

```bash
python3 .claude/skills/video-subtitle/scripts/progress_bar.py \
  input.mp4 output.mp4
```

可调颜色和高度：

```bash
python3 .claude/skills/video-subtitle/scripts/progress_bar.py \
  input.mp4 output.mp4 --color FF7A45 --height 6
```

## 6.10 音画同步

这套工具按“配音时长”决定画面时长，所以正常流程下音画是对齐的。

常见不同步原因：

- 手动替换了音频
- 手动改了 SRT
- 视频变速后没有重定时字幕
- 用了外部剪辑软件拼接

如果变速了视频，字幕要重定时：

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py \
  retime input.srt output.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

## 6.11 常见问题

### 没有声音

- 检查 TTS 是否成功
- 检查 `ffprobe` 是否有音频流
- 检查播放器是否静音

### 声音断断续续

- 网络不稳定，重跑
- 换本地 TTS
- 检查磁盘空间

### 字幕是方块

字体缺失。安装 Noto Sans CJK SC。

### 字幕太靠下

调整烧录样式里的 `MarginV`，或者在分镜里减少底部内容。

### 字幕和声音对不上

不要手动改 SRT 后再和旧视频混用。重新生成最稳。

## 6.12 小练习

- [ ] 用 `edge` 生成一段 30 秒配音
- [ ] 换成男声再生成一次
- [ ] 用 `cps` 检查字幕
- [ ] 用 `optimize` 优化一次 SRT
- [ ] 对比优化前后的行宽和时长

## 本章检查清单

- [ ] 我知道 `edge` 适合大多数中文视频
- [ ] 我会设置音色和语速
- [ ] 我知道 TTS 有缓存
- [ ] 我会用 `cps` 检查阅读速度
- [ ] 我知道字幕默认已经烧录
- [ ] 我知道变速后要重定时字幕

下一章进入 ComfyUI。
