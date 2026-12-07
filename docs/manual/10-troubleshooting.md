# 第 10 章 故障排查

## 本章目标

遇到问题时，能快速判断是环境、输入、TTS、画面还是 ComfyUI 的问题。

## 10.1 排查顺序

```text
先看日志
  → 是环境问题吗？
  → 是 JSON 问题吗？
  → 是 TTS 问题吗？
  → 是画面/字体问题吗？
  → 是 ComfyUI 问题吗？
  → 是合成/编码问题吗？
```

不要一上来就重装系统。

## 10.2 先看日志

运行命令时，把输出保存到文件：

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
- `ComfyUI` 相关报错

## 10.3 环境问题

### `python3: command not found`

安装 Python，或改用 `python`。

### `ffmpeg: command not found`

安装 ffmpeg，并确认 PATH。

### `ModuleNotFoundError`

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### `Permission denied`

不要用 `sudo` 跑项目脚本。检查目录权限。

### 磁盘空间不足

```bash
df -h
```

视频和 ComfyUI 缓存会占空间。

## 10.4 JSON 问题

### `json.decoder.JSONDecodeError`

常见原因：

- 最后一项多了逗号
- 中文引号
- 少了括号
- JSON 里写了注释
- 路径里有反斜杠

解决：

- 用 VS Code 打开
- 看报错行
- 用在线 JSON 校验器检查
- 确保字符串用英文双引号

### 字段拼错

比如 `naration` 不会报错，但会被当成空旁白。

检查：

- `narration`
- `visual`
- `type`
- `title`
- `items`

### 路径找不到

确认路径相对于**运行命令时所在目录**。

建议所有命令都在项目根目录执行。

## 10.5 TTS 问题

### 没有声音

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

- `edge-tts` 是否 `ok`
- 是否联网
- 是否在虚拟环境里

### 网络失败

换网络，或先用静音命令验证主流程：

```bash
--tts command \
--tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 1.0 {out}"
```

### 多音字读错

- 改写句子
- 用同义词替换
- 换音色
- 后期单独替换某段音频

### 语速太快/太慢

```bash
--tts-rate="-5%"
--tts-rate="+5%"
```

## 10.6 字体问题

### 中文变方块

安装 Noto Sans CJK SC：

```bash
sudo apt install fonts-noto-cjk
```

macOS 用字体册安装。

### 字体 grep 不到

```bash
fc-list :lang=zh
```

没有输出就说明字体没装好。

## 10.7 画面问题

### 文字溢出卡片

- 缩短标题/描述
- 减少卡片数量
- 换更简单的版式

### 画面重叠

- 减少元素
- 拆成两页
- 用 `flow` 代替 `desk`

### 画面全黑

- 检查输入路径
- 检查 ComfyUI 是否返回视频
- 先用 `--comfy off`

### 画面比例不对

检查 `resolution` 和 `aspect`。默认 16:9。

## 10.8 ComfyUI 问题

### 连接失败

```bash
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

- ComfyUI 是否启动
- 端口是否 8188
- WSL 是否需要手动 IP
- 防火墙

### OOM / 显存不足

- 降低 `megapixels`
- 缩短 `duration`
- 重启 ComfyUI
- 关闭其他程序
- 用 `--comfy off` 先出片

### 生成很慢

正常。视频模型比图片慢很多。

### 生成结果里出现文字

prompt 加：

```text
no text, no logos, no watermark
```

换 seed 也可能解决。

### 风格不一致

- 统一 prompt 风格词
- 写实和动漫不要混用
- 固定 seed 范围

## 10.9 合成/编码问题

### 播放器报编码错误

确保输出是 `yuv420p`：

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=pix_fmt -of csv=p=0 output/video.mp4
```

### 视频没有声音

检查音频流：

```bash
ffprobe -v error -show_streams output/video.mp4 | grep codec_type
```

### 音画不同步

- 不要手动替换音频
- 变速后重定时字幕
- 重新生成最稳

## 10.10 性能问题

- 降低分辨率
- 降低 `fps`
- 减少 ComfyUI b-roll
- 用缓存
- 关闭不必要的动画
- 一次只改一个变量

## 10.11 快速决策表

| 现象 | 先检查 |
|---|---|
| 命令找不到 | 环境/PATH |
| JSON 报错 | 逗号、引号、括号 |
| 没声音 | TTS/网络 |
| 方块字 | 中文字体 |
| 黑屏 | 画面路径/ComfyUI |
| 很慢 | ComfyUI/分辨率/缓存 |
| 字幕不同步 | 是否手动改过音频/SRT |
| 上传后没章节 | 是否至少 3 个 section/part |

## 10.12 最后的兜底

如果完全卡住：

1. 用最小示例跑一次
2. 加 `--comfy off`
3. 用静音 TTS
4. 只保留一个 segment
5. 逐步加回变量

最小可复现，是排查问题的第一原则。

## 本章检查清单

- [ ] 我知道先看日志
- [ ] 我知道 JSON 报错先查逗号和引号
- [ ] 我知道 TTS 失败可以先用静音命令
- [ ] 我知道字体问题的表现
- [ ] 我知道 ComfyUI 问题先看连接和显存
- [ ] 我知道如何用最小示例兜底

下一章看真实案例。
