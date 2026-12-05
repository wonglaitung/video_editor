---
name: video-subtitle
description: 视频拼接、语音识别生成字幕、校对优化、烧录硬字幕，支持局部变速后按新时间轴重定时字幕，并可叠加顶部进度条
userInvocable: true
---

# 视频字幕制作

把视频（或多段视频拼接后）自动生成中文字幕、校对优化、烧录成硬字幕。支持对语速过快的段落局部放慢，并把字幕按新时间轴同步重定时。

## 用法

```
/video-subtitle <输入视频> [--concat <片段...>] [--lang 中文] [--model medium] [--burn] [--target-cps 7]
```

## 参数说明

- `<输入视频>`: 源视频；若提供 `--concat`，则按给定顺序拼接多段
- `--concat`: 需要拼接的片段列表（可选）
- `--lang`: 识别语言，默认中文
- `--model`: whisper 模型，默认 `medium`；先用 `small` 试跑可更快
- `--burn`: 输出烧录硬字幕的视频（默认仅生成 SRT）
- `--target-cps`: 目标最大阅读速度，默认 7 字/秒

## 工具

字幕处理用 `subtitle_tools.py`（无需额外依赖）：

```bash
python3 subtitle_tools.py optimize in.srt out.srt   # 合并碎句/限行宽/保最短时长
python3 subtitle_tools.py cps in.srt                # 评估字/秒，超标返回非零
python3 subtitle_tools.py retime in.srt out.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

`optimize` 常用参数：`--max-chars 30 --max-dur 5.2 --min-dur 1.8 --max-line 16 --max-gap 1.0`。
`cps` 常用参数：`--max-cps 7.5 --min-dur 2.0`。

## 执行步骤

### 1. 拼接（多段视频）

先确认各段编码参数一致；一致时可直接无损拼接：

```bash
printf "file '1.mp4'\nfile '2.mp4'\n...\n" > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy 合集.mp4
```

### 2. 语音识别生成字幕

```bash
whisper "合集.mp4" --language Chinese --model medium --task transcribe \
  --output_format srt --output_dir . --fp16 False
```

注意：
- whisper 常会**漏掉整段**或按错误断句。必须检查时间轴是否出现大段空白（如 10s 以上 gap）。
- 对可疑区间，用 `ffmpeg -ss A -to B` 切出音频单独跑 `medium` 复核，再人工拼回。
- 同音错字要靠上下文纠正，例如：`教演脚本→校验脚本`、`导实签字→导师签字`、`闭坑→避坑`、`减肤→减负`。

### 3. 字幕优化

```bash
python3 subtitle_tools.py optimize 合集.srt 合集_优化.srt
python3 subtitle_tools.py cps 合集_优化.srt
```

优化规则：合并碎句、每条最多 2 行（每行 ≤16 字）、保证最短显示时长，且不跨"第X招"等标题合并。`cps` 超标（>7.5 字/秒）或单条 <2s 的会标出。

### 4. 烧录硬字幕

```bash
ffmpeg -y -i 合集.mp4 -vf "subtitles=合集_优化.srt:force_style='FontName=Noto Sans CJK SC,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1,Shadow=1,MarginV=18'" \
  -c:v libx264 -crf 20 -preset medium -c:a copy 合集_字幕.mp4
```

中文字体可用 `fc-list :lang=zh family` 查看；本机有 `Noto Sans CJK SC`、`WenQuanYi Micro Hei`。

### 5. 语速过快时局部放慢并重定时

若某些段落字幕"太快"，在不改文案的前提下放慢视频：视频用 `setpts`、音频用 `atempo`（保持音调），再按新时间轴重定时 SRT。

```bash
# 例：0-10s 与 20s-结尾 放慢到 0.8x，10-20s 原速
ffmpeg -y -i 合集.mp4 -filter_complex "\
[0:v]trim=0:10,setpts=(PTS-STARTPTS)/0.8[v1];[0:a]atrim=0:10,asetpts=PTS-STARTPTS,atempo=0.8[a1];\
[0:v]trim=10:20,setpts=PTS-STARTPTS[v2];[0:a]atrim=10:20,asetpts=PTS-STARTPTS[a2];\
[0:v]trim=20,setpts=(PTS-STARTPTS)/0.8[v3];[0:a]atrim=20,asetpts=PTS-STARTPTS,atempo=0.8[a3];\
[v1][a1][v2][a2][v3][a3]concat=n=3:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 20 -preset medium -c:a aac -b:a 128k 合集_慢放.mp4

python3 subtitle_tools.py retime 合集_优化.srt 合集_慢放.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
```

`--segments` 的时间是**原始时间轴**，`speed<1` 表示放慢，`1.0` 为原速；`end` 表示直到字幕结尾。变速后重新执行第 4 步烧录。

### 6. 顶部进度条

在画面顶部叠加随播放增长的细线：半透明底轨 + 主色填充。**不要用 `drawbox` 的 `w` 表达式做动画**——`drawbox` 里的 `t` 是粗细，不是时间戳，宽度不会变化（会一直是满宽）。要用 `overlay` 的逐帧 `x` 表达式。

```bash
W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 in.mp4)
python3 - "$W" <<'PY'
import sys
from PIL import Image
Image.new("RGBA", (int(sys.argv[1]), 4), (62, 166, 255, 230)).save("/tmp/fill.png")
PY
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 in.mp4)
ffmpeg -y -i in.mp4 -i /tmp/fill.png -filter_complex \
  "[0:v]drawbox=x=0:y=0:w=iw:h=4:color=black@0.22:t=fill[bg];[bg][1:v]overlay=x='-w+w*t/$D':y=0:eval=frame,format=yuv420p[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -movflags +faststart -c:a copy out.mp4
```

**必须加 `format=yuv420p` / `-pix_fmt yuv420p`**：叠加带透明通道的 PNG 会让输出变成 `yuv444p`（High 4:4:4），多数播放器和手机会报"编码错误"或无法播放。

原理：填充图为一条全宽色条，`overlay` 的 `x=-w+w*t/D` 让它从左向右滑出，屏幕可见宽度即为 `W*t/D`。`(62,166,255,230)` 是 #3EA6FF、约 90% 不透明；底轨为 `black@0.22`。追求更精致可换成圆角/渐变填充图（Pillow 生成）。

验证：抽帧后统计顶部第 1 行的蓝色像素宽度，应约等于 `t/D`：

```python
from PIL import Image
im = Image.open("/tmp/frame.png").convert("RGBA"); W = im.size[0]
run = 0
for x in range(W):
    r, g, b, a = im.getpixel((x, 1))
    if b > 150 and b > r + 30 and g > 100:
        run = x + 1
print(run / W)
```

### 7. 抽帧验证

```bash
ffmpeg -y -ss <时间点> -i 合集_慢放_字幕.mp4 -frames:v 1 /tmp/check.png
```

逐点检查字幕与画面/语音是否同步、是否溢出屏幕；若有进度条，同时核对其长度。

## 输出建议命名

- `<名称>.srt`：原始识别稿
- `<名称>_优化.srt`：优化后字幕
- `<名称>_字幕.mp4`：烧录版
- `<名称>_慢放.mp4` / `<名称>_慢放.srt` / `<名称>_慢放_字幕.mp4`：变速版
- `<名称>_进度.mp4`：带顶部进度条的成片

## 经验阈值

- 中文舒适阅读速度约 **5–7 字/秒**，上限 7.5；单条建议 ≥2 秒。
- 只合并不降速时，CPS 不会下降；要真正"变慢"必须放慢视频或精简文案。
- 局部放慢会改变后续所有时间点，必须用 `retime` 同步字幕。
- `atempo` 范围 0.5–100；低于 0.5 需链式拆分。
- 动画叠加（进度条等）必须用 `overlay` 的 `x/y` 表达式并 `eval=frame`；`drawbox/crop` 的尺寸参数不随时间变化。

## 依赖

- `ffmpeg` / `ffprobe`（需在 PATH 中；拼接、切片、烧录、变速、进度条都依赖）
- `python3`（运行 `subtitle_tools.py`，仅用标准库）
- `openai-whisper`（提供 `whisper` 命令，会安装 `torch`/`torchaudio`；首次运行自动下载模型权重，离线环境需预下载）
- `Pillow`（进度条填充图与像素验证脚本使用）
- 中文字体（如 `Noto Sans CJK SC`；可用 `fc-list :lang=zh family` 查看）

安装：

```bash
pip install -r requirements.txt   # moviepy、Pillow 等
pip install openai-whisper        # 语音识别（较大，含 torch）
```
