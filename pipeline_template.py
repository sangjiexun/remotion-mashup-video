#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频理解 + 混剪数据生成流水线（模板，可独立使用）

子命令：
  understand <video> [--frames N] [--json]   # VLM 识别理解（aiping Qwen3-VL，OpenAI 兼容）
  gen-data    <keypoints.json>                # keypoints → Remotion data.ts 片段

凭证：一律走环境变量，绝不写入文件：
  AIPING_API_KEY    必填（aiping 平台密钥）
  AIPING_BASE_URL   可选，默认 https://www.aiping.cn/api/v1
  AIPING_VL_MODEL   可选，默认 Qwen3-VL-30B-A3B-Instruct
  FFMPEG_BIN        可选，默认指向 ffmpeg-static 二进制

用法示例：
  AIPING_API_KEY=xxx python pipeline_template.py understand demo.mp4 --json
  python pipeline_template.py gen-data demo.mp4.keypoints.json
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys

BASE_URL = os.environ.get("AIPING_BASE_URL", "https://www.aiping.cn/api/v1")
API_KEY = os.environ.get("AIPING_API_KEY", "")
VL_MODEL = os.environ.get("AIPING_VL_MODEL", "Qwen3-VL-30B-A3B-Instruct")
FFMPEG_BIN = os.environ.get(
    "FFMPEG_BIN",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "remotion-videos",
                 "node_modules", "ffmpeg-static", "ffmpeg.exe"),
)
FPS = 30

PROVIDER_EXTRA = {
    "provider": {
        "only": [], "order": [], "sort": None,
        "input_price_range": [], "output_price_range": [],
        "input_length_range": [], "output_length_range": [],
        "throughput_range": [], "latency_range": [],
    }
}


def get_duration(video):
    out = subprocess.run([FFMPEG_BIN, "-i", video, "-f", "null", "-"],
                         stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out.stderr)
    if not m:
        return None
    h, mi, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mi * 60 + s


def sample_frames(video, n, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    dur = get_duration(video) or 30.0
    fps = max(0.05, n / dur)
    pat = os.path.join(out_dir, "frame_%03d.jpg")
    subprocess.run([FFMPEG_BIN, "-y", "-i", video, "-vf", f"fps={fps:.4f}", pat],
                   check=True, stderr=subprocess.DEVNULL)
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir)
                  if f.endswith(".jpg"))[:n]


def call_vlm(images, prompt):
    if not API_KEY:
        raise RuntimeError("缺少 AIPING_API_KEY 环境变量")
    from openai import OpenAI
    client = OpenAI(base_url=BASE_URL, api_key=API_KEY)
    content = [{"type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{_b64(p)}"}}
               for p in images]
    content.append({"type": "text", "text": prompt})
    resp = client.chat.completions.create(
        model=VL_MODEL, stream=True, extra_body=PROVIDER_EXTRA,
        messages=[{"role": "user", "content": content}])
    reason, text = [], []
    for chunk in resp:
        if not getattr(chunk, "choices", None):
            continue
        d = chunk.choices[0].delta
        rc = getattr(d, "reasoning_content", None)
        if rc:
            reason.append(rc)
        ct = getattr(d, "content", None)
        if ct:
            text.append(ct)
    return "".join(reason), "".join(text)


def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def cmd_understand(args):
    prompt = (args.prompt or
              "你是一个视频理解助手。基于抽帧：(1) 一句话概括主题；(2) 列出 3-5 个重点"
              "及其时间点(秒)；(3) 英文文字给中文翻译建议。用中文结构化输出。" +
              ('\n请只输出 JSON：{"summary":"...","keypoints":[{"t":秒,"keyword":"...","note":"..."}]}'
               if args.json else ""))
    frames = sample_frames(args.video, args.frames, args.video + ".frames")
    _, text = call_vlm(frames, prompt)
    out = args.video + (".keypoints.json" if args.json else ".understanding.md")
    with open(out, "w", encoding="utf-8") as f:
        if args.json:
            json.dump({"result": text}, f, ensure_ascii=False, indent=2)
        else:
            f.write("# 视频理解\n\n" + text + "\n")
    print(f"[OK] {out}")


def cmd_gen_data(args):
    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "result" in data:
        try:
            data = json.loads(data["result"])
        except Exception:
            data = data["result"] if isinstance(data["result"], list) else []
    if isinstance(data, dict):
        data = data.get("keypoints", [])
    captions, kws = [], []
    for kp in data:
        t = kp.get("t") or kp.get("time") or 0
        kw = (kp.get("keyword") or "").strip()
        note = (kp.get("note") or "").strip()
        if kw:
            kws.append(kw)
        captions.append({"text": note or kw, "translation": kw,
                         "start": max(0, int((t - 1) * FPS)), "end": int((t + 2) * FPS)})
    clip = {"id": args.clip_id, "src": None, "placeholderColor": args.placeholder,
            "durationInFrames": max((c["end"] for c in captions), default=0) + 30,
            "captions": captions}

    def esc(s):
        return s.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")

    lines = ["  {", f'    id: "{esc(clip["id"])}",',
             '    src: null, // TODO: staticFile("assets/xxx.mp4")',
             f'    placeholderColor: "{esc(clip["placeholderColor"])}",',
             f"    durationInFrames: {clip['durationInFrames']},", "    captions: ["]
    for c in captions:
        lines += ["      {", f'        text: "{esc(c["text"])}",',
                  f'        translation: "{esc(c["translation"])}",',
                  f"        start: {c['start']},", f"        end: {c['end']},", "      },"]
    lines += ["    ],", "  },"]
    focus = ("export const focusConfigLandscape: FocusConfig = {\n"
             f"  keywords: [{', '.join('\"' + esc(k) + '\"' for k in kws)}],\n"
             '  label: "重点",\n};')
    out = args.input.rsplit(".", 1)[0] + ".ts" if not args.out else args.out
    with open(out, "w", encoding="utf-8") as f:
        f.write("// 由 pipeline_template.py gen-data 生成\n\n" + "\n".join(lines) + "\n\n" + focus + "\n")
    print(f"[OK] {out}")


def main():
    p = argparse.ArgumentParser(description="视频理解 + Remotion 数据生成流水线")
    sub = p.add_subparsers(dest="cmd")
    u = sub.add_parser("understand")
    u.add_argument("video")
    u.add_argument("--frames", type=int, default=4)
    u.add_argument("--json", action="store_true")
    u.add_argument("--prompt", default="")
    u.set_defaults(func=cmd_understand)
    g = sub.add_parser("gen-data")
    g.add_argument("input")
    g.add_argument("--clip-id", default="Clip-VLM")
    g.add_argument("--placeholder", default="linear-gradient(135deg,#0f2027,#2c5364)")
    g.add_argument("--out", default="")
    g.set_defaults(func=cmd_gen_data)
    a = p.parse_args()
    if not getattr(a, "func", None):
        p.print_help()
        sys.exit(1)
    a.func(a)


if __name__ == "__main__":
    main()
