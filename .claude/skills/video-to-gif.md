---
name: video-to-gif
description: 将视频转换为 GIF，支持分辨率/帧率/颜色数调节以控制体积，并可选用 gifsicle 有损压缩
userInvocable: true
---

# 视频转 GIF

把视频转换成动图 GIF。GIF 不支持音频，会丢弃音轨。整段长视频直接转出的 GIF 体积很大，需通过 **分辨率、帧率、颜色数、抖动** 以及 **gifsicle 有损压缩** 逐级控制体积。

## 用法

```
/video-to-gif <输入视频> [-o <输出路径>] [-w <宽度>] [-r <帧率>] [-c <颜色数>] [--lossy <值>]
```

## 参数说明

- `<输入视频>`: 源视频文件路径（必需）
- `-o <输出路径>`: 输出 GIF 路径（可选，默认 `<原文件名>.gif`）
- `-w <宽度>`: 输出宽度，高度按比例自动计算（可选，默认 480；源分辨率更大时不应超过原生宽度，否则只会变糊）
- `-r <帧率>`: 输出帧率（可选，默认 10；越低体积越小但会卡顿）
- `-c <颜色数>`: 调色板颜色数，范围 2–256（可选，默认 256）
- `--lossy <值>`: 用 gifsicle 做有损压缩，值越大体积越小（可选，常用 80）

## 执行步骤

当用户调用此技能时，执行以下操作：

1. 先用 `ffprobe` 查看源视频分辨率、帧率、时长，据此选择合理的宽度/帧率，避免无意义放大。
   ```bash
   ffprobe -v error -show_entries format=duration,size -show_entries stream=width,height,r_frame_rate -of default=noprint_wrappers=1 "<输入视频>"
   ```

2. 两遍法生成调色板并转 GIF（画质/体积最优）：
   ```bash
   ffmpeg -y -i "<输入视频>" -vf "fps=<帧率>,scale=<宽度>:-1:flags=lanczos,palettegen" /tmp/gif_pal.png
   ffmpeg -y -i "<输入视频>" -i /tmp/gif_pal.png \
     -lavfi "fps=<帧率>,scale=<宽度>:-1:flags=lanczos[x];[x][1:v]paletteuse" \
     -loop 0 "<输出路径>"
   ```

3. 需要控制体积时，改用减少颜色 + 关闭抖动 + 差分压缩（画质略降，体积可省约一半）：
   ```bash
   ffmpeg -y -i "<输入视频>" -vf "fps=<帧率>,scale=<宽度>:-1:flags=lanczos,palettegen=max_colors=<颜色数>:stats_mode=diff" /tmp/gif_pal.png
   ffmpeg -y -i "<输入视频>" -i /tmp/gif_pal.png \
     -lavfi "fps=<帧率>,scale=<宽度>:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=none" \
     -gifflags +transdiff -loop 0 "<输出路径>"
   ```

4. 若指定 `--lossy`，再叠加 gifsicle 有损压缩：
   ```bash
   gifsicle -O3 --lossy=<值> -o "<输出路径>" "<输出路径>"
   ```
   本机无 sudo 时可用 npm 安装预编译版到本地：
   ```bash
   mkdir -p /tmp/gifsicle && cd /tmp/gifsicle && npm init -y && npm i gifsicle
   /tmp/gifsicle/node_modules/gifsicle/vendor/gifsicle --version
   ```

5. 报告结果：输出路径、分辨率、帧率、颜色数、文件大小，以及相对上一步的压缩率。

## 体积/画质参考

以 640×480、60 秒视频为例（经验值，随内容变化）：

| 配置 | 体积 |
|------|------|
| 640×480 / 12fps / 256色 | ~60–72 MB |
| 640×480 / 8fps / 128色 无抖动 | ~34 MB |
| 同上 + gifsicle `--lossy=80` | ~24 MB |
| 320×240 / 8fps | ~20 MB |

建议顺序：先确定分辨率 → 再降帧率 → 再减颜色/抖动 → 最后 gifsicle 有损。分辨率优先满足观看需求，尽量不超过源视频原生分辨率。

## 示例调用

用户输入：
```
/video-to-gif 黑科技/12月3日.mp4 -w 640 -r 8 -c 128 --lossy 80
```

执行：
```bash
ffmpeg -y -i "黑科技/12月3日.mp4" -vf "fps=8,scale=640:-1:flags=lanczos,palettegen=max_colors=128:stats_mode=diff" /tmp/gif_pal.png
ffmpeg -y -i "黑科技/12月3日.mp4" -i /tmp/gif_pal.png \
  -lavfi "fps=8,scale=640:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=none" \
  -gifflags +transdiff -loop 0 "黑科技/12月3日.gif"
/tmp/gifsicle/node_modules/gifsicle/vendor/gifsicle -O3 --lossy=80 -o "黑科技/12月3日.gif" "黑科技/12月3日.gif"
```

用户输入（只要小体积预览）：
```
/video-to-gif input.mp4 -w 320 -r 8 -o preview.gif
```

## 依赖

- `ffmpeg` / `ffprobe`（必需，需在 PATH 中）
- `gifsicle`（可选，仅使用 `--lossy` 时需要）。安装方式：
  - Debian/Ubuntu：`sudo apt install gifsicle`
  - macOS：`brew install gifsicle`
  - 无 sudo 时用 npm 预编译版（需先装 Node.js/npm）：
    ```bash
    mkdir -p /tmp/gifsicle && cd /tmp/gifsicle && npm init -y && npm i gifsicle
    /tmp/gifsicle/node_modules/gifsicle/vendor/gifsicle --version
    ```

## 功能特性

- 两遍调色板法，画质与体积优于单行 `-vf fps` 转换
- 分辨率/帧率/颜色数可调，按需平衡体积
- 支持 gifsicle 有损压缩进一步缩小
- 自动按源分辨率给出合理参数，避免放大变糊
