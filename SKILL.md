---
name: hand-drawn-travel-guide
slug: hand-drawn-travel-guide
displayName: 手绘风长图旅行攻略
description: 生成手绘风竖版长图旅行攻略与可打印 A4 PDF，提供复古手账版和夜行霓虹版，可按需只出一套以省积分。支持自驾、高铁、飞机及地铁、出租、公交、步行短驳，路线图标注东南西北，附公交指引与可勾选自填数量的行前清单，加入天气、穿衣与坏天气备选。用户提出做攻略图、手绘攻略、路线图、时间轴图，或要行程做成可打印长图时使用。输出 SVG、PNG 加同版 PDF。
summary: 一份行程数据生成手绘竖版长图攻略，支持单套或双套，含罗盘、公共交通指引、行前清单、天气备选与可打印 A4 PDF。
agent_created: true
version: 1.0.9
author: WorkBuddy 用户
license: MIT
iconUrl: https://skillhub-1388575217.cos.accelerate.myqcloud.com/skill-icons/uploads/867997/e736506518b34cef91024d6c13e4c5ef.png
---

# 手绘风长图旅行攻略

把行程数据渲染为手绘竖版长图和 A4 打印 PDF。版式、路线地图、时间轴与卡片已固化在渲染器，只需准备数据和替换表。

| 风格 | 视觉特征 | 适用 |
|---|---|---|
| 复古手账版 | 牛皮纸、网格、纸纹、胶带、橡皮章、拍立得 | 打印翻阅 |
| 夜行霓虹版 | 深墨底、点阵、霓虹光晕、冷色速写 | 手机投屏 |

交付套数由用户决定，一套或两套。单套只做选定风格，跳过另一套的插图、渲染、导出与校验，省约一半步骤。

固定结构为封面、按天时间轴、交通衔接、公交指引、行前清单、天气穿着、路线地图、景点卡片、确认清单、信源。地图右下角固定东南西北罗盘，仅示意方位、不可作导航图。清单按类分组，对婴幼儿、老人、过敏、孕期、票务时限设红色标注，每行含勾选框、种类、数量格。

## 何时使用

- 做旅行攻略图、手绘攻略、路线图、时间轴图，或把行程做成图文可打印攻略。
- 用户说按之前攻略风格继续做，或明确只要其中一套。
- 行程含高铁、飞机或落地地铁、出租、公交、步行短驳。
- 查目的地天气、穿衣或坏天气备选，或要手绘长图、A4 打印版。

不适用于纯文字行程清单、单一景点介绍、需要真实导航的地图。

## 核心约束

1. 中文必须为真 SVG 文本节点，AI 插图不带文字，缺图时渲染器回退手绘占位图。
2. 地图为非等比示意，保留不可作导航图提示。
3. 时间轴用单向箭头推进，禁止放射状脑图。
4. 交付套数先过风格决策门，默认单套，未在确认情况下禁止默认生成两套。
5. 票价、开放时间、停车费、过路费须标来源，写入信源区。
6. 文案替换只改 trip.json 的 text 表，禁止改渲染脚本业务逻辑。
7. 交通段用独立图标和线型区分，跨城段与短驳段在衔接面板逐条列明。
8. 天气数据须可核验，穿衣与备选依温度、体感、降水、风力和行程推导，写入 trip.json。
9. 公共交通指引按实际行程逐段给出，线路、换乘、票价须查官方或头部来源写入 sources。填不出真实线路时留空，禁止编造。
10. 清单覆盖特殊人群与事项，用药只写须遵医嘱。每行含勾选框、种类、数量格，数量格默认留空手写，可用 qty 预填。
11. 交付前全盘自审，检查罗盘、面板、文字完整与越界，确认后交用户审核。

## 使用流程

### 0. 风格决策门（必做，最先执行）

在准备数据前确定套数与风格。

- 已指定风格则直接采用，不再询问。
- 未指定时用 AskUserQuestion 三选一：复古手账版（首位标推荐）、夜行霓虹版、两套都要。弹窗写明单套更快省积分，两套适合打印加手机双用。
- 记为 `style` 值：复古手账版 `journal`、夜行霓虹版 `neon`、两套 `both`。后续只围绕该值执行。

此门放最前面，单套模式下只做选定风格。

### 1. 准备行程数据

复制 `assets/trip-template.json` 到工作目录改名 `trip.json` 并替换。字段见 `references/data-schema.md`。

- `stops` 景点卡片，建议 8 至 12 条。
- `map_nodes` 与 `map_routes` 路线示意，节点建议不超过 12 个。
- `transport` 跨城交通与短驳，`transit` 公交指引，可留空。
- `timeline_days` 标准时间轴，`style_days` 与 `style_routes` 为两风格微调版。
- `packing` 行前清单，`weather` 天气，`weather_backups` 备选。
- `sources` 信息来源，逐条给站点名、链接、要点。
- `art_dir` 插图目录，文件名与 `stops[].img` 一致，缺图占位。
- `text` 固定文案替换表，键为样例原文，值为新文案。

text 表为原文到新文映射，渲染器先应用到脚本副本再生成图，长句换行也能替换。替换文本避免英文引号与反斜杠。

### 2. 补充天气与备选方案

- 出行 16 天内运行 `python <skill>/scripts/fetch_weather.py --city <目的地> --start <YYYY-MM-DD> --days <天数> --out <工作目录>/weather.json` 取预报。
- 超出窗口写示例天气，在 `weather.source` 标明，临近更新。
- 参考 `weather-playbook.md`，按温度、体感、降水、风力、紫外线及人群推导 `weather.clothing`、`weather.packing`、`weather_backups`。
- `weather_backups` 每条须含 `trigger`、`affected`、`plan`、`reason`、`cost`，落到具体地点或顺序，禁止只写「视情况调整」。
- 天气来源写入 `sources`，用预计或可能，避免写成事实。空 `weather` 或 `weather_backups` 时面板隐藏。

### 3. 渲染选定风格

把 `style` 值传入渲染入口。

```bash
python <skill>/scripts/render.py --config <绝对工作目录>/trip.json --work <绝对工作目录> --style <journal|neon|both>
```

`journal` 出复古手账版 SVG 与 `print_a.html`，`neon` 出霓虹版 SVG 与 `print_b.html`，`both` 两套都出，省略默认 both。工作目录生成 `trip_data.py` 和渲染脚本副本。

### 4. 导出 PNG 与 PDF

只导出选定风格产物，单套两条命令，两套四条。

复古手账版：

```bash
python <skill>/scripts/export.py --mode png --src "<工作目录>/<名称>-复古手账版-长图.svg" --dst "<工作目录>/<名称>-复古手账版-长图.png"
python <skill>/scripts/export.py --mode pdf --src "<工作目录>/print_a.html" --dst "<工作目录>/<名称>-复古手账版.pdf"
```

夜行霓虹版：

```bash
python <skill>/scripts/export.py --mode png --src "<工作目录>/<名称>-夜行霓虹版-长图.svg" --dst "<工作目录>/<名称>-夜行霓虹版-长图.png"
python <skill>/scripts/export.py --mode pdf --src "<工作目录>/print_b.html" --dst "<工作目录>/<名称>-夜行霓虹版.pdf"
```

导出用 Edge 无头模式，每次全新配置目录。找不到 Edge 时用 `--edge` 指定。PDF 为 A4 无页眉页脚。

### 5. 校验与交付

- PIL 检查 PNG 宽 1240、高与 SVG 一致。
- PyMuPDF 检查 PDF 页数、首页文本与渲染图。
- `scan_text.py` 核对中文错字与旧地名。
- present_files 展示 PNG 与 PDF，两套时优先复古版。

```bash
python <skill>/scripts/scan_text.py --work <绝对工作目录>
```

## 资源

- `scripts/`：render 渲染入口、make_data JSON 转数据、core 基础渲染、styles 两风格、export PNG 与 PDF、scan_text 中文核对、fetch_weather 天气查询
- `assets/trip-template.json` 完整样例；`references/`：data-schema 字段、weather-playbook 穿衣备选、rendering-notes 渲染经验
