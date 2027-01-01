#!/usr/bin/env python3
"""
TTS 引擎抽象：auto / cosyvoice2 / piper / edge / command

auto 优先使用本地 CosyVoice2（需 --tts-model），其次 Piper，最后 edge-tts。
最终统一输出 44100Hz 双声道 wav。
"""

import argparse
import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

SR = 44100
_COSY = {}
CACHE_DIR = os.environ.get("VIDEO_EDITOR_TTS_CACHE", os.path.expanduser("~/.cache/video_editor/tts"))

DEFAULT_PRONUNCIATION = {
    "银行": "银航",
    "行业": "航业",
    "行号": "航号",
    "行级": "航级",
    "十六行": "十六航",
    "多行": "多航",
    "整行": "整航",
    "逐行": "逐航",
    "一行代码": "一航代码",
    "两行字幕": "两航字幕",
}
_PRONUNCIATION = None


def pronunciation_map():
    global _PRONUNCIATION
    if _PRONUNCIATION is None:
        merged = dict(DEFAULT_PRONUNCIATION)
        path = os.environ.get("VIDEO_EDITOR_PRONUNCIATION")
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                merged.update(json.load(f))
        _PRONUNCIATION = merged
    return _PRONUNCIATION


def apply_pronunciation(text):
    out = text
    for src, dst in sorted(pronunciation_map().items(), key=lambda kv: len(kv[0]), reverse=True):
        out = out.replace(src, dst)
    return out


def _cache_file(engine, text, voice, rate, model, speaker, command):
    key = "\0".join([
        engine, text, voice or "", rate or "", model or "", speaker or "", command or "",
        json.dumps(pronunciation_map(), sort_keys=True, ensure_ascii=False),
    ])
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, digest + ".wav")


def check(model=None):
    def has(module):
        try:
            __import__(module)
            return True
        except Exception:
            return False

    print("ffmpeg      :", shutil.which("ffmpeg") or "missing")
    print("edge-tts    :", "ok" if has("edge_tts") else "missing")
    print("piper       :", shutil.which("piper") or "missing")
    print("cosyvoice   :", "ok" if has("cosyvoice.cli.cosyvoice") else "missing")
    print("torch       :", "ok" if has("torch") else "missing")
    if model:
        print("tts model   :", model, "ok" if os.path.exists(model) else "NOT FOUND")
    order = []
    if can_cosyvoice2(model):
        order.append("cosyvoice2")
    if shutil.which("piper") and model:
        order.append("piper")
    if has("edge_tts"):
        order.append("edge")
    print("auto order  :", " -> ".join(order) or "none")



def to_wav(src, out):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", out],
        check=True,
    )


def synth_edge(text, out, voice=None, rate=None):
    import edge_tts

    voice = voice or "zh-CN-XiaoxiaoNeural"
    kwargs = {}
    if rate:
        kwargs["rate"] = rate
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        mp3 = tmp.name
    try:
        asyncio.run(edge_tts.Communicate(text, voice, **kwargs).save(mp3))
        to_wav(mp3, out)
    finally:
        if os.path.exists(mp3):
            os.remove(mp3)
    return "edge"


def synth_piper(text, out, model=None):
    if not shutil.which("piper"):
        raise RuntimeError("未找到 piper 命令")
    if not model:
        raise RuntimeError("piper 需要 --tts-model 指定 .onnx 模型")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        raw = tmp.name
    try:
        subprocess.run(
            ["piper", "--model", model, "--output_file", raw],
            input=text.encode("utf-8"), check=True,
        )
        to_wav(raw, out)
    finally:
        if os.path.exists(raw):
            os.remove(raw)
    return "piper"


def _get_cosy(model_dir):
    from cosyvoice.cli.cosyvoice import CosyVoice2

    if model_dir not in _COSY:
        _COSY[model_dir] = CosyVoice2(model_dir, load_jit=False, load_trt=False, fp16=True)
    return _COSY[model_dir]


def synth_cosyvoice2(text, out, model=None, speaker=None):
    if not model:
        raise RuntimeError("CosyVoice2 需要 --tts-model 指定模型目录")
    try:
        import soundfile as sf
        import torch
    except Exception as exc:
        raise RuntimeError(f"CosyVoice2 依赖缺失: {exc}")
    cosy = _get_cosy(model)
    speaker = speaker or "中文女"
    chunks = [o["tts_speech"] for o in cosy.inference_sft(text, speaker, stream=False)]
    wav = torch.cat(chunks, dim=1).cpu().numpy().squeeze(0)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        raw = tmp.name
    try:
        sf.write(raw, wav, cosy.sample_rate)
        to_wav(raw, out)
    finally:
        if os.path.exists(raw):
            os.remove(raw)
    return "cosyvoice2"


def synth_command(text, out, command=None):
    if not command:
        raise RuntimeError("command 引擎需要 --tts-command 模板")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
        tmp.write(text)
        text_file = tmp.name
    try:
        cmd = command.format(text=text, text_file=text_file, out=out)
        subprocess.run(cmd, shell=True, check=True)
    finally:
        if os.path.exists(text_file):
            os.remove(text_file)
    return "command"


def can_cosyvoice2(model):
    if not model:
        return False
    try:
        import cosyvoice.cli.cosyvoice  # noqa: F401
        import torch  # noqa: F401
        return True
    except Exception:
        return False


def resolve_engine(engine, model):
    if engine != "auto":
        return engine
    if can_cosyvoice2(model):
        return "cosyvoice2"
    if shutil.which("piper") and model:
        return "piper"
    return "edge"


def synthesize(text, out, engine="auto", voice=None, rate=None, model=None,
               speaker=None, command=None, cache=True):
    text = apply_pronunciation(text)
    engine = resolve_engine(engine, model)
    cached = _cache_file(engine, text, voice, rate, model, speaker, command) if cache else None
    if cached and os.path.exists(cached):
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        shutil.copyfile(cached, out)
        return engine
    if engine == "cosyvoice2":
        used = synth_cosyvoice2(text, out, model=model, speaker=speaker or voice)
    elif engine == "piper":
        used = synth_piper(text, out, model=model)
    elif engine == "edge":
        used = synth_edge(text, out, voice=voice, rate=rate)
    elif engine == "command":
        used = synth_command(text, out, command=command)
    else:
        raise ValueError(f"未知 TTS 引擎: {engine}")
    if cached:
        os.makedirs(CACHE_DIR, exist_ok=True)
        shutil.copyfile(out, cached)
    return used


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TTS 合成 / 引擎预检")
    parser.add_argument("--text", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--engine", default="auto")
    parser.add_argument("--voice", default=None)
    parser.add_argument("--rate", default=None)
    parser.add_argument("--tts-model", default=None)
    parser.add_argument("--speaker", default=None)
    parser.add_argument("--tts-command", default=None)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--check", action="store_true", help="打印各引擎可用性后退出")
    args = parser.parse_args()

    if args.check:
        check(args.tts_model)
    else:
        if not args.text or not args.out:
            parser.error("非 --check 模式需要 --text 和 --out")
        used = synthesize(
            args.text, args.out, engine=args.engine, voice=args.voice, rate=args.rate,
            model=args.tts_model, speaker=args.speaker, command=args.tts_command,
            cache=not args.no_cache,
        )
        print(f"engine={used} -> {args.out}")
