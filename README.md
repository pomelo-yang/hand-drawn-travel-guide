# 手绘风长图旅行攻略 Skill

把行程数据渲染为手绘风格竖版长图和 A4 打印 PDF。当前版本 1.0.8，支持自驾、高铁、飞机及落地短驳，并生成目的地天气、穿衣建议与坏天气备选方案。路线图示东南西北方位，另附公共交通指引与可勾选、可自填数量的行前物品清单。时间轴起始时间以 24 小时制显示。复古手账版适合打印，夜行霓虹版适合手机查看。可按需只出一套以节省积分和时间，也支持两套一起生成。

![复古手账版](assets/preview-journal.jpg)

![夜行霓虹版](assets/preview-neon.jpg)

## 能力

- 固定结构：封面、按行程天数展开的横向时间轴、交通衔接面板、公共交通指引、天气与穿着面板、路线手绘地图、景点卡片、行前物品准备清单、出发前确认清单、信息来源。
- 路线图右下角标东南西北四向罗盘，仅示方位，非导航图。公共交通指引按行程逐段列出线路、换乘、时长与票价，取自官方或头部来源。
- 行前物品清单为可核对表格，每行含勾选框、物品种类、数量填写格；特殊人群与事项用红框单独标注，打印后可手写勾选与数量。
- 风格可选。用户未指定时弹出三选一，可只出复古手账版或夜行霓虹版，也可两套都出。单套节省约一半时间和积分。
- 卡片采用景点插画加文字，覆盖路线、开放时间、停车、门票和特殊人群动线。
- 所有中文为真实 SVG 文本，可选中、可编辑。插图缺失时自动回退手绘占位图。
- 输出长图 SVG、长图 PNG、A4 多页 PDF，可直接打印。
- 交通方式用独立图标与线型区分，跨城段和落地短驳在交通衔接面板逐条列明。
- 地图为非等比示意图，只表达点位、先后和里程。

## 安装方式

### 方式一 对话安装

把下面这句话发给 WorkBuddy，它会自动下载并安装本技能。

```text
请根据 https://raw.githubusercontent.com/pomelo-yang/hand-drawn-travel-guide/main/install.md 安装 hand-drawn-travel-guide 技能
```

### 方式二 手动导入 zip

1. 打开本仓库 Releases 页面，下载 `hand-drawn-travel-guide-skillhub.zip`
2. 在 WorkBuddy 左侧栏进入「专家·技能·连接器」，选中「技能」页签
3. 点击「添加技能」>「上传技能」，选择刚下载的 zip
4. 导入后在新会话中生效

### 方式三 本地克隆

```bash
git clone https://github.com/pomelo-yang/hand-drawn-travel-guide.git ~/.workbuddy/skills/hand-drawn-travel-guide
```

重启 WorkBuddy 后生效。

## 使用方法

复制 `assets/trip-template.json` 为 `trip.json`，替换行程数据和 `text` 文案表。天气在渲染前补齐。完整命令见 `SKILL.md`。

```bash
python scripts/fetch_weather.py --city 哈尔滨 --start 2026-12-21 --days 5 --out weather.json
```

把输出合并进 `trip.json` 的 `weather`，再按 `references/weather-playbook.md` 生成穿衣建议与 `weather_backups`。随后运行渲染与导出。

渲染时用 `--style` 指定套数，取值 journal、neon 或 both，默认 both。

```bash
python scripts/render.py --config <绝对路径>/trip.json --work <绝对路径> --style journal
python scripts/export.py --mode png --src "<工作目录>/<名称>-复古手账版-长图.svg" --dst "<工作目录>/<名称>-复古手账版-长图.png"
python scripts/export.py --mode pdf --src "<工作目录>/print_a.html" --dst "<工作目录>/<名称>-复古手账版.pdf"
```

字段定义见 `references/data-schema.md`，避坑与校验命令见 `references/rendering-notes.md`。

## 依赖

- Python 3.10 及以上
- Pillow
- PyMuPDF（仅校验环节需要）
- 本机 Microsoft Edge（用于导出 PNG 与 PDF）

```bash
pip install pillow pymupdf
```

## 文件结构

```text
SKILL.md                    技能说明与工作流
CHANGELOG.md                版本更新说明
assets/icon.svg             技能图标源文件
assets/icon-512.png         技能图标 512×512 PNG
assets/trip-template.json   完整样例数据
assets/preview-*.jpg        两风格预览图
references/data-schema.md   字段说明
references/weather-playbook.md 穿衣与备选方案推导规则
references/rendering-notes.md 渲染经验
scripts/render.py           统一渲染入口
scripts/fetch_weather.py    逐日天气查询
scripts/make_data.py        JSON 转渲染数据
scripts/core.py             基础版渲染器
scripts/styles.py           两风格渲染器
scripts/export.py           PNG 与 PDF 导出
scripts/scan_text.py        中文文案核对
.github/workflows/publish.yml  自动发布工作流
.github/scripts/skillhub_cli.py 内置发布 CLI（vendored）
```

## 自动发布到 SkillHub

仓库内置 GitHub Actions，推送版本 tag 即自动发布到 SkillHub。

### 一次性配置

1. 登录 SkillHub，进入个人中心 > API keys，创建一枚 Token，以 `skh_` 开头。只显示一次，立即复制。
2. 打开本仓库 Settings > Secrets and variables > Actions > New repository secret。
3. 新建名为 `SKILLHUB_TOKEN` 的 Secret，粘贴上一步的 Token 并保存。

### 触发发布

方式一，推送 tag。

```bash
git tag v1.0.1
git push origin v1.0.1
```

版本号从 tag 自动提取，需符合 `x.y.z` 格式。

方式二，手动触发。进入仓库 Actions 页，选择 Publish to SkillHub，点 Run workflow，填入版本号和变更说明。

### CI 做什么

1. 校验 SKILL.md 必填字段并本地预检。
2. 用 `--version` 覆盖版本号，向 SkillHub 提交发布请求。
3. 发布后轮询技能详情 API，最长 10 分钟，确认新版本上线并输出安全扫描状态。
4. 在 Actions 运行页的 Summary 汇总结果。

### 边界说明

审核由 SkillHub 平台执行，包含内容合规、科恩实验室漏洞扫描、云鼎实验室 AI 安全评估三条流水线。CI 负责提交发布请求和观察结果，不参与判定，也无法让审核通过。

新版本上线前，技能详情页仍显示旧版本。若 10 分钟内未观察到新版本，属于审核排队或人工复核，到 SkillHub 个人中心 > 我的 Skills 查看实时状态。

版本号必须递增。SkillHub 以 `slug` 标识技能，重复版本号会被拒绝。`slug` 发布后不可修改，改动等同于新建技能。

GitHub Actions 托管 runner 位于境外，访问国内 `api.skillhub.cn` 存在偶发网络波动。发布步骤失败时，在 Actions 页点 Re-run jobs 重试即可。同样内容也可通过 SkillHub 网页的更新按钮手动发布。

## 许可

MIT。版权归 WorkBuddy 用户所有。
