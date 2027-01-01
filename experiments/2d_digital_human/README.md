# 2D 数字人播报验证

## 目标

验证两条 2D 数字人链路，并对比「只动嘴」和「带头部动作」的差异：

```text
主播图 + TTS 音频
  → Wav2Lip（仅口型）
  → SadTalker（口型 + 头部动作）
  → 演播室背景 + 圆角合成
  → 左下角信息条 + 字幕
  → 1920×1080 MP4
```

这是技术验证，不是最终数字人产品。

> 本轮主播形象：20 岁出头的年轻华人女主播，闭口微笑正脸图。

## 对比结果

![Wav2Lip vs SadTalker](assets/compare_wav2lip_sadtalker.gif)

多帧对比：

![多帧对比](assets/compare_contact.png)

| 项目 | Wav2Lip | SadTalker |
|---|---|---|
| 口型 | 有 | 有 |
| 头部动作 | 无，画面基本静止 | 有轻微转头/点头 |
| 眨眼/表情 | 无 | 有一些 |
| 自然度 | 像照片开口 | 更接近播报 |
| CPU 耗时 | 约 6 秒 | 约 25 分钟（8 秒视频） |
| 分辨率 | 960×544 | 960×544 |
| 伪影 | 牙齿/下巴模糊 | 仍有模糊和轻微「3D 感」 |
| GFPGAN 增强 | 未使用 | 未完成（CPU 太慢） |

## 单版效果

### Wav2Lip

![Wav2Lip](assets/wav2lip_demo.gif)

- 输出：`assets/wav2lip_demo.mp4`
- 关键帧：`assets/wav2lip_frame.png`

### SadTalker

![SadTalker](assets/sadtalker_demo.gif)

- 输出：`assets/sadtalker_demo.mp4`
- 关键帧：`assets/sadtalker_frame.png`

## 已验证什么

- 单张正脸图可以做出口型同步视频
- edge-tts 中文音频可以直接驱动
- SadTalker 能补上 Wav2Lip 缺失的头部动作
- 两条链路都能接进现有的字幕、信息条、ffmpeg 合成流程
- 可以复用项目的 TTS、字幕、合成能力

## 还没解决什么

- 没有手势和身体动作
- SadTalker 仍有「3D 感」和面部模糊
- 输出分辨率只有 960×544，放大到 1080p 后不够锐利
- 长视频可能出现闪烁/身份漂移
- 没有声音克隆，目前用 edge-tts 预设音色
- 没有做口型质量和闪烁的自动检测
- SadTalker CPU 太慢，不适合批量

## 复现步骤

### 1. 准备 Wav2Lip

```bash
bash scripts/setup_wav2lip.sh
```

### 2. 准备 SadTalker

```bash
bash scripts/setup_sadtalker.sh
```

这个脚本会：

- 克隆 SadTalker 到 `/tmp/SadTalker`
- 下载 256/512 模型和 GFPGAN 权重
- 创建 `/tmp/sadtalker_venv`
- 安装依赖
- 修正新版 numpy/torchvision/librosa 的兼容问题

### 3. 准备主播图和音频

- 主播图：正脸、清晰、嘴巴不被遮挡
- 音频：中文 wav，44.1kHz

示例文件：

- `assets/portrait.png`

生成音频：

```bash
python3 .claude/skills/video-explainer/scripts/tts.py \
  --text "大家好，欢迎收看本期数字人播报。今天我们测试二维数字人的口型同步效果。" \
  --out /tmp/2d_poc/voice.wav \
  --engine edge --voice zh-CN-XiaoxiaoNeural
```

### 4. 运行 Wav2Lip

```bash
cd /tmp/wav2lip

python3 inference.py \
  --checkpoint_path checkpoints/wav2lip_gan.pth \
  --face /path/to/portrait.png \
  --audio /tmp/2d_poc/voice.wav \
  --outfile /tmp/2d_poc/lipsync.mp4 \
  --static True --fps 25 \
  --pads 0 20 0 0 \
  --resize_factor 1 \
  --wav2lip_batch_size 64 \
  --nosmooth
```

### 5. 运行 SadTalker

```bash
cd /tmp/SadTalker

/tmp/sadtalker_venv/bin/python inference.py \
  --driven_audio /tmp/2d_poc/voice.wav \
  --source_image /path/to/portrait.png \
  --result_dir /tmp/2d_poc/sadtalker \
  --size 512 \
  --preprocess full \
  --batch_size 1
```

CPU 上 8 秒视频约 25 分钟。GPU 会快很多。

### 6. 生成背景、信息条、字幕

```bash
python3 scripts/make_overlay.py \
  --out-dir /tmp/2d_poc/sad_work \
  --subtitle "SadTalker · edge-tts · 头部动作"
```

会生成：

- `background.png`
- `video_mask.png`
- `overlay.png`
- `sub.srt`

### 7. 合成

```bash
bash scripts/composite.sh \
  /tmp/2d_poc/sad_work \
  /tmp/2d_poc/sadtalker/xxx/portrait##voice_full.mp4 \
  /tmp/2d_poc/sad_final.mp4
```

## 文件

```text
experiments/2d_digital_human/
├── README.md
├── assets/
│   ├── portrait.png
│   ├── wav2lip_demo.gif
│   ├── wav2lip_demo.mp4
│   ├── wav2lip_frame.png
│   ├── sadtalker_demo.gif
│   ├── sadtalker_demo.mp4
│   ├── sadtalker_frame.png
│   ├── compare_wav2lip_sadtalker.gif
│   └── compare_contact.png
└── scripts/
    ├── setup_wav2lip.sh
    ├── setup_sadtalker.sh
    ├── make_overlay.py
    └── composite.sh
```

## 结论

- **要头部动作**：SadTalker 比 Wav2Lip 明显更像播报。
- **要质量**：SadTalker CPU 版还不够，需要 GPU + GFPGAN，或者换 MuseTalk/LatentSync。
- **要批量**：目前两条链路都不适合大量生产，CPU 太慢。
- **要成品数字人**：还需要声音克隆、眨眼/表情优化、质检和 3D/商业方案评估。

下一步建议：

1. 用 GPU 跑 SadTalker + GFPGAN，看质量上限
2. 对比 MuseTalk / LatentSync 的口型和清晰度
3. 加声音克隆
4. 做口型/闪烁自动质检
