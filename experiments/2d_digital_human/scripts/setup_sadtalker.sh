#!/usr/bin/env bash
set -euo pipefail

SADTALKER_DIR="${SADTALKER_DIR:-/tmp/SadTalker}"
SADTALKER_VENV="${SADTALKER_VENV:-/tmp/sadtalker_venv}"

if [ ! -d "$SADTALKER_DIR/.git" ]; then
  git clone --depth 1 https://github.com/OpenTalker/SadTalker.git "$SADTALKER_DIR"
fi

cd "$SADTALKER_DIR"
python3 - <<'PY2'
from pathlib import Path
p = Path("scripts/download_models.sh")
s = p.read_text(encoding="utf-8").replace("mkdir ./checkpoints", "mkdir -p ./checkpoints")
p.write_text(s, encoding="utf-8")
PY2
bash scripts/download_models.sh || true

for f in checkpoints/SadTalker_V0.0.2_256.safetensors checkpoints/mapping_00109-model.pth.tar checkpoints/mapping_00229-model.pth.tar; do
  [ -f "$f" ] || { echo "missing $f"; exit 1; }
done

python3 -m pip install -q virtualenv
if [ ! -x "$SADTALKER_VENV/bin/python" ]; then
  virtualenv -p python3 --system-site-packages "$SADTALKER_VENV"
fi

"$SADTALKER_VENV/bin/pip" install -q \
  face_alignment imageio imageio-ffmpeg librosa numba resampy pydub scipy \
  kornia tqdm yacs pyyaml joblib scikit-image basicsr facexlib gfpgan av safetensors

"$SADTALKER_VENV/bin/python" - "$SADTALKER_VENV" "$SADTALKER_DIR" <<'PY'
from pathlib import Path
import sys

venv = Path(sys.argv[1])
root = Path(sys.argv[2])

# torchvision removed functional_tensor; basicsr still imports it.
for p in (venv / "lib").glob("python*/site-packages/basicsr/data/degradations.py"):
    s = p.read_text(encoding="utf-8")
    s = s.replace(
        "from torchvision.transforms.functional_tensor import rgb_to_grayscale",
        "from torchvision.transforms.functional import rgb_to_grayscale",
    )
    p.write_text(s, encoding="utf-8")
    print("patched", p)

# numpy 2.x compatibility.
p = root / "src/face3d/util/preprocess.py"
s = p.read_text(encoding="utf-8")
s = s.replace(
    'warnings.filterwarnings("ignore", category=np.VisibleDeprecationWarning)',
    'warnings.filterwarnings("ignore", category=np.exceptions.VisibleDeprecationWarning)',
)
s = s.replace(
    "trans_params = np.array([w0, h0, s, t[0], t[1]])",
    "t_flat = np.asarray(t).reshape(-1)\n    trans_params = np.array([w0, h0, s, float(t_flat[0]), float(t_flat[1])])",
)
p.write_text(s, encoding="utf-8")
print("patched", p)

p = root / "src/face3d/util/my_awing_arch.py"
s = p.read_text(encoding="utf-8").replace("np.float, copy=False", "float, copy=False")
p.write_text(s, encoding="utf-8")
print("patched", p)
PY

echo "SadTalker ready: $SADTALKER_DIR"
echo "Python env: $SADTALKER_VENV"
