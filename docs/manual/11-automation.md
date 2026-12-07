# 第 11 章 自动化与扩展

## 本章目标

从“会做一条视频”升级到“能稳定批量生产”。

## 11.1 对话版

```text
我有 stories/ 下 5 个分镜 JSON。
请批量生成到 output/：
- 每个文件输出同名 mp4
- 使用 edge-tts
- 先 --comfy off
- 每个生成后检查时长和编码
- 失败时记录日志并继续下一个
先给我计划，不要直接跑。
```

## 11.2 批量生成

```bash
for f in stories/*.json; do
  name=$(basename "$f" .json)
  python3 .claude/skills/video-explainer/scripts/generate.py \
    --storyboard "$f" \
    --out "output/$name.mp4" \
    --tts edge --comfy off
done
```

注意：

- 输出目录先建好
- 标题/标签不要重复
- 先跑一个样例
- 记录日志

## 11.3 自定义 ComfyUI 工作流

1. ComfyUI 里搭好
2. **Export (API)** 导出
3. 确认节点有 prompt、时长、seed、分辨率
4. `--comfy-workflow` 指定

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard story.json --out final.mp4 \
  --comfy-workflow my_workflow_api.json
```

节点名不同需要改脚本逻辑。

## 11.4 接入自己的 TTS

```bash
--tts command \
--tts-command "your-tts --text {text_file} --out {out}"
```

支持：

- `{text}`
- `{text_file}`
- `{out}`

最终输出 44.1kHz 双声道 wav，或让脚本用 ffmpeg 转。

## 11.5 自动化流水线

```text
Markdown 文章
  → storyboard.py
  → generate.py
  → 人工审核
  → 发布
```

保留人工检查点：

- 文案审核
- 成片审核
- 合规审核
- 发布确认

完全无人值守适合内部草稿，不适合直接公开发布。

## 11.6 模板化

常用模板：

- 3 分钟知识讲解
- 5 分钟深度讲解
- 2 分钟快节奏
- 产品更新
- 周报/月报

只改内容，不改结构。

## 11.7 数据复盘

记录：

- 标题
- 封面
- 时长
- 点击率
- 平均观看时长
- 前 30 秒留存
- 评论问题

用数据改下一支视频。

## 11.8 版本管理

- 分镜、脚本、prompt 放 Git
- 成片、素材、缓存不要提交
- 每次大改留版本
- 重要项目保留 hero/b-roll 源文件

## 11.9 性能优化

- 复用 TTS 缓存
- 复用 ComfyUI 缓存
- 先低清预览，再高清成片
- 批量任务放夜间

## 11.10 团队协作

- 文案、画面、发布分开
- 统一模板和命名
- 统一风格词
- 统一检查清单
- 发布前双人复核

## 本章检查清单

- [ ] 我会批量跑多个分镜
- [ ] 我知道接自定义 ComfyUI 工作流
- [ ] 我知道接自己的 TTS
- [ ] 我知道哪些环节必须人工
- [ ] 我知道用数据改进

下一章是附录。
