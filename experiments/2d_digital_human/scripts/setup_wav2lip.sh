#!/usr/bin/env bash
set -euo pipefail

WAV2LIP_DIR="${WAV2LIP_DIR:-/tmp/wav2lip}"

python3 -m pip install -q opencv-python-headless librosa face-alignment tqdm

if [ ! -d "$WAV2LIP_DIR/.git" ]; then
  git clone --depth 1 https://github.com/Rudrabha/Wav2Lip.git "$WAV2LIP_DIR"
fi

mkdir -p "$WAV2LIP_DIR/checkpoints"
if [ ! -f "$WAV2LIP_DIR/checkpoints/wav2lip_gan.pth" ]; then
  curl -L --fail \
    -o "$WAV2LIP_DIR/checkpoints/wav2lip_gan.pth" \
    https://huggingface.co/camenduru/Wav2Lip/resolve/main/checkpoints/wav2lip_gan.pth
fi

if [ ! -f "$WAV2LIP_DIR/face_detection/detection/sfd/s3fd.pth" ]; then
  if [ ! -f "$WAV2LIP_DIR/checkpoints/s3fd-619a316812.pth" ]; then
    curl -L --fail \
      -o "$WAV2LIP_DIR/checkpoints/s3fd-619a316812.pth" \
      https://huggingface.co/camenduru/Wav2Lip/resolve/main/checkpoints/s3fd-619a316812.pth
  fi
  cp "$WAV2LIP_DIR/checkpoints/s3fd-619a316812.pth" \
     "$WAV2LIP_DIR/face_detection/detection/sfd/s3fd.pth"
fi

python3 - "$WAV2LIP_DIR/audio.py" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "return librosa.filters.mel(hp.sample_rate, hp.n_fft, n_mels=hp.num_mels,"
new = "return librosa.filters.mel(sr=hp.sample_rate, n_fft=hp.n_fft, n_mels=hp.num_mels,"
if old in text:
    path.write_text(text.replace(old, new), encoding="utf-8")
    print("patched librosa mel() compatibility")
else:
    print("librosa patch not needed or already applied")
PY

echo "Wav2Lip ready: $WAV2LIP_DIR"
