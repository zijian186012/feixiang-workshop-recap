# feixiang-workshop-recap

飞象老师线下 AI 工作坊「活动回顾片」制作 skill（Claude Code）。
输入：一场已经办完的工作坊的现场素材（采访、讲师、屏幕、学员、全景、手部、合影）和活动通知；
输出：85–95 秒竖屏纪实短视频（1080×1920，-14 LUFS），用于视频号发布。

经过 6 场工作坊、约 30 个版本的审片沉淀而成（海南儋州、天津河西、山东德州、河北承德、天津滨海、北京昌平）。

## 安装

```bash
git clone https://github.com/zijian186012/feixiang-workshop-recap ~/.claude/skills/feixiang-workshop-recap
```

依赖：ffmpeg（libx264）、Python 3（Pillow、numpy、scipy）、whisper CLI（large-v3-turbo）、MiSans 字体；
按需：demucs、praat-parselmouth、ego-browser（录屏 / Suno）、lark-cli（飞书文档）。

装好后在 Claude Code 里说「这场工作坊的素材到了，做个回顾片」，并给出素材文件夹和活动通知即可。

## 目录

| 路径 | 内容 |
|---|---|
| `SKILL.md` | 入口：片子定位、四个判断标准、红线、发挥空间、流程 |
| `references/craft.md` | 各部分的做法与原因（核心） |
| `references/checklist.md` | 交付前自检清单 |
| `references/packaging.md` | 字幕、人名条、作品面板、字卡、落版规格 |
| `references/workflow-tools.md` | 转写、切点、录屏、Suno、合成、局部重渲、换旁白的操作与坑 |
| `references/reference-samples.md` | 参考片拆解 + 各期审片纪要 |
| `scripts/` | 合成引擎 build_recap.py、包装 pack.py、时间线示例、合影运镜、拉伸检测等 |
| `docs/guide.html` | 给同事的交接指南（浏览器打开） |

示例中的老师姓名、学校已脱敏为「A老师」「某某小学」等；路径需按自己的机器修改。
