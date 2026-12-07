# 截图素材清单

实际可用的示例素材已经放在：

- `../images/`：各章节截图
- `../clips/`：快速通道演示 GIF/MP4

生成示例：

```bash
python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard docs/manual/examples/storyboard.min.json \
  --out /tmp/quickstart.mp4 \
  --tts edge --voice zh-CN-XiaoxiaoNeural --comfy off
```

下面保留后续补拍清单。

手册中的截图建议放在本目录。推荐命名：

```text
S01-three-routes.png
S02-pipeline.png
S03-project-tree.png
S04-environment-check.png
S05-first-video-command.png
S06-output-files.png
S07-storyboard-json.png
S08-markdown-to-storyboard.png
S09-ui-desk.png
S10-ui-browser.png
S11-ui-nodes.png
S12-ui-flow.png
S13-ui-kanban.png
S14-ui-compare.png
S15-ui-hero.png
S16-tts-check.png
S17-cps-report.png
S18-comfy-check.png
S19-chapter-broll.png
S20-hero-thumbnail.png
S21-youtube-upload.png
S22-error-log.png
S23-desensitize-before-after.png
```

## 拍摄建议

- **S01**：三种风格各取一帧并排
- **S02**：文字 → 分镜 → TTS → 画面 → 合成 → YouTube 的流程图
- **S03**：项目根目录和 `video-explainer` 目录
- **S04**：`tts.py --check` 与 `comfy_client.py --check` 输出
- **S05**：第一条命令完整执行
- **S06**：输出目录里的 MP4、SRT、PNG、MD
- **S07**：分镜 JSON 与对应画面
- **S08**：Markdown 脚本与转换后的 JSON
- **S09–S15**：每种 UI 版式最终帧
- **S16**：TTS 预检
- **S17**：CPS 报告
- **S18**：ComfyUI 连接检查
- **S19**：章节 b-roll + 标题叠加
- **S20**：hero 封面
- **S21**：YouTube 上传页
- **S22**：一个真实报错日志
- **S23**：脱敏前（示意）与脱敏后

## 注意

- 截图前先脱敏
- 不要出现真实客户数据、内部指标、机构标识
- 重要区域可以加模糊/遮挡
- 优先用 1920×1080 或更清晰的截图
