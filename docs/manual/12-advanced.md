# 第 12 章 进阶扩展

## 本章目标

从“会做一条视频”升级到“能稳定批量生产”。

## 12.1 批量生成

最简单的批量方式：准备多个分镜 JSON，用 shell 循环。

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
- 每个分镜的标题、标签不要重复
- 批量前先用一个样例跑通
- 失败时记录日志

## 12.2 自定义 ComfyUI 工作流

步骤：

1. 在 ComfyUI 里搭好工作流
2. 用 **Export (API)** 导出
3. 确认节点里有 prompt、时长、seed、分辨率
4. 用 `--comfy-workflow` 指定

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard story.json --out final.mp4 \
  --comfy-workflow my_workflow_api.json
```

如果节点名不同，需要改脚本里的节点查找逻辑。

## 12.3 接入自己的 TTS

用 `command` 引擎：

```bash
--tts command \
--tts-command "your-tts --text {text_file} --out {out}"
```

模板支持：

- `{text}`：直接文本
- `{text_file}`：文本文件路径
- `{out}`：输出 wav 路径

要求最终输出 44.1kHz 双声道 wav，或让脚本用 ffmpeg 转。

## 12.4 自动化流水线

可以组合：

```text
Markdown 文章
  → storyboard.py
  → generate.py
  → 上传脚本 / 人工上传
```

建议保留人工检查点：

- 文案审核
- 成片审核
- 合规审核
- 发布确认

完全无人值守适合内部草稿，不适合直接公开发布。

## 12.5 模板化

把常用结构存成模板：

- 3 分钟知识讲解
- 5 分钟深度讲解
- 2 分钟快节奏
- 产品更新
- 周报/月报

模板只改内容，不改结构，出片更稳定。

## 12.6 数据复盘

发布后记录：

- 标题
- 封面
- 时长
- 点击率
- 平均观看时长
- 前 30 秒留存
- 评论问题

用这些数据反过来改下一支视频，而不是凭感觉。

## 12.7 版本管理

建议：

- 分镜、脚本、prompt 放 Git
- 成片、素材、缓存不要提交
- 每次大改留一个版本
- 重要项目保留 hero/b-roll 源文件

本项目的 `.gitignore` 默认忽略媒体目录，避免仓库膨胀。

## 12.8 性能优化

- 复用 TTS 缓存
- 复用 ComfyUI 缓存
- 降低测试分辨率
- 先出低清预览，再出高清成片
- 批量任务放到夜间

## 12.9 团队协作

- 文案、画面、发布分开负责
- 统一模板和命名
- 统一风格词
- 统一检查清单
- 发布前双人复核

## 12.10 本章检查清单

- [ ] 我会批量跑多个分镜
- [ ] 我知道如何接自定义 ComfyUI 工作流
- [ ] 我知道如何接自己的 TTS
- [ ] 我知道哪些环节必须保留人工
- [ ] 我知道如何用数据改进下一支视频

下一章是附录。
