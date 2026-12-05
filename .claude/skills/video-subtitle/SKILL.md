---
name: video-subtitle
description: 从视频语音识别生成中文字幕，校对优化、烧录硬字幕，支持变速后字幕重定时与顶部进度条叠加
---

# 视频字幕制作

把视频的语音识别成中文字幕，校对优化后烧录成硬字幕。支持对语速过快的段落局部放慢并按新时间轴重定时字幕，以及叠加顶部进度条。

多段视频需要先拼接时，使用 `/video-clip` 技能。

## 用法

```
/video-subtitle <输入视频> [--lang 中文] [--model medium] [--burn] [--progress]
```

## 参数说明

- `<输入视频>`: 源视频
- `--lang`: 识别语言，默认中文
- `--model`: whisper 模型，默认 `medium`；先用 `small` 试跑可更快
- `--burn`: 输出烧录硬字幕的视频（默认仅生成 SRT）
- `--progress`: 在烧录后叠加顶部进度条

## 工具

以下命令在项目根目录执行。

```bash
# 字幕优化 / 评估 / 变速重定时
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py optimize in.srt out.srt
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py cps in.srt
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py retime in.srt out.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"

# 顶部进度条（默认复制原音频）
python3 .claude/skills/video-subtitle/scripts/progress_bar.py in.mp4 out.mp4
python3 .claude/skills/video-subtitle/scripts/progress_bar.py in.mp4 out.mp4 --audio none
```

`optimize` 常用参数：`--max-chars 30 --max-dur 5.2 --min-dur 1.8 --max-line 16 --max-gap 1.0`。
`cps` 常用参数：`--max-cps 7.5 --min-dur 2.0`。

## 执行步骤

### 1. 语音识别生成字幕

```bash
whisper "<输入视频>" --language Chinese --model medium --task transcribe \
  --output_format srt --output_dir . --fp16 False
```

whisper 常会漏段或错断句，务必检查时间轴空白并对可疑区间切片复核，详见 `references/pitfalls.md`。

### 2. 校对

- 修正同音字（如 `教演脚本→校验脚本`、`导实签字→导师签字`）。
- 补回漏掉的整段，必要时用 `ffmpeg -ss A -to B` 切片单独识别。

### 3. 字幕优化

```bash
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py optimize 原稿.srt 优化.srt
python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py cps 优化.srt
```

合并碎句、每条最多 2 行（每行 ≤16 字）、保证最短显示时长，且不跨"第X招"等标题合并。`cps` 超标或过短会标出。

### 4. 烧录硬字幕

```bash
ffmpeg -y -i "<输入视频>" -vf "subtitles=优化.srt:force_style='FontName=Noto Sans CJK SC,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1,Shadow=1,MarginV=18'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy 字幕版.mp4
```

中文字体可用 `fc-list :lang=zh family` 查看。

### 5. 语速过快时局部放慢并重定时

视频用 `setpts`、音频用 `atempo`（保持音调），再按新时间轴重定时 SRT：

```bash
# 例：0-10s 与 20s-结尾 放慢到 0.8x，10-20s 原速
ffmpeg -y -i 源.mp4 -filter_complex "\
[0:v]trim=0:10,setpts=(PTS-STARTPTS)/0.8[v1];[0:a]atrim=0:10,asetpts=PTS-STARTPTS,atempo=0.8[a1];\
[0:v]trim=10:20,setpts=PTS-STARTPTS[v2];[0:a]atrim=10:20,asetpts=PTS-STARTPTS[a2];\
[0:v]trim=20,setpts=(PTS-STARTPTS)/0.8[v3];[0:a]atrim=20,asetpts=PTS-STARTPTS,atempo=0.8[a3];\
[v1][a1][v2][a2][v3][a3]concat=n=3:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 20 -preset medium -c:a aac -b:a 128k 慢放.mp4

python3 .claude/skills/video-subtitle/scripts/subtitle_tools.py retime 优化.srt 慢放.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

`--segments` 使用**原始时间轴**，`speed<1` 放慢、`1.0` 原速、`end` 表示到字幕结尾。变速后需重新烧录字幕。

### 6. 顶部进度条

```bash
python3 .claude/skills/video-subtitle/scripts/progress_bar.py 字幕版.mp4 成片.mp4
```

默认 4px、蓝色 #3EA6FF、半透明底轨，脚本已强制 `yuv420p` 兼容播放器。可调 `--height/--color/--alpha`。

### 7. 抽帧验证

```bash
ffmpeg -y -ss <时间点> -i 成片.mp4 -frames:v 1 /tmp/check.png
```

逐点检查字幕同步、不溢出；有进度条时核对其长度。

## 输出建议命名

- `<名称>.srt`：原始识别稿
- `<名称>_优化.srt`：优化后字幕
- `<名称>_字幕.mp4`：烧录版
- `<名称>_慢放.mp4` / `<名称>_慢放_字幕.mp4`：变速版
- `<名称>_进度.mp4`：带顶部进度条的成片

## 更多

经验阈值、同音字表、变速/进度条踩坑见 `references/pitfalls.md`。

## 依赖

- `ffmpeg` / `ffprobe`（需在 PATH 中）
- `python3`（`scripts/subtitle_tools.py` 仅用标准库）
- `openai-whisper`（提供 `whisper` 命令，会安装 `torch`/`torchaudio`；首次运行自动下载模型权重）
- `Pillow`（`scripts/progress_bar.py` 生成填充图）
- 中文字体（如 `Noto Sans CJK SC`）

安装：

```bash
pip install -r requirements.txt
pip install openai-whisper
```
