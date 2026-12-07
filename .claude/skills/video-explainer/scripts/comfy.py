#!/usr/bin/env python3
"""
MiniMax H3 文生视频（通过 ComfyUI API）

用法:
    python3 comfy.py --prompt "a cat on a beach" --duration 3 --out clip.mp4
"""

import argparse
import hashlib
import json
import os
import random
import shutil
import tempfile
from pathlib import Path

import comfy_client

DEFAULT_WORKFLOW = Path(__file__).resolve().parents[1] / "templates" / "minimax_h3_t2v_api.json"
CACHE_DIR = os.environ.get("VIDEO_EDITOR_COMFY_CACHE", os.path.expanduser("~/.cache/video_editor/comfy"))


def _nodes(workflow, class_type):
    return [(nid, n) for nid, n in workflow.items() if n.get("class_type") == class_type]


def generate_clip(prompt, duration=3.0, seed=None, megapixels=0.3,
                  aspect="16:9 (Widescreen)", workflow_path=None, cache=True, timeout=1800,
                  first_frame=None, last_frame=None):
    workflow_path = Path(workflow_path or DEFAULT_WORKFLOW)
    workflow_bytes = workflow_path.read_bytes()
    workflow = json.loads(workflow_bytes)

    prompt_nodes = _nodes(workflow, "MiniMaxH3ImageToVideo")
    if not prompt_nodes:
        raise SystemExit("工作流里找不到 MiniMaxH3ImageToVideo")
    for _, node in prompt_nodes:
        node["inputs"]["prompt"] = prompt

    for _, node in _nodes(workflow, "PrimitiveFloat"):
        node["inputs"]["value"] = float(duration)

    if seed is None:
        seed = random.randint(0, 2**31 - 1)
    for _, node in _nodes(workflow, "RandomNoise"):
        node["inputs"]["noise_seed"] = int(seed)

    for _, node in _nodes(workflow, "ResolutionSelector"):
        node["inputs"]["megapixels"] = float(megapixels)
        node["inputs"]["aspect_ratio"] = aspect

    frame_hashes = {}
    for label, frame in (("first", first_frame), ("last", last_frame)):
        if frame:
            frame_hashes[label] = hashlib.sha256(open(frame, "rb").read()).hexdigest()
    key_src = json.dumps({
        "prompt": prompt, "duration": duration, "seed": seed,
        "megapixels": megapixels, "aspect": aspect,
        "first_frame": frame_hashes.get("first"),
        "last_frame": frame_hashes.get("last"),
        "workflow": hashlib.sha1(workflow_bytes).hexdigest(),
    }, ensure_ascii=False)
    key = hashlib.sha1(key_src.encode("utf-8")).hexdigest()
    cached = os.path.join(CACHE_DIR, key + ".mp4")
    if cache and os.path.exists(cached):
        return cached

    base = comfy_client.resolve_base()
    for node_id, label, frame in (("900", "first_frame", first_frame),
                                  ("901", "last_frame", last_frame)):
        if not frame:
            continue
        uploaded = comfy_client.upload_image(base, frame)
        name = uploaded.get("name")
        subfolder = uploaded.get("subfolder") or ""
        image_ref = f"{subfolder}/{name}" if subfolder else name
        workflow[node_id] = {"class_type": "LoadImage", "inputs": {"image": image_ref}}
        for _, node in prompt_nodes:
            node["inputs"][label] = [node_id, 0]

    base, prompt_id = comfy_client.submit(workflow, base=base)
    print(f"comfy prompt_id={prompt_id} ({duration}s, seed={seed}, {megapixels}MP)")
    entry = comfy_client.wait(base, prompt_id, timeout=timeout)
    outdir = tempfile.mkdtemp(prefix="comfy_clip_")
    saved = comfy_client.download(base, entry, outdir)
    clip = next((p for p in saved if p.lower().endswith((".mp4", ".webm", ".mov"))), None)
    if not clip:
        raise SystemExit("ComfyUI 没有返回视频文件")

    if cache:
        os.makedirs(CACHE_DIR, exist_ok=True)
        shutil.copyfile(clip, cached)
        shutil.rmtree(outdir, ignore_errors=True)
        return cached
    return clip


def main():
    parser = argparse.ArgumentParser(description="MiniMax H3 文生视频（ComfyUI）")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--duration", type=float, default=3.0)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--megapixels", type=float, default=0.3)
    parser.add_argument("--aspect", default="16:9 (Widescreen)")
    parser.add_argument("--workflow", default=None)
    parser.add_argument("--first-frame", default=None)
    parser.add_argument("--last-frame", default=None)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--out", default=None)
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()

    clip = generate_clip(
        args.prompt, duration=args.duration, seed=args.seed,
        megapixels=args.megapixels, aspect=args.aspect,
        workflow_path=args.workflow, cache=not args.no_cache, timeout=args.timeout,
        first_frame=args.first_frame, last_frame=args.last_frame,
    )
    if args.out:
        shutil.copyfile(clip, args.out)
        clip = args.out
    print("clip:", clip)


if __name__ == "__main__":
    main()
