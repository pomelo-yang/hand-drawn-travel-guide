---
name: hand-drawn-travel-guide
slug: hand-drawn-travel-guide
displayName: 手绘风长图旅行攻略
description: 生成手绘风竖版长图旅行攻略与可打印 A4 PDF，同时产出复古手账版和夜行霓虹版两种风格。支持自驾、高铁、飞机及地铁、出租、公交、步行等落地短驳，并加入目的地天气、穿衣建议与坏天气备选方案。适用于用户提出做攻略图、旅行攻略图、手绘攻略、路线图、行程时间轴图，或要求把行程做成可打印长图时。输出固定为长图 SVG 与 PNG 加同版 PDF。
summary: 一份行程数据生成复古手账版与夜行霓虹版两种手绘竖版长图攻略，附天气与备选方案及可打印 A4 PDF。
agent_created: true
version: 1.0.2
author: WorkBuddy 用户
license: MIT
iconUrl: https://skillhub-1388575217.cos.accelerate.myqcloud.com/skill-icons/uploads/867997/e736506518b34cef91024d6c13e4c5ef.png
---

# 手绘风长图旅行攻略

## 用途

把一份行程数据渲染为两种视觉风格的手绘竖版长图和 A4 打印 PDF。渲染器已固化版式、字体、路线地图、时间轴与图文卡片，只需准备行程数据和文案替换表。

最终交付必须成对出现。

| 风格 | 视觉特征 | 适用场景 |
|---|---|---|
| 复古手账版 | 牛皮纸、网格、纸纹、胶带、橡皮章、拍立得、荧光标题 | 打印、纸质翻阅 |
| 夜行霓虹版 | 深墨底、点阵、霓虹光晕、冷色速写、发光节点与发光地图 | 手机查看、投屏 |

固定结构为封面、按行程天数展开的横向时间轴、交通衔接面板、天气与穿着面板、路线手绘地图、景点卡片、出发前确认清单、信息来源。天气面板包含逐日预报、穿衣推导、携带清单和坏天气备选。景点卡片采用景点插画加文字的形式，文字覆盖路线、开放时间、停车、门票和特殊人群动线。

## 何时使用

出现以下任一情形即启用。

- 用户要求做旅行攻略图、手绘攻略、路线图、行程时间轴图。
- 用户要求把已有行程做成图，或要求图加文的可打印攻略。
- 用户明确说按之前的攻略风格继续做。
- 用户行程包含高铁、飞机或落地后的地铁、出租、公交、步行短驳。
- 用户要求查看目的地天气、温度、穿衣建议或坏天气备选方案。
- 用户要求两种风格、长图、A4 打印版。

不适用场景为纯文字行程清单、单一景点介绍、需要真实导航的地图。

## 核心约束

1. 所有中文必须是真实 SVG 文本节点，AI 插图本身不带文字。插图缺失时渲染器自动回退到手绘占位图。
2. 地图为非等比示意图，只表达点位、先后和里程，图上保留不可作导航图的提示。
3. 时间轴用单向箭头推进，禁止放射状脑图。
4. 至少交付两种风格，禁止只出一张图充当最终稿。
5. 票价、开放时间、停车费、过路费必须标注来源，来源清单写入信息来源区。
6. 文案替换只改 trip.json 的 text 表，禁止直接改渲染脚本的业务逻辑。
7. 交通段用独立图标和线型区分，跨城段与短驳段在交通衔接面板逐条列明。
8. 天气数据必须有可核验来源。穿衣与备选方案由大模型依据温度、体感、降水、风力和行程内容推导，结论写入 trip.json。

## 使用流程

### 1. 准备行程数据

复制 `assets/trip-template.json` 到工作目录并改名为 `trip.json`。模板自带一份完整样例，按实际行程替换字段。字段定义见 `references/data-schema.md`。

- `stops` 景点卡片，建议 8 至 12 条。
- `map_nodes` 与 `map_routes` 路线示意，节点建议不超过 12 个。
- `transport` 跨城交通与落地短驳清单，可留空。
- `timeline_days` 标准版时间轴，`style_days` 与 `style_routes` 为两风格微调版。时段可向后再加一项交通方式。
- `sources` 信息来源，逐条给出站点名、链接和要点。
- `art_dir` 手绘插图目录，文件名与 `stops[].img` 一致。插图不存在时用占位图。
- `text` 固定文案替换表，键为样例原文，值改为新行程文案。

text 表采用原文到新文的映射。渲染器先把映射应用到脚本副本再生成图，因此被自动换行的长句也能替换。替换文本避免英文引号和反斜杠。

### 2. 补充天气与备选方案

- 出行日期在 16 天以内时运行 `python <skill>/scripts/fetch_weather.py --city <目的地> --start <YYYY-MM-DD> --days <天数> --out <工作目录>/weather.json`。工具返回逐日天气与来源。
- 出行日期超出预报窗口时，写入示例天气并在 `weather.source` 标明示例数据，临近出行再更新。
- 参考 `references/weather-playbook.md`，由大模型按温度、体感、降水概率、风力、紫外线以及老人儿童等人群情况推导 `weather.clothing`、`weather.packing` 与 `weather_backups`。
- `weather_backups` 每条必须含 `trigger`、`affected`、`plan`、`reason`、`cost`。备选方案要落到具体地点或顺序，禁止只写视情况调整。
- 天气来源写入 `sources`，文案使用预计或可能，避免把预报写成确定事实。
- `weather` 或 `weather_backups` 为空时，天气面板自动隐藏。

### 3. 渲染两风格长图与打印页

```bash
python <skill>/scripts/render.py --config <绝对工作目录>/trip.json --work <绝对工作目录>
```

工作目录会生成 `trip_data.py`、两份渲染脚本副本、三份长图 SVG、若干分页 SVG，以及 `print_a.html` 和 `print_b.html`。

### 4. 导出 PNG 与 PDF

```bash
python <skill>/scripts/export.py --mode png --src "<工作目录>/<名称>-复古手账版-长图.svg" --dst "<工作目录>/<名称>-复古手账版-长图.png"
python <skill>/scripts/export.py --mode pdf --src "<工作目录>/print_a.html" --dst "<工作目录>/<名称>-复古手账版.pdf"
python <skill>/scripts/export.py --mode png --src "<工作目录>/<名称>-夜行霓虹版-长图.svg" --dst "<工作目录>/<名称>-夜行霓虹版-长图.png"
python <skill>/scripts/export.py --mode pdf --src "<工作目录>/print_b.html" --dst "<工作目录>/<名称>-夜行霓虹版.pdf"
```

导出使用本机 Edge 无头模式，每次自动启用全新用户配置目录。找不到 Edge 时用 `--edge` 指定可执行文件路径。PDF 使用 A4 无页眉页脚。

### 5. 校验与交付

- 用 PIL 检查 PNG 尺寸，宽度应为 1240，高度与长图 SVG 高度一致。
- 用 PyMuPDF 检查 PDF 页数、首页文本和渲染图。
- 用 `scan_text.py` 列出全部中文文本节点，核对错字和替换遗漏的旧地名。
- 调用 present_files 展示两份 PNG 和两份 PDF，优先展示复古手账版。

```bash
python <skill>/scripts/scan_text.py --work <绝对工作目录>
```

## 已知问题与处理

详见 `references/rendering-notes.md`。重点包括地图标签碰撞、时间轴窄块文字溢出、PDF 体积膨胀、短线滤镜消失和 Edge 缓存占用。

## 资源

- `scripts/render.py` 统一渲染入口
- `scripts/make_data.py` JSON 转渲染数据
- `scripts/core.py` 基础版渲染器
- `scripts/styles.py` 两风格渲染器
- `scripts/export.py` PNG 与 PDF 导出
- `scripts/scan_text.py` 中文文案核对
- `scripts/fetch_weather.py` 逐日天气查询
- `assets/trip-template.json` 完整样例数据
- `references/data-schema.md` 字段说明
- `references/weather-playbook.md` 穿衣与备选方案推导规则
- `references/rendering-notes.md` 渲染经验与验证命令
