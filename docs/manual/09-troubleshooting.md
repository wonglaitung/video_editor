# 第 9 章 排错：按流水线定位

## 本章目标

遇到问题时，快速判断是环境、输入、TTS、画面还是 ComfyUI 的问题。

## 9.1 对话版

```text
生成失败了。请：
1. 读取完整日志
2. 判断是环境、JSON、TTS、字体、ComfyUI 还是编码问题
3. 给我最小修复步骤
4. 不要直接重装系统或删除缓存
```

## 9.2 排查顺序

```text
日志
  → 环境
  → JSON
  → TTS
  → 字体/画面
  → ComfyUI
  → 合成/编码
```

## 9.3 先看日志

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard story.json --out output/video.mp4 \
  --comfy off > run.log 2>&1
tail -50 run.log
```

重点看：

- `Traceback`
- `Error`
- `No such file`
- `command not found`
- `ModuleNotFoundError`
- ComfyUI 报错

## 9.4 环境

### `python3: command not found`

安装 Python，或改用 `python`。

### `ffmpeg: command not found`

安装 ffmpeg，确认 PATH。

### `ModuleNotFoundError`

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### `Permission denied`

不要用 `sudo` 跑项目脚本。

### 磁盘不足

```bash
df -h
```

## 9.5 JSON

### `JSONDecodeError`

- 最后一项多了逗号
- 中文引号
- 少了括号
- JSON 注释
- 反斜杠

用 VS Code 打开，看报错行。

### 字段拼错

比如 `naration` 不会报错，但旁白为空。

检查：

- `narration`
- `visual`
- `type`
- `title`
- `items`

### 路径找不到

确认相对路径是相对于运行命令的目录。

## 9.6 TTS

### 没有声音

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

### 网络失败

用静音命令验证主流程：

```bash
--tts command \
--tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 1.0 {out}"
```

### 多音字

改写句子、换音色、后期替换。

## 9.7 字体

### 中文方块

```bash
sudo apt install fonts-noto-cjk
```

macOS 用字体册。

### `fc-list` 没输出

字体没装好。

## 9.8 画面

### 文字溢出

缩短标题/描述，减少卡片。

### 画面重叠

减少元素，拆页，用 `flow`。

### 全黑

检查路径、ComfyUI 返回、先 `--comfy off`。

### 比例不对

检查 `resolution` 和 `aspect`。

## 9.9 ComfyUI

### 连接失败

```bash
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

- 是否启动
- 端口
- WSL IP
- 防火墙

### OOM

- 降低 `megapixels`
- 缩短 `duration`
- 重启 ComfyUI
- 关闭其他程序
- `--comfy off`

### 生成很慢

正常。视频模型比图片慢。

### 画面有文字

prompt 加 `no text, no logos, no watermark`，换 seed。

### 风格不一致

统一风格词，固定 seed 范围。

## 9.10 合成/编码

### 编码错误

检查 `yuv420p`：

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=pix_fmt -of csv=p=0 output/video.mp4
```

### 没声音

```bash
ffprobe -v error -show_streams output/video.mp4 | grep codec_type
```

### 音画不同步

不要手动替换音频；变速后重定时字幕；重新生成最稳。

## 9.11 性能

- 降低分辨率
- 降低 fps
- 减少 b-roll
- 用缓存
- 关闭不必要动画
- 一次只改一个变量

## 9.12 快速决策表

| 现象 | 先检查 |
|---|---|
| 命令找不到 | 环境/PATH |
| JSON 报错 | 逗号、引号、括号 |
| 没声音 | TTS/网络 |
| 方块字 | 字体 |
| 黑屏 | 路径/ComfyUI |
| 很慢 | ComfyUI/分辨率/缓存 |
| 字幕不同步 | 是否手动改过音频/SRT |
| 没章节 | 是否至少 3 个 section/part |

## 9.13 兜底

1. 用最小示例
2. 加 `--comfy off`
3. 用静音 TTS
4. 只保留一个 segment
5. 逐步加回变量

最小可复现，是排查第一原则。

## 本章检查清单

- [ ] 先看日志
- [ ] JSON 先查逗号和引号
- [ ] TTS 失败先用静音命令
- [ ] 字体问题知道表现
- [ ] ComfyUI 先查连接和显存
- [ ] 会用最小示例兜底

下一章看案例。
