#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用 ffmpeg-static 对视频均匀抽帧（用于 VLM 视频理解），无需 ffprobe。
用法: python extract_frames.py <video> <n_frames> <out_dir>
依赖: 环境变量 FFMPEG_BIN（默认指向项目 ffmpeg-static 二进制）
"""
import os
import re
import subprocess
import sys

FFMPEG_BIN = os.environ.get(
    "FFMPEG_BIN",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                 "remotion-videos", "node_modules", "ffmpeg-static", "ffmpeg.exe"),
)


def get_duration(video):
    out = subprocess.run(
        [FFMPEG_BIN, "-i", video, "-f", "null", "-"],
        stderr=subprocess.PIPE, text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out.stderr)
    if not m:
        return None
    h, mi, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mi * 60 + s


def extract_frames(video, n, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    dur = get_duration(video) or 30.0
    fps = max(0.05, n / dur)
    pat = os.path.join(out_dir, "frame_%03d.jpg")
    subprocess.run(
        [FFMPEG_BIN, "-y", "-i", video, "-vf", f"fps={fps:.4f}", pat],
        check=True, stderr=subprocess.DEVNULL,
    )
    files = sorted(f for f in os.listdir(out_dir) if f.endswith(".jpg"))
    return [os.path.join(out_dir, f) for f in files[:n]]


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("用法: extract_frames.py <video> <n_frames> <out_dir>")
        sys.exit(1)
    for f in extract_frames(sys.argv[1], int(sys.argv[2]), sys.argv[3]):
        print(f)
