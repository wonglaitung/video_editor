# 第 2 章 环境准备

## 本章目标

让项目能跑起来，并用离线冒烟测试确认环境正常。

## 2.1 对话版：让智能体检查

```text
请检查这个项目的视频生成环境：
1. Python 和 ffmpeg 是否可用
2. 中文字体是否存在
3. edge-tts 是否可用
4. ComfyUI 是否连接（可选）
5. 跑一次 bash tests/smoke.sh
先只检查，不生成新视频。失败时给出最小修复步骤。
```

智能体应该报告每一项的状态，而不是只说“环境没问题”。

## 2.2 手工版：安装基础软件

推荐系统：

1. Windows 10/11 + WSL2 Ubuntu
2. macOS
3. Linux

### Ubuntu / WSL

```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv ffmpeg fonts-noto-cjk
```

### macOS

```bash
brew install git python ffmpeg
```

中文字体建议安装 **Noto Sans CJK SC**。可以用字体册安装，或在 Homebrew 中搜索 Noto 字体包。确认：

```bash
fc-list :lang=zh | head
```

如果系统没有 `fc-list`，直接在字体册里确认中文字体存在即可。

## 2.3 获取项目

```bash
git clone https://github.com/wonglaitung/video_editor.git
cd video_editor
```

如果你已经下载了压缩包，解压后进入目录。

确认在项目根目录：

```bash
pwd
ls
```

应该能看到 `README.md`、`requirements.txt`、`.claude/`、`tests/`。

## 2.4 创建虚拟环境

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows 原生 PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

升级 pip 并安装依赖：

```bash
python3 -m pip install -U pip
pip install -r requirements.txt
pip install edge-tts
```

`edge-tts` 需要联网。第一次使用会下载语音，之后走缓存。

## 2.5 检查 ffmpeg 和字体

```bash
ffmpeg -version
ffprobe -version
fc-list :lang=zh | head
```

三条都要正常。

## 2.6 检查 TTS

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

对小白来说，看到：

```text
edge-tts    : ok
```

就可以开始。

如果 `edge-tts` 是 `missing`：

```bash
pip install edge-tts
```

## 2.7 检查 ComfyUI（可选）

第一次做视频不需要 ComfyUI。

```bash
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

失败也没关系，生成时加 `--comfy off`。

Windows 原生 ComfyUI + WSL 项目时，可以手动指定：

```bash
export COMFYUI_URL=http://<Windows主机IP>:8188
```

## 2.8 跑离线冒烟测试

```bash
bash tests/smoke.sh
```

成功时会看到：

```text
OK duration=2.50s pix_fmt=yuv420p + youtube assets
smoke test passed
```

看到 `smoke test passed`，说明：

- Python 依赖正常
- ffmpeg 正常
- 字体正常
- 视频编码正常
- 字幕和 YouTube 素材生成正常

## 2.9 常见问题

### `python3: command not found`

安装 Python，或改用 `python`。

### `No module named 'soundfile'`

虚拟环境没激活，或依赖没装：

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### `ffmpeg: command not found`

重新安装 ffmpeg，并确认 PATH。

### 中文变方块

安装 Noto Sans CJK SC 后重跑。

### `edge-tts` 合成失败

- 检查网络
- 确认 `pip install edge-tts`
- 临时用静音命令验证主流程（见第 1 章）

### `Permission denied`

不要用 `sudo` 跑项目脚本。检查目录权限。

## 2.10 本章检查清单

- [ ] Git、Python、ffmpeg 已安装
- [ ] 已克隆项目并进入根目录
- [ ] 已创建并激活 `.venv`
- [ ] 已安装 `requirements.txt` 和 `edge-tts`
- [ ] `ffmpeg -version` 正常
- [ ] 中文字体存在
- [ ] `tts.py --check` 显示 `edge-tts: ok`
- [ ] `bash tests/smoke.sh` 通过

下一章开始做内容。
