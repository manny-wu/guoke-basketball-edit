![Guoke Basketball Edit](docs/banner.svg)

# 果壳篮球剪辑 · Guoke Basketball Edit

[English](README.en.md) · [免费下载 v1.0.0](https://github.com/manny-wu/guoke-basketball-edit/releases/download/v1.0.0/guoke-basketball-edit-v1.0.0.zip) · [MIT](LICENSE) · [版本记录](CHANGELOG.md)

从一份已复核的进球清单，生成按得分人分组的原声集锦和带半速回放的篮球倒计时。可以作为 Codex Skill 使用，也可以只用 Python 命令行在本机免费运行，无需 API 密钥。

| 输出 | 时间结构 | 声音 |
| --- | --- | --- |
| 全部有效进球 | 进球前 5 秒至后 2 秒，同一来源时间重叠时合并 | 现场原声 |
| 精选倒计时 | 每球 3 秒排名动画、7 秒实战、5 秒半速回放 | 可选中文实战及英文回放录音 |

**能力边界** 篮圈扫描找出运动候选。得分判定、球员分组、精彩程度和名次由人或具备视频理解能力的助手复核。直接运行命令行需提供确认后的清单。工程不含学校标识、个人比赛录像、声音模型或主持人录音。

## 快速开始

从 GitHub 下载源码解压，在项目根目录打开终端。推荐 Python 3.11 至 3.13，已在 Windows 与 Python 3.13 上测试。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/edit.py job.json both
```

运行最后一行前，复制 [job.example.json](job.example.json) 为 job.json，改成自己的文件名和进球时刻。路径相对于清单文件。macOS 和 Linux 使用 .venv/bin/python，需要中英文字体，可将 GUOKE_FONT 环境变量指向本地支持中文的字体文件。图形输出为横屏 1080p、30 fps。默认使用 CPU，设置 GUOKE_QSV=1 可尝试 Intel QSV。

## 有什么素材就用什么

- sources 按顺序列出本地原片。output 指向导出目录。同名成品自动加序号。
- events 中每一项代表一次有效进球。src 从 0 开始，t 为入筐秒数，player 为同场一致的匿名球员编号。重叠窗口按首位得分人归组，原片边缘只取可用时长。
- 给上榜球补 rank、cn、en。名次从 1 连续编号到最多 10，导出从末名开始。三分设 three 为 true，最多两球。focus 为回放中心横纵比例和放大倍数，例如 [0.50, 0.42, 1.15]。建议 1 至 1.35 倍。
- 可选字段均为本地文件路径。opening 用于首段前 3 秒，voice 用于 7 秒实战，replay 用于 5 秒慢放，music 覆盖本球。transition 可替换为已带名次的 30 fps 横版视频，取前 90 帧。无素材时使用自带排名动画和现场音。只用有权使用的影音。
- 命令末尾可改为 all 或 top 单独导出。把整份项目放入 Codex 的 skills 目录下，文件夹名用 guoke-basketball-edit，重新打开会话后可用“果壳十佳球”或 $guoke-basketball-edit。助手服务的使用条件由相应平台决定。

## 辅助找球

```sh
python scripts/scan.py game.mp4 review 0.56 0.19 0.038 0 90
python -m unittest discover -s tests
```

上例检查前 90 秒。三个小数依次是篮圈中心横坐标占画宽的比例、中心纵坐标占画高的比例、篮圈宽度占画宽的比例。最后两个数为起始秒和时长。每个机位和篮筐使用新的输出目录。查看 page 图片及 candidates.json，回到原片核实，避免把篮网晃动、热身或投丢记为得分。移动镜头需要分段重新取点。不要运行来自陌生人的未审查清单。

[参与开发](CONTRIBUTING.md) · [安全与隐私](SECURITY.md) · [依赖说明](NOTICE.md)
