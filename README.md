# Remotion 混剪/讲解视频生成 Skill 包

把「素材嗅探下载（YouTube）→ VLM 视频理解 → 零碎视频渐变转场混剪 + 关键词聚焦标记 + 双语字幕 + 30 秒讲解视频」的完整代码驱动工作流，整理成可复用的 Skill。

## 内容

- `skills/remotion-mashup-video/SKILL.md` — 主工作流（环境、组件模板、数据驱动、yt-dlp 嗅探下载 403 破解、VLM 闭环、修坑记录）
- `skills/remotion-mashup-video/scripts/extract_frames.py` — ffmpeg 均匀抽帧（VLM 理解用，无需 ffprobe）
- `skills/remotion-mashup-video/scripts/gen_clip_ts.py` — VLM keypoints → Remotion data.ts 片段生成器
- `pipeline_template.py` — 独立模板：`download`（yt-dlp 嗅探下载）/ `understand`（VLM 理解）/ `gen-data`（生成数据）

## 快速开始

```bash
# 1) 工程
cd remotion-videos
export npm_config_cache="$PWD/.npm-cache"
npm install --legacy-peer-deps --no-audit --no-fund
npm install lucide-react --legacy-peer-deps --no-audit --no-fund

# 2) 渲染
./node_modules/.bin/remotion render explain-30s out/explain-30s.mp4 --concurrency=2
```

## 素材嗅探下载（YouTube，403 破解）

```bash
pip install yt-dlp
python pipeline_template.py download "https://www.youtube.com/watch?v=xxx" \
  --cc-licensed   # 或 --i-own-this（合规守卫，二选一必填）

# 等效手写命令（核心是 tv_android player_client 破解 403）
python -m yt_dlp --extractor-args "youtube:player_client=tv_android" -4 \
  -f "bv*[height<=1080]+ba/b[height<=1080]" --merge-output-format mp4 \
  -o "work/yt_downloads/%(id)s.%(ext)s" "URL"
```

403 排障顺序：直连 403 → chrome cookies → edge cookies → web_safari → **tv_android**（本机实测有效）。

## 可复用模板工程（代码）

完整可运行工程在 `../remotion-videos/`（组件模板见 SKILL.md 结构），核心文件：

- `src/compositions/mashup/` — 混剪：fade 渐变转场 + 关键词聚焦 + 双语字幕（含 `llmClips` 30 秒真实视频混剪模板）
- `src/compositions/explain/` — 30 秒讲解：场景制 + lucide 图标
- `src/Root.tsx` — composition 注册（竖屏 9:16 / 横屏 16:9 / VLM 版 / 30s 讲解 / 30s LLM 混剪）
- `pipeline/` — Python 视频理解（aiping Qwen3-VL）+ keypoints→data 生成器

## 许可证

MIT License（详见仓库根 LICENSE）。代码模板与工作流文档均开源。
