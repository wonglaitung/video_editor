#!/usr/bin/env python3
"""
ComfyUI API 客户端：提交工作流、轮询、下载产物

用法:
    python3 comfy_client.py --check
    python3 comfy_client.py --workflow t2v_api.json --set 6.text="a cat" --set 70.width=768 --out clips/

工作流必须是 ComfyUI 的 API 格式（在界面里用 Export (API) 导出）。
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import uuid


def _get(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(url, payload, timeout=30):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def upload_image(base, path, subfolder="video_editor"):
    boundary = "----comfy" + uuid.uuid4().hex
    filename = os.path.basename(path)
    with open(path, "rb") as f:
        data = f.read()

    def field(name, value):
        return (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f'{value}\r\n'
        ).encode("utf-8")

    body = b"".join([
        field("type", "input"),
        field("subfolder", subfolder),
        (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
            f'Content-Type: image/png\r\n\r\n'
        ).encode("utf-8"),
        data,
        f"\r\n--{boundary}--\r\n".encode("utf-8"),
    ])
    req = urllib.request.Request(
        base + "/upload/image",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def candidates():
    env = os.environ.get("COMFYUI_URL")
    urls = [env] if env else []
    urls.append("http://127.0.0.1:8188")
    try:
        gw = subprocess.run(
            ["bash", "-lc", "ip route | awk '/default/{print $3; exit}'"],
            capture_output=True, text=True, timeout=3,
        ).stdout.strip()
        if gw:
            urls.append(f"http://{gw}:8188")
    except Exception:
        pass
    return [u.rstrip("/") for u in urls if u]


def resolve_base():
    for base in candidates():
        try:
            _get(base + "/system_stats", timeout=3)
            return base
        except Exception:
            continue
    raise SystemExit("无法连接 ComfyUI；请确认监听 0.0.0.0:8188，或设置 COMFYUI_URL")


def check():
    base = resolve_base()
    stats = _get(base + "/system_stats")
    sysinfo = stats.get("system", {})
    devices = stats.get("devices", [])
    print("base     :", base)
    print("version  :", sysinfo.get("comfyui_version"))
    print("os       :", sysinfo.get("os"))
    print("ram_free :", round(sysinfo.get("ram_free", 0) / 1024 ** 3, 1), "GB")
    for d in devices:
        print("device   :", d.get("name"), "|", d.get("type"), "| vram_free",
              round(d.get("vram_free", 0) / 1024 ** 2), "MB" if d.get("vram_free") else "")


def parse_value(text):
    try:
        return json.loads(text)
    except Exception:
        return text


def apply_overrides(workflow, overrides):
    for item in overrides or []:
        if "=" not in item:
            raise SystemExit(f"--set 需要 NODE.INPUT=VALUE 格式: {item}")
        target, value = item.split("=", 1)
        node_id, _, key = target.rpartition(".")
        if not node_id or not key:
            raise SystemExit(f"无法解析 --set 目标: {target}")
        if node_id not in workflow:
            raise SystemExit(f"工作流里没有节点 {node_id}")
        workflow[node_id].setdefault("inputs", {})[key] = parse_value(value)
    return workflow


def submit(workflow, base=None):
    base = base or resolve_base()
    payload = {"prompt": workflow, "client_id": uuid.uuid4().hex}
    result = _post(base + "/prompt", payload, timeout=60)
    if "prompt_id" not in result:
        raise SystemExit("提交失败: " + json.dumps(result, ensure_ascii=False)[:1000])
    return base, result["prompt_id"]


def wait(base, prompt_id, timeout=1800, interval=2):
    start = time.time()
    while time.time() - start < timeout:
        history = _get(f"{base}/history/{prompt_id}", timeout=15)
        entry = history.get(prompt_id)
        if entry:
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise SystemExit("工作流执行失败: " + json.dumps(status, ensure_ascii=False)[:2000])
            if status.get("completed") or entry.get("outputs"):
                return entry
        time.sleep(interval)
    raise SystemExit(f"等待超时 ({timeout}s): {prompt_id}")


def download(base, entry, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    saved = []
    for node_output in (entry.get("outputs") or {}).values():
        for items in node_output.values():
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict) or "filename" not in item:
                    continue
                query = urllib.parse.urlencode({
                    "filename": item["filename"],
                    "subfolder": item.get("subfolder", ""),
                    "type": item.get("type", "output"),
                })
                name = item["filename"]
                path = os.path.join(out_dir, name)
                with urllib.request.urlopen(f"{base}/view?{query}", timeout=120) as r:
                    open(path, "wb").write(r.read())
                saved.append(path)
    return saved


def main():
    parser = argparse.ArgumentParser(description="ComfyUI API 客户端")
    parser.add_argument("--check", action="store_true", help="检查连接与设备信息")
    parser.add_argument("--workflow", help="API 格式工作流 JSON")
    parser.add_argument("--set", action="append", default=[], help="覆盖输入: NODE.INPUT=VALUE")
    parser.add_argument("--out", default="comfy_out")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--wait", type=int, default=2)
    args = parser.parse_args()

    if args.check:
        check()
        return
    if not args.workflow:
        parser.error("需要 --workflow，或使用 --check")

    workflow = json.load(open(args.workflow, encoding="utf-8"))
    workflow = apply_overrides(workflow, args.set)
    base, prompt_id = submit(workflow)
    print("prompt_id:", prompt_id)
    entry = wait(base, prompt_id, timeout=args.timeout, interval=args.wait)
    saved = download(base, entry, args.out)
    if not saved:
        print("完成，但没有找到可下载的文件；查看 history:")
        print(json.dumps(entry, ensure_ascii=False)[:2000])
        sys.exit(1)
    for path in saved:
        print("saved:", path)


if __name__ == "__main__":
    main()
