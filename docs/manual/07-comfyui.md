# 第 7 章 电影感：ComfyUI b-roll 与 hero

## 本章目标

知道什么时候需要 ComfyUI，并能生成章节 b-roll 和 hero 片头图。

**这一章是可选的。** 前 6 章不需要 ComfyUI。

## 7.1 对话版

```text
请先检查 ComfyUI 连接和显存：
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check

然后给 5 个章节加 b-roll：
- 写实风格
- 每段 4 秒
- 和 hero 风格一致
- 显存不足就降低 megapixels 或回退静态页
先给我计划，不要直接跑。
```

## 7.2 ComfyUI 解决什么

适合：

- 章节转场 b-roll
- hero 片头图
- YouTube 封面
- 写实/动漫场景

不擅长：

- 精确文字
- 图表
- 流程结构
- 严格版式

最佳组合：

```text
正片：UI motion / 图文 / 图表
章节：ComfyUI b-roll
片头：ComfyUI hero
```

## 7.3 连接检查

```bash
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

失败时：

```bash
export COMFYUI_URL=http://127.0.0.1:8188
```

Windows 原生 ComfyUI + WSL 项目时，通常填 Windows 主机 IP。

## 7.4 两种模式

### `explainer`（默认）

- 章节页 / 显式 `video` 段生成 b-roll
- 图文、图表、UI 保留本地渲染

### `aroll`

- 叙述段默认生成 I2V 连续主画面

```bash
--mode aroll
```

单段覆盖：

```json
{"type": "bullets", "aroll": true}
{"type": "bullets", "aroll": false}
```

## 7.5 章节 b-roll

```json
{
  "type": "video",
  "prompt": "dark security operations center, slow push-in, cinematic, no text, no logos",
  "duration": 4,
  "seed": 101,
  "megapixels": 0.35,
  "number": "01",
  "title": "真实教训",
  "subtitle": "四类事件，同一组缺口",
  "part": "PART 01 / 05"
}
```

带 `number/title/subtitle/part` 会自动叠加章节标题，并计入 YouTube 章节。

也可以引用已有片段：

```json
{"type": "video", "path": "broll/part01.mp4"}
```

## 7.6 hero

```json
"youtube": {
  "hero": {
    "prompt": "cinematic photorealistic corporate photograph, one Chinese bank engineer with glasses and one white humanoid robot reviewing a document, no text, no logos",
    "duration": 3,
    "megapixels": 0.5,
    "seed": 5253,
    "full_bleed": true
  }
}
```

生成后取首帧作为封面，`full_bleed: true` 时铺满 1280×720。

也可以引用本地图片：

```json
"hero": {"path": "assets/hero.png"}
```

配合 `ui` 的 `hero` 版式做片头：

```json
{
  "type": "ui",
  "layout": "hero",
  "path": "assets/hero.png",
  "title": "标题",
  "subtitle": "副标题"
}
```

### 生成效果

写实 hero 首帧：

![写实 hero](assets/images/comfy-hero.png)

章节 b-roll + 标题叠加：

![章节 b-roll](assets/images/comfy-broll-01.png)

## 7.7 prompt 公式

```text
主体 + 动作 + 场景 + 光线 + 镜头 + 风格 + 禁止项
```

示例：

```text
one Chinese bank engineer with glasses and one white humanoid robot,
reviewing a document together,
dark modern security operations center,
blue and orange bokeh, warm desk lamp,
slow push-in, cinematic,
photorealistic, premium corporate,
no text, no logos, no watermark
```

## 7.8 风格一致性

- 写实 b-roll → 写实 hero
- 动漫 b-roll → 动漫 hero
- 不要在写实章节里插入动漫封面

写实关键词：

```text
cinematic photorealistic photograph, natural skin, shallow depth of field
```

动漫关键词：

```text
anime style illustration, cel shading, key visual, clean line art
```

## 7.9 seed

- 同 prompt + seed + 分辨率，结果通常一致
- 想微调：换 seed
- 想稳定：固定 seed

缓存：

```text
~/.cache/video_editor/comfy
```

## 7.10 显存

| 用途 | megapixels |
|---|---|
| 章节 b-roll | 0.3–0.5 |
| hero / 封面 | 0.5–1.0 |
| 测试 | 0.2–0.3 |

显存不足：

- 降低 `megapixels`
- 缩短 `duration`
- 重启 ComfyUI
- `--comfy off`

## 7.11 回退

```bash
--comfy auto   # 默认：失败自动回退
--comfy on     # 强制：失败报错
--comfy off    # 关闭
```

调试先 `--comfy off`。

## 7.12 常见问题

### 连接失败

- ComfyUI 是否启动
- 端口 8188
- WSL 是否要手动 IP
- 防火墙

### OOM

- 降低 megapixels
- 缩短时长
- 重启 ComfyUI
- 关闭其他程序

### 画面有文字

prompt 加：

```text
no text, no logos, no watermark
```

仍出现就换 seed。

### 风格不一致

统一风格词，固定 seed 范围，写实/动漫不要混。

## 7.13 小练习

- [ ] 检查连接
- [ ] 生成 3 秒测试 b-roll
- [ ] 生成 hero 首帧
- [ ] 加到一个章节页
- [ ] 确认风格一致

## 本章检查清单

- [ ] 我知道 ComfyUI 可选
- [ ] 我会检查连接
- [ ] 我会写 b-roll
- [ ] 我会写 hero
- [ ] 我知道 `--comfy off`
- [ ] 我知道显存不足怎么处理
- [ ] 我知道 hero 和 b-roll 要一致

下一章讲发布。
