# trip.json 字段说明

模板 `assets/trip-template.json` 自带南京样例，按同结构替换。

## 顶层字段

| 字段 | 说明 |
|---|---|
| out_name | 输出文件名前缀 |
| art_dir | 插图目录，相对 trip.json 或绝对路径 |
| colors | `d1` `d2` `d3` 三日主色，十六进制 |
| stops | 景点卡片数组 |
| map_nodes / map_routes | 地图节点与路线 |
| transport | 跨城交通与短驳，可空 |
| transit | 公共交通指引，可空 |
| packing | 行前清单，可省略 |
| weather / weather_backups | 天气与备选方案，可省略 |
| ranking | TOP10 内部评选口径，可省略；空则面板隐藏 |
| niche_spots | 小众彩蛋，最多 2 条，可省略；空则面板隐藏 |
| hotels | 住宿推荐，1 至 2 条，可省略；空则面板隐藏 |
| timeline_days | 基础时间轴 |
| style_days / style_routes | 两风格微调 |
| sources | 信息来源 |
| text | 文案替换表 |

## stops

单条字段：`day`、`color`、`time`、`span`、`title`、`img`、`ph`、`sub`、`info`、`icons`、`etiquette`、`allergy`、`tag`。

- `img` 为插图文件名（不含扩展名），对应 `art_dir/文件名.png`，留空用占位图。
- `ph` 为占位图类型，取 `car` `rail` `flight` `metro` `taxi` `bus` `walk` `ferry` `coach` `charter` `bike`，其他值画路牌。
- `info` 为二元组数组，固定四项最整齐（路线、开放时间、停车、费用），超过四项卡片变高；中度压缩每项 1 至 2 行。
- `icons` 可选，手绘图标加短值带，2 至 4 组，写法 `"图标名:短值"` 或 `{"icon":"图标名","value":"短值"}`，完整图标表见 `visual-compression.md`。
- `etiquette` 可选，红色纪念馆与沉重历史伤痛地点的当日衣着与红线提醒，单独以素色礼仪框呈现，其他地点留空。
- `allergy` 写特殊人群动线，无特殊人群写普通注意事项。`tag` 建议两到四字。

## map_nodes

`[编号, x, y, 名称, 颜色]`。画布宽 1240，地图区高 700，x 建议 80 至 1150，y 建议 40 至 640，编号从 1 连续。右下角固定罗盘，仅示意方位、不可作导航图，避开 x 大于 1000 且 y 大于 500 区域。

## map_routes

`[起点, 终点, 颜色, 里程说明, 标签比例, 垂直偏移, 交通方式]`。前六项必填，第七项可选、省略按自驾。方式取值同 `ph`，用不同虚线线型，`flight` 走弧线。标签比例 0 到 1，偏移单位像素，调标签优先改第五、六项。

## timeline_days

`[日序号, 颜色, 日期标题, 时段数组]`。时段为 `[开始小时, 结束小时, 主标题, 副标题, 交通方式]`，第五项可选，小时可用小数（13.5 为 13:30）。箭头按交通方式着色显图标，底部汇总本日方式。横轴 8 至 20，超出裁切，每天 4 至 6 段。窄块自动缩字号、必要时隐藏副标题。

## transport

单条：`mode`、`from`、`to`、`depart`、`arrive`、`duration`、`detail`，均为字符串。`mode` 取值同 `ph`。两列排版，自动计算高度并分页。无跨城或短驳传空数组，面板不显示。短驳段（地铁换乘、网约车到景区、景区步行）建议单独列条。

## transit

按路线的公共交通指引，每条：`mode`、`day`（如 `D1`）、`from`、`to`、`line`（线路徽章）、`duration`、`fare`、`transfer`（换乘）、`detail`。均字符串，`mode` 取值同 `ph`。两列排版分页，空数组不显示。线路、票价须给来源写入 `sources`，以官方 App 或现场公示为准。

## packing

行前清单，两列分组表格，每行含勾选框、种类、数量格，表头「物品种类 / 数量」，副标题「勾选已备 · 自填数量」。结构 `{"groups":[{"title":"组名","items":[...]}],"special":[{"tag":"事项","detail":"说明"}]}`。

- `groups` 每组 `title` 加最多 3 条 `items`，超过不渲染。
- `items` 可为字符串（数量格留空手写）或 `{"name":"物品","qty":"建议数量"}`（预填可覆盖），同组可混用。
- `special` 用于特殊人群或事项（婴幼儿、老人、过敏、孕期、票务时限），`tag` 红色标签，`detail` 自动换行。整宽置底。
- 省略不显示。用药剂量、过敏与婴幼儿用品须提示按实际情况调整。

## weather

结构含 `destination`、`days`（`date`、`cond`、`low`、`high`、`wind`、`feels`）、`summary`、`clothing`（`[标签, 建议]`）、`packing`、`source`。留空面板隐藏。

- `date` 用 `M.D`，最多 7 天。`low`、`high` 用数字不加 ℃。
- `summary`、`packing`、`source` 可省略，对应行隐藏。
- 超出预报窗口时在 `source` 写明示例数据，临近再更新。

## weather_backups

单条：`trigger`（阈值）、`affected`（受影响项目）、`plan`（替代项目与顺序）、`reason`（为何稳妥）、`cost`（费用）。建议 2 至 4 条，覆盖降雨、降雪、低温大风，须落到具体地点。规则见 `weather-playbook.md`。

## ranking

TOP10 内部评选口径，可选。`audience` 人群画像、`time_profile` 出行时间口径、`criteria` 八维口径、`assumption` 推断假设、`hard_gates` 最多 3 条硬门槛、`fit_matrix` 最多 6 项人群适应度（每项 `{"icon","label","value"}` 或 `"图标:标签:短值"`）、`excluded` 最多 3 条反推荐、`img` 可选右侧小图。省略或全空时面板隐藏。评选方法见 `spot-selection.md`。

## niche_spots

小众彩蛋，最多 2 条，可选。单条 `title`、`sub`、`img`、`ph`、`tag`、`color`、`icons`、`time_window`。省略或空数组时面板隐藏。

## hotels

住宿推荐，1 至 2 条，可选。单条 `name`、`area`（金融区 / 工业区 / 居民区 / 科创区 / 文旅区 / 郊县 / 其他）、`district`、`tag`、`booked`（布尔）、`price`、`img`、`ph`、`color`、`reason`、`icons`（最多 4 组）、`distances`（最多 3 条，如「阅江楼 约1.2km / 5分钟自驾」）、`nearby`、`transport`、`basic`、`pending`（未预订时的下单前核验项）。省略或空数组时面板隐藏。区域判定与距离口径见 `stay-selection.md`。

## sources

`[编号, 站点名, 链接, 要点]`，编号形如 `[1]`。建议 10 至 18 条，两列排版。平台报价、停车费、游客反馈须给可核验来源。

## text 替换表

键为样例原文，值为新文案，渲染器复制脚本时精确替换，键须与原文完全一致。常用键含封面标题副标题、出行人、日期章、时间轴标题、地名、图例、清单标题、必办与复核条目、信源标题、免责声明、页脚。替换文本避免英文引号与反斜杠，用中文引号。可用 `scan_text.py` 提取固定文案。

## 插图建议

PNG，正方形或 4 比 3，短边不小于 1024。插图不含文字，中文由 SVG 文本承担。风格 A 提亮、风格 B 降饱和偏冷，原图用中性手绘最稳妥。缺图退回占位图。
