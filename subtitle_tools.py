#!/usr/bin/env python3
"""
字幕处理工具 - 优化、阅读速度评估、变速重定时

使用示例:
    python subtitle_tools.py optimize in.srt out.srt
    python subtitle_tools.py cps in.srt
    python subtitle_tools.py retime in.srt out.srt --segments "0-10:0.8,10-20:1.0,20-end:0.8"
"""

import argparse
import re
import sys

MARKER = re.compile(r"^第[一二三四五六七八九十]+招")


def ts_to_ms(ts: str) -> int:
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)


def ms_to_ts(ms: float) -> str:
    ms = max(0, int(round(ms)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def char_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def parse_srt(path: str):
    cues = []
    content = open(path, encoding="utf-8").read().strip()
    for block in re.split(r"\n\s*\n", content):
        lines = [line for line in block.splitlines() if line.strip()]
        if len(lines) < 3:
            continue
        start, end = lines[1].split("-->")
        text = " ".join(line.strip() for line in lines[2:])
        cues.append([ts_to_ms(start.strip()), ts_to_ms(end.strip()), text])
    return cues


def write_srt(path: str, cues):
    with open(path, "w", encoding="utf-8") as f:
        for index, (start, end, text) in enumerate(cues, 1):
            f.write(f"{index}\n{ms_to_ts(start)} --> {ms_to_ts(end)}\n{text}\n\n")


def fit_lines(text: str, max_line: int):
    lines, current = [], ""
    for token in text.split():
        if not current:
            current = token
        elif char_len(current) + char_len(token) <= max_line:
            current += " " + token
        else:
            lines.append(current)
            current = token
    if current:
        lines.append(current)
    return lines


def balanced_two(text: str):
    tokens = text.split()
    best, best_diff = None, float("inf")
    for i in range(1, len(tokens)):
        left, right = " ".join(tokens[:i]), " ".join(tokens[i:])
        diff = abs(char_len(left) - char_len(right))
        if diff < best_diff:
            best, best_diff = (left, right), diff
    return best or (text, "")


def wrap_text(text: str, max_line: int):
    lines = fit_lines(text, max_line)
    if len(lines) > 2:
        return "\n".join(balanced_two(text))
    return "\n".join(lines)


def cmd_optimize(args):
    cues = parse_srt(args.input)
    groups, current = [], None
    for cue in cues:
        if current is None:
            current = cue[:]
            continue
        combined = current[2] + " " + cue[2]
        mergeable = (
            cue[0] - current[1] <= args.max_gap * 1000
            and char_len(combined) <= args.max_chars
            and cue[1] - current[0] <= args.max_dur * 1000
            and not MARKER.match(cue[2].strip())
            and len(fit_lines(combined, args.max_line)) <= 2
        )
        if mergeable:
            current[1], current[2] = cue[1], combined
        else:
            groups.append(current)
            current = cue[:]
    if current:
        groups.append(current)

    for i, group in enumerate(groups):
        if group[1] - group[0] < args.min_dur * 1000:
            cap = groups[i + 1][0] - 50 if i + 1 < len(groups) else group[0] + args.min_dur * 1000
            group[1] = max(group[1], min(group[0] + args.min_dur * 1000, cap))

    out = [[start, end, wrap_text(text, args.max_line)] for start, end, text in groups]
    write_srt(args.output, out)
    print(f"{len(cues)} cues -> {len(out)} cues -> {args.output}")


def cmd_cps(args):
    cues = parse_srt(args.input)
    rows, problems = [], []
    for index, (start, end, text) in enumerate(cues, 1):
        duration = (end - start) / 1000
        chars = char_len(text)
        cps = chars / duration if duration else 0
        flags = []
        if cps > args.max_cps:
            flags.append("CPS高")
        if duration < args.min_dur:
            flags.append("太短")
        if flags:
            problems.append(index)
        rows.append((index, start, end, duration, chars, cps, flags, text))

    print(f"{'#':>2} {'start':>7} {'end':>7} {'dur':>5} {'字':>3} {'字/秒':>5}  flag")
    for index, start, end, duration, chars, cps, flags, text in rows:
        print(f"{index:>2} {start/1000:7.2f} {end/1000:7.2f} {duration:5.2f} {chars:3d} {cps:5.1f}  {' '.join(flags):<10} {text}")

    total_duration = sum(row[3] for row in rows)
    total_chars = sum(row[4] for row in rows)
    avg = total_chars / total_duration if total_duration else 0
    print()
    print(f"总时长 {total_duration:.1f}s, 总字数 {total_chars}, 平均 {avg:.1f} 字/秒")
    if problems:
        print("需处理序号:", ", ".join(str(i) for i in problems))
        sys.exit(1)


def parse_segments(spec: str, end_time_ms: float):
    segments = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        time_range, speed_text = part.rsplit(":", 1)
        start_text, end_text = time_range.split("-", 1)
        start = float(start_text)
        end = end_time_ms / 1000 if end_text.lower() == "end" else float(end_text)
        segments.append((start, end, float(speed_text)))
    segments.sort()
    for left, right in zip(segments, segments[1:]):
        if right[0] + 1e-6 < left[1]:
            raise ValueError("时间段重叠")
    return segments


def cmd_retime(args):
    cues = parse_srt(args.input)
    end_time_ms = max(end for _, end, _ in cues)
    segments = parse_segments(args.segments, end_time_ms)

    offsets = []
    offset = 0.0
    for start, end, speed in segments:
        offsets.append(offset)
        offset += (end - start) / speed

    def remap(ms: float) -> float:
        seconds = ms / 1000
        for (start, end, speed), base in zip(segments, offsets):
            if seconds <= end + 1e-9:
                if seconds < start:
                    return base * 1000
                return (base + (seconds - start) / speed) * 1000
        return offset * 1000

    out = [[remap(start), remap(end), text] for start, end, text in cues]
    write_srt(args.output, out)
    print(f"重定时完成: {len(out)} 条, 新时长约 {offset:.2f}s -> {args.output}")


def main():
    parser = argparse.ArgumentParser(description="字幕处理工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_opt = sub.add_parser("optimize", help="合并碎句、限制行宽、保证最短时长")
    p_opt.add_argument("input")
    p_opt.add_argument("output")
    p_opt.add_argument("--max-chars", type=int, default=30, help="每条最多字数")
    p_opt.add_argument("--max-dur", type=float, default=5.2, help="每条最长秒数")
    p_opt.add_argument("--min-dur", type=float, default=1.8, help="每条第最短秒数")
    p_opt.add_argument("--max-line", type=int, default=16, help="每行最多字数")
    p_opt.add_argument("--max-gap", type=float, default=1.0, help="可合并的最大间隔秒数")
    p_opt.set_defaults(func=cmd_optimize)

    p_cps = sub.add_parser("cps", help="评估阅读速度，超标时返回非零")
    p_cps.add_argument("input")
    p_cps.add_argument("--max-cps", type=float, default=7.5, help="允许的最大字/秒")
    p_cps.add_argument("--min-dur", type=float, default=2.0, help="最短显示秒数")
    p_cps.set_defaults(func=cmd_cps)

    p_ret = sub.add_parser("retime", help="按变速分段重定时字幕")
    p_ret.add_argument("input")
    p_ret.add_argument("output")
    p_ret.add_argument("--segments", required=True, help="例如 0-10:0.8,10-20:1.0,20-end:0.8")
    p_ret.set_defaults(func=cmd_retime)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
