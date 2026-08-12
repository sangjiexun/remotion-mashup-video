# Remotion 混剪/讲解视频生成 Skill 包

把「零碎视频 → 渐变转场混剪 + 关键词聚焦标记 + 双语字幕 + 30 秒讲解视频 + VLM 自动标重点」的完整代码驱动工作流，整理成可复用的 Skill。

## 内容

- `skills/remotion-mashup-video/SKILL.md` — 主工作流（环境、组件模板、数据驱动、VLM 闭环、修坑记录）
- `skills/remotion-mashup-video/scripts/extract_frames.py` — ffmpeg 均匀抽帧（VLM 理解用，无需 ffprobe）
- `skills/remotion-mashup-video/scripts/gen_clip_ts.py` — VLM keypoints → Remotion data.ts 片段生成器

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

## 可复用模板工程（代码）

完整可运行工程在 `../remotion-videos/`（组件模板见 SKILL.md 结构），核心文件：

- `src/compositions/mashup/` — 混剪：fade 渐变转场 + 关键词聚焦 + 双语字幕
- `src/compositions/explain/` — 30 秒讲解：场景制 + lucide 图标
- `src/Root.tsx` — composition 注册（竖屏 9:16 / 横屏 16:9 / VLM 版 / 30s 讲解）
- `pipeline/` — Python 视频理解（aiping Qwen3-VL）+ keypoints→data 生成器

## 许可证

MIT License（详见仓库根 LICENSE）。代码模板与工作流文档均开源。
