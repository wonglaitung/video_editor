# 第 7 章 ComfyUI 进阶

## 本章目标

知道什么时候需要 ComfyUI，并能生成章节 b-roll 和 hero 片头图。

**这一章是可选的。** 前 6 章不需要 ComfyUI 也能完成。

## 7.1 ComfyUI 解决什么问题

纯图文和 UI motion 适合解释概念，但缺少“真实场景”和“电影感”。

ComfyUI 可以生成：

- 章节转场 b-roll
- hero 片头图
- YouTube 封面
- 写实或动漫风格的场景

它不擅长：

- 精确文字
- 图表
- 流程结构
- 需要严格可控的版式

所以最佳组合通常是：

```text
正片：UI motion / 图文 / 图表
章节：ComfyUI b-roll
片头：ComfyUI hero
```

## 7.2 前置条件

- 已安装 ComfyUI
- 已安装 MiniMax H3 工作流所需模型
- ComfyUI 正在运行
- 项目能连接到 ComfyUI
- 显卡有足够显存

项目内置工作流：

```text
.claude/skills/video-explainer/templates/minimax_h3_t2v_api.json
```

## 7.3 连接检查

```bash
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

成功时会显示：

- `base`
- `version`
- `os`
- `ram_free`
- `device`
- `vram_free`

如果失败：

```bash
export COMFYUI_URL=http://127.0.0.1:8188
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

Windows 原生 ComfyUI + WSL 项目时，通常要填 Windows 主机 IP，而不是 `127.0.0.1`。

## 7.4 两种项目模式

### `explainer`（默认）

- 章节页 / 显式 `video` 段生成 b-roll
- 图文、图表、代码、UI 保留本地渲染

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard story.json --out final.mp4
```

### `aroll`

- 叙述段默认生成 I2V 连续主画面
- 适合“画面驱动”的视频

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard story.json --out final.mp4 --mode aroll
```

也可以在分镜根节点写：

```json
{"mode": "aroll", "segments": [...]}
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
  "prompt": "dark security operations center, rows of monitors, slow push-in, cinematic, no text, no logos",
  "duration": 4,
  "seed": 101,
  "megapixels": 0.35,
  "number": "01",
  "title": "真实教训",
  "subtitle": "四类事件，同一组缺口",
  "part": "PART 01 / 05"
}
```

带 `number` / `title` / `subtitle` / `part` 时，会自动叠加章节标题，并计入 YouTube 章节。

也可以直接引用已有片段：

```json
{"type": "video", "path": "broll/part01.mp4"}
```

## 7.6 hero 片头 / 封面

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

生成后：

- 取首帧作为封面
- `full_bleed: true` 时铺满 1280×720，并叠加大标题
- 也可以 `"hero": {"path": "assets/hero.png"}` 直接引用本地图片

如果还想把 hero 用作片头，可以配合 `ui` 的 `hero` 版式：

```json
{
  "type": "ui",
  "layout": "hero",
  "path": "assets/hero.png",
  "title": "视频标题",
  "subtitle": "副标题"
}
```

## 7.7 prompt 公式

一个够用的公式：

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

### 风格一致性

- 写实 b-roll → 写实 hero
- 动漫 b-roll → 动漫 hero
- 不要在写实章节里插入动漫封面，除非你就是要这种反差

写实关键词：

```text
cinematic photorealistic photograph, natural skin, shallow depth of field, premium corporate
```

动漫关键词：

```text
anime style illustration, cel shading, key visual, clean line art
```

## 7.8 seed 和可复现性

`seed` 控制随机性。

- 同一个 prompt + seed + 分辨率，通常会得到同一个结果
- 想微调：换 seed
- 想稳定风格：固定 seed，改 prompt 的一小部分

项目会把生成结果缓存到：

```text
~/.cache/video_editor/comfy
```

重复渲染不会重复生成。

## 7.9 显存和分辨率

`megapixels` 越大，画面越清晰，但越吃显存和时间。

建议：

| 用途 | megapixels |
|---|---|
| 章节 b-roll | 0.3–0.5 |
| hero / 封面 | 0.5–1.0 |
| 测试 | 0.2–0.3 |

如果显存不足：

- 降低 `megapixels`
- 缩短 `duration`
- 关闭其他占显存的程序
- 重启 ComfyUI
- 先用 `--comfy off` 完成主流程

## 7.10 自动回退

```bash
--comfy auto   # 默认：失败自动回退
--comfy on     # 强制：失败直接报错
--comfy off    # 关闭：完全不调用
```

第一次调试建议：

```bash
--comfy off
```

确认 UI/图文流程没问题后，再打开 ComfyUI。

## 7.11 缓存

- TTS 缓存：`~/.cache/video_editor/tts`
- ComfyUI 缓存：`~/.cache/video_editor/comfy`

缓存 key 通常包含：

- prompt
- duration
- seed
- megapixels
- aspect
- workflow
- 首帧/末帧哈希

想强制重做，可以换 seed，或删除对应缓存。

## 7.12 自定义工作流

如果你有自己的 ComfyUI 工作流：

1. 在 ComfyUI 里搭好
2. 用 **Export (API)** 导出 JSON
3. 用 `--comfy-workflow your_workflow.json` 指定

项目会替换工作流里的 prompt、时长、seed、分辨率等节点。

## 7.13 常见问题

### 连接失败

- ComfyUI 是否启动
- 端口是否 8188
- WSL 是否要用手动 IP
- 防火墙是否拦截

### 显存不足（OOM）

- 降低 megapixels
- 缩短时长
- 重启 ComfyUI
- 关闭其他程序

### 生成很慢

- 正常，视频模型本来就慢
- 用缓存
- 降低分辨率
- 减少 b-roll 数量

### 画面有文字/水印

在 prompt 里加：

```text
no text, no logos, no watermark
```

仍然出现就换 seed。

### 风格不一致

统一 prompt 风格词，固定 seed 范围，写实和动漫不要混用。

## 7.14 小练习

- [ ] 用 `comfy_client.py --check` 确认连接
- [ ] 生成一段 3 秒测试 b-roll
- [ ] 生成一个 hero 首帧
- [ ] 把 b-roll 加到章节页
- [ ] 把 hero 用作片头和封面
- [ ] 确认写实/动漫风格一致

## 本章检查清单

- [ ] 我知道 ComfyUI 是可选的
- [ ] 我会检查连接
- [ ] 我会写章节 b-roll
- [ ] 我会写 hero
- [ ] 我知道 `--comfy off` 用于排错
- [ ] 我知道显存不足怎么处理
- [ ] 我知道 hero 和 b-roll 风格要一致

下一章讲 YouTube 发布。
