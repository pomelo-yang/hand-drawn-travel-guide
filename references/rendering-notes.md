# 渲染经验与验证

## 画布与导出

- 画布宽 1240，A4 竖版按 150dpi 换算，长图高度由内容决定（南京样例约 7900 至 8400，启用评选后增高约 500）。
- PNG 导出必须传 `--window-size`（脚本已从 SVG viewBox 读取），否则 Edge 只截默认视口得小图。
- PDF 从 `print_a.html` 与 `print_b.html` 打印，A4 无页眉页脚，每次全新配置目录，输出占用时先删旧文件。

## 已修复问题（改渲染器时须保留）

1. 手绘矩形用闭合路径，多段开放路径会让 fill 失效。
2. 绘制类属性与方法不能同名，否则 SVG 出现 `<bound method>`。
3. 地图标签加矩形碰撞检测（含节点圆点），迭代到零重叠。
4. 时间轴窄块按块宽自适应字号，必要时隐藏副标题。
5. 清单与信源区只做一次平移，避免双重平移推出画布。
6. PDF 按区块装箱、图片压缩缓存、纸纹平铺，南京版从 46MB 降到 3.5 至 4.9MB。
7. 短线不加滤镜，竖直发光线用矩形实现，零宽路径加滤镜会让线消失。
8. 图片缓存在工作目录 `img/`，插图更新后须删对应缓存。
9. 交通面板高度按条数计算并分页，空数组不渲染。
10. 交通图标保持纯路径，不写文字。
11. 时间轴交通图例放在日期循环之外，否则被重复平移。
12. 飞机弧线用采样折线加虚线，不给零宽竖直路径加发光滤镜。
13. 评选口径面板由 `ranking` 驱动，空字段隐藏；`stops[].icons` 图标带自动换行并计入卡片高度，空字段隐藏，旧数据兼容。
14. 渲染入口复制 `core.py`、`styles.py`、`icons.py` 三个脚本，新增共享模块须同步加入 `render.py` 的复制列表。
15. `stops[].etiquette` 走素色礼仪框，两风格均无装饰涂鸦；`ranking`、`niche_spots`、`hotels` 为空时各自隐藏，旧数据兼容。
16. 国内行程交付前运行 `python <skill>/scripts/scan_text.py --work <工作目录> --check-domestic --config <trip.json>`，核对日本元素零命中与纪念地礼仪框齐备。
17. 卡片与提醒框严格水平垂直，禁止给卡片或提醒框加 `rotate` 与抖动路径；过敏框与礼仪框共用 `styles.py` 的 `reminder_box`，同 `x`、`width`、`BOX_PAD_X`，标题与正文左起点一致，上下留白按 `box_height` 对称计算。卡片高度为实际内容末尾加 20 底部留白。手账版时间章固定角度与位置。交付前用 `xml.etree.ElementTree` 校验 SVG 标签配对，避免缺失闭合标签导致 PNG 大面积黑屏。

## 质量检查

```bash
python - <<'PY'
from PIL import Image
import pymupdf
img = r"<工作目录>/<名称>-复古手账版-长图.png"
doc = r"<工作目录>/<名称>-复古手账版.pdf"
print("png", Image.open(img).size)
d = pymupdf.open(doc)
print("pages", len(d), d[0].get_text()[:120])
d[0].get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save("<工作目录>/check.png")
PY
```

核对清单：PNG 宽 1240、高与 SVG 一致；PDF 首页标题正确、A4；两风格封面、时间轴、交通、地图、卡片、清单、信源齐全；卡片数等于 `stops`；节点有编号名称；交通段有对应记录；无旧地名残留（`scan_text.py`）；插图无文字、中文可选中；信源可访问。

## 常见失误

- 只改 `stops` 未改 `text`，封面页脚仍为旧行程。
- 只加 `map_nodes` 未调 `map_routes`，标签压住新节点。
- 时段超过 20 点，右端色块裁切。
- 插图文件名与 `img` 不一致，卡片退回占位。
- 直接改 Skill 内 `core.py` 或 `styles.py`。渲染入口每次用模板覆盖工作目录副本，改动会丢失，应改数据或 `text`。
