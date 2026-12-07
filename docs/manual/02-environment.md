# 第 2 章 环境准备

## 本章目标

把项目跑起来，并用一条自检命令确认环境没有问题。

完成本章后，你应该能：

- 打开终端
- 找到项目目录
- 运行 `ffmpeg`
- 运行 TTS 预检
- 运行离线冒烟测试

## 2.1 选一个系统

推荐顺序：

1. **Windows 10/11 + WSL2 Ubuntu**（最推荐，资料多、路径统一）
2. **macOS 13+**
3. **原生 Linux**

原生 Windows 也能用，但本手册的命令以 WSL / macOS / Linux 的 shell 为准。Windows 原生环境请把 `python3` 换成 `python`，并注意路径分隔符。

WSL2 安装简述：

```powershell
wsl --install -d Ubuntu
```

安装完成后从开始菜单打开 Ubuntu，按提示设置用户名和密码。

## 2.2 安装基础软件

### Ubuntu / WSL

```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv ffmpeg fonts-noto-cjk
```

### macOS

先安装 Homebrew（如果还没有）：

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

然后：

```bash
brew install git python ffmpeg
```

中文字体建议安装 **Noto Sans CJK SC**。可以用“字体册”安装，或在 Homebrew 中搜索 Noto 字体包。安装后确认：

```bash
fc-list :lang=zh | head
```

如果命令不存在，macOS 可以跳过这条，直接在系统字体册里确认有中文字体。

### 原生 Windows

需要安装：

- Git for Windows
- Python 3.10+
- ffmpeg（并加入 PATH）
- Noto Sans CJK SC 字体

安装后打开 PowerShell 或 Git Bash，确认：

```powershell
python --version
ffmpeg -version
```

## 2.3 获取项目

```bash
git clone https://github.com/wonglaitung/video_editor.git
cd video_editor
```

如果你已经下载了压缩包，解压后进入目录即可。

确认自己在项目根目录：

```bash
pwd
ls
```

你应该能看到 `README.md`、`requirements.txt`、`.claude/`、`tests/` 等目录。

## 2.4 创建 Python 虚拟环境

强烈建议使用虚拟环境，避免污染系统 Python。

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows 原生 PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

激活后，命令行前面通常会出现 `(.venv)`。

升级 pip：

```bash
python3 -m pip install -U pip
```

安装项目依赖：

```bash
pip install -r requirements.txt
```

再安装在线 TTS：

```bash
pip install edge-tts
```

`edge-tts` 需要联网。第一次使用会自动下载语音，之后会走缓存。

## 2.5 检查 ffmpeg

```bash
ffmpeg -version
ffprobe -version
```

两条都能输出版本号即可。

如果提示 `command not found`：

- Ubuntu/WSL：重新执行 `sudo apt install ffmpeg`
- macOS：`brew install ffmpeg`
- Windows：确认 ffmpeg 的 `bin` 目录已加入 PATH

## 2.6 检查中文字体

```bash
fc-list :lang=zh | head
```

应该能看到 `Noto Sans CJK` 或其他中文字体。

如果完全没有输出：

- Ubuntu/WSL：`sudo apt install fonts-noto-cjk`
- macOS：用字体册安装 Noto Sans CJK SC
- Windows：安装后重启终端

字体缺失时，视频里的中文可能变成方块。

## 2.7 检查 TTS

```bash
python3 .claude/skills/video-explainer/scripts/tts.py --check
```

示例输出会列出：

```text
ffmpeg      : /usr/bin/ffmpeg
edge-tts    : ok
piper       : missing
cosyvoice   : missing
torch       : missing
auto order  : edge
```

对小白来说，**`edge-tts: ok` 就够用了**。

如果 `edge-tts` 是 `missing`：

```bash
pip install edge-tts
```

如果你在虚拟环境里安装，请确认运行命令前已经激活 `.venv`。

## 2.8 检查 ComfyUI（可选）

**第一次做视频不需要 ComfyUI。**

如果你已经装了 ComfyUI，可以检查连接：

```bash
python3 .claude/skills/video-explainer/scripts/comfy_client.py --check
```

成功时会显示 ComfyUI 版本、显存等信息。

如果失败也没关系，后面命令加上 `--comfy off` 即可跳过所有 ComfyUI 步骤。

Windows 原生 ComfyUI + WSL 项目时，如果自动连接失败，可以手动指定：

```bash
export COMFYUI_URL=http://<Windows主机IP>:8188
```

项目也会自动尝试 WSL 网关地址。

## 2.9 认识目录

```text
video_editor/
├── .claude/skills/video-explainer/
│   ├── scripts/          # 所有生成脚本
│   └── templates/        # 分镜模板
├── tests/
│   ├── smoke.sh          # 离线冒烟测试
│   └── fixtures/         # 测试分镜
├── docs/manual/          # 本手册
└── README.md
```

你主要会编辑：

- 自己的分镜 JSON
- 自己的 Markdown 脚本

你通常不需要改脚本。

## 2.10 跑一次离线自检

这是判断环境是否正常的推荐方式：

```bash
bash tests/smoke.sh
```

它使用静音 TTS、关闭 ComfyUI，完整跑一遍生成流程。成功时会看到类似：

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

## 2.11 常见问题

### `python3: command not found`

Ubuntu/WSL：

```bash
sudo apt install python3
```

Windows 原生请用 `python`。

### `No module named 'soundfile'`

虚拟环境没激活，或依赖没装：

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### `ffmpeg: command not found`

重新安装 ffmpeg，并确认 PATH。

### 中文字幕显示方块

安装 Noto Sans CJK SC，然后重跑。

### `edge-tts` 合成失败

- 检查网络
- 确认 `pip install edge-tts`
- 临时改用静音命令测试主流程（见第 3 章）

### `Permission denied`

不要用 `sudo` 跑项目脚本。确认当前用户对项目目录有读写权限。

## 2.12 本章检查清单

- [ ] 已安装 Git、Python 3.10+、ffmpeg
- [ ] 已克隆项目并进入根目录
- [ ] 已创建并激活 `.venv`
- [ ] 已安装 `requirements.txt` 和 `edge-tts`
- [ ] `ffmpeg -version` 正常
- [ ] `fc-list :lang=zh` 有输出
- [ ] `tts.py --check` 显示 `edge-tts: ok`
- [ ] `bash tests/smoke.sh` 通过

下一章做第一支视频。
