#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 VLM 视频理解的 keypoints 转成 Remotion data.ts 片段（可粘贴即用）。
用法: python gen_clip_ts.py <keypoints.json> [--clip-id X] [--out file.ts]
输入形态（兼容）:
  1) {"keypoints":[{"t":秒,"keyword":"...","note":"..."}, ...]}
  2) [{"t":秒,"keyword":"...","note":"..."}, ...]
输出: clip 对象 TS 代码 + focusConfigLandscape TS 代码
"""
import argparse
import json
import os
import re

FPS = 30


def _strip_fence(s):
    """VLM 常把 JSON 包在 ```json 围栏里，剥离后 json.loads 才能解析。"""
    s = s.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    return s.strip()


def _load_keypoints(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "result" in data:
        raw = data["result"]
        if isinstance(raw, str):
            try:
                data = json.loads(_strip_fence(raw))
            except Exception:
                data = []
        elif isinstance(raw, list):
            data = raw
        else:
            data = []
    return data


def build(data, clip_id, placeholder):
    if isinstance(data, dict):
        data = data.get("keypoints", data)
    captions, keywords = [], []
    for kp in data:
        t = kp.get("t") or kp.get("time") or 0
        kw = (kp.get("keyword") or "").strip()
        note = (kp.get("note") or "").strip()
        if kw:
            keywords.append(kw)
        captions.append({
            "text": note or kw or "(no text)",
            "translation": kw,
            "start": max(0, int((t - 1) * FPS)),
            "end": int((t + 2) * FPS),
        })
    if not captions:
        captions.append({"text": "(empty)", "translation": "", "start": 0, "end": 60})
    clip = {
        "id": clip_id,
        "src": None,
        "placeholderColor": placeholder,
        "durationInFrames": max(c["end"] for c in captions) + 30,
        "captions": captions,
    }
    return clip, keywords


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--clip-id", default="Clip-VLM")
    p.add_argument("--placeholder", default="linear-gradient(135deg,#0f2027,#2c5364)")
    p.add_argument("--out", default="remotion_clips.ts")
    a = p.parse_args()

    with open(a.input, encoding="utf-8") as f:
        data = _load_keypoints(a.input)

    clip, kws = build(data, a.clip_id, a.placeholder)

    def esc(s):
        return s.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")

    lines = ["  {", f'    id: "{esc(clip["id"])}",',
             '    src: null, // TODO: staticFile("assets/xxx.mp4")',
             f'    placeholderColor: "{esc(clip["placeholderColor"])}",',
             f"    durationInFrames: {clip['durationInFrames']},", "    captions: ["]
    for c in clip["captions"]:
        lines += ["      {", f'        text: "{esc(c["text"])}",',
                  f'        translation: "{esc(c["translation"])}",',
                  f"        start: {c['start']},", f"        end: {c['end']},", "      },"]
    lines += ["    ],", "  },"]
    clip_ts = "\n".join(lines)
    focus_ts = ("export const focusConfigLandscape: FocusConfig = {\n"
                f"  keywords: [{', '.join('\"' + esc(k) + '\"' for k in kws)}],\n"
                '  label: "重点",\n};')

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("// 由 gen_clip_ts.py 自动生成\n\n" + clip_ts + "\n\n" + focus_ts + "\n")
    print(f"[OK] {a.out}")


if __name__ == "__main__":
    main()
