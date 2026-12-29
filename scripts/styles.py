# -*- coding: utf-8 -*-
"""两种长图风格生成器
风格 A：复古旅行手账（Scrapbook / 牛皮纸 · 胶带 · 橡皮章 · 拍立得）
风格 C：宋代水墨（Song Ink / 宣纸 · 青绿设色或纯墨 · 朱印 · 留白 · 文字后嵌）
信息结构与 build_sketchmap.py 完全一致，仅视觉风格不同。
夜行霓虹版自 1.1.0 起取消。
"""
import base64, os, math, random, re

import core as B
import icons as ICON

BASE = B.BASE
SKETCH = B.SKETCH
CACHE = B.CACHE
os.makedirs(CACHE, exist_ok=True)

W, M = B.W, B.M
esc, wid, wrap = B.esc, B.wid, B.wrap
from trip_data import STYLE_DAYS as TL_DAYS, STYLE_ROUTES as MAP_ROUTES
STOPS = B.STOPS
MAP_NODES = B.MAP_NODES
SOURCES = B.SOURCES

FONT_K = B.FONT_K
FONT_B = B.FONT_B
FONT_M = "'Consolas','Courier New',monospace"

MAP_X, MAP_Y, MAP_W, MAP_H = 60, 0, W - 120, 700
CARD_X = 60
CARD_W = W - 2 * CARD_X
IMG_W = 336
TXT_X = CARD_X + IMG_W + 26
TXT_W = CARD_X + CARD_W - TXT_X - 8
TL_X, TL_Y, TL_W, TL_H = 60, 0, W - 120, 356

DAYS = ["#B4452F", "#3A5A8C", "#5F7A45"]

# 共用面板与提醒框的水墨色映射：把复古彩色调为墨分五色，朱砂仅留作印记与红线提示
INK_KEEP = set(["#1B2F2C", "#24413C", "#266E82", "#2A6E82", "#2E7C8E", "#2F8B6E", "#3C8FA0", "#3C9676", "#4AA483", "#B57642", "#BFA274", "#C4342A", "#C79948", "#C7E2DA", "#CBB98B", "#D2A044", "#D8C89A", "#DFEFE9", "#EFE5C8", "#F5EFDD", "#FBF5E4", "#FCF8EC"]) | {
    "#1F6E8C", "#3C8FA0", "#2F8B6E", "#5EAD8A", "#C4342A", "#D96B43", "#C79948",
    "#B57642", "#D2A044", "#1B2F2C", "#FCF8EC", "#EFE5C8", "#D8C89A", "#4A635C",
}


def _ink_map(m):
    """把复古彩色映射到宋画青绿设色板：石青、石绿、朱砂、藤黄、赭石，墨骨不变。"""
    h = m.group(0)[1:].upper()
    if h in INK_KEEP:
        return "#" + h
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / (mx or 1)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if sat > 0.16:
        if r > g * 1.22 and r > b * 1.22:
            return "#C4342A" if lum < 150 else "#D96B43"
        if b >= r * 1.08 and b >= g * 0.94:
            return "#1F6E8C" if lum < 150 else "#3C8FA0"
        if g > r * 1.06 and g > b * 1.02:
            return "#2F8B6E" if lum < 150 else "#5EAD8A"
        if r > b * 1.20 and g > b * 1.08:
            return "#C79948" if lum < 190 else "#D8C89A"
    if lum > 232:
        return "#FCF8EC"
    if lum > 195:
        return "#EFE5C8"
    if lum > 150:
        return "#D8C89A"
    if lum > 105:
        return "#3C9676"
    if lum > 60:
        return "#2A6E82"
    return "#1B2F2C"


def _inkify(svg):
    """仅对水墨风输出的 SVG 片段做青绿设色转换，不改动位图 base64 与文字内容。"""
    return re.sub(r"#[0-9A-Fa-f]{6}", _ink_map, svg)


# 水墨风配色子选项：color = 宋画青绿设色（默认），mono = 纯墨素雅
INK_TONE = "color"
_INK_MONO_WRAPPED = False
_INK_ORIGINAL_METHODS = {}

INK_KEEP_MONO = {
    "#F3EFE3", "#F9F6ED", "#F7F4EA", "#EFECE0", "#242627", "#4C504D",
    "#777B76", "#9A9D95", "#A63D2F", "#666965", "#B6B7AC", "#8A8D86",
    "#5C605B", "#5C6569", "#7A7E79", "#8C9089", "#E9ECE8", "#D8DBD4",
}

SONG_TO_MONO = {
    "#1B2F2C": "#242627", "#24413C": "#333635", "#266E82": "#3F4A4C",
    "#2A6E82": "#4C504D", "#2E7C8E": "#5C605B", "#3C8FA0": "#7B8487",
    "#2F8B6E": "#666965", "#3C9676": "#6E736E", "#4AA483": "#777B76",
    "#B57642": "#8C9089", "#8A8D86": "#8C9089", "#BFA274": "#9A9689",
    "#C4342A": "#A63D2F", "#D96B43": "#A63D2F", "#C79948": "#9A9D95",
    "#C7E2DA": "#D8DBD4", "#CBB98B": "#C9C6BA", "#D2A044": "#9FA29B",
    "#D8C89A": "#B6B7AC", "#DFEFE9": "#E9ECE8", "#EFE5C8": "#EFECE0",
    "#F5EFDD": "#F3EFE3", "#FBF5E4": "#F7F4EA", "#FCF8EC": "#F9F6ED",
    "#1F6E8C": "#4C504D", "#5EAD8A": "#777B76", "#4A635C": "#5C605B",
}
_MONO_RE = re.compile("|".join(re.escape(k) for k in sorted(SONG_TO_MONO, key=len, reverse=True)))


def _mono_tone(svg):
    """把青绿设色板整体转回墨分五色，朱砂仅留作印记与红线提示。"""
    return _MONO_RE.sub(lambda m: SONG_TO_MONO[m.group(0)], svg)


def _ink_map_mono(m):
    """纯墨映射：彩色归墨分五色，饱和红保留朱砂。"""
    h = m.group(0)[1:].upper()
    if h in INK_KEEP_MONO:
        return "#" + h
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    sat = (max(r, g, b) - min(r, g, b)) / (max(r, g, b) or 1)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if sat > 0.45 and r > g * 1.35 and r > b * 1.35:
        return "#A63D2F"
    if lum > 232:
        return "#F9F6ED"
    if lum > 195:
        return "#EAE6D9"
    if lum > 150:
        return "#B6B7AC"
    if lum > 105:
        return "#777B76"
    if lum > 60:
        return "#4C504D"
    return "#242627"


def _ink_map(m):
    """把复古彩色映射到宋画青绿设色板：石青、石绿、朱砂、藤黄、赭石，墨骨不变。"""
    h = m.group(0)[1:].upper()
    if h in INK_KEEP:
        return "#" + h
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / (mx or 1)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if sat > 0.16:
        if r > g * 1.22 and r > b * 1.22:
            return "#C4342A" if lum < 150 else "#D96B43"
        if b >= r * 1.08 and b >= g * 0.94:
            return "#1F6E8C" if lum < 150 else "#3C8FA0"
        if g > r * 1.06 and g > b * 1.02:
            return "#2F8B6E" if lum < 150 else "#5EAD8A"
        if r > b * 1.20 and g > b * 1.08:
            return "#C79948" if lum < 190 else "#D8C89A"
    if lum > 232:
        return "#FCF8EC"
    if lum > 195:
        return "#EFE5C8"
    if lum > 150:
        return "#D8C89A"
    if lum > 105:
        return "#3C9676"
    if lum > 60:
        return "#2A6E82"
    return "#1B2F2C"


def _inkify(svg):
    """仅对水墨风输出的 SVG 片段做设色转换，不改动位图 base64 与文字内容。"""
    return re.sub(r"#[0-9A-Fa-f]{6}", _ink_map_mono if INK_TONE == "mono" else _ink_map, svg)


def _inkwash_image_mono(im):
    """彩色手绘转纯墨水墨：墨分五色、宣纸底、淡墨晕染与细勾线。图内绝不绘制文字。"""
    from PIL import Image, ImageOps, ImageFilter, ImageDraw
    import random
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
    paper = (245, 240, 227)

    def _ch(v, pc, ic):
        t = (v / 255.0) ** 0.90
        ink = (1 - t) * 0.88
        if v > 205:
            ink *= 0.32
        return int(pc * (1 - ink) + ic * ink)

    out = Image.merge("RGB", (
        g.point([_ch(v, paper[0], 34) for v in range(256)]),
        g.point([_ch(v, paper[1], 36) for v in range(256)]),
        g.point([_ch(v, paper[2], 39) for v in range(256)]),
    ))
    out = Image.blend(out, out.filter(ImageFilter.GaussianBlur(1.4)), 0.32)
    e = g.filter(ImageFilter.FIND_EDGES)
    mask = e.point(lambda p: int(min(255, max(0, (p - 55) * 3)) * 0.22)).filter(
        ImageFilter.GaussianBlur(0.7))
    out = Image.composite(Image.new("RGB", out.size, (34, 36, 38)), out, mask)
    rnd = random.Random(11)
    fib = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(fib)
    for _ in range(160):
        x = rnd.randint(0, out.size[0])
        y = rnd.randint(0, out.size[1])
        l = rnd.randint(12, 60)
        d.line((x, y, x + l, y + rnd.randint(-1, 1)),
               fill=(92, 82, 66, rnd.randint(8, 20)), width=1)
    return Image.alpha_composite(out.convert("RGBA"), fib).convert("RGB")


# ---------------------------------------------------------------- 图片预处理
def _inkwash_image(im):
    """彩色手绘转宋画青绿设色：提纯石青石绿赭石朱砂，保留宣纸底、淡墨勾线与晕染。图内不绘文字。"""
    from PIL import Image, ImageOps, ImageFilter, ImageEnhance, ImageDraw
    import random
    im = ImageEnhance.Color(im).enhance(1.42)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Brightness(im).enhance(1.03)
    r, g0, b = im.split()
    r = r.point(lambda v: min(255, int(v * 0.97)))
    g0 = g0.point(lambda v: min(255, int(v * 1.02)))
    b = b.point(lambda v: min(255, int(v * 0.99)))
    im = Image.merge("RGB", (r, g0, b))
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
    paper = Image.new("RGB", im.size, (246, 239, 220))
    out = Image.blend(im, paper, 0.15)
    out = Image.blend(out, out.filter(ImageFilter.GaussianBlur(1.0)), 0.16)
    e = g.filter(ImageFilter.FIND_EDGES)
    mask = e.point(lambda p: int(min(255, max(0, (p - 66) * 2.4)) * 0.27)).filter(
        ImageFilter.GaussianBlur(0.6))
    out = Image.composite(Image.new("RGB", out.size, (27, 47, 44)), out, mask)
    rnd = random.Random(11)
    fib = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(fib)
    for _ in range(160):
        x = rnd.randint(0, out.size[0])
        y = rnd.randint(0, out.size[1])
        l = rnd.randint(12, 60)
        d.line((x, y, x + l, y + rnd.randint(-1, 1)),
               fill=(92, 82, 66, rnd.randint(8, 20)), width=1)
    return Image.alpha_composite(out.convert("RGBA"), fib).convert("RGB")


def img_b64(fname, style, wpx=520):
    tag = ("m_" if (style == "c" and INK_TONE == "mono") else "c_" if style == "c" else "b_" if style == "b" else "a_") + fname
    cache = os.path.join(CACHE, "s2_" + tag + ".jpg")
    if not os.path.exists(cache):
        from PIL import Image, ImageEnhance
        if style == "c":
            ink_path = os.path.join(SKETCH, fname + "_ink.png")
            src = ink_path if os.path.exists(ink_path) else os.path.join(SKETCH, fname + ".png")
            im = Image.open(src).convert("RGB")
            if os.path.exists(ink_path):
                im = ImageEnhance.Color(im).enhance(0.25 if INK_TONE == "mono" else 1.35)
            else:
                im = _inkwash_image_mono(im) if INK_TONE == "mono" else _inkwash_image(im)
        else:
            src = os.path.join(SKETCH, fname + ".png")
            im = Image.open(src).convert("RGB")
            if style == "b":
                im = ImageEnhance.Color(im).enhance(0.40)
                im = ImageEnhance.Contrast(im).enhance(1.28)
                im = ImageEnhance.Brightness(im).enhance(0.90)
                r, g, b = im.split()
                r = r.point(lambda v: min(255, int(v * 0.84)))
                g = g.point(lambda v: min(255, int(v * 0.97)))
                b = b.point(lambda v: min(255, int(v * 1.16)))
                im = Image.merge("RGB", (r, g, b))
            else:
                im = ImageEnhance.Color(im).enhance(1.05)
                im = ImageEnhance.Brightness(im).enhance(1.03)
        nw = wpx
        nh = int(im.size[1] * nw / im.size[0])
        im = im.resize((nw, nh), Image.LANCZOS)
        im.save(cache, "JPEG", quality=76, optimize=True, progressive=True, subsampling=2)
    with open(cache, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


def placeholder_svg(style, kind, x, y, w, h, color):
    """出发/返程卡片的手绘占位图，支持各类交通方式"""
    if kind in B.MODES:
        dark = style == "b"
        colr = B.mode_color(kind, dark=dark)
        o = ['<g transform="translate(%.1f %.1f)">' % (x + w / 2, y + h / 2 - 10)]
        o.append(B.mode_icon(kind, 0, 0, min(96, int(w * 0.36)), colr, dark))
        o.append('<text x="0" y="62" font-family="%s" font-size="19" fill="%s" '
                 'text-anchor="middle" font-weight="700">%s</text>' %
                 (FONT_K, colr if dark else "#4A4436", B.mode_name(kind)))
        o.append('</g>')
        return "".join(o)
    sc = w / 196.0
    ox = x + (w - 180 * sc) / 2
    oy = y + (h - 70 * sc) / 2
    if style == "a":
        bg, stroke, wheel = "#EFE6D2", "#4A4436", "#FFFDF6"
        fillop = 0.16
    elif style == "c":
        bg, stroke, wheel = "#F3EFE3", "#2C2E2F", "#FAF7EE"
        fillop = 0.13
    else:
        bg, stroke, wheel = "#0E1420", color, "#0B0F16"
        fillop = 0.20
    o = [f'<g transform="translate({ox:.1f} {oy:.1f}) scale({sc:.3f})">']
    o.append(f'<rect x="0" y="0" width="{180*sc:.0f}" height="{70*sc:.0f}" fill="{bg}"/>')
    if style == "b":
        o.append(f'<rect x="0" y="0" width="{180*sc:.0f}" height="{70*sc:.0f}" fill="none" '
                 f'stroke="{color}" stroke-width="1" opacity="0.35" filter="url(#pen2)"/>')
    o.append(f'<path d="M 8 46 L 8 30 Q 10 22 22 22 L 40 22 L 56 6 L 106 6 L 124 22 '
             f'L 158 22 Q 172 24 174 34 L 174 48 L 162 48 A 14 14 0 0 0 134 48 '
             f'L 48 48 A 14 14 0 0 0 20 48 Z" fill="{color}" fill-opacity="{fillop}" '
             f'stroke="{stroke}" stroke-width="{2.0 if style == "b" else 2.6}" stroke-linejoin="round" filter="url(#pen2)"/>')
    o.append(f'<path d="M 60 24 L 76 12 L 100 12 L 100 24 Z" fill="{wheel}" stroke="{stroke}" '
             f'stroke-width="{1.8 if style == "b" else 2.2}" filter="url(#pen2)"/>')
    o.append(f'<path d="M 108 24 L 108 12 L 130 12 L 146 24 Z" fill="{wheel}" stroke="{stroke}" '
             f'stroke-width="{1.8 if style == "b" else 2.2}" filter="url(#pen2)"/>')
    o.append(f'<circle cx="34" cy="48" r="11" fill="{wheel}" stroke="{stroke}" '
             f'stroke-width="{2.0 if style == "b" else 2.6}" filter="url(#pen2)"/>')
    o.append(f'<circle cx="148" cy="48" r="11" fill="{wheel}" stroke="{stroke}" '
             f'stroke-width="{2.0 if style == "b" else 2.6}" filter="url(#pen2)"/>')
    o.append(f'<path d="M 20 66 L 176 66" stroke="{stroke}" stroke-width="2" stroke-dasharray="9 8" '
             f'stroke-linecap="round" opacity="0.7"/>')
    o.append('</g>')
    return "".join(o)


def fit_block(x1, x2, name, sub, fs=14.5, fsub=11.5):
    """窄块里文字自适应：必要时缩字号、省略副标题。返回 (fs, sub 或 None)"""
    w = x2 - x1
    wn = sum(wid(c, fs) for c in name)
    if w < wn + 12:
        fs = max(10.0, (w - 9) / max(1, len(name)))
        wn = sum(wid(c, fs) for c in name)
        if wn + 6 > w:
            return fs, None
    if sub:
        wsub = sum(wid(c, fsub) for c in sub)
        if wsub + 10 > w:
            sub = None
    return fs, sub


# ---------------------------------------------------------------- 通用绘制件
def squiggle(x1, y1, x2, y2, color, sw=2.4, seed=0, dash=None, op=1.0):
    rnd = random.Random(seed)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    px, py = -dy / L, dx / L
    off = rnd.uniform(-16, 16)
    c1x, c1y = x1 + dx * 0.3 + px * off, y1 + dy * 0.3 + py * off
    c2x, c2y = x1 + dx * 0.7 + px * (off * 0.6), y1 + dy * 0.7 + py * (off * 0.6)
    d = (f"M {x1:.1f} {y1:.1f} C {c1x:.1f} {c1y:.1f} {c2x:.1f} {c2y:.1f} "
         f"{x2:.1f} {y2:.1f}")
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round"{da} opacity="{op}"/>')


def wrect(x, y, w, h, fill, stroke, sw=2, r=14, seed=1, filt=None, op=1.0):
    """手绘感矩形：闭合四边形 + 抖动顶点（可正常填充）"""
    rnd = random.Random(seed)
    j = lambda m: rnd.uniform(-m, m)
    rr = max(0, min(r, w / 2 - 1, h / 2 - 1))
    pts = [(x + rr + j(3), y + j(2)),
           (x + w - rr + j(3), y + j(2)),
           (x + w + j(2), y + rr + j(3)),
           (x + w + j(2), y + h - rr + j(3)),
           (x + w - rr + j(3), y + h + j(2)),
           (x + rr + j(3), y + h + j(2)),
           (x + j(2), y + h - rr + j(3)),
           (x + j(2), y + rr + j(3))]
    d = "M " + " L ".join(f"{a:.1f} {b:.1f}" for a, b in pts) + " Z"
    fa = f' filter="url(#{filt})"' if filt else ''
    out = [f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
           f'stroke-linejoin="round" stroke-linecap="round"{fa} opacity="{op}"/>']
    if w >= 240 and h >= 140:
        out.append(sketch_inner(x, y, w, h, stroke, seed=seed, dark=False))
    return "".join(out)


# ---------------------------------------------------------------- 手绘质感件
def sketch_inner(x, y, w, h, color, seed=1, dark=False, op=None):
    """大面板内侧铅笔复描虚线，模拟二次勾边，不侵占文字区。"""
    if w < 240 or h < 140:
        return ""
    rnd = random.Random(seed + 701)
    j = lambda m: rnd.uniform(-m, m)
    x0, y0, ww, hh = x + 6, y + 6, w - 12, h - 12
    pts = [(x0 + 3 + j(1.4), y0 + 3 + j(1.4)),
           (x0 + ww - 3 + j(1.4), y0 + 3 + j(1.4)),
           (x0 + ww - 3 + j(1.4), y0 + hh - 3 + j(1.4)),
           (x0 + 3 + j(1.4), y0 + hh - 3 + j(1.4))]
    d = "M " + " L ".join(f"{a:.1f} {b:.1f}" for a, b in pts) + " Z"
    op = op if op is not None else (0.28 if dark else 0.42)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.1" '
            f'stroke-dasharray="7 6" stroke-linejoin="round" opacity="{op}" '
            f'filter="url(#pen2)"/>')


def corner_marks(x, y, w, h, color, seed=1, dark=False, op=0.82):
    """四角手绘笔触角标，手账似订书钉、霓虹似荧光笔收角。"""
    rnd = random.Random(seed + 909)
    L = 20 if dark else 15
    o = []
    for cx, cy, sx, sy in [(x + 8, y + 8, 1, 1), (x + w - 8, y + 8, -1, 1),
                           (x + w - 8, y + h - 8, -1, -1), (x + 8, y + h - 8, 1, -1)]:
        jy, jx = rnd.uniform(-1.8, 1.8), rnd.uniform(-1.8, 1.8)
        o.append(f'<path d="M {cx+sx*L:.1f} {cy+jy:.1f} L {cx+jx:.1f} {cy+jy:.1f} '
                 f'L {cx+jx:.1f} {cy+sy*L:.1f}" fill="none" stroke="{color}" '
                 f'stroke-width="{2.6 if dark else 1.9}" stroke-linecap="round" '
                 f'stroke-linejoin="round" opacity="{op}" filter="url(#pen2)"/>')
    return "".join(o)


def photo_corners(x, y, w, h, color, seed=1):
    """拍立得四角三角胶片角贴。"""
    s = 22
    o = []
    for px, py, sx, sy in [(x, y, 1, 1), (x + w, y, -1, 1),
                           (x + w, y + h, -1, -1), (x, y + h, 1, -1)]:
        o.append(f'<path d="M {px:.1f} {py:.1f} L {px+sx*s:.1f} {py:.1f} '
                 f'L {px:.1f} {py+sy*s:.1f} Z" fill="{color}" opacity="0.60" '
                 f'filter="url(#pen2)"/>')
    return "".join(o)


def doodle_star(cx, cy, r, color, dark=False, op=0.72):
    """手绘小星星或十字光斑。"""
    if dark:
        return (f'<g opacity="{op}" filter="url(#glows)">'
                f'<path d="M {cx-r:.1f} {cy:.1f} L {cx+r:.1f} {cy:.1f} '
                f'M {cx:.1f} {cy-r:.1f} L {cx:.1f} {cy+r:.1f}" '
                f'stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>'
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2" fill="{color}"/></g>')
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.44
        pts.append(f"{cx+math.cos(a)*rr:.1f} {cy+math.sin(a)*rr:.1f}")
    return (f'<path d="M {" L ".join(pts)} Z" fill="none" stroke="{color}" '
            f'stroke-width="1.7" stroke-linejoin="round" opacity="{op}" '
            f'filter="url(#pen2)"/>')


def brush_streak(x, y, w, color, seed=1, op=0.30):
    """荧光笔刷扫痕，多道不等长细笔触叠涂。"""
    rnd = random.Random(seed + 313)
    o = []
    for k in range(3):
        yy = y + k * 4.2 + rnd.uniform(-1.2, 1.2)
        x1 = x + rnd.uniform(0, 14)
        x2 = x + w - rnd.uniform(0, 26)
        o.append(f'<path d="M {x1:.1f} {yy:.1f} Q {(x1+x2)/2:.1f} '
                 f'{yy+rnd.uniform(-3,3):.1f} {x2:.1f} {yy+rnd.uniform(-2,2):.1f}" '
                 f'fill="none" stroke="{color}" stroke-width="{2.2-k*0.3:.1f}" '
                 f'stroke-linecap="round" opacity="{op*(1-k*0.2):.2f}" '
                 f'filter="url(#pen2)"/>')
    return "".join(o)


def stamp_perforation(x, y, w, h, color, step=14, op=0.55):
    """票根齿孔虚线框。"""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="none" '
            f'stroke="{color}" stroke-width="1.6" stroke-dasharray="2 {step-2}" '
            f'opacity="{op}" filter="url(#pen2)"/>')


def doodle_tree(cx, cy, color, dark=False, op=0.45):
    """地图角落的手绘小树涂鸦，纯背景层。"""
    fill = "none" if dark else color
    return (f'<g opacity="{op}" filter="url(#pen2)">'
            f'<path d="M {cx:.1f} {cy+16:.1f} L {cx:.1f} {cy+26:.1f}" '
            f'stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
            f'<path d="M {cx-13:.1f} {cy+14:.1f} Q {cx-8:.1f} {cy-4:.1f} {cx:.1f} {cy-18:.1f} '
            f'Q {cx+8:.1f} {cy-4:.1f} {cx+13:.1f} {cy+14:.1f} Z" '
            f'fill="{fill}" fill-opacity="{0.14 if not dark else 0}" '
            f'stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/></g>')


LABEL_ICON = {
    "路线": "route", "交通": "route", "开放": "clock", "时间": "clock",
    "停车": "parking", "费用": "price", "门票": "ticket", "预约": "calendar",
    "人群": "people", "过敏": "shield", "天气": "sun", "用餐": "meal",
    "餐饮": "meal", "携带": "bag", "拍摄": "camera", "亮点": "star",
    "建议": "info", "位置": "pin",
}


def icon_for_label(lb):
    for k, v in LABEL_ICON.items():
        if k in str(lb):
            return v
    return "pin"


def icon_strip(items, x, y, maxw, color, dark=False):
    """手绘图标加短值带，代替描述性文字。返回 (svg, height)。"""
    if not items:
        return "", 0
    filt = "pen2"
    ink = "#E9F0F8" if dark else "#4A4234"
    o = []
    cx, cy = x, y
    for raw in items:
        if isinstance(raw, dict):
            ic, val = raw.get("icon", "info"), str(raw.get("value", ""))
        else:
            parts = str(raw).split(":", 1)
            ic, val = (parts[0], parts[1]) if len(parts) > 1 else ("info", parts[0])
        if not val:
            continue
        vw = sum(wid(c, 13) for c in val)
        need = vw + 34
        if cx + need > x + maxw and cx > x:
            cx, cy = x, cy + 26
        o.append(ICON.icon(ic, cx + 10, cy + 10, 19, color, filt=filt, op=0.92))
        o.append(f'<text x="{cx+22:.0f}" y="{cy+15}" font-family="{FONT_B}" '
                 f'font-size="13" fill="{ink}" font-weight="700">{esc(val)}</text>')
        cx += need + 10
    return "".join(o), (cy - y) + 26


# 提醒框统一几何：左右同宽同边距，标题与正文左对齐，上下留白对称
BOX_PAD_X = 14
BOX_TOP = 10
BOX_HEAD_H = 28
BOX_LINE_H = 18
BOX_BOT = 10
BOX_HEAD_Y = BOX_TOP + 16
BOX_LINE_Y = BOX_TOP + BOX_HEAD_H + 13


def box_height(n_lines):
    return BOX_TOP + BOX_HEAD_H + n_lines * BOX_LINE_H + BOX_BOT


def reminder_box(y, head, lines, dark=False, kind="allergy"):
    """严格水平、左右上下对称的提醒框，两风格共用同一套几何。"""
    if not lines:
        return "", 0
    bh = box_height(len(lines))
    if kind == "etiquette":
        fill, stroke, head_c, body_c = (
            ("#151B26", "#8D9AAE", "#D7E0EA", "#C3CDD9") if dark
            else ("#F2EFE8", "#8C8578", "#4A453D", "#5C564C"))
    else:
        fill, stroke, head_c, body_c = (
            ("#2A1620", "#FF6B8A", "#FF6B8A", "#E0B9C4") if dark
            else ("#F7EED2", "#C9B27A", "#8A6414", "#6E5C32"))
    dash = ' stroke-dasharray="7 5"' if (dark and kind == "allergy") else ''
    o = [f'<rect x="{TXT_X}" y="{y}" width="{TXT_W}" height="{bh}" rx="8" '
         f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>']
    o.append(f'<text x="{TXT_X+BOX_PAD_X}" y="{y+BOX_HEAD_Y}" font-family="{FONT_K}" '
             f'font-size="14.5" fill="{head_c}" font-weight="700">{esc(head)}</text>')
    for i, ln in enumerate(lines):
        o.append(f'<text x="{TXT_X+BOX_PAD_X}" y="{y+BOX_LINE_Y+i*BOX_LINE_H}" '
                 f'font-family="{FONT_B}" font-size="13" fill="{body_c}">{esc(ln)}</text>')
    return "".join(o), bh


# ================================================================= 风格 A 手账
class Journal:
    key = "a"
    paper = "#E9DCBE"
    panel = "#FFFCF2"
    ink = "#3A3324"
    ink2 = "#7B6E56"
    accent = ["#B4452F", "#C08A1C", "#4E6E42", "#37558A", "#855274"]

    def defs(self):
        return """
<defs>
  <filter id="pen" x="-6%" y="-6%" width="112%" height="112%">
    <feTurbulence type="fractalNoise" baseFrequency="0.028" numOctaves="3" seed="9" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="2.5" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="pen2" x="-6%" y="-6%" width="112%" height="112%">
    <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="21" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="1.7" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="sh" x="-25%" y="-25%" width="150%" height="150%">
    <feDropShadow dx="4" dy="6" stdDeviation="5" flood-color="#6B5A3E" flood-opacity="0.26"/>
  </filter>
  <filter id="shs" x="-25%" y="-25%" width="150%" height="150%">
    <feDropShadow dx="2" dy="3" stdDeviation="2.4" flood-color="#6B5A3E" flood-opacity="0.22"/>
  </filter>
  <pattern id="grain" width="180" height="180" patternUnits="userSpaceOnUse">
    <image href="data:image/png;base64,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" width="180" height="180" preserveAspectRatio="none"/>
  </pattern>
  <marker id="ah" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M1 1 L11 6 L1 11 z" fill="context-stroke"/>
  </marker>
  <pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse">
    <path d="M30 0 L0 0 0 30" fill="none" stroke="#C9B489" stroke-width="0.7" opacity="0.5"/>
  </pattern>
  <pattern id="tape" width="9" height="9" patternUnits="userSpaceOnUse">
    <path d="M0 4.5 H9" stroke="#FFFFFF" stroke-width="1.6" opacity="0.28"/>
  </pattern>
</defs>"""

    # ---------------------------------------------------------- 装饰件
    def tape(self, x, y, w, h, color, rot, op=0.62, seed=1):
        o = [f'<g transform="rotate({rot} {x+w/2:.0f} {y+h/2:.0f})">']
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" opacity="{op}" '
                 f'filter="url(#pen2)"/>')
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#tape)" opacity="0.5"/>')
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{color}" '
                 f'stroke-width="1" opacity="0.5" filter="url(#pen2)"/>')
        o.append('</g>')
        return "".join(o)

    def stamp(self, cx, cy, r, lines, color, rot=-9):
        o = [f'<g transform="rotate({rot} {cx} {cy})">']
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" '
                 f'stroke-width="3.4" opacity="0.72" filter="url(#pen2)"/>')
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r-7}" fill="none" stroke="{color}" '
                 f'stroke-width="1.5" opacity="0.62" stroke-dasharray="5 4" filter="url(#pen2)"/>')
        n = len(lines)
        for i, (txt, fs) in enumerate(lines):
            yy = cy - (n - 1) * fs * 0.62 + i * fs * 1.24
            o.append(f'<text x="{cx}" y="{yy:.0f}" font-family="{FONT_K}" font-size="{fs}" '
                     f'fill="{color}" text-anchor="middle" font-weight="700" opacity="0.84">'
                     f'{esc(txt)}</text>')
        o.append('</g>')
        return "".join(o)

    def highlighter(self, x, y, w, color, h=15, seed=3):
        rnd = random.Random(seed)
        d = (f"M {x:.0f} {y:.0f} Q {x+w*0.3:.0f} {y+h+rnd.uniform(-2,2):.1f} "
             f"{x+w*0.55:.0f} {y+rnd.uniform(-1.5,1.5):.1f} "
             f"T {x+w:.0f} {y+rnd.uniform(-1.5,1.5):.1f}")
        return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{h}" '
                f'stroke-linecap="round" opacity="0.62" filter="url(#pen2)"/>')

    def chip(self, x, y, text, color, fs=14):
        w = sum(wid(c, fs) for c in text) + 18
        h = fs + 12
        o = [f'<g transform="rotate({-1.2 if hash(text)%2 else 1.0} {x+w/2:.0f} {y+h/2:.0f})">',
             wrect(x, y, w, h, color, color, 1.4, 7, seed=hash(text) % 999),
             f'<text x="{x+w/2:.0f}" y="{y+h/2+fs*0.36:.0f}" font-family="{FONT_K}" '
             f'font-size="{fs}" fill="#FFFDF6" text-anchor="middle" font-weight="700">'
             f'{esc(text)}</text></g>']
        return "".join(o), w, h

    # ---------------------------------------------------------- 背景
    def _binding(self, off, ph, total):
        """装订孔与页边手绘缝线，位于内容区左侧空白。"""
        o = [f'<path d="M 30 {off} L 30 {off+ph}" stroke="#B9A57C" stroke-width="1.3" '
             f'stroke-dasharray="4 9" opacity="0.55" filter="url(#pen2)"/>']
        for cy in range(120, total, 240):
            if off - 30 <= cy <= off + ph + 30:
                o.append(f'<circle cx="18" cy="{cy}" r="6" fill="#C7B38A" opacity="0.55"/>')
                o.append(f'<circle cx="18" cy="{cy}" r="4" fill="{self.paper}" '
                         f'stroke="#A9946C" stroke-width="1" opacity="0.75"/>')
        return "".join(o)

    def paper_bg(self, h):
        o = [f'<rect width="{W}" height="{h}" fill="{self.paper}"/>']
        o.append(f'<rect width="{W}" height="{h}" fill="url(#grid)" opacity="0.55"/>')
        o.append(f'<rect width="{W}" height="{h}" filter="url(#grain)" opacity="0.9"/>')
        # 咖啡渍
        for (cx, cy, r, op) in [(150, 820, 60, 0.07), (1120, 2140, 74, 0.06),
                                (980, 4260, 66, 0.06), (180, 5300, 58, 0.07)]:
            o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#8A6A3E" opacity="{op}"/>')
            o.append(f'<circle cx="{cx}" cy="{cy}" r="{r*0.72}" fill="#8A6A3E" opacity="{op*0.8}"/>')
        o.append(self._binding(0, h, h))
        return "".join(o)


    def paper_bg_slice(self, off, ph, total):
        o = [f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="{self.paper}"/>',
             f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="url(#grid)" opacity="0.55"/>',
             f'<rect x="0" y="{off}" width="{W}" height="{ph}" filter="url(#grain)" opacity="0.9"/>']
        for (cx, cy, r, op) in [(150, 820, 60, 0.07), (1120, 2140, 74, 0.06),
                                (980, 4260, 66, 0.06), (180, 5300, 58, 0.07)]:
            if off - 200 <= cy <= off + ph + 200:
                o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#8A6A3E" opacity="{op}"/>')
                o.append(f'<circle cx="{cx}" cy="{cy}" r="{r*0.72}" fill="#8A6A3E" opacity="{op*0.8}"/>')
        o.append(self._binding(off, ph, total))
        return "".join(o)

    # ---------------------------------------------------------- 封面
    def cover(self, y0):
        o = []
        o.append(f'<g transform="translate(0 {y0})">')
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(MAP_X, 0, W - 120, 208, self.panel, "#B9A57C", 2.4, 16, seed=13)}</g>')
        o.append(self.tape(MAP_X + 22, -12, 148, 34, "#E0B24C", -8, 0.7, 5))
        o.append(self.tape(W - M - 372, -12, 148, 34, "#8FB08A", 7, 0.62, 6))
        o.append(f'<text x="{MAP_X+36}" y="70" font-family="{FONT_K}" font-size="52" '
                 f'fill="{self.ink}" font-weight="700">南京元旦 3 天 2 晚</text>')
        o.append(self.highlighter(MAP_X + 34, 72, 396, "#F3D46A", 12, seed=9))
        o.append(f'<text x="{MAP_X+38}" y="112" font-family="{FONT_K}" font-size="26" '
                 f'fill="#B4452F" font-weight="700">手绘自驾手账 · 看景点 记路线</text>')
        o.append(f'<text x="{MAP_X+40}" y="146" font-family="{FONT_B}" font-size="15" fill="{self.ink2}">'
                 f'2027 年 1 月 1 日至 3 日 · 上海松江往返南京 · 外公外婆、父母、3 岁男宝</text>')
        o.append(f'<text x="{MAP_X+40}" y="172" font-family="{FONT_B}" font-size="14.5" fill="{self.ink2}">'
                 f'住南京滨江雅高瑞享酒店 2 间 2 晚 · 全程约 770 公里 · 含动物毛发过敏专项动线</text>')
        # 右下三张小贴纸
        for i, (col, txt) in enumerate([("#B4452F", "自驾"), ("#37558A", "3 天 2 晚"),
                                        ("#4E6E42", "全家老小")]):
            bx = W - M - 356 + i * 92
            o.append(f'<g transform="rotate({-6+i*6} {bx+42:.0f} 146)">'
                     f'{wrect(bx, 120, 84, 52, col, col, 1.6, 6, seed=31+i)}'
                     f'<text x="{bx+42:.0f}" y="152" font-family="{FONT_K}" font-size="18" '
                     f'fill="#FFFDF6" text-anchor="middle" font-weight="700">{esc(txt)}</text></g>')
        # 橡皮章
        o.append(self.stamp(W - M - 92, 54, 48, [("元旦", 21), ("2027", 18), ("1.1-1.3", 14)],
                             "#B4452F", rot=-11))
        o.append(corner_marks(MAP_X, 0, W - 120, 208, "#B9A57C", seed=13, op=0.55))
        o.append(doodle_star(W - M - 402, 96, 12, "#C08A1C", op=0.58))
        o.append(doodle_star(MAP_X + 44, 190, 8, "#B4452F", op=0.45))
        o.append('</g>')
        return "".join(o), 208 + 20

    # ---------------------------------------------------------- 时间轴
    def timeline(self):
        o = []
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(TL_X, TL_Y, TL_W, TL_H, self.panel, "#B9A57C", 2.2, 16, seed=55)}</g>')
        o.append(self.tape(TL_X + 24, TL_Y - 14, 96, 28, "#E0B24C", -5, 0.55, 21))
        o.append(corner_marks(TL_X, TL_Y, TL_W, TL_H, "#B9A57C", seed=55, op=0.5))
        o.append(squiggle(TL_X + 24, TL_Y + 62, TL_X + 206, TL_Y + 62, "#B4452F", 2.2,
                          seed=58, op=0.62))
        o.append(f'<text x="{TL_X+26}" y="{TL_Y+52}" font-family="{FONT_K}" font-size="24" '
                 f'fill="{self.ink}" font-weight="700">三日手账时间轴</text>')
        o.append(f'<text x="{TL_X+232}" y="{TL_Y+52}" font-family="{FONT_B}" font-size="14" '
                 f'fill="{self.ink2}">每格为一段行程，纸条下方为起始时间（24 小时制），纸条之间箭头为转场车程</text>')
        gx, gw = TL_X + 152, TL_W - 194
        for i, (dn, col, dname, segs) in enumerate(TL_DAYS):
            ry = TL_Y + 96 + i * 76
            o.append(f'<g transform="translate(0 {ry})">')
            # 日期徽章
            o.append(f'<g transform="rotate({-3+i*3} {TL_X+62:.0f} 20)">'
                     f'{wrect(TL_X+22, -12, 84, 46, col, col, 1.6, 8, seed=41+i)}'
                     f'<text x="{TL_X+64:.0f}" y="18" font-family="{FONT_M}" font-size="18" '
                     f'fill="#FFFDF6" text-anchor="middle" font-weight="700">D{dn}</text></g>')
            o.append(f'<circle cx="{TL_X+64}" cy="-13" r="5.5" fill="#8A6A48" '
                     f'stroke="#FFFDF6" stroke-width="1.2" filter="url(#pen2)"/>')
            _dp = dname.split(" · ", 1)
            _d1 = _dp[0]
            _d2 = _dp[1] if len(_dp) > 1 else ""
            o.append(f'<text x="{TL_X+18}" y="50" font-family="{FONT_B}" font-size="10.5" '
                     f'fill="{self.ink2}">{esc(_d1)}</text>')
            if _d2:
                o.append(f'<text x="{TL_X+18}" y="63" font-family="{FONT_B}" font-size="10.5" '
                         f'fill="{self.ink2}">{esc(_d2)}</text>')
            nseg = len(segs)
            slot = gw / nseg
            gap = 14
            curx = gx
            for j, seg in enumerate(segs):
                a, b, name, sub = seg[:4]
                mode = seg[4] if len(seg) > 4 else "car"
                bw = slot - gap
                x1, x2 = curx, curx + bw
                cx = (x1 + x2) / 2
                fsz, subt = fit_block(x1, x2, name, sub)
                o.append(f'<g transform="rotate({-0.6 if j%2 else 0.6:.1f} {cx:.1f} 20)">'
                         f'{wrect(x1, 0, bw, 40, col, col, 1.4, 7, seed=int(a*10)+dn)}'
                         f'<text x="{x1+4:.1f}" y="54" font-family="{FONT_M}" font-size="11" '
                         f'fill="{col}" font-weight="700">{B.hhmm(a)}</text>'
                         f'<text x="{cx:.1f}" y="{19 if subt else 26}" font-family="{FONT_K}" '
                         f'font-size="{fsz:.1f}" fill="#FFFDF6" text-anchor="middle" '
                         f'font-weight="700">{esc(name)}</text>')
                if subt:
                    o.append(f'<text x="{cx:.1f}" y="34" font-family="{FONT_B}" '
                             f'font-size="11.5" fill="#FFFDF6" text-anchor="middle" '
                             f'opacity="0.9">{esc(subt)}</text>')
                o.append('</g>')
                if j < nseg - 1:
                    nx1 = x2 + gap
                    mc = B.mode_color(mode, dark=(self.key == "b"))
                    o.append(f'<path d="M {x2:.1f} 20 L {nx1:.1f} 20" stroke="{mc}" '
                             f'stroke-width="2" stroke-dasharray="4 3" marker-end="url(#ah)"/>')
                    if mode in B.MODES and gap >= 18:
                        mx = (x2 + nx1) / 2
                        bgc = "#0E1420" if self.key == "b" else "#FFFDF6"
                        o.append(f'<circle cx="{mx:.1f}" cy="20" r="8" fill="{bgc}" '
                                 f'stroke="{mc}" stroke-width="1.2"/>')
                        o.append(B.mode_icon(mode, mx, 20, 12, mc, self.key == "b"))
                curx = nx1 if j < nseg - 1 else x2
            o.append('</g>')
            used = []
            for seg in segs:
                mm = seg[4] if len(seg) > 4 else "car"
                if mm in B.MODES and mm not in used:
                    used.append(mm)
            if used:
                lx = TL_X + 24
                ly = TL_Y + TL_H - 13
                o.append(f'<text x="{lx}" y="{ly}" font-family="{FONT_B}" font-size="12" '
                         f'fill="{self.ink2}">交通方式</text>')
                lx += 76
                for mm in used:
                    mc = B.mode_color(mm, dark=(self.key == "b"))
                    o.append(B.mode_icon(mm, lx + 9, ly - 5, 13, mc, self.key == "b"))
                    o.append(f'<text x="{lx+20}" y="{ly}" font-family="{FONT_B}" font-size="12" '
                             f'fill="{self.ink2}">{esc(B.mode_name(mm))}</text>')
                    lx += 20 + len(B.mode_name(mm)) * 13 + 14
        return "".join(o)

    # ---------------------------------------------------------- 地图
    def map(self):
        o = []
        ox, oy = MAP_X, MAP_Y
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(MAP_X, MAP_Y, MAP_W, MAP_H, "#F7EFDA", "#B9A57C", 2.4, 16, seed=77)}</g>')
        o.append(corner_marks(MAP_X, MAP_Y, MAP_W, MAP_H, "#B9A57C", seed=77, op=0.5))
        o.append(doodle_tree(ox + 52, oy + 150, "#8FAE74", op=0.55))
        o.append(doodle_tree(ox + 878, oy + 470, "#8FAE74", op=0.45))
        # 长江：多条蜡笔线叠涂
        for k, (sw, op) in enumerate([(13, 0.16), (8, 0.20), (3.6, 0.34)]):
            o.append(squiggle(ox + 118, oy + 20, ox + 470, oy + 470, "#7FA8C4", sw,
                              seed=200 + k, op=op))
            o.append(squiggle(ox + 470, oy + 470, ox + 596, oy + 700, "#7FA8C4", sw,
                              seed=210 + k, op=op))
        o.append(f'<text x="{ox+252}" y="{oy+498}" font-family="{FONT_K}" font-size="19" '
                 f'fill="#4E7C96" transform="rotate(58 {ox+252} {oy+498})">长江</text>')
        # 玄武湖
        o.append(f'<path d="M {ox+566} {oy+212} q 32 -17 64 -4 q 26 12 8 30 q -32 21 -74 6 '
                 f'q -17 -17 2 -32 z" fill="#A9D4E4" stroke="#6FA6BD" stroke-width="2.2" '
                 f'filter="url(#pen2)"/>')
        # 紫金山
        o.append(f'<path d="M {ox+760} {oy+196} q 20 -34 44 -10 q 20 20 -4 34 q -30 14 -40 -24 z" '
                 f'fill="#CBDDB2" stroke="#8FAE74" stroke-width="2" filter="url(#pen2)"/>')
        o.append(f'<text x="{ox+820}" y="{oy+172}" font-family="{FONT_K}" font-size="12.5" '
                 f'fill="#5F7A4A">紫金山</text>')
        # 上海邮票角标
        sx, sy, sw_, sh_ = ox + 930, oy + 22, 178, 112
        o.append(f'<g transform="rotate(3 {sx+sw_/2:.0f} {sy+sh_/2:.0f})" filter="url(#shs)">'
                 f'<rect x="{sx}" y="{sy}" width="{sw_}" height="{sh_}" fill="#FFFDF6" '
                 f'stroke="#B9A57C" stroke-width="2" filter="url(#pen2)"/>'
                 f'<rect x="{sx+8}" y="{sy+8}" width="{sw_-16}" height="{sh_-34}" fill="#DDE7EA" '
                 f'stroke="#9FB3BC" stroke-width="1.4" stroke-dasharray="5 4" filter="url(#pen2)"/>'
                 f'<text x="{sx+sw_/2:.0f}" y="{sy+52}" font-family="{FONT_K}" font-size="17" '
                 f'fill="#6B6152" text-anchor="middle" font-weight="700">上海松江</text>'
                 f'<path d="M {sx+sw_/2:.0f} {sy+62} L {sx+sw_/2:.0f} {sy+92}" stroke="#B4452F" '
                 f'stroke-width="2.6" marker-end="url(#ah)" filter="url(#pen2)"/>'
                 f'<text x="{sx+sw_/2:.0f}" y="{sy+102}" font-family="{FONT_B}" font-size="11" '
                 f'fill="#9C8F7A" text-anchor="middle">出发地 · 沿高速西南行</text></g>')
        # 路线
        pos = {n[0]: (n[1], n[2]) for n in MAP_NODES}
        for route in MAP_ROUTES:
            a, b, col, lab, t, off = route[:6]
            mode = route[6] if len(route) > 6 else "car"
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            dash = B.MODE_DASH.get(mode, "11 8")
            if mode == "flight":
                pts = B.arc_points(x1, y1, x2, y2, lift=54)
                segs_path = " L ".join("%.1f %.1f" % p for p in pts)
                lx, ly = pts[len(pts)//2][0], pts[len(pts)//2][1] + off
            else:
                segs_path = "%.1f %.1f L %.1f %.1f" % (x1, y1, x2, y2)
                lx, ly = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + off
            o.append(f'<path d="M {segs_path}" fill="none" stroke="{col}" stroke-width="3.4" '
                     f'stroke-linecap="round" stroke-dasharray="{dash}" filter="url(#pen2)"/>')
            dx, dy = x2 - x1, y2 - y1
            L = math.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L
            ex, ey = x2 - ux * 20, y2 - uy * 20
            o.append(f'<path d="M {ex-uy*7:.1f} {ey+ux*7:.1f} L {x2-ux*3:.1f} {y2-uy*3:.1f} '
                     f'L {ex+uy*7:.1f} {ey-ux*7:.1f}" fill="none" stroke="{col}" stroke-width="3.4" '
                     f'stroke-linecap="round" stroke-linejoin="round" filter="url(#pen2)"/>')
            lw = sum(wid(c, 13.5) for c in lab) + 18
            o.append(f'<g transform="rotate(-2 {lx:.0f} {ly:.0f})" filter="url(#shs)">'
                     f'<rect x="{lx-lw/2:.0f}" y="{ly-12:.0f}" width="{lw:.0f}" height="24" rx="12" '
                     f'fill="#FFFDF6" stroke="{col}" stroke-width="1.4" filter="url(#pen2)"/>'
                     f'<text x="{lx:.0f}" y="{ly+5:.0f}" font-family="{FONT_B}" font-size="13.5" '
                     f'fill="{col}" text-anchor="middle" font-weight="700">{esc(lab)}</text></g>')
        # 节点
        for num, x, y, name, col in MAP_NODES:
            if num == 1:
                continue
            o.append(f'<g filter="url(#shs)">'
                     f'<circle cx="{x}" cy="{y}" r="18" fill="{col}" stroke="#FFFDF6" '
                     f'stroke-width="3.4" filter="url(#pen2)"/></g>')
            o.append(f'<text x="{x}" y="{y+7}" font-family="{FONT_M}" font-size="16" fill="#FFFDF6" '
                     f'text-anchor="middle" font-weight="700">{num}</text>')
            anchor, tx, ty = "middle", x, y + 37
            if x > 720:
                anchor, tx = "end", x - 22
            elif x < 400:
                anchor, tx = "start", x + 22
            if num == 5:
                anchor, tx, ty = "start", x + 22, y + 6
            elif num == 8:
                anchor, tx, ty = "start", x + 22, y - 22
            elif y < 110:
                ty = y - 24
            o.append(f'<text x="{tx}" y="{ty}" font-family="{FONT_K}" font-size="16" '
                     f'fill="{self.ink}" text-anchor="{anchor}" font-weight="700">{esc(name)}</text>')
        # 图例票根
        lx, ly = MAP_X + 22, MAP_Y + MAP_H - 92
        o.append(f'<g filter="url(#shs)">'
                 f'{wrect(lx - 12, ly - 28, 340, 84, "#FFFDF6", "#B9A57C", 1.6, 8, seed=91)}</g>')
        o.append(stamp_perforation(lx - 18, ly - 34, 352, 96, "#C9B27A", step=13, op=0.6))
        for i, t in enumerate(["Day 1 抵达夜游", "Day 2 淘石放电", "Day 3 室内湖景"]):
            o.append(squiggle(lx, ly + i * 22, lx + 30, ly + i * 22, DAYS[i], 3.4, seed=70 + i))
            o.append(f'<text x="{lx+40}" y="{ly+i*22+6}" font-family="{FONT_B}" font-size="14" '
                     f'fill="{self.ink}">{esc(t)}</text>')
        o.append(f'<text x="{lx}" y="{ly+72}" font-family="{FONT_B}" font-size="12" fill="#A99775">'
                 f'示意图，非等比地理图，仅示点位与先后</text>')
        # 四向罗盘：东南西北。右上空处，避开节点与图例
        nx, ny = MAP_X + MAP_W - 96, MAP_Y + MAP_H - 96
        o.append(f'<circle cx="{nx}" cy="{ny}" r="53" fill="none" stroke="#B9A57C" '
                 f'stroke-width="1.4" stroke-dasharray="3 5" opacity="0.72" filter="url(#pen2)"/>')
        o.append(f'<circle cx="{nx}" cy="{ny}" r="46" fill="#FFFDF6" fill-opacity="0.9" '
                 f'stroke="#B9A57C" stroke-width="1.8" filter="url(#pen2)"/>')
        o.append(f'<circle cx="{nx}" cy="{ny}" r="5" fill="#7B6E56"/>')
        o.append(f'<path d="M {nx} {ny-40} L {nx+8} {ny-8} L {nx} {ny-14} L {nx-8} {ny-8} Z" '
                 f'fill="#C0392B" filter="url(#pen2)"/>')
        o.append(f'<path d="M {nx} {ny+40} L {nx+8} {ny+8} L {nx} {ny+14} L {nx-8} {ny+8} Z" '
                 f'fill="#7B6E56" filter="url(#pen2)"/>')
        o.append(f'<path d="M {nx-40} {ny} L {nx-8} {ny+8} L {nx-14} {ny} L {nx-8} {ny-8} Z" '
                 f'fill="#7B6E56" filter="url(#pen2)"/>')
        o.append(f'<path d="M {nx+40} {ny} L {nx+8} {ny+8} L {nx+14} {ny} L {nx+8} {ny-8} Z" '
                 f'fill="#7B6E56" filter="url(#pen2)"/>')
        for dx, dy, t in ((0, -50, "北"), (0, 66, "南"), (-58, 6, "西"), (58, 6, "东")):
            o.append(f'<text x="{nx+dx}" y="{ny+dy}" font-family="{FONT_K}" font-size="16" '
                     f'fill="{self.ink}" text-anchor="middle" font-weight="700">{t}</text>')
        return "".join(o)

    # ---------------------------------------------------------- 卡片
    def card_layout(self, st):
        rows = []
        for lb, txt in st["info"]:
            lines = wrap(txt, TXT_W - 118, 14.5)
            rh = max(28, len(lines) * 20 + 8)
            rows.append((lb, lines, rh))
        al = wrap(st["allergy"], TXT_W - 2 * BOX_PAD_X, 13)
        etq = wrap(str(st.get("etiquette") or ""), TXT_W - 2 * BOX_PAD_X, 13) if st.get("etiquette") else []
        _, strip_h = icon_strip(st.get("icons"), TXT_X, 0, TXT_W, st["color"], dark=False)
        y = 44 + 46 + (strip_h + 4 if strip_h else 0) + sum(rh for _, _, rh in rows)
        y += box_height(len(al)) + 10 + (box_height(len(etq)) + 10 if etq else 0)
        h = max(y + 20, 322)
        return rows, al, etq, h

    def card(self, st, idx):
        col = st["color"]
        rows, al, etq, h = self.card_layout(st)
        o = [f'<g transform="translate(0 0)">']
        o.append('<g>')
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(CARD_X, 0, CARD_W, h, self.panel, "#B9A57C", 2, 14, seed=idx*7+3)}</g>')
        o.append(corner_marks(CARD_X, 0, CARD_W, h, "#B9A57C", seed=idx*7+3, op=0.42))
        # 拍立得照片
        px, py, pw, ph = CARD_X + 22, 20, IMG_W, 252
        o.append(f'<g filter="url(#shs)">'
                 f'<rect x="{px}" y="{py}" width="{pw}" height="{ph+30}" rx="4" fill="#FFFDF6" '
                 f'stroke="#CBBFA0" stroke-width="1.6" filter="url(#pen2)"/></g>')
        o.append(photo_corners(px, py, pw, ph + 30, col, seed=idx))
        cid = f"ja{idx}"
        o.append(f'<clipPath id="{cid}"><rect x="{px+10}" y="{py+10}" width="{pw-20}" '
                 f'height="{ph-10}" rx="3"/></clipPath>')
        if st["img"] and B.art_exists(st["img"]):
            o.append(f'<image x="{px+10}" y="{py+10}" width="{pw-20}" height="{ph-10}" '
                     f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})" '
                     f'href="{img_b64(st["img"], self.key)}"/>')
        else:
            o.append(f'<g clip-path="url(#{cid})">'
                     f'{placeholder_svg(self.key, st.get("ph"), px+10, py+10, pw-20, ph-10, col)}</g>')
        o.append(f'<text x="{px+pw/2:.0f}" y="{py+ph+18}" font-family="{FONT_K}" font-size="14" '
                 f'fill="{self.ink2}" text-anchor="middle">{esc(st["title"])}</text>')
        # 时间章（固定角度与位置，保持各卡片对齐）
        o.append(self.stamp(px + 58, py + 52, 34, [(st["time"], 14)], col, rot=-9))
        # 标题
        ty = 44
        tw = sum(wid(c, 27) for c in st["title"])
        o.append(self.highlighter(TXT_X - 4, ty + 2, min(360, tw + 12), "#F3D46A", 13, seed=idx))
        o.append(self.highlighter(TXT_X + 4, ty + 7, min(330, tw), "#F8E7AD", 6, seed=idx + 50))
        o.append(f'<text x="{TXT_X}" y="{ty}" font-family="{FONT_K}" font-size="27" '
                 f'fill="{self.ink}" font-weight="700">{esc(st["title"])}</text>')
        if st.get("tag"):
            chip, cw, ch = self.chip(TXT_X + tw + 34, ty - 26, st["tag"], col, 14)
            o.append(chip)
        o.append(f'<text x="{TXT_X}" y="{ty+26}" font-family="{FONT_B}" font-size="13.5" '
                 f'fill="{self.ink2}">{esc(st["sub"])}</text>')
        # 手绘图标带，短值代替描述文字
        y = ty + 46
        strip, strip_h = icon_strip(st.get("icons"), TXT_X, y, TXT_W, col, dark=False)
        o.append(strip)
        y += strip_h + 4
        # 信息行
        for lb, lines, rh in rows:
            o.append(ICON.icon(icon_for_label(lb), TXT_X + 12, y + 10, 20, col, filt="pen2"))
            chip, cw, ch = self.chip(TXT_X + 28, y - 4, lb, col, 14)
            o.append(chip)
            for i, ln in enumerate(lines):
                o.append(f'<text x="{TXT_X+cw+40}" y="{y+13+i*20}" font-family="{FONT_B}" '
                         f'font-size="14.5" fill="#4A4234">{esc(ln)}</text>')
            y += rh
        # 过敏提醒框
        ab, ah = reminder_box(y, "! 过敏提醒", al, dark=False, kind="allergy")
        o.append(ab)
        y += ah + 10
        # 场所礼仪框
        if etq:
            eb, _ = reminder_box(y, "场所礼仪 · 衣着与红线", etq, dark=False, kind="etiquette")
            o.append(eb)
        o.append('</g></g>')
        return "".join(o), h

    # ---------------------------------------------------------- 清单
    def tips(self, y0):
        left = [
            "酒店停车是否免费，电话 +86 25 5281 1888",
            "酒店要求无烟无宠房型，撤走房内毛绒玩具",
            "雨花石公园元旦营业时间与停车，025-57580009",
            "3 岁儿童安全座椅",
            "银杏湖公众号订票，1 月 1 日开园时间看公告",
            "给孩子备雪地鞋与厚手套，冰雪世界必须穿鞋套",
            "科技馆带全员身份证或公众号二维码，025-58076111",
        ]
        right = [
            "12 月 26 日 18:00 预约南博 1 月 3 日上午场",
            "向儿科医生确认抗组胺药剂量并带足三天量",
            "备齐无香湿巾、生理盐水洗鼻、儿童口罩、替换衣物",
            "打印 3 份过敏史提示卡，同行长辈各带一份",
            "急诊：南京市儿童医院广州路院区 025-83117500",
            "ETC 正常，导航设为避开拥堵",
            "南博与科技馆周一二闭馆，核对每日开放安排",
        ]
        n = max(len(left), len(right))
        body_top = 66
        rowh = 27
        ph = body_top + n * rowh + 30
        o = []
        o.append(f'<g transform="translate(0 {y0})">')
        o.append(f'<g filter="url(#sh)">{wrect(CARD_X, 0, CARD_W, ph, self.panel, "#B9A57C", 2, 14, seed=181)}</g>')
        o.append(corner_marks(CARD_X, 0, CARD_W, ph, "#B9A57C", seed=181, op=0.45))
        o.append(doodle_star(MAP_X + 250, 26, 11, "#C08A1C", op=0.55))
        o.append(self.highlighter(MAP_X - 2, 14, 214, "#F3D46A", 14, seed=181))
        o.append(f'<text x="{MAP_X}" y="36" font-family="{FONT_K}" font-size="26" fill="{self.ink}" '
                 f'font-weight="700">出发前确认清单</text>')
        for ci, col in enumerate([left, right]):
            x = MAP_X + 8 + ci * ((W - 120) / 2)
            hd = "必办" if ci == 0 else "复核"
            chip, cw, ch = self.chip(x, 46, hd, self.accent[ci], 15)
            o.append(chip)
            for i, t in enumerate(col):
                yy = body_top + 8 + i * rowh
                o.append(f'<g transform="translate({x} {yy})">'
                         f'<rect x="2" y="2" width="16" height="16" rx="2" fill="none" '
                         f'stroke="{self.accent[ci]}" stroke-width="2.2" filter="url(#pen2)"/>'
                         f'<text x="30" y="16" font-family="{FONT_B}" font-size="15" fill="#3E362A">'
                         f'{esc(t)}</text></g>')
        o.append('</g>')
        return "".join(o), ph

    # ---------------------------------------------------------- 信源
    def footer(self, y0):
        colw = (W - 120) / 2 - 14
        half = (len(SOURCES) + 1) // 2
        note = ("平台报价与游客反馈均为参考，以现场公示、电话确认和实时导航为准。"
                "用药剂量须由医生按孩子体重确定。生成日期 2026 年 12 月 15 日。")
        col_end = []
        for ci in range(2):
            sub = SOURCES[ci * half:(ci + 1) * half]
            yy = 70
            for (n, t, u, d) in sub:
                yy += 18 + len(wrap(d, colw - 30, 13)) * 16 + 10
            col_end.append(yy)
        sep = max(col_end) + 10
        nlines = wrap(note, W - 190, 13)
        boxh = 44 + len(nlines) * 20
        ph = sep + 18 + boxh + 28
        o = []
        o.append(f'<g transform="translate(0 {y0})">')
        o.append(f'<g filter="url(#sh)">{wrect(CARD_X, 0, CARD_W, ph, self.panel, "#B9A57C", 2, 14, seed=191)}</g>')
        o.append(corner_marks(CARD_X, 0, CARD_W, ph, "#B9A57C", seed=191, op=0.45))
        o.append(doodle_star(MAP_X + 196, 26, 10, "#B4452F", op=0.5))
        o.append(self.highlighter(MAP_X - 2, 14, 158, "#F3D46A", 14, seed=191))
        o.append(f'<text x="{MAP_X}" y="36" font-family="{FONT_K}" font-size="26" fill="{self.ink}" '
                 f'font-weight="700">信息来源</text>')
        for ci in range(2):
            sub = SOURCES[ci * half:(ci + 1) * half]
            x = MAP_X + 6 + ci * ((W - 120) / 2)
            yy = 70
            for (n, t, u, d) in sub:
                o.append(f'<circle cx="{x+7}" cy="{yy-4}" r="5" fill="{self.accent[ci]}"/>')
                o.append(f'<text x="{x+20}" y="{yy}" font-family="{FONT_B}" font-size="13.5" '
                         f'fill="#3E362A"><tspan font-weight="800">{n}</tspan> {esc(t)}</text>')
                for li, ln in enumerate(wrap(d, colw - 30, 13)):
                    o.append(f'<text x="{x+20}" y="{yy+18+li*16}" font-family="{FONT_B}" font-size="13" '
                             f'fill="#4A4234">{esc(ln)}</text>')
                yy += 18 + len(wrap(d, colw - 30, 13)) * 16 + 10
        o.append(f'<path d="M {MAP_X+6} {sep} L {MAP_X+W-120} {sep}" stroke="#B9A57C" stroke-width="1.6"/>')
        o.append(f'<g transform="rotate(-0.4 {W/2:.0f} {sep+18+boxh/2:.0f})">'
                 f'{wrect(MAP_X+6, sep+14, W-132, boxh, "#F7EED2", "#C9B27A", 1.4, 9, seed=193)}</g>')
        o.append(f'<circle cx="{MAP_X+24}" cy="{sep+36}" r="9" fill="#C08A1C" filter="url(#pen2)"/>')
        o.append(f'<text x="{MAP_X+24}" y="{sep+40}" font-family="{FONT_B}" font-size="12" '
                 f'fill="#FFFDF6" text-anchor="middle" font-weight="700">!</text>')
        for i, ln in enumerate(nlines):
            o.append(f'<text x="{MAP_X+42}" y="{sep+40+i*20}" font-family="{FONT_B}" font-size="13" '
                     f'fill="#4A4234">{esc(ln)}</text>')
        o.append('</g>')
        return "".join(o), ph

    def page_svg(self, body, h):
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}">
{self.defs()}
{self.paper_bg(h)}
{body}
<text x="{M}" y="{h-18}" font-family="{FONT_B}" font-size="13" fill="#A99775">南京元旦手绘自驾手账 · 复古旅行拼贴风</text>
</svg>"""


# ================================================================= 风格 B 霓虹
class Marker:
    key = "b"
    paper = "#0B0F16"
    panel = "#141B27"
    ink = "#E9F0F8"
    ink2 = "#8CA0B8"
    accent = ["#38E1FF", "#FFD84D", "#6EF2A0", "#FF6B8A", "#B08CFF"]

    def defs(self):
        return """
<defs>
  <filter id="pen" x="-6%" y="-6%" width="112%" height="112%">
    <feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="3" seed="11" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="2.6" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="pen2" x="-6%" y="-6%" width="112%" height="112%">
    <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="31" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="1.6" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="4" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="glows" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="2.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <marker id="ah" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M1 1 L11 6 L1 11 z" fill="context-stroke"/>
  </marker>
  <pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse">
    <path d="M34 0 L0 0 0 34" fill="none" stroke="#1E2A3C" stroke-width="1"/>
  </pattern>
  <pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1.1" fill="#22304A" opacity="0.9"/>
  </pattern>
  <linearGradient id="coverglow" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#38E1FF" stop-opacity="0.30"/>
    <stop offset="55%" stop-color="#B08CFF" stop-opacity="0.16"/>
    <stop offset="100%" stop-color="#FF6B8A" stop-opacity="0.24"/>
  </linearGradient>
</defs>"""

    def _stars(self, off, ph, total):
        o = []
        rnd = random.Random(2027)
        for cy in range(90, total, 210):
            cx = 70 + rnd.randint(0, W - 140)
            r = 4 + rnd.randint(0, 5)
            if off - 30 <= cy <= off + ph + 30:
                o.append(doodle_star(cx, cy, r, "#38E1FF", dark=True, op=0.22))
        return "".join(o)

    def _bg_streaks(self, off, ph, total):
        o = []
        for cy in range(320, total, 1400):
            if off - 120 <= cy <= off + ph + 120:
                o.append(f'<path d="M 80 {cy} Q 620 {cy-70:.0f} 1160 {cy+20:.0f}" '
                         f'fill="none" stroke="#B08CFF" stroke-width="18" stroke-linecap="round" '
                         f'opacity="0.045" filter="url(#glow)"/>')
        return "".join(o)

    def paper_bg(self, h):
        o = [f'<rect width="{W}" height="{h}" fill="{self.paper}"/>']
        o.append(f'<rect width="{W}" height="{h}" fill="url(#grid)" opacity="0.85"/>')
        o.append(f'<rect width="{W}" height="{h}" fill="url(#dots)" opacity="0.6"/>')
        o.append(f'<ellipse cx="{W*0.18:.0f}" cy="120" rx="520" ry="230" fill="url(#coverglow)" '
                 f'opacity="0.55" filter="url(#glow)"/>')
        o.append(f'<ellipse cx="{W*0.88:.0f}" cy="{h-260:.0f}" rx="460" ry="260" '
                 f'fill="url(#coverglow)" opacity="0.38" filter="url(#glow)"/>')
        o.append(self._bg_streaks(0, h, h))
        o.append(self._stars(0, h, h))
        return "".join(o)


    def paper_bg_slice(self, off, ph, total):
        o = [f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="{self.paper}"/>',
             f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="url(#grid)" opacity="0.85"/>',
             f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="url(#dots)" opacity="0.6"/>',
             f'<ellipse cx="{W*0.18:.0f}" cy="120" rx="520" ry="230" fill="url(#coverglow)" '
             f'opacity="0.55" filter="url(#glow)"/>',
             f'<ellipse cx="{W*0.88:.0f}" cy="{total-260:.0f}" rx="460" ry="260" '
             f'fill="url(#coverglow)" opacity="0.38" filter="url(#glow)"/>']
        o.append(self._bg_streaks(off, ph, total))
        o.append(self._stars(off, ph, total))
        return "".join(o)

    def chip(self, x, y, text, color, fs=14):
        w = sum(wid(c, fs) for c in text) + 20
        h = fs + 12
        o = [f'<g filter="url(#glows)">'
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2:.0f}" fill="{color}" '
             f'fill-opacity="0.12" stroke="{color}" stroke-width="1.6" filter="url(#pen2)"/></g>',
             f'<text x="{x+w/2:.0f}" y="{y+h/2+fs*0.36:.0f}" font-family="{FONT_B}" '
             f'font-size="{fs}" fill="{color}" text-anchor="middle" font-weight="700">'
             f'{esc(text)}</text>']
        return "".join(o), w, h

    def cover(self, y0):
        o = [f'<g transform="translate(0 {y0})">']
        o.append(f'<rect x="{MAP_X}" y="0" width="{W-120}" height="212" rx="14" fill="{self.panel}" '
                 f'stroke="#2A3A52" stroke-width="2" filter="url(#pen2)"/>')
        o.append(f'<rect x="{MAP_X}" y="0" width="{W-120}" height="212" rx="14" fill="url(#coverglow)" '
                 f'opacity="0.30"/>')
        # 顶部霓虹条
        o.append(f'<path d="M {MAP_X+30} 14 L {MAP_X+250} 14" stroke="#38E1FF" stroke-width="6" '
                 f'stroke-linecap="round" filter="url(#glow)"/>')
        o.append(f'<path d="M {MAP_X+262} 14 L {MAP_X+400} 14" stroke="#FF6B8A" stroke-width="6" '
                 f'stroke-linecap="round" filter="url(#glow)"/>')
        o.append(brush_streak(MAP_X + 28, 22, 380, "#38E1FF", seed=11, op=0.24))
        o.append(doodle_star(MAP_X + 440, 20, 9, "#FFD84D", dark=True, op=0.72))
        o.append(corner_marks(MAP_X, 0, W - 120, 212, "#38E1FF", seed=12,
                              dark=True, op=0.48))
        o.append(f'<text x="{MAP_X+34}" y="76" font-family="{FONT_B}" font-size="50" fill="#FFFFFF" '
                 f'font-weight="800" letter-spacing="1">南京元旦 3 天 2 晚</text>')
        o.append(f'<text x="{MAP_X+36}" y="118" font-family="{FONT_B}" font-size="26" '
                 f'fill="#38E1FF" font-weight="700" filter="url(#glows)">手绘自驾手账 · 看景点 记路线</text>')
        o.append(f'<text x="{MAP_X+38}" y="152" font-family="{FONT_B}" font-size="15" fill="{self.ink2}">'
                 f'2027 年 1 月 1 日至 3 日 · 上海松江往返南京 · 外公外婆、父母、3 岁男宝</text>')
        o.append(f'<text x="{MAP_X+38}" y="178" font-family="{FONT_B}" font-size="14.5" fill="{self.ink2}">'
                 f'住南京滨江雅高瑞享酒店 2 间 2 晚 · 全程约 770 公里 · 含动物毛发过敏专项动线</text>')
        # 右侧霓虹数字块
        bx = W - M - 250
        o.append(f'<g filter="url(#glow)">'
                 f'<rect x="{bx}" y="34" width="216" height="146" rx="12" fill="#0E1420" '
                 f'stroke="#FFD84D" stroke-width="2" filter="url(#pen2)"/></g>')
        o.append(f'<text x="{bx+108}" y="92" font-family="{FONT_M}" font-size="42" fill="#FFD84D" '
                 f'text-anchor="middle" font-weight="700" filter="url(#glows)">2027</text>')
        o.append(f'<text x="{bx+108}" y="128" font-family="{FONT_B}" font-size="22" fill="#FFFFFF" '
                 f'text-anchor="middle" font-weight="700">元旦假期</text>')
        o.append(f'<text x="{bx+108}" y="160" font-family="{FONT_M}" font-size="17" fill="#6EF2A0" '
                 f'text-anchor="middle" font-weight="700">1.1 - 1.3</text>')
        o.append(corner_marks(bx, 34, 216, 146, "#FFD84D", seed=77, dark=True, op=0.75))
        o.append('</g>')
        return "".join(o), 212 + 20

    def timeline(self):
        o = []
        o.append(f'<rect x="{TL_X}" y="{TL_Y}" width="{TL_W}" height="{TL_H}" rx="14" fill="{self.panel}" '
                 f'stroke="#2A3A52" stroke-width="2" filter="url(#pen2)"/>')
        o.append(sketch_inner(TL_X, TL_Y, TL_W, TL_H, "#38E1FF", seed=55, dark=True))
        o.append(corner_marks(TL_X, TL_Y, TL_W, TL_H, "#38E1FF", seed=55,
                              dark=True, op=0.55))
        o.append(brush_streak(TL_X + 24, TL_Y + 58, 148, "#38E1FF", seed=21, op=0.35))
        o.append(f'<text x="{TL_X+26}" y="{TL_Y+50}" font-family="{FONT_B}" font-size="24" '
                 f'fill="#FFFFFF" font-weight="800">三日时间轴</text>')
        o.append(f'<text x="{TL_X+166}" y="{TL_Y+50}" font-family="{FONT_B}" font-size="14" '
                 f'fill="{self.ink2}">每格为一段行程，霓虹条下方为起始时间（24 小时制），条间箭头为转场车程</text>')
        gx, gw = TL_X + 152, TL_W - 194
        for i, (dn, col, dname, segs) in enumerate(TL_DAYS):
            ry = TL_Y + 92 + i * 76
            o.append(f'<g transform="translate(0 {ry})">')
            o.append(f'<text x="{TL_X+24}" y="18" font-family="{FONT_M}" font-size="18" fill="{col}" '
                     f'font-weight="700" filter="url(#glows)">DAY {dn}</text>')
            o.append(f'<circle cx="{TL_X+102}" cy="12" r="4" fill="{col}" '
                     f'filter="url(#glow)"/>')
            _dp = dname.split(" · ", 1)
            _d1 = _dp[0]
            _d2 = _dp[1] if len(_dp) > 1 else ""
            o.append(f'<text x="{TL_X+18}" y="30" font-family="{FONT_B}" font-size="10.5" '
                     f'fill="{self.ink2}">{esc(_d1)}</text>')
            if _d2:
                o.append(f'<text x="{TL_X+18}" y="43" font-family="{FONT_B}" font-size="10.5" '
                         f'fill="{self.ink2}">{esc(_d2)}</text>')
            nseg = len(segs)
            slot = gw / nseg
            gap = 14
            curx = gx
            for j, seg in enumerate(segs):
                a, b, name, sub = seg[:4]
                mode = seg[4] if len(seg) > 4 else "car"
                bw = slot - gap
                x1, x2 = curx, curx + bw
                cx = (x1 + x2) / 2
                fsz, subt = fit_block(x1, x2, name, sub)
                o.append(f'<g filter="url(#glows)">'
                         f'<rect x="{x1:.1f}" y="0" width="{bw:.1f}" height="42" rx="8" '
                         f'fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="1.8" '
                         f'filter="url(#pen2)"/></g>')
                o.append(f'<text x="{x1+4:.1f}" y="55" font-family="{FONT_M}" font-size="11" '
                         f'fill="{col}" font-weight="700">{B.hhmm(a)}</text>')
                o.append(f'<text x="{cx:.1f}" y="{19 if subt else 27}" font-family="{FONT_B}" '
                         f'font-size="{fsz:.1f}" fill="{col}" text-anchor="middle" '
                         f'font-weight="700">{esc(name)}</text>')
                if subt:
                    o.append(f'<text x="{cx:.1f}" y="34" font-family="{FONT_B}" font-size="11.5" '
                             f'fill="#B9C9DC" text-anchor="middle">{esc(subt)}</text>')
                if j < nseg - 1:
                    nx1 = x2 + gap
                    mc = B.mode_color(mode, dark=(self.key == "b"))
                    o.append(f'<path d="M {x2:.1f} 21 L {nx1:.1f} 21" stroke="{mc}" '
                             f'stroke-width="2" stroke-dasharray="4 3" marker-end="url(#ah)"/>')
                    if mode in B.MODES and gap >= 18:
                        mx = (x2 + nx1) / 2
                        o.append(f'<circle cx="{mx:.1f}" cy="21" r="8" fill="#0E1420" '
                                 f'stroke="{mc}" stroke-width="1.2"/>')
                        o.append(B.mode_icon(mode, mx, 21, 12, mc, True))
                curx = nx1 if j < nseg - 1 else x2
            o.append('</g>')
            used = []
            for seg in segs:
                mm = seg[4] if len(seg) > 4 else "car"
                if mm in B.MODES and mm not in used:
                    used.append(mm)
            if used:
                lx = TL_X + 24
                ly = TL_Y + TL_H - 13
                o.append(f'<text x="{lx}" y="{ly}" font-family="{FONT_B}" font-size="12" '
                         f'fill="{self.ink2}">交通方式</text>')
                lx += 76
                for mm in used:
                    mc = B.mode_color(mm, dark=True)
                    o.append(B.mode_icon(mm, lx + 9, ly - 5, 13, mc, True))
                    o.append(f'<text x="{lx+20}" y="{ly}" font-family="{FONT_B}" font-size="12" '
                             f'fill="{self.ink2}">{esc(B.mode_name(mm))}</text>')
                    lx += 20 + len(B.mode_name(mm)) * 13 + 14
        return "".join(o)

    def map(self):
        o = []
        ox, oy = MAP_X, MAP_Y
        o.append(f'<rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" rx="14" '
                 f'fill="#0E1420" stroke="#2A3A52" stroke-width="2" filter="url(#pen2)"/>')
        o.append(f'<rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" rx="14" '
                 f'fill="url(#dots)" opacity="0.5"/>')
        o.append(corner_marks(MAP_X, MAP_Y, MAP_W, MAP_H, "#38E1FF", seed=77,
                              dark=True, op=0.45))
        o.append(doodle_tree(ox + 52, oy + 150, "#6EF2A0", dark=True, op=0.34))
        o.append(doodle_tree(ox + 878, oy + 470, "#6EF2A0", dark=True, op=0.28))
        o.append(doodle_star(ox + 940, oy + 240, 6, "#38E1FF", dark=True, op=0.45))
        # 长江：发光折线
        river = [(ox + 118, oy + 20), (ox + 250, oy + 220), (ox + 400, oy + 470), (ox + 596, oy + 700)]
        pts = " L ".join(f"{a} {b}" for a, b in river)
        o.append(f'<path d="M {pts}" fill="none" stroke="#1E6E96" stroke-width="22" '
                 f'stroke-linecap="round" opacity="0.45" filter="url(#glow)"/>')
        o.append(f'<path d="M {pts}" fill="none" stroke="#38E1FF" stroke-width="3.4" '
                 f'stroke-linecap="round" opacity="0.85" filter="url(#pen2)"/>')
        o.append(f'<text x="{ox+252}" y="{oy+500}" font-family="{FONT_B}" font-size="18" '
                 f'fill="#38E1FF" transform="rotate(58 {ox+252} {oy+500})" filter="url(#glows)">长江</text>')
        # 玄武湖
        o.append(f'<path d="M {ox+566} {oy+212} q 32 -17 64 -4 q 26 12 8 30 q -32 21 -74 6 '
                 f'q -17 -17 2 -32 z" fill="#123A4C" stroke="#38E1FF" stroke-width="2" '
                 f'filter="url(#pen2)"/>')
        # 紫金山
        o.append(f'<path d="M {ox+760} {oy+196} q 20 -34 44 -10 q 20 20 -4 34 q -30 14 -40 -24 z" '
                 f'fill="#14321F" stroke="#6EF2A0" stroke-width="2" filter="url(#pen2)"/>')
        o.append(f'<text x="{ox+820}" y="{oy+172}" font-family="{FONT_B}" font-size="12.5" '
                 f'fill="#6EF2A0">紫金山</text>')
        # 上海角标
        sx, sy, sw_, sh_ = ox + 930, oy + 22, 178, 112
        o.append(f'<rect x="{sx}" y="{sy}" width="{sw_}" height="{sh_}" rx="10" fill="#0E1420" '
                 f'stroke="#FFD84D" stroke-width="1.8" filter="url(#pen2)"/>')
        o.append(f'<text x="{sx+sw_/2:.0f}" y="{sy+50}" font-family="{FONT_B}" font-size="17" '
                 f'fill="#FFD84D" text-anchor="middle" font-weight="700">上海松江</text>')
        o.append(f'<path d="M {sx+sw_/2:.0f} {sy+60} L {sx+sw_/2:.0f} {sy+94}" stroke="#FFD84D" '
                 f'stroke-width="2.6" marker-end="url(#ah)" filter="url(#pen2)"/>')
        o.append(f'<text x="{sx+sw_/2:.0f}" y="{sy+106}" font-family="{FONT_B}" font-size="11" '
                 f'fill="{self.ink2}" text-anchor="middle">出发地 · 沿高速西南行</text>')
        # 路线
        pos = {n[0]: (n[1], n[2]) for n in MAP_NODES}
        for route in MAP_ROUTES:
            a, b, col, lab, t, off = route[:6]
            mode = route[6] if len(route) > 6 else "car"
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            dash = B.MODE_DASH.get(mode, "10 7")
            if mode == "flight":
                pts = B.arc_points(x1, y1, x2, y2, lift=54)
                segs_path = " L ".join("%.1f %.1f" % p for p in pts)
                lx, ly = pts[len(pts)//2][0], pts[len(pts)//2][1] + off
            else:
                segs_path = "%.1f %.1f L %.1f %.1f" % (x1, y1, x2, y2)
                lx, ly = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + off
            glow = '<path d="M %s" fill="none" stroke="%s" stroke-width="7" opacity="0.30" '                    'stroke-linecap="round" filter="url(#glow)"/>'
            o.append(glow % (segs_path, col))
            o.append(f'<path d="M {segs_path}" fill="none" stroke="{col}" '
                     f'stroke-width="2.6" stroke-dasharray="{dash}" stroke-linecap="round" '
                     f'filter="url(#pen2)" opacity="0.95"/>')
            lw = sum(wid(c, 13) for c in lab) + 20
            o.append(f'<g filter="url(#glows)">'
                     f'<rect x="{lx-lw/2:.0f}" y="{ly-12:.0f}" width="{lw:.0f}" height="24" rx="12" '
                     f'fill="#0B0F16" stroke="{col}" stroke-width="1.4" filter="url(#pen2)"/></g>')
            o.append(f'<text x="{lx:.0f}" y="{ly+5:.0f}" font-family="{FONT_B}" font-size="13" '
                     f'fill="{col}" text-anchor="middle" font-weight="700">{esc(lab)}</text>')
        # 节点
        for num, x, y, name, col in MAP_NODES:
            if num == 1:
                continue
            o.append(f'<g filter="url(#glow)">'
                     f'<circle cx="{x}" cy="{y}" r="17" fill="#0B0F16" stroke="{col}" '
                     f'stroke-width="3" filter="url(#pen2)"/></g>')
            o.append(f'<text x="{x}" y="{y+6}" font-family="{FONT_M}" font-size="16" fill="{col}" '
                     f'text-anchor="middle" font-weight="700" filter="url(#glows)">{num}</text>')
            anchor, tx, ty = "middle", x, y + 37
            if x > 720:
                anchor, tx = "end", x - 22
            elif x < 400:
                anchor, tx = "start", x + 22
            if num == 5:
                anchor, tx, ty = "start", x + 22, y + 6
            elif num == 8:
                anchor, tx, ty = "start", x + 22, y - 22
            elif y < 110:
                ty = y - 24
            o.append(f'<text x="{tx}" y="{ty}" font-family="{FONT_B}" font-size="16" fill="#E9F0F8" '
                     f'text-anchor="{anchor}" font-weight="700">{esc(name)}</text>')
        # 图例
        lx, ly = MAP_X + 22, MAP_Y + MAP_H - 92
        o.append(f'<rect x="{lx-12}" y="{ly-28}" width="344" height="84" rx="10" fill="#0E1420" '
                 f'stroke="#2A3A52" stroke-width="1.6" filter="url(#pen2)"/>')
        o.append(corner_marks(lx - 12, ly - 28, 344, 84, "#38E1FF", seed=91,
                              dark=True, op=0.5))
        for i, t in enumerate(["Day 1 抵达夜游", "Day 2 淘石放电", "Day 3 室内湖景"]):
            o.append(f'<path d="M {lx} {ly+i*22} L {lx+30} {ly+i*22}" stroke="{DAYS[i]}" '
                     f'stroke-width="3.4" stroke-linecap="round"/>')
            o.append(f'<text x="{lx+40}" y="{ly+i*22+6}" font-family="{FONT_B}" font-size="14" '
                     f'fill="#E9F0F8">{esc(t)}</text>')
        o.append(f'<text x="{lx}" y="{ly+72}" font-family="{FONT_B}" font-size="12" fill="#5E7392">'
                 f'示意图，非等比地理图，仅示点位与先后</text>')
        # 四向罗盘：东南西北。右上空处，避开节点与图例
        nx, ny = MAP_X + MAP_W - 96, MAP_Y + MAP_H - 96
        o.append(f'<circle cx="{nx}" cy="{ny}" r="53" fill="none" stroke="#38E1FF" '
                 f'stroke-width="1.4" stroke-dasharray="3 5" opacity="0.55" '
                 f'filter="url(#glows)"/>')
        o.append(f'<circle cx="{nx}" cy="{ny}" r="46" fill="#0B0F16" fill-opacity="0.85" '
                 f'stroke="#2A3A52" stroke-width="1.8" filter="url(#pen2)"/>')
        o.append(f'<circle cx="{nx}" cy="{ny}" r="5" fill="#AEC4DE"/>')
        o.append(f'<path d="M {nx} {ny-40} L {nx+8} {ny-8} L {nx} {ny-14} L {nx-8} {ny-8} Z" '
                 f'fill="#38E1FF" filter="url(#pen2)"/>')
        o.append(f'<path d="M {nx} {ny+40} L {nx+8} {ny+8} L {nx} {ny+14} L {nx-8} {ny+8} Z" '
                 f'fill="#8CA0B8" filter="url(#pen2)"/>')
        o.append(f'<path d="M {nx-40} {ny} L {nx-8} {ny+8} L {nx-14} {ny} L {nx-8} {ny-8} Z" '
                 f'fill="#8CA0B8" filter="url(#pen2)"/>')
        o.append(f'<path d="M {nx+40} {ny} L {nx+8} {ny+8} L {nx+14} {ny} L {nx+8} {ny-8} Z" '
                 f'fill="#8CA0B8" filter="url(#pen2)"/>')
        for dx, dy, t in ((0, -50, "北"), (0, 66, "南"), (-58, 6, "西"), (58, 6, "东")):
            o.append(f'<text x="{nx+dx}" y="{ny+dy}" font-family="{FONT_B}" font-size="16" '
                     f'fill="#D4E0EE" text-anchor="middle" font-weight="700">{t}</text>')
        return "".join(o)

    def card_layout(self, st):
        rows = []
        for lb, txt in st["info"]:
            lines = wrap(txt, TXT_W - 118, 14.5)
            rh = max(28, len(lines) * 20 + 8)
            rows.append((lb, lines, rh))
        al = wrap(st["allergy"], TXT_W - 2 * BOX_PAD_X, 13)
        etq = wrap(str(st.get("etiquette") or ""), TXT_W - 2 * BOX_PAD_X, 13) if st.get("etiquette") else []
        _, strip_h = icon_strip(st.get("icons"), TXT_X, 0, TXT_W, st["color"], dark=True)
        y = 46 + 46 + (strip_h + 4 if strip_h else 0) + sum(rh for _, _, rh in rows)
        y += box_height(len(al)) + 10 + (box_height(len(etq)) + 10 if etq else 0)
        h = max(y + 20, 292)
        return rows, al, etq, h

    def card(self, st, idx):
        col = st["color"]
        rows, al, etq, h = self.card_layout(st)
        o = [f'<g transform="translate(0 0)">']
        o.append(f'<rect x="{CARD_X}" y="0" width="{CARD_W}" height="{h}" rx="14" fill="{self.panel}" '
                 f'stroke="#2A3A52" stroke-width="2" filter="url(#pen2)"/>')
        o.append(sketch_inner(CARD_X, 0, CARD_W, h, col, seed=idx * 7 + 3, dark=True))
        o.append(corner_marks(CARD_X, 0, CARD_W, h, col, seed=idx * 7 + 3,
                              dark=True, op=0.42))
        # 左侧霓虹边
        o.append(f'<g filter="url(#glow)"><rect x="{CARD_X+6}" y="18" width="6" height="{h-36}" '
                 f'rx="3" fill="{col}" filter="url(#pen2)"/></g>')
        # 图片
        px, py, pw, ph = CARD_X + 22, 20, IMG_W, 252
        cid = f"mb{idx}"
        o.append(f'<clipPath id="{cid}"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8"/></clipPath>')
        if st["img"] and B.art_exists(st["img"]):
            o.append(f'<image x="{px}" y="{py}" width="{pw}" height="{ph}" '
                     f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})" '
                     f'href="{img_b64(st["img"], "b")}"/>')
        else:
            o.append(f'<g clip-path="url(#{cid})">'
                     f'{placeholder_svg("b", st.get("ph"), px, py, pw, ph, col)}</g>')
        o.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" fill="none" '
                 f'stroke="{col}" stroke-width="2" filter="url(#pen2)"/>')
        o.append(corner_marks(px, py, pw, ph, col, seed=idx + 20, dark=True, op=0.85))
        # 时间码
        o.append(f'<rect x="{px+10}" y="{py+10}" width="96" height="34" rx="6" fill="#0B0F16" '
                 f'stroke="{col}" stroke-width="1.4" filter="url(#pen2)"/>')
        o.append(f'<text x="{px+58}" y="{py+34}" font-family="{FONT_M}" font-size="19" fill="{col}" '
                 f'text-anchor="middle" font-weight="700" filter="url(#glows)">{esc(st["time"])}</text>')
        # 序号
        o.append(f'<text x="{CARD_X+CARD_W-28}" y="42" font-family="{FONT_M}" font-size="30" '
                 f'fill="#1E2A3C" text-anchor="end" font-weight="700">{idx+1:02d}</text>')
        # 标题
        ty = 46
        tw = sum(wid(c, 26) for c in st["title"])
        o.append(f'<text x="{TXT_X}" y="{ty}" font-family="{FONT_B}" font-size="26" fill="#FFFFFF" '
                 f'font-weight="800">{esc(st["title"])}</text>')
        o.append(f'<path d="M {TXT_X} {ty+8} L {TXT_X+tw+16} {ty+8}" stroke="{col}" stroke-width="3" '
                 f'stroke-linecap="round" filter="url(#glow)"/>')
        o.append(brush_streak(TXT_X, ty + 10, min(340, tw + 16), col,
                              seed=idx + 9, op=0.22))
        if st.get("tag"):
            chip, cw, ch = self.chip(TXT_X + tw + 34, ty - 26, st["tag"], col, 14)
            o.append(chip)
        o.append(f'<text x="{TXT_X}" y="{ty+28}" font-family="{FONT_B}" font-size="13.5" '
                 f'fill="{self.ink2}">{esc(st["sub"])}</text>')
        # 手绘图标带，短值代替描述文字
        y = ty + 46
        strip, strip_h = icon_strip(st.get("icons"), TXT_X, y, TXT_W, col, dark=True)
        o.append(strip)
        y += strip_h + 4
        # 信息
        for lb, lines, rh in rows:
            o.append(ICON.icon(icon_for_label(lb), TXT_X + 12, y + 10, 20, col, filt="pen2"))
            chip, cw, ch = self.chip(TXT_X + 28, y - 4, lb, col, 14)
            o.append(chip)
            for i, ln in enumerate(lines):
                o.append(f'<text x="{TXT_X+cw+40}" y="{y+13+i*20}" font-family="{FONT_B}" '
                         f'font-size="14.5" fill="#D4E0EE">{esc(ln)}</text>')
            y += rh
        # 过敏提醒框
        ab, ah = reminder_box(y, "! 过敏提醒", al, dark=True, kind="allergy")
        o.append(ab)
        y += ah + 10
        # 场所礼仪框
        if etq:
            eb, _ = reminder_box(y, "场所礼仪 · 衣着与红线", etq, dark=True, kind="etiquette")
            o.append(eb)
        o.append('</g>')
        return "".join(o), h

    def tips(self, y0):
        left = [
            "酒店停车是否免费，电话 +86 25 5281 1888",
            "酒店要求无烟无宠房型，撤走房内毛绒玩具",
            "雨花石公园元旦营业时间与停车，025-57580009",
            "3 岁儿童安全座椅",
            "银杏湖公众号订票，1 月 1 日开园时间看公告",
            "给孩子备雪地鞋与厚手套，冰雪世界必须穿鞋套",
            "科技馆带全员身份证或公众号二维码，025-58076111",
        ]
        right = [
            "12 月 26 日 18:00 预约南博 1 月 3 日上午场",
            "向儿科医生确认抗组胺药剂量并带足三天量",
            "备齐无香湿巾、生理盐水洗鼻、儿童口罩、替换衣物",
            "打印 3 份过敏史提示卡，同行长辈各带一份",
            "急诊：南京市儿童医院广州路院区 025-83117500",
            "ETC 正常，导航设为避开拥堵",
            "南博与科技馆周一二闭馆，核对每日开放安排",
        ]
        n = max(len(left), len(right))
        body_top = 90
        rowh = 27
        ph = body_top + n * rowh + 26
        pad = 30
        cx = MAP_X + pad
        inner_w = (W - 120) - pad
        o = []
        o.append(f'<g transform="translate(0 {y0})">')
        o.append(f'<rect x="{CARD_X}" y="0" width="{CARD_W}" height="{ph}" rx="14" '
                 f'fill="{self.panel}" stroke="#2A3A52" stroke-width="2" filter="url(#pen2)"/>')
        o.append(sketch_inner(CARD_X, 0, CARD_W, ph, self.accent[2], seed=181, dark=True))
        o.append(corner_marks(CARD_X, 0, CARD_W, ph, self.accent[2], seed=181,
                              dark=True, op=0.48))
        o.append(f'<g filter="url(#glow)"><rect x="{CARD_X+6}" y="18" width="6" '
                 f'height="{ph-36}" rx="3" fill="{self.accent[2]}" filter="url(#pen2)"/></g>')
        o.append(f'<text x="{cx}" y="34" font-family="{FONT_B}" font-size="25" fill="#FFFFFF" '
                 f'font-weight="800">出发前确认清单</text>')
        o.append(f'<path d="M {cx} 42 L {cx+206} 42" stroke="{self.accent[2]}" stroke-width="3" '
                 f'stroke-linecap="round" filter="url(#glow)"/>')
        o.append(brush_streak(cx, 46, 190, self.accent[2], seed=181, op=0.24))
        o.append(doodle_star(cx + 260, 28, 8, self.accent[2], dark=True, op=0.6))
        for ci, col in enumerate([left, right]):
            x = cx + ci * (inner_w / 2)
            hd = "必办" if ci == 0 else "复核"
            chip, cw, ch = self.chip(x, 54, hd, self.accent[ci], 15)
            o.append(chip)
            for i, t in enumerate(col):
                yy = body_top + i * rowh
                o.append(f'<g transform="translate({x} {yy})">'
                         f'<rect x="2" y="2" width="16" height="16" rx="4" fill="none" '
                         f'stroke="{self.accent[ci]}" stroke-width="2.2" filter="url(#pen2)"/>'
                         f'<text x="30" y="16" font-family="{FONT_B}" font-size="15" fill="#D4E0EE">'
                         f'{esc(t)}</text></g>')
        o.append('</g>')
        return "".join(o), ph

    def footer(self, y0):
        pad = 30
        cx = MAP_X + pad
        inner_w = (W - 120) - pad
        colw = inner_w / 2 - 14
        half = (len(SOURCES) + 1) // 2
        note = ("平台报价与游客反馈均为参考，以现场公示、电话确认和实时导航为准。"
                "用药剂量须由医生按孩子体重确定。生成日期 2026 年 12 月 15 日。")
        col_end = []
        for ci in range(2):
            sub = SOURCES[ci * half:(ci + 1) * half]
            yy = 66
            for (n, t, u, d) in sub:
                yy += 18 + len(wrap(d, colw - 30, 13)) * 16 + 10
            col_end.append(yy)
        sep = max(col_end) + 10
        nlines = wrap(note, inner_w - 60, 13)
        ph = sep + 18 + 40 + len(nlines) * 20 + 26
        o = []
        o.append(f'<g transform="translate(0 {y0})">')
        o.append(f'<rect x="{CARD_X}" y="0" width="{CARD_W}" height="{ph}" rx="14" '
                 f'fill="{self.panel}" stroke="#2A3A52" stroke-width="2" filter="url(#pen2)"/>')
        o.append(sketch_inner(CARD_X, 0, CARD_W, ph, self.accent[3], seed=191, dark=True))
        o.append(corner_marks(CARD_X, 0, CARD_W, ph, self.accent[3], seed=191,
                              dark=True, op=0.48))
        o.append(f'<g filter="url(#glow)"><rect x="{CARD_X+6}" y="18" width="6" '
                 f'height="{ph-36}" rx="3" fill="{self.accent[3]}" filter="url(#pen2)"/></g>')
        o.append(f'<text x="{cx}" y="34" font-family="{FONT_B}" font-size="25" fill="#FFFFFF" '
                 f'font-weight="800">信息来源</text>')
        o.append(f'<path d="M {cx} 42 L {cx+150} 42" stroke="{self.accent[3]}" stroke-width="3" '
                 f'stroke-linecap="round" filter="url(#glow)"/>')
        o.append(brush_streak(cx, 46, 138, self.accent[3], seed=191, op=0.24))
        o.append(doodle_star(cx + 210, 28, 8, self.accent[3], dark=True, op=0.6))
        for ci in range(2):
            sub = SOURCES[ci * half:(ci + 1) * half]
            x = cx + ci * (inner_w / 2)
            yy = 66
            for (n, t, u, d) in sub:
                o.append(f'<circle cx="{x+7}" cy="{yy-4}" r="5" fill="{self.accent[ci]}"/>')
                o.append(f'<text x="{x+20}" y="{yy}" font-family="{FONT_B}" font-size="13.5" '
                         f'fill="#FFFFFF"><tspan font-weight="800" fill="{self.accent[ci]}">{n}</tspan> '
                         f'{esc(t)}</text>')
                for li, ln in enumerate(wrap(d, colw - 30, 13)):
                    o.append(f'<text x="{x+20}" y="{yy+18+li*16}" font-family="{FONT_B}" font-size="13" '
                             f'fill="#D4E0EE">{esc(ln)}</text>')
                yy += 18 + len(wrap(d, colw - 30, 13)) * 16 + 10
        o.append(f'<path d="M {cx} {sep} L {MAP_X+W-120} {sep}" stroke="#2A3A52" stroke-width="1.6"/>')
        o.append(f'<rect x="{cx}" y="{sep+12}" width="{inner_w}" height="{40+len(nlines)*20}" rx="10" '
                 f'fill="#38E1FF" fill-opacity="0.06" stroke="{self.accent[0]}" stroke-width="1.4" '
                 f'stroke-dasharray="7 5" filter="url(#pen2)"/>')
        for i, ln in enumerate(nlines):
            o.append(f'<text x="{cx+16}" y="{sep+34+i*20}" font-family="{FONT_B}" font-size="13" '
                     f'fill="#E9F0F8">{esc(ln)}</text>')
        o.append('</g>')
        return "".join(o), ph

    def page_svg(self, body, h):
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}">
{self.defs()}
{self.paper_bg(h)}
{body}
<text x="{M}" y="{h-18}" font-family="{FONT_B}" font-size="13" fill="#4E6180">南京元旦手绘自驾手账 · 夜行霓虹马克笔风</text>
</svg>"""




# ================================================================= 风格 C 宋代水墨
FONT_S = "'SimSun','Songti SC','STSong','Noto Serif CJK SC','宋体',serif"
FONT_SB = "'FangSong','STFangsong','仿宋','SimSun','Songti SC','宋体',serif"


class InkSong(Journal):
    """宋代水墨长图：宣纸留白、墨分五色、朱印题跋；场景图水墨化，全部中文以后嵌真 SVG 文本呈现。"""
    key = "c"
    tone = INK_TONE
    paper = "#F5EFDD"
    panel = "#FCF8EC"
    ink = "#1B2F2C"
    ink2 = "#4A635C"
    accent = ["#1F6E8C", "#2F8B6E", "#C4342A", "#C79948", "#B57642"]
    days = ["#1F6E8C", "#C4342A", "#2F8B6E"]
    fk = FONT_S
    fb = FONT_SB
    seal = "#C4342A"

    def defs(self):
        return """
<defs>
  <filter id="pen" x="-4%" y="-4%" width="108%" height="108%">
    <feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="2" seed="5" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="1.0" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="pen2" x="-3%" y="-3%" width="106%" height="106%">
    <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="13" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="0.7" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <pattern id="fibers" width="140" height="140" patternUnits="userSpaceOnUse">
    <path d="M 8 18 l 26 1 M 74 34 l 31 -1 M 22 69 l 18 1 M 96 88 l 28 1 M 40 118 l 34 -1 M 112 12 l 16 1"
          fill="none" stroke="#BFA274" stroke-width="0.5" opacity="0.24"/>
    <circle cx="54" cy="46" r="0.7" fill="#BFA274" opacity="0.22"/>
    <circle cx="118" cy="64" r="0.6" fill="#BFA274" opacity="0.20"/>
    <circle cx="16" cy="102" r="0.7" fill="#BFA274" opacity="0.18"/>
  </pattern>
  <filter id="sh" x="-15%" y="-15%" width="130%" height="130%">
    <feDropShadow dx="2" dy="3" stdDeviation="2.2" flood-color="#24413C" flood-opacity="0.09"/>
  </filter>
  <filter id="shs" x="-15%" y="-15%" width="130%" height="130%">
    <feDropShadow dx="1" dy="1.5" stdDeviation="1.2" flood-color="#24413C" flood-opacity="0.08"/>
  </filter>
  <pattern id="grid" width="120" height="120" patternUnits="userSpaceOnUse">
    <path d="M 0 0 L 0 120 M 0 0 L 120 0" fill="none" stroke="#CBB98B" stroke-width="0.7" opacity="0.32"/>
  </pattern>
  <pattern id="tape" width="80" height="24" patternUnits="userSpaceOnUse">
    <path d="M 0 12 Q 20 10 40 12 T 80 12" fill="none" stroke="#C79948" stroke-width="0.6" opacity="0.35"/>
  </pattern>
  <marker id="ah" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="8" markerHeight="8" orient="auto">
    <path d="M 1 1 L 10 6 L 1 11 Z" fill="#2A6E82"/>
  </marker>
</defs>"""

    # ---------------------------------------------------------- 水墨装饰件
    def tape(self, x, y, w, h, color, rot, op=0.62, seed=1):
        """复古胶带改为淡墨压角细线，保留调用接口。"""
        return (f'<path d="M {x:.0f} {y+h/2:.0f} Q {x+w*0.5:.0f} {y+h/2-3:.0f} '
                f'{x+w:.0f} {y+h/2:.0f}" fill="none" stroke="#4AA483" '
                f'stroke-width="1.1" opacity="0.45" filter="url(#pen2)"/>')

    def highlighter(self, x, y, w, color, h=15, seed=3):
        """荧光笔改为淡墨扫笔，保留留白。"""
        rnd = random.Random(seed)
        d = (f"M {x:.0f} {y+h*0.6:.0f} Q {x+w*0.32:.0f} {y+h*0.6+rnd.uniform(-2,2):.1f} "
             f"{x+w*0.62:.0f} {y+h*0.6+rnd.uniform(-1.5,1.5):.1f} "
             f"T {x+w:.0f} {y+h*0.6+rnd.uniform(-1.5,1.5):.1f}")
        return (f'<path d="{d}" fill="none" stroke="#D2A044" stroke-width="{max(5, h*0.55):.1f}" '
                f'stroke-linecap="round" opacity="0.38" filter="url(#pen2)"/>')

    def stamp(self, cx, cy, r, lines, color, rot=-9):
        """朱文方印，文字后嵌为真 SVG 文本。"""
        s = r * 1.72
        x, y = cx - s / 2, cy - s / 2
        o = [f'<g transform="rotate({rot} {cx:.0f} {cy:.0f})">',
             f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" rx="2" '
             f'fill="#FCF8EC" fill-opacity="0.75" stroke="{self.seal}" '
             f'stroke-width="2.6" opacity="0.88" filter="url(#pen2)"/>',
             f'<rect x="{x+4:.1f}" y="{y+4:.1f}" width="{s-8:.1f}" height="{s-8:.1f}" rx="1" '
             f'fill="none" stroke="{self.seal}" stroke-width="0.8" opacity="0.55"/>']
        n = len(lines)
        for i, (txt, fs) in enumerate(lines):
            yy = cy - (n - 1) * fs * 0.62 + i * fs * 1.24 + fs * 0.30
            o.append(f'<text x="{cx:.0f}" y="{yy:.0f}" font-family="{self.fk}" font-size="{fs}" '
                     f'fill="{self.seal}" text-anchor="middle" font-weight="700" opacity="0.92">'
                     f'{esc(txt)}</text>')
        o.append('</g>')
        return "".join(o)

    def chip(self, x, y, text, color, fs=14):
        w = sum(wid(c, fs) for c in text) + 18
        h = fs + 12
        ink = color if color in (self.seal,) else "#24413C"
        o = [f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="3" '
             f'fill="#EFE5C8" stroke="{ink}" stroke-width="1.1" filter="url(#pen2)"/>',
             f'<text x="{x+w/2:.0f}" y="{y+h/2+fs*0.36:.0f}" font-family="{self.fk}" '
             f'font-size="{fs}" fill="{ink}" text-anchor="middle" font-weight="700">'
             f'{esc(text)}</text>']
        return "".join(o), w, h

    def _mountains(self, off, ph):
        """远山淡墨与留白，按页切片定位，避免重复堆墨。"""
        o = []
        for by in (240, 1680, 3120, 4560, 6000):
            if not (off - 420 <= by <= off + ph + 120):
                continue
            yy = by
            o.append(f'<path d="M -20 {yy+120:.0f} Q 160 {yy+18:.0f} 330 {yy+76:.0f} '
                     f'T 720 {yy+42:.0f} T 1160 {yy+104:.0f} L 1160 {yy+180:.0f} L -20 {yy+180:.0f} Z" '
                     f'fill="#3C9676" opacity="0.045"/>')
            o.append(f'<path d="M -20 {yy+128:.0f} Q 220 {yy+56:.0f} 480 {yy+104:.0f} '
                     f'T 1160 {yy+88:.0f}" fill="none" stroke="#B57642" '
                     f'stroke-width="1.2" opacity="0.22" filter="url(#pen2)"/>')
        return "".join(o)

    def paper_bg(self, h):
        o = [f'<rect width="{W}" height="{h}" fill="{self.paper}"/>',
             f'<rect width="{W}" height="{h}" fill="url(#grid)" opacity="0.38"/>',
             f'<rect width="{W}" height="{h}" fill="url(#fibers)" opacity="0.65"/>']
        o.append(self._mountains(0, h))
        o.append(f'<path d="M 34 0 L 34 {h}" stroke="#D8C89A" stroke-width="0.9" opacity="0.45"/>')
        o.append(f'<path d="M {W-34} 0 L {W-34} {h}" stroke="#D8C89A" stroke-width="0.9" opacity="0.45"/>')
        return "".join(o)

    def paper_bg_slice(self, off, ph, total):
        o = [f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="{self.paper}"/>',
             f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="url(#grid)" opacity="0.38"/>',
             f'<rect x="0" y="{off}" width="{W}" height="{ph}" fill="url(#fibers)" opacity="0.65"/>']
        o.append(self._mountains(off, ph))
        o.append(f'<path d="M 34 {off} L 34 {off+ph}" stroke="#D8C89A" stroke-width="0.9" opacity="0.45"/>')
        o.append(f'<path d="M {W-34} {off} L {W-34} {off+ph}" stroke="#D8C89A" stroke-width="0.9" opacity="0.45"/>')
        return "".join(o)

    # ---------------------------------------------------------- 封面
    def cover(self, y0):
        o = [f'<g transform="translate(0 {y0})">']
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(MAP_X, 0, W - 120, 208, self.panel, "#C79948", 1.6, 4, seed=13)}</g>')
        o.append(corner_marks(MAP_X, 0, W - 120, 208, "#3C9676", seed=13, dark=False, op=0.42))
        o.append(f'<path d="M {W-M-430} 190 Q {W-M-350} 92 {W-M-280} 148 '
                 f'T {W-M-140} 118 L {W-M-60} 190 Z" fill="#3C9676" opacity="0.08"/>')
        o.append(f'<path d="M {W-M-430} 190 Q {W-M-350} 92 {W-M-280} 148 '
                 f'T {W-M-140} 118" fill="none" stroke="#3C9676" stroke-width="1.3" opacity="0.38"/>')
        o.append(f'<text x="{MAP_X+36}" y="70" font-family="{self.fk}" font-size="52" '
                 f'fill="{self.ink}" font-weight="700">南京元旦 3 天 2 晚</text>')
        o.append(self.highlighter(MAP_X + 34, 72, 396, "#D2A044", 12, seed=9))
        o.append(f'<text x="{MAP_X+38}" y="112" font-family="{self.fk}" font-size="26" '
                 f'fill="#2A6E82" font-weight="700">手绘自驾手账 · 看景点 记路线</text>')
        o.append(f'<text x="{MAP_X+40}" y="146" font-family="{self.fb}" font-size="15" '
                 f'fill="{self.ink2}">2027 年 1 月 1 日至 3 日 · 上海松江往返南京 · 外公外婆、父母、3 岁男宝</text>')
        o.append(f'<text x="{MAP_X+40}" y="172" font-family="{self.fb}" font-size="14.5" '
                 f'fill="{self.ink2}">住南京滨江雅高瑞享酒店 2 间 2 晚 · 全程约 770 公里 · 含动物毛发过敏专项动线</text>')
        for i, txt in enumerate(["自驾", "3 天 2 晚", "全家老小"]):
            bx = W - M - 356 + i * 92
            o.append(f'<rect x="{bx}" y="120" width="84" height="52" rx="2" '
                     f'fill="#EFE5C8" stroke="{self.days[min(i,2)]}" stroke-width="1.2"/>')
            o.append(f'<text x="{bx+42}" y="152" font-family="{self.fk}" font-size="18" '
                     f'fill="{self.days[min(i,2)]}" text-anchor="middle" font-weight="700">{esc(txt)}</text>')
        o.append(self.stamp(W - M - 92, 54, 48, [("元旦", 21), ("2027", 18), ("1.1-1.3", 14)],
                            self.seal, rot=-6))
        o.append('</g>')
        return "".join(o), 208 + 20

    # ---------------------------------------------------------- 时间轴
    def timeline(self):
        o = [f'<g filter="url(#sh)">'
             f'{wrect(TL_X, TL_Y, TL_W, TL_H, self.panel, "#C79948", 1.5, 4, seed=55)}</g>']
        o.append(corner_marks(TL_X, TL_Y, TL_W, TL_H, "#C79948", seed=55, op=0.35))
        o.append(squiggle(TL_X + 24, TL_Y + 62, TL_X + 206, TL_Y + 62, "#2A6E82", 1.6,
                          seed=58, op=0.55))
        o.append(f'<text x="{TL_X+26}" y="{TL_Y+52}" font-family="{self.fk}" font-size="24" '
                 f'fill="{self.ink}" font-weight="700">三日手账时间轴</text>')
        o.append(f'<text x="{TL_X+232}" y="{TL_Y+52}" font-family="{self.fb}" font-size="14" '
                 f'fill="{self.ink2}">每格为一段行程，纸条下方为起始时间（24 小时制），纸条之间箭头为转场车程</text>')
        gx, gw = TL_X + 152, TL_W - 194
        for i, (dn, col, dname, segs) in enumerate(TL_DAYS):
            dc = self.days[min(i, len(self.days) - 1)]
            ry = TL_Y + 96 + i * 76
            o.append(f'<g transform="translate(0 {ry})">')
            o.append(f'<rect x="{TL_X+22}" y="-12" width="84" height="46" rx="2" '
                     f'fill="{dc}" stroke="{dc}" stroke-width="1.2"/>')
            o.append(f'<text x="{TL_X+64}" y="18" font-family="{FONT_M}" font-size="18" '
                     f'fill="#FCF8EC" text-anchor="middle" font-weight="700">D{dn}</text>')
            o.append(f'<circle cx="{TL_X+64}" cy="-13" r="5.5" fill="{self.seal}" '
                     f'stroke="#FCF8EC" stroke-width="1.2"/>')
            _dp = dname.split(" · ", 1)
            _d1 = _dp[0]
            _d2 = _dp[1] if len(_dp) > 1 else ""
            o.append(f'<text x="{TL_X+18}" y="50" font-family="{self.fb}" font-size="10.5" '
                     f'fill="{self.ink2}">{esc(_d1)}</text>')
            if _d2:
                o.append(f'<text x="{TL_X+18}" y="63" font-family="{self.fb}" font-size="10.5" '
                         f'fill="{self.ink2}">{esc(_d2)}</text>')
            nseg = len(segs)
            slot = gw / nseg
            gap = 14
            curx = gx
            for j, seg in enumerate(segs):
                a, b, name, sub = seg[:4]
                mode = seg[4] if len(seg) > 4 else "car"
                bw = slot - gap
                x1, x2 = curx, curx + bw
                cx = (x1 + x2) / 2
                fsz, subt = fit_block(x1, x2, name, sub)
                o.append(f'<rect x="{x1:.1f}" y="0" width="{bw:.1f}" height="40" rx="2" '
                         f'fill="{dc}" stroke="{dc}" stroke-width="1"/>')
                o.append(f'<text x="{x1+4:.1f}" y="54" font-family="{FONT_M}" font-size="11" '
                         f'fill="{dc}" font-weight="700">{B.hhmm(a)}</text>')
                o.append(f'<text x="{cx:.1f}" y="{19 if subt else 26}" font-family="{self.fk}" '
                         f'font-size="{fsz:.1f}" fill="#FCF8EC" text-anchor="middle" '
                         f'font-weight="700">{esc(name)}</text>')
                if subt:
                    o.append(f'<text x="{cx:.1f}" y="34" font-family="{self.fb}" '
                             f'font-size="11.5" fill="#FCF8EC" text-anchor="middle" '
                             f'opacity="0.92">{esc(subt)}</text>')
                if j < nseg - 1:
                    nx1 = x2 + gap
                    mc = B.mode_color(mode, dark=False)
                    o.append(f'<path d="M {x2:.1f} 20 L {nx1:.1f} 20" stroke="{mc}" '
                             f'stroke-width="1.6" stroke-dasharray="4 3" marker-end="url(#ah)"/>')
                    if mode in B.MODES and gap >= 18:
                        mx = (x2 + nx1) / 2
                        o.append(f'<circle cx="{mx:.1f}" cy="20" r="8" fill="#FCF8EC" '
                                 f'stroke="{mc}" stroke-width="1"/>')
                        o.append(B.mode_icon(mode, mx, 20, 12, mc, False))
                curx = nx1 if j < nseg - 1 else x2
            o.append('</g>')
            used = []
            for seg in segs:
                mm = seg[4] if len(seg) > 4 else "car"
                if mm in B.MODES and mm not in used:
                    used.append(mm)
            if used:
                lx = TL_X + 24
                ly = TL_Y + TL_H - 13
                o.append(f'<text x="{lx}" y="{ly}" font-family="{self.fb}" font-size="12" '
                         f'fill="{self.ink2}">交通方式</text>')
                lx += 76
                for mm in used:
                    mc = B.mode_color(mm, dark=False)
                    o.append(B.mode_icon(mm, lx + 9, ly - 5, 13, mc, False))
                    o.append(f'<text x="{lx+20}" y="{ly}" font-family="{self.fb}" font-size="12" '
                             f'fill="{self.ink2}">{esc(B.mode_name(mm))}</text>')
                    lx += 20 + len(B.mode_name(mm)) * 13 + 14
        return "".join(o)

    # ---------------------------------------------------------- 路线地图
    def map(self):
        o = []
        ox, oy = MAP_X, MAP_Y
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(MAP_X, MAP_Y, MAP_W, MAP_H, "#FBF5E4", "#C79948", 1.6, 4, seed=77)}</g>')
        o.append(corner_marks(MAP_X, MAP_Y, MAP_W, MAP_H, "#C79948", seed=77, op=0.35))
        o.append(f'<path d="M {ox+20} {oy+140} Q {ox+120} {oy+46} {ox+230} {oy+112} '
                 f'T {ox+430} {oy+96} L {ox+430} {oy+160} L {ox+20} {oy+160} Z" '
                 f'fill="#3C9676" opacity="0.06"/>')
        o.append(f'<path d="M {ox+20} {oy+140} Q {ox+120} {oy+46} {ox+230} {oy+112} '
                 f'T {ox+430} {oy+96}" fill="none" stroke="#B57642" stroke-width="1.2" opacity="0.4"/>')
        for k, (sw, op) in enumerate([(12, 0.07), (6, 0.10), (2.2, 0.28)]):
            o.append(squiggle(ox + 118, oy + 20, ox + 470, oy + 470, "#3C8FA0", sw,
                              seed=200 + k, op=op))
            o.append(squiggle(ox + 470, oy + 470, ox + 596, oy + 700, "#3C8FA0", sw,
                              seed=210 + k, op=op))
        o.append(f'<text x="{ox+252}" y="{oy+498}" font-family="{self.fk}" font-size="19" '
                 f'fill="#2E7C8E" transform="rotate(58 {ox+252} {oy+498})">长江</text>')
        o.append(f'<path d="M {ox+566} {oy+212} q 32 -17 64 -4 q 26 12 8 30 q -32 21 -74 6 '
                 f'q -17 -17 2 -32 z" fill="#DFEFE9" stroke="#3C8FA0" stroke-width="1.4"/>')
        o.append(f'<path d="M {ox+752} {oy+206} q 22 -44 48 -12 q 24 24 -6 38 '
                 f'q -36 16 -44 -26 z" fill="#C7E2DA" stroke="#4AA483" stroke-width="1.3"/>')
        o.append(f'<text x="{ox+820}" y="{oy+172}" font-family="{self.fk}" font-size="12.5" '
                 f'fill="#2E7C8E">紫金山</text>')
        sx, sy, sw_, sh_ = ox + 930, oy + 22, 178, 112
        o.append(f'<g filter="url(#shs)">'
                 f'<rect x="{sx}" y="{sy}" width="{sw_}" height="{sh_}" fill="#FCF8EC" '
                 f'stroke="#B57642" stroke-width="1.3"/>'
                 f'<text x="{sx+sw_/2:.0f}" y="{sy+52}" font-family="{self.fk}" font-size="17" '
                 f'fill="{self.ink}" text-anchor="middle" font-weight="700">上海松江</text>'
                 f'<path d="M {sx+sw_/2:.0f} {sy+62} L {sx+sw_/2:.0f} {sy+92}" stroke="{self.seal}" '
                 f'stroke-width="1.8" marker-end="url(#ah)"/>'
                 f'<text x="{sx+sw_/2:.0f}" y="{sy+102}" font-family="{self.fb}" font-size="11" '
                 f'fill="{self.ink2}" text-anchor="middle">出发地 · 沿高速西南行</text></g>')
        pos = {n[0]: (n[1], n[2]) for n in MAP_NODES}
        for route in MAP_ROUTES:
            a, b, col, lab, t, off = route[:6]
            mode = route[6] if len(route) > 6 else "car"
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            dash = B.MODE_DASH.get(mode, "11 8")
            if mode == "flight":
                pts = B.arc_points(x1, y1, x2, y2, lift=54)
                segs_path = " L ".join("%.1f %.1f" % p for p in pts)
                lx, ly = pts[len(pts)//2][0], pts[len(pts)//2][1] + off
            else:
                segs_path = "%.1f %.1f L %.1f %.1f" % (x1, y1, x2, y2)
                lx, ly = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + off
            rc = "#2A6E82"
            o.append(f'<path d="M {segs_path}" fill="none" stroke="{rc}" stroke-width="2.6" '
                     f'stroke-linecap="round" stroke-dasharray="{dash}" filter="url(#pen2)"/>')
            dx, dy = x2 - x1, y2 - y1
            L = math.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L
            ex, ey = x2 - ux * 20, y2 - uy * 20
            o.append(f'<path d="M {ex-uy*6:.1f} {ey+ux*6:.1f} L {x2-ux*3:.1f} {y2-uy*3:.1f} '
                     f'L {ex+uy*6:.1f} {ey-ux*6:.1f}" fill="none" stroke="{rc}" stroke-width="2.6" '
                     f'stroke-linecap="round" stroke-linejoin="round"/>')
            lw = sum(wid(c, 13.5) for c in lab) + 18
            o.append(f'<rect x="{lx-lw/2:.0f}" y="{ly-12:.0f}" width="{lw:.0f}" height="24" rx="2" '
                     f'fill="#FCF8EC" stroke="#B57642" stroke-width="1"/>')
            o.append(f'<text x="{lx:.0f}" y="{ly+5:.0f}" font-family="{self.fb}" font-size="13.5" '
                     f'fill="{self.ink}" text-anchor="middle" font-weight="700">{esc(lab)}</text>')
        for num, x, y, name, col in MAP_NODES:
            if num == 1:
                continue
            nc = self.seal if num in (2, 6) else "#1B2F2C"
            o.append(f'<circle cx="{x}" cy="{y}" r="18" fill="{nc}" stroke="#FCF8EC" '
                     f'stroke-width="2.6"/>')
            o.append(f'<text x="{x}" y="{y+7}" font-family="{FONT_M}" font-size="16" '
                     f'fill="#FCF8EC" text-anchor="middle" font-weight="700">{num}</text>')
            anchor, tx, ty = "middle", x, y + 37
            if x > 720:
                anchor, tx = "end", x - 22
            elif x < 400:
                anchor, tx = "start", x + 22
            if num == 5:
                anchor, tx, ty = "start", x + 22, y + 6
            elif num == 8:
                anchor, tx, ty = "start", x + 22, y - 22
            elif y < 110:
                ty = y - 24
            o.append(f'<text x="{tx}" y="{ty}" font-family="{self.fk}" font-size="16" '
                     f'fill="{self.ink}" text-anchor="{anchor}" font-weight="700">{esc(name)}</text>')
        lx, ly = MAP_X + 22, MAP_Y + MAP_H - 92
        o.append(f'<rect x="{lx-12}" y="{ly-28}" width="340" height="84" rx="2" '
                 f'fill="#FCF8EC" stroke="#C79948" stroke-width="1.2"/>')
        for i, t in enumerate(["Day 1 抵达夜游", "Day 2 淘石放电", "Day 3 室内湖景"]):
            o.append(squiggle(lx, ly + i * 22, lx + 30, ly + i * 22, self.days[i], 2.8,
                              seed=70 + i))
            o.append(f'<text x="{lx+40}" y="{ly+i*22+6}" font-family="{self.fb}" font-size="14" '
                     f'fill="{self.ink}">{esc(t)}</text>')
        o.append(f'<text x="{lx}" y="{ly+72}" font-family="{self.fb}" font-size="12" '
                 f'fill="{self.ink2}">示意图，非等比地理图，仅示点位与先后</text>')
        nx, ny = MAP_X + MAP_W - 96, MAP_Y + MAP_H - 96
        o.append(f'<circle cx="{nx}" cy="{ny}" r="53" fill="none" stroke="#B57642" '
                 f'stroke-width="1" stroke-dasharray="3 5" opacity="0.7"/>')
        o.append(f'<circle cx="{nx}" cy="{ny}" r="46" fill="#FCF8EC" fill-opacity="0.92" '
                 f'stroke="#4AA483" stroke-width="1.3"/>')
        o.append(f'<circle cx="{nx}" cy="{ny}" r="4" fill="{self.ink}"/>')
        o.append(f'<path d="M {nx} {ny-40} L {nx+7} {ny-8} L {nx} {ny-14} L {nx-7} {ny-8} Z" '
                 f'fill="{self.seal}"/>')
        o.append(f'<path d="M {nx} {ny+40} L {nx+7} {ny+8} L {nx} {ny+14} L {nx-7} {ny+8} Z" '
                 f'fill="#2E7C8E"/>')
        o.append(f'<path d="M {nx-40} {ny} L {nx-8} {ny+7} L {nx-14} {ny} L {nx-8} {ny-7} Z" '
                 f'fill="#2E7C8E"/>')
        o.append(f'<path d="M {nx+40} {ny} L {nx+8} {ny+7} L {nx+14} {ny} L {nx+8} {ny-7} Z" '
                 f'fill="#2E7C8E"/>')
        for dx, dy, t in ((0, -50, "北"), (0, 66, "南"), (-58, 6, "西"), (58, 6, "东")):
            o.append(f'<text x="{nx+dx}" y="{ny+dy}" font-family="{self.fk}" font-size="16" '
                     f'fill="{self.ink}" text-anchor="middle" font-weight="700">{t}</text>')
        return "".join(o)

    # ---------------------------------------------------------- 景点卡片
    def card(self, st, idx):
        col = self.days[idx % len(self.days)]
        rows, al, etq, h = self.card_layout(st)
        o = [f'<g transform="translate(0 0)"><g>']
        o.append(f'<g filter="url(#sh)">'
                 f'{wrect(CARD_X, 0, CARD_W, h, self.panel, "#C79948", 1.4, 3, seed=idx*7+3)}</g>')
        o.append(corner_marks(CARD_X, 0, CARD_W, h, "#C79948", seed=idx*7+3, op=0.30))
        px, py, pw, ph = CARD_X + 22, 20, IMG_W, 252
        o.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph+30}" rx="2" '
                 f'fill="#FCF8EC" stroke="#D8C89A" stroke-width="1"/>')
        cid = f"ik{idx}"
        o.append(f'<clipPath id="{cid}"><rect x="{px+10}" y="{py+10}" width="{pw-20}" '
                 f'height="{ph-10}" rx="2"/></clipPath>')
        if st["img"] and B.art_exists(st["img"]):
            o.append(f'<image x="{px+10}" y="{py+10}" width="{pw-20}" height="{ph-10}" '
                     f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})" '
                     f'href="{img_b64(st["img"], self.key)}"/>')
        else:
            o.append(f'<g clip-path="url(#{cid})">'
                     f'{placeholder_svg(self.key, st.get("ph"), px+10, py+10, pw-20, ph-10, col)}</g>')
        o.append(f'<text x="{px+pw/2:.0f}" y="{py+ph+18}" font-family="{self.fk}" font-size="14" '
                 f'fill="{self.ink2}" text-anchor="middle">{esc(st["title"])}</text>')
        o.append(self.stamp(px + 58, py + 52, 34, [(st["time"], 14)], self.seal, rot=-6))
        ty = 44
        tw = sum(wid(c, 27) for c in st["title"])
        o.append(self.highlighter(TXT_X - 4, ty + 2, min(360, tw + 12), "#D2A044", 13, seed=idx))
        o.append(f'<text x="{TXT_X}" y="{ty}" font-family="{self.fk}" font-size="27" '
                 f'fill="{self.ink}" font-weight="700">{esc(st["title"])}</text>')
        if st.get("tag"):
            chip, cw, ch = self.chip(TXT_X + tw + 34, ty - 26, st["tag"], col, 14)
            o.append(chip)
        o.append(f'<text x="{TXT_X}" y="{ty+26}" font-family="{self.fb}" font-size="13.5" '
                 f'fill="{self.ink2}">{esc(st["sub"])}</text>')
        y = ty + 46
        strip, strip_h = icon_strip(st.get("icons"), TXT_X, y, TXT_W, col, dark=False)
        o.append(_inkify(strip))
        y += strip_h + 4
        for lb, lines, rh in rows:
            o.append(_inkify(ICON.icon(icon_for_label(lb), TXT_X + 12, y + 10, 20, col, filt="pen2")))
            chip, cw, ch = self.chip(TXT_X + 28, y - 4, lb, col, 14)
            o.append(chip)
            for i, ln in enumerate(lines):
                o.append(f'<text x="{TXT_X+cw+40}" y="{y+13+i*20}" font-family="{self.fb}" '
                         f'font-size="14.5" fill="{self.ink}">{esc(ln)}</text>')
            y += rh
        ab, ah = reminder_box(y, "! 过敏提醒", al, dark=False, kind="allergy")
        o.append(_inkify(ab))
        y += ah + 10
        if etq:
            eb, _ = reminder_box(y, "场所礼仪 · 衣着与红线", etq, dark=False, kind="etiquette")
            o.append(_inkify(eb))
        o.append('</g></g>')
        return "".join(o), h

    # ---------------------------------------------------------- 清单与信源
    def tips(self, y0):
        left = [
            "酒店停车是否免费，电话 +86 25 5281 1888",
            "酒店要求无烟无宠房型，撤走房内毛绒玩具",
            "雨花石公园元旦营业时间与停车，025-57580009",
            "3 岁儿童安全座椅",
            "银杏湖公众号订票，1 月 1 日开园时间看公告",
            "给孩子备雪地鞋与厚手套，冰雪世界必须穿鞋套",
            "科技馆带全员身份证或公众号二维码，025-58076111",
        ]
        right = [
            "12 月 26 日 18:00 预约南博 1 月 3 日上午场",
            "向儿科医生确认抗组胺药剂量并带足三天量",
            "备齐无香湿巾、生理盐水洗鼻、儿童口罩、替换衣物",
            "打印 3 份过敏史提示卡，同行长辈各带一份",
            "急诊：南京市儿童医院广州路院区 025-83117500",
            "ETC 正常，导航设为避开拥堵",
            "南博与科技馆周一二闭馆，核对每日开放安排",
        ]
        n = max(len(left), len(right))
        body_top = 66
        rowh = 27
        ph = body_top + n * rowh + 30
        o = [f'<g transform="translate(0 {y0})">',
             f'<g filter="url(#sh)">{wrect(CARD_X, 0, CARD_W, ph, self.panel, "#C79948", 1.4, 3, seed=181)}</g>',
             corner_marks(CARD_X, 0, CARD_W, ph, "#C79948", seed=181, op=0.3),
             self.highlighter(MAP_X - 2, 14, 214, "#D2A044", 14, seed=181),
             f'<text x="{MAP_X}" y="36" font-family="{self.fk}" font-size="26" fill="{self.ink}" '
             f'font-weight="700">出发前确认清单</text>']
        for i, col in enumerate([left, right]):
            x = MAP_X + 8 + i * ((W - 120) / 2)
            hd = "必办" if i == 0 else "复核"
            chip, cw, ch = self.chip(x, 46, hd, self.days[i], 15)
            o.append(chip)
            for j, t in enumerate(col):
                yy = body_top + 8 + j * rowh
                o.append(f'<g transform="translate({x} {yy})">'
                         f'<rect x="2" y="2" width="16" height="16" rx="1" fill="none" '
                         f'stroke="{self.days[i]}" stroke-width="1.5"/>'
                         f'<text x="30" y="16" font-family="{self.fb}" font-size="15" '
                         f'fill="{self.ink}">{esc(t)}</text></g>')
        o.append('</g>')
        return "".join(o), ph

    def footer(self, y0):
        colw = (W - 120) / 2 - 14
        half = (len(SOURCES) + 1) // 2
        note = ("平台报价与游客反馈均为参考，以现场公示、电话确认和实时导航为准。"
                "用药剂量须由医生按孩子体重确定。生成日期 2026 年 12 月 15 日。")
        col_end = []
        for ci in range(2):
            sub = SOURCES[ci * half:(ci + 1) * half]
            yy = 70
            for (n, t, u, d) in sub:
                yy += 18 + len(wrap(d, colw - 30, 13)) * 16 + 10
            col_end.append(yy)
        sep = max(col_end) + 10
        nlines = wrap(note, W - 190, 13)
        boxh = 44 + len(nlines) * 20
        ph = sep + 18 + boxh + 28
        o = [f'<g transform="translate(0 {y0})">',
             f'<g filter="url(#sh)">{wrect(CARD_X, 0, CARD_W, ph, self.panel, "#C79948", 1.4, 3, seed=191)}</g>',
             corner_marks(CARD_X, 0, CARD_W, ph, "#C79948", seed=191, op=0.3),
             self.highlighter(MAP_X - 2, 14, 158, "#D2A044", 14, seed=191),
             f'<text x="{MAP_X}" y="36" font-family="{self.fk}" font-size="26" fill="{self.ink}" '
             f'font-weight="700">信息来源</text>']
        for ci in range(2):
            sub = SOURCES[ci * half:(ci + 1) * half]
            x = MAP_X + 6 + ci * ((W - 120) / 2)
            yy = 70
            for (n, t, u, d) in sub:
                o.append(f'<circle cx="{x+7}" cy="{yy-4}" r="4" fill="{self.days[ci]}"/>')
                o.append(f'<text x="{x+20}" y="{yy}" font-family="{self.fb}" font-size="13.5" '
                         f'fill="{self.ink}"><tspan font-weight="800">{n}</tspan> {esc(t)}</text>')
                for li, ln in enumerate(wrap(d, colw - 30, 13)):
                    o.append(f'<text x="{x+20}" y="{yy+18+li*16}" font-family="{self.fb}" '
                             f'font-size="13" fill="{self.ink2}">{esc(ln)}</text>')
                yy += 18 + len(wrap(d, colw - 30, 13)) * 16 + 10
        o.append(f'<path d="M {MAP_X+6} {sep} L {MAP_X+W-120} {sep}" stroke="#D8C89A" stroke-width="1"/>')
        o.append(f'<rect x="{MAP_X+6}" y="{sep+14}" width="{W-132}" height="{boxh}" rx="2" '
                 f'fill="#EFE5C8" stroke="#D8C89A" stroke-width="1"/>')
        o.append(f'<circle cx="{MAP_X+24}" cy="{sep+36}" r="9" fill="{self.seal}"/>')
        o.append(f'<text x="{MAP_X+24}" y="{sep+40}" font-family="{self.fb}" font-size="12" '
                 f'fill="#FCF8EC" text-anchor="middle" font-weight="700">!</text>')
        for i, ln in enumerate(nlines):
            o.append(f'<text x="{MAP_X+42}" y="{sep+40+i*20}" font-family="{self.fb}" font-size="13" '
                     f'fill="{self.ink}">{esc(ln)}</text>')
        o.append('</g>')
        return "".join(o), ph

    def page_svg(self, body, h):
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}">
{self.defs()}
{self.paper_bg(h)}
{body}
<text x="{M}" y="{h-18}" font-family="{self.fb}" font-size="13" fill="{self.ink2}">南京元旦手绘自驾手账 · 宋代水墨风</text>
</svg>"""


def set_ink_tone(tone="color"):
    """切换宋代水墨风配色：color 青绿设色 / mono 纯墨素雅。"""
    global INK_TONE, _INK_MONO_WRAPPED, _INK_ORIGINAL_METHODS
    INK_TONE = "mono" if tone == "mono" else "color"
    InkSong.tone = INK_TONE
    if _INK_MONO_WRAPPED and INK_TONE == "color":
        for name, fn in _INK_ORIGINAL_METHODS.items():
            setattr(InkSong, name, fn)
        _INK_MONO_WRAPPED = False
    if INK_TONE == "mono":
        InkSong.paper = "#F3EFE3"
        InkSong.panel = "#F9F6ED"
        InkSong.ink = "#242627"
        InkSong.ink2 = "#666965"
        InkSong.accent = ["#242627", "#4C504D", "#777B76", "#A63D2F", "#3F4A4C"]
        InkSong.days = ["#242627", "#4C504D", "#777B76"]
        InkSong.seal = "#A63D2F"
        if not _INK_MONO_WRAPPED:
            _INK_ORIGINAL_METHODS = {}
            for name, fn in list(InkSong.__dict__.items()):
                if name.startswith("__") or not callable(fn):
                    continue
                _INK_ORIGINAL_METHODS[name] = fn
                def _wrap(f):
                    def _w(self, *a, **kw):
                        r = f(self, *a, **kw)
                        if isinstance(r, str):
                            return _mono_tone(r)
                        if isinstance(r, tuple) and r and isinstance(r[0], str):
                            return (_mono_tone(r[0]),) + r[1:]
                        return r
                    return _w
                setattr(InkSong, name, _wrap(fn))
            _INK_MONO_WRAPPED = True
    else:
        InkSong.paper = "#F5EFDD"
        InkSong.panel = "#FCF8EC"
        InkSong.ink = "#1B2F2C"
        InkSong.ink2 = "#4A635C"
        InkSong.accent = ["#1F6E8C", "#2F8B6E", "#C4342A", "#C79948", "#B57642"]
        InkSong.days = ["#1F6E8C", "#C4342A", "#2F8B6E"]
        InkSong.seal = "#C4342A"


# ---------------------------------------------------------------- 打印版 PDF
PAGE_H = 1654          # A4 高 @150dpi（宽 1240 对应 210mm）


def build_pdf(style, out_html):
    """把长图按区块装箱成 A4 多页，每张图只出现在其所在页，避免 PDF 体积膨胀"""
    blocks = []
    y = M
    c, ch = style.cover(y)
    blocks.append((c, ch, y)); y += ch
    blocks.append((f'<g transform="translate(0 {y})">{style.timeline()}</g>', TL_H + 20, y))
    y += TL_H + 20
    tc, th = transport_block(style)
    if tc:
        blocks.append((f'<g transform="translate(0 {y})">{tc}</g>', th + 20, y))
        y += th + 20
    gc, gh = transit_block(style)
    if gc:
        blocks.append((f'<g transform="translate(0 {y})">{gc}</g>', gh + 20, y))
        y += gh + 20
    pc, ph = packing_block(style)
    if pc:
        blocks.append((f'<g transform="translate(0 {y})">{pc}</g>', ph + 20, y))
        y += ph + 20
    wc, wh = weather_block(style)
    if wc:
        blocks.append((f'<g transform="translate(0 {y})">{wc}</g>', wh + 20, y))
        y += wh + 20
    blocks.append((f'<g transform="translate(0 {y})">{style.map()}</g>', MAP_H + 20, y))
    y += MAP_H + 20
    rc, rh = ranking_block(style)
    if rc:
        blocks.append((f'<g transform="translate(0 {y})">{rc}</g>', rh + 20, y))
        y += rh + 20
    for i, st in enumerate(STOPS):
        cc, h = style.card(st, i)
        blocks.append((f'<g transform="translate(0 {y})">{cc}</g>', h + 12, y))
        y += h + 12
    nc, nh = niche_block(style)
    if nc:
        blocks.append((f'<g transform="translate(0 {y})">{nc}</g>', nh + 20, y))
        y += nh + 20
    hc, hh = hotel_block(style)
    if hc:
        blocks.append((f'<g transform="translate(0 {y})">{hc}</g>', hh + 20, y))
        y += hh + 20
    tc, th = style.tips(0)
    blocks.append((f'<g transform="translate(0 {y})">{tc}</g>', th, y)); y += th
    fc, fh = style.footer(0)
    blocks.append((f'<g transform="translate(0 {y})">{fc}</g>', fh + M, y))
    y += fh + M
    total = int(y)

    # 按页装箱：区块不跨页，超出则另起一页
    pages = []
    cur, curh, start = [], 0, M
    for svg, h, y0 in blocks:
        if curh + h > PAGE_H - 40 and cur:
            pages.append((cur, start))
            cur, curh, start = [], 0, y0
        cur.append(svg)
        curh += h
    if cur:
        pages.append((cur, start))

    parts = []
    for pi, (items, acc) in enumerate(pages):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {acc} {W} {PAGE_H}" '
             f'width="{W}" height="{PAGE_H}">',
             style.defs(),
             f'<rect x="0" y="{acc}" width="{W}" height="{PAGE_H}" fill="{style.paper}"/>',
             style.paper_bg_slice(acc, PAGE_H, total),
             "".join(items),
             f'<text x="{M}" y="{acc+PAGE_H-18}" font-family="{getattr(style, "fb", FONT_B)}" '
             f'font-size="13" fill="{style.ink2}">第 {pi+1} 页 / 共 {len(pages)} 页</text>',
             '</svg>']
        parts.append("".join(o))
    html = ('<!DOCTYPE html><html><head><meta charset="UTF-8"><style>'
            '@page { size: A4; margin: 0; } html,body { margin:0; padding:0; }'
            'svg { display:block; width:210mm; height:297mm; page-break-after:always; }'
            'svg:last-child { page-break-after:auto; }'
            '</style></head><body>' + "".join(parts) + '</body></html>')
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    return len(pages)


# ---------------------------------------------------------------- 交通面板
def _panel_stroke(style):
    if style.key == "c":
        return "#9A9D95" if getattr(style, "tone", "color") == "mono" else "#C79948"
    return "#2A3A52" if style.key == "b" else "#B9A57C"


def panel_box(style):
    """共用面板的边框回调，大面板加四角笔触，小卡片只加铅笔复描。"""
    dark = style.key == "b"
    accent = "#38E1FF" if dark else ("#9A9D95" if style.key == "c" else "#B9A57C")

    def _box(x, y, w, h, f, s, sw=2, r=14, seed=None):
        sd = 157 if seed is None else seed
        if dark:
            out = [('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" '
                    'stroke="%s" stroke-width="%s" filter="url(#pen2)"/>'
                    % (x, y, w, h, r, f, s, sw)),
                   sketch_inner(x, y, w, h, accent, seed=sd, dark=True)]
        else:
            out = [wrect(x, y, w, h, f, s, sw, r, seed=sd)]
        if w >= 900 and h >= 150:
            out.append(corner_marks(x, y, w, h, accent, seed=sd,
                                    dark=dark, op=0.42 if dark else 0.38))
        return "".join(out)

    return _box


def transport_block(style):
    if not B.TRANSPORT:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.transport_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                             sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


def transit_block(style):
    if not B.TRANSIT:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.transit_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                           sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


def packing_block(style):
    if not B.PACKING:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.packing_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                           sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


# ---------------------------------------------------------------- 天气面板
def weather_block(style):
    if not B.WEATHER and not B.WEATHER_BACKUPS:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.weather_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                           sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


def ranking_block(style):
    if not B.RANKING:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.ranking_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                           sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


def niche_block(style):
    if not B.NICHE_SPOTS:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.niche_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                         sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


def hotel_block(style):
    if not B.HOTELS:
        return "", 0
    dark = style.key == "b"
    stroke = _panel_stroke(style)
    res = B.hotel_panel(0, fill=style.panel, stroke=stroke, ink=style.ink,
                         sub=style.ink2, dark=dark, box=panel_box(style))
    return (_inkify(res[0]), res[1]) if style.key == "c" else res


# ---------------------------------------------------------------- 组装
def build(style):
    body = []
    y = M
    c, ch = style.cover(y)
    body.append(c); y += ch
    body.append(f'<g transform="translate(0 {y})">{style.timeline()}</g>'); y += TL_H + 20
    tc, th = transport_block(style)
    if tc:
        body.append(f'<g transform="translate(0 {y})">{tc}</g>'); y += th + 20
    gc, gh = transit_block(style)
    if gc:
        body.append(f'<g transform="translate(0 {y})">{gc}</g>'); y += gh + 20
    pc, ph = packing_block(style)
    if pc:
        body.append(f'<g transform="translate(0 {y})">{pc}</g>'); y += ph + 20
    wc, wh = weather_block(style)
    if wc:
        body.append(f'<g transform="translate(0 {y})">{wc}</g>'); y += wh + 20
    body.append(f'<g transform="translate(0 {y})">{style.map()}</g>'); y += MAP_H + 20
    rc, rh = ranking_block(style)
    if rc:
        body.append(f'<g transform="translate(0 {y})">{rc}</g>'); y += rh + 20
    for i, st in enumerate(STOPS):
        cc, h = style.card(st, i)
        body.append(f'<g transform="translate(0 {y})">{cc}</g>')
        y += h + 12
    nc, nh = niche_block(style)
    if nc:
        body.append(f'<g transform="translate(0 {y})">{nc}</g>'); y += nh + 20
    hc, hh = hotel_block(style)
    if hc:
        body.append(f'<g transform="translate(0 {y})">{hc}</g>'); y += hh + 20
    tc, th = style.tips(0)
    body.append(f'<g transform="translate(0 {y})">{tc}</g>'); y += th
    fc, fh = style.footer(0)
    body.append(f'<g transform="translate(0 {y})">{fc}</g>'); y += fh + M
    return style.page_svg("".join(body), int(y)), int(y)


STYLE_ALIASES = {
    "journal": ("a",),
    "复古手账版": ("a",),
    "复古风": ("a",),
    "手账": ("a",),
    "a": ("a",),
    "ink": ("c",),
    "song-ink": ("c",),
    "宋代水墨风": ("c",),
    "宋代水墨": ("c",),
    "水墨风": ("c",),
    "水墨": ("c",),
    "c": ("c",),
}


def main(style="both", tone="color"):
    """style 取值 both / journal(a) / ink(c)；ink 下 tone 取 color(青绿设色) 或 mono(纯墨)。"""
    set_ink_tone(tone)
    if style in ("neon", "b", "夜行霓虹版", "霓虹"):
        raise ValueError("夜行霓虹版已取消，请选用 journal（复古手账版）或 ink（宋代水墨风）")
    keys = ("a", "c")
    if style and style != "both":
        keys = STYLE_ALIASES.get(style, (style,))
    jobs = [
        (Journal(), B.OUT_NAME + "-复古手账版-长图"),
        (InkSong(), B.OUT_NAME + "-宋代水墨风-长图"),
    ]
    jobs = [(st, name) for st, name in jobs if st.key in keys]
    for st, name in jobs:
        svg, h = build(st)
        p = os.path.join(BASE, name + ".svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(svg)
        print(name, h, os.path.getsize(p) // 1024, "KB")
        hp = os.path.join(BASE, "print_" + st.key + ".html")
        n = build_pdf(st, hp)
        print("  print html", hp, n, "pages")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", default="both", help="both / journal(a 复古手账版) / ink(c 宋代水墨风)")
    ap.add_argument("--tone", default="color", help="水墨风配色：color(青绿设色) / mono(纯墨)")
    a = ap.parse_args()
    main(a.style, a.tone)
