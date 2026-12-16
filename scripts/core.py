# -*- coding: utf-8 -*-
"""生成手绘风南京元旦攻略图：SVG（连续长图 + 分页 PDF 用页面）"""
import base64, os, math, json

BASE = os.environ.get("GUIDE_WORK_DIR", os.path.dirname(os.path.abspath(__file__)))
SKETCH = os.environ.get("GUIDE_ART_DIR", os.path.join(BASE, "art"))
CACHE = os.path.join(BASE, "img")
OUT_NAME = os.environ.get("GUIDE_NAME", "手绘攻略图")
os.makedirs(CACHE, exist_ok=True)

W = 1240                     # 页面宽（A4 @150dpi）
H = 1754                     # 页面高
M = 48                       # 页边距
CONTENT_W = W - 2 * M

D1, D2, D3 = "#C0392B", "#2E5C74", "#166534"
INK = "#2B2B2B"
PAPER = "#FBF6EC"

FONT_K = "'KaiTi','STKaiti','楷体','Microsoft YaHei',sans-serif"
FONT_B = "'Microsoft YaHei','PingFang SC','SimHei',sans-serif"


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def wid(ch, fs):
    o = ord(ch)
    if o > 0x2E80:
        return fs
    if ch == ' ':
        return fs * 0.30
    if ch in ".,:;!|'()[]/":
        return fs * 0.36
    if ch.isupper():
        return fs * 0.62
    if ch.isdigit():
        return fs * 0.56
    return fs * 0.54


def wrap(text, maxw, fs):
    """按像素宽度换行，支持显式换行"""
    out = []
    for para in text.split("\n"):
        if not para:
            out.append("")
            continue
        cur, w = "", 0.0
        for ch in para:
            cw = wid(ch, fs)
            if w + cw > maxw and cur:
                out.append(cur)
                cur, w = ch, cw
            else:
                cur += ch
                w += cw
        out.append(cur)
    return out


def sketch_b64(fname, wpx=760, tag=None):
    """把手绘 PNG 压缩成 JPEG 并 base64，缓存到 img/"""
    tag = tag or fname
    cache = os.path.join(CACHE, "sk_" + tag + ".jpg")
    if not os.path.exists(cache):
        from PIL import Image
        src = os.path.join(SKETCH, fname + ".png")
        im = Image.open(src).convert("RGB")
        nw = wpx
        nh = int(im.size[1] * nw / im.size[0])
        im = im.resize((nw, nh), Image.LANCZOS)
        im.save(cache, "JPEG", quality=80, optimize=True, progressive=True)
    with open(cache, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


def art_exists(fname):
    """插图文件不存在时回退到手绘占位图，避免整批渲染中断"""
    return bool(fname) and os.path.exists(os.path.join(SKETCH, fname + ".png"))


# ---------------------------------------------------------------- 行程数据
from trip_data import STOPS, MAP_NODES, MAP_ROUTES, TL_DAYS, SOURCES, D1, D2, D3

# ---------------------------------------------------------------- SVG 基础件
def defs():
    return """
  <defs>
    <filter id="rough" x="-6%" y="-6%" width="112%" height="112%">
      <feTurbulence type="fractalNoise" baseFrequency="0.024" numOctaves="3" seed="9" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="2.6" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
    <filter id="rough2" x="-6%" y="-6%" width="112%" height="112%">
      <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="21" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="1.8" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
    <marker id="ah" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M1 1 L11 6 L1 11 z" fill="context-stroke"/>
    </marker>
    <marker id="ah2" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M1 1 L11 6 L1 11 z" fill="context-stroke"/>
    </marker>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.1" fill="#C9BE9E" opacity="0.35"/>
    </pattern>
  </defs>"""


def squiggle(x1, y1, x2, y2, color, sw=2.4, seed=0, dash=None):
    """手绘感的弯曲线（用正弦扰动的贝塞尔）"""
    import random
    rnd = random.Random(seed)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    px, py = -dy / L, dx / L
    off = rnd.uniform(-14, 14)
    c1x, c1y = x1 + dx * 0.3 + px * off, y1 + dy * 0.3 + py * off
    c2x, c2y = x1 + dx * 0.7 + px * (off * 0.6), y1 + dy * 0.7 + py * (off * 0.6)
    d = f"M {x1:.1f} {y1:.1f} C {c1x:.1f} {c1y:.1f} {c2x:.1f} {c2y:.1f} {x2:.1f} {y2:.1f}"
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round"{da}/>')


def wobbly_rect(x, y, w, h, fill, stroke, sw=2, r=14, seed=1, filt="rough"):
    """手绘感矩形：用四条微弯的直线路径拼成"""
    import random
    rnd = random.Random(seed)
    j = lambda m: rnd.uniform(-m, m)
    p = []
    # 上边
    p.append(f"M {x+r+j(2):.1f} {y+j(1.6):.1f} L {x+w-r+j(2):.1f} {y+j(1.6):.1f}")
    # 右边
    p.append(f"M {x+w+j(1.6):.1f} {y+r+j(2):.1f} L {x+w+j(1.6):.1f} {y+h-r+j(2):.1f}")
    # 下边
    p.append(f"M {x+w-r+j(2):.1f} {y+h+j(1.6):.1f} L {x+r+j(2):.1f} {y+h+j(1.6):.1f}")
    # 左边
    p.append(f"M {x+j(1.6):.1f} {y+h-r+j(2):.1f} L {x+j(1.6):.1f} {y+r+j(2):.1f}")
    d = " ".join(p)
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-linejoin="round" stroke-linecap="round" filter="url(#{filt})"/>')


def marker_highlight(x, y, w, color="#F7D774", h=13, seed=3):
    import random
    rnd = random.Random(seed)
    d = (f"M {x:.0f} {y:.0f} Q {x+w*0.3:.0f} {y+h+rnd.uniform(-2,2):.1f} "
         f"{x+w*0.55:.0f} {y+rnd.uniform(-1.5,1.5):.1f} T {x+w:.0f} {y+rnd.uniform(-1.5,1.5):.1f}")
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{h}" '
            f'stroke-linecap="round" opacity="0.85" filter="url(#rough2)"/>')


def label_chip(x, y, text, color, fs=15):
    w = sum(wid(c, fs) for c in text) + 14
    h = fs + 11
    s = (f'<g transform="rotate({-1.1 if hash(text)%2 else 1.0} {x+w/2:.0f} {y+h/2:.0f})">'
         f'{wobbly_rect(x, y, w, h, color, color, 1, 7, seed=hash(text) % 999)}'
         f'<text x="{x+w/2:.0f}" y="{y+h/2+fs*0.35:.0f}" font-family="{FONT_K}" font-size="{fs}" '
         f'fill="#FFFFFF" text-anchor="middle" font-weight="700">{esc(text)}</text></g>')
    return s, w, h


def dashed_arrow(pts, color, label=None, lx=None, ly=None, fs=14):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    s = (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3.2" '
         f'stroke-dasharray="11 8" stroke-linecap="round" marker-end="url(#ah2)" '
         f'filter="url(#rough2)" opacity="0.92"/>')
    if label:
        tw = sum(wid(c, fs) for c in label) + 12
        lx = lx if lx is not None else (pts[0][0] + pts[1][0]) / 2
        ly = ly if ly is not None else (pts[0][1] + pts[1][1]) / 2
        s += (f'<g transform="rotate(-2 {lx:.0f} {ly:.0f})">'
              f'<rect x="{lx-tw/2:.0f}" y="{ly-11:.0f}" width="{tw:.0f}" height="22" rx="11" '
              f'fill="#FFFDF5" stroke="{color}" stroke-width="1.2" stroke-dasharray="4 3"/>'
              f'<text x="{lx:.0f}" y="{ly+5:.0f}" font-family="{FONT_B}" font-size="{fs}" '
              f'fill="{color}" text-anchor="middle" font-weight="700">{esc(label)}</text></g>')
    return s


# ---------------------------------------------------------------- 卡片
CARD_X = 196
CARD_W = W - M - CARD_X
IMG_W = 336
TXT_X = CARD_X + IMG_W + 26
TXT_W = W - M - TXT_X - 8


def card_height(st):
    h = 96                                   # 标题区
    for lb, txt in st["info"]:
        lines = wrap(txt, TXT_W - 78, 14.5)
        h += max(28, len(lines) * 20 + 8)
    al = len(wrap(st["allergy"], TXT_W - 60, 13)[:3])
    h += al * 18 + 20                         # 过敏条
    h += 46                                   # 底部余量
    return h


def sketch_placeholder(kind, idx, color):
    """无照片卡片的占位手绘小图：出发/返程用小车，酒店等用手绘元素"""
    x, y, w = CARD_X + 22, 22, IMG_W
    h = int(w * 0.75)
    o = []
    o.append(wobbly_rect(x, y, w, h, "#F6F1E4", "#C8BCA0", 2, 12, seed=idx + 101))
    cx, cy = x + w / 2, y + h / 2
    if kind == "car":
        # 手绘小汽车侧视
        o.append(f'<g transform="translate({cx-92} {cy-40})">')
        o.append(f'<path d="M 8 46 L 8 30 Q 10 22 22 22 L 40 22 L 56 6 L 106 6 L 124 22 '
                 f'L 158 22 Q 172 24 174 34 L 174 48 L 162 48 A 14 14 0 0 0 134 48 '
                 f'L 48 48 A 14 14 0 0 0 20 48 Z" fill="{color}" opacity="0.18" stroke="#4A4436" '
                 f'stroke-width="2.6" stroke-linejoin="round" filter="url(#rough2)"/>')
        o.append(f'<path d="M 60 24 L 76 12 L 100 12 L 100 24 Z" fill="#FFFFFF" stroke="#4A4436" '
                 f'stroke-width="2.2" filter="url(#rough2)"/>')
        o.append(f'<path d="M 108 24 L 108 12 L 130 12 L 146 24 Z" fill="#FFFFFF" stroke="#4A4436" '
                 f'stroke-width="2.2" filter="url(#rough2)"/>')
        o.append(f'<circle cx="34" cy="48" r="11" fill="#FFFDF7" stroke="#4A4436" stroke-width="2.6" '
                 f'filter="url(#rough2)"/>')
        o.append(f'<circle cx="148" cy="48" r="11" fill="#FFFDF7" stroke="#4A4436" stroke-width="2.6" '
                 f'filter="url(#rough2)"/>')
        o.append(f'<path d="M 20 66 L 176 66" stroke="#8A7F68" stroke-width="2" '
                 f'stroke-dasharray="9 8" stroke-linecap="round"/>')
        o.append('</g>')
    else:
        # 手绘路牌
        o.append(f'<g transform="translate({cx-70} {cy-52})">')
        o.append(f'<path d="M 62 40 L 62 104" stroke="#8A6F4E" stroke-width="7" '
                 f'stroke-linecap="round" filter="url(#rough2)"/>')
        o.append(f'<path d="M 12 8 L 118 8 L 118 52 L 12 52 Z" fill="{color}" opacity="0.16" '
                 f'stroke="#4A4436" stroke-width="2.6" stroke-linejoin="round" filter="url(#rough2)"/>')
        o.append(f'<path d="M 26 26 L 104 26 M 26 38 L 78 38" stroke="#4A4436" stroke-width="3" '
                 f'stroke-linecap="round" filter="url(#rough2)"/>')
        o.append('</g>')
    return "".join(o), h


def render_card(st, idx):
    col = st["color"]
    h = card_height(st)
    o = []
    o.append(f'<g transform="translate(0 0)">')
    o.append(wobbly_rect(CARD_X, 0, CARD_W, h, "#FFFDF7", "#C8BCA0", 2, 16, seed=idx * 7 + 3))
    # 左侧色条
    o.append(f'<path d="M {CARD_X+8} 16 L {CARD_X+8} {h-16}" stroke="{col}" stroke-width="6" '
             f'stroke-linecap="round" filter="url(#rough2)"/>')
    # 图片
    if st["img"] and art_exists(st["img"]):
        ih = int(IMG_W * 0.75)
        o.append(f'<clipPath id="clip{idx}"><rect x="{CARD_X+22}" y="22" width="{IMG_W}" '
                 f'height="{ih}" rx="10"/></clipPath>')
        o.append(f'<image x="{CARD_X+22}" y="22" width="{IMG_W}" height="{ih}" '
                 f'preserveAspectRatio="xMidYMid slice" clip-path="url(#clip{idx})" '
                 f'href="{sketch_b64(st["img"])}"/>')
        o.append(f'<rect x="{CARD_X+22}" y="22" width="{IMG_W}" height="{ih}" rx="10" '
                 f'fill="none" stroke="#8C7F63" stroke-width="2.4" filter="url(#rough2)"/>')
    else:
        ph, ih = sketch_placeholder(st.get("ph", "sign"), idx, col)
        o.append(ph)
    # 时间章
    o.append(f'<g transform="rotate(-3 {CARD_X+34} 40)">'
             f'{wobbly_rect(CARD_X+34, 30, 118, 46, col, col, 1.6, 8, seed=idx+41)}'
             f'<text x="{CARD_X+93}" y="{60}" font-family="{FONT_K}" font-size="24" '
             f'fill="#FFFFFF" text-anchor="middle" font-weight="700">{esc(st["time"])}</text></g>')
    # 标题
    ty = 44
    o.append(marker_highlight(TXT_X, ty - 22, min(330, sum(wid(c, 27) for c in st["title"])), seed=idx))
    o.append(f'<text x="{TXT_X}" y="{ty}" font-family="{FONT_K}" font-size="27" fill="{INK}" '
             f'font-weight="700">{esc(st["title"])}</text>')
    tw = sum(wid(c, 27) for c in st["title"])
    if st.get("tag"):
        chip, cw, ch = label_chip(TXT_X + tw + 14, ty - 24, st["tag"], col, 14)
        o.append(chip)
    o.append(f'<text x="{TXT_X}" y="{ty+26}" font-family="{FONT_B}" font-size="13.5" fill="#7A6E56">'
             f'{esc(st["sub"])}</text>')
    # 信息行
    y = ty + 52
    for lb, txt in st["info"]:
        chip, cw, ch = label_chip(TXT_X, y - 3, lb, col, 14)
        o.append(chip)
        lines = wrap(txt, TXT_W - 78, 14.5)
        for i, ln in enumerate(lines):
            o.append(f'<text x="{TXT_X+cw+9}" y="{y+14+i*20}" font-family="{FONT_B}" '
                     f'font-size="14.5" fill="#3A3A3A">{esc(ln)}</text>')
        y += max(28, len(lines) * 20 + 8)
    # 过敏条
    alines = wrap(st["allergy"], TXT_W - 60, 13)[:3]
    abox = alines.__len__() * 18 + 20
    o.append(wobbly_rect(TXT_X, y - 2, TXT_W, abox, "#F3EEFF", "#A78BD6", 1.4, 10, seed=idx + 61))
    o.append(f'<text x="{TXT_X+12}" y="{y+21}" font-family="{FONT_K}" font-size="14.5" fill="#5B3FA8" '
             f'font-weight="700">过敏</text>')
    for i, ln in enumerate(alines):
        o.append(f'<text x="{TXT_X+12}" y="{y+21+i*18}" font-family="{FONT_B}" font-size="13" '
                 f'fill="#4A3A78">{esc(ln)}</text>')
    o.append('</g>')
    return "".join(o), h


# ---------------------------------------------------------------- 路线示意图
MAP_X, MAP_Y, MAP_W, MAP_H = 60, 0, W - 120, 700


def render_map():
    o = []
    o.append(wobbly_rect(MAP_X, MAP_Y, MAP_W, MAP_H, "#F3F7F4", "#9DB8A8", 2.4, 18, seed=77))
    ox, oy = MAP_X, MAP_Y
    # 长江：自西北向东南斜带，把河西与主城分开
    o.append(f'<path d="M {ox+150} {oy+20} C {ox+210} {oy+190} {ox+300} {oy+340} '
             f'{ox+400} {oy+470} C {ox+490} {oy+590} {ox+560} {oy+680} {ox+600} {oy+760} '
             f'L {ox+490} {oy+760} C {ox+450} {oy+680} {ox+386} {oy+590} {ox+300} {oy+470} '
             f'C {ox+205} {oy+338} {ox+115} {oy+190} {ox+52} {oy+20} Z" '
             f'fill="#CFE0EA" opacity="0.78" filter="url(#rough2)"/>')
    o.append(f'<text x="{ox+262}" y="{oy+508}" font-family="{FONT_K}" font-size="19" fill="#5E8095" '
             f'transform="rotate(58 {ox+262} {oy+508})">长江</text>')
    # 玄武湖
    o.append(f'<path d="M {ox+566} {oy+212} q 32 -17 64 -4 q 26 12 8 30 q -32 21 -74 6 '
             f'q -17 -17 2 -32 z" fill="#BBDCE8" stroke="#7FB2C6" stroke-width="2" '
             f'filter="url(#rough2)"/>')
    # 紫金山
    o.append(f'<path d="M {ox+760} {oy+196} q 20 -34 44 -10 q 20 20 -4 34 q -30 14 -40 -24 z" '
             f'fill="#D9E7CE" stroke="#A9C493" stroke-width="1.8" filter="url(#rough2)"/>')
    o.append(f'<text x="{ox+756}" y="{oy+202}" font-family="{FONT_K}" font-size="12.5" '
             f'fill="#5F7A4A">紫金山</text>')
    # 上海角标插图
    o.append(wobbly_rect(ox+930, oy+22, 178, 112, "#FFFDF7", "#A8998A", 1.8, 12, seed=131))
    o.append(f'<text x="{ox+1019}" y="{oy+52}" font-family="{FONT_K}" font-size="17" fill="#6B6152" '
             f'text-anchor="middle" font-weight="700">上海松江</text>')
    o.append(f'<path d="M {ox+1019} {oy+60} L {ox+1019} {oy+116}" stroke="#8A6A48" '
             f'stroke-width="3" marker-end="url(#ah)" filter="url(#rough2)"/>')
    o.append(f'<text x="{ox+1019}" y="{oy+127}" font-family="{FONT_B}" font-size="11.5" fill="#9C8F7A" '
             f'text-anchor="middle">出发地 · 沿高速西南行</text>')
    # 路线
    pos = {n[0]: (n[1], n[2]) for n in MAP_NODES}
    for a, b, col, lab, t, off in MAP_ROUTES:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        o.append(dashed_arrow([(x1, y1), (x2, y2)], col, None))
        lx = x1 + (x2 - x1) * t
        ly = y1 + (y2 - y1) * t + off
        o.append(dashed_arrow([], col, lab, lx=lx, ly=ly))
    # 节点
    for num, x, y, name, col in MAP_NODES:
        if num == 1:
            continue
        o.append(f'<circle cx="{x}" cy="{y}" r="17" fill="{col}" stroke="#FFFFFF" stroke-width="3.5" '
                 f'filter="url(#rough2)"/>')
        o.append(f'<text x="{x}" y="{y+7}" font-family="{FONT_B}" font-size="16" fill="#FFFFFF" '
                 f'text-anchor="middle" font-weight="800">{num}</text>')
        anchor, tx, ty = "middle", x, y + 32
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
        o.append(f'<text x="{tx}" y="{ty}" font-family="{FONT_K}" font-size="16" fill="#3E3A2E" '
                 f'text-anchor="{anchor}" font-weight="700">{esc(name)}</text>')
    # 图例
    lx, ly = MAP_X + 22, MAP_Y + MAP_H - 92
    o.append(wobbly_rect(lx - 12, ly - 28, 336, 82, "#FFFDF7", "#C8BCA0", 1.6, 10, seed=91))
    items = [("Day 1 抵达夜游", D1), ("Day 2 淘石放电", D2), ("Day 3 室内湖景", D3)]
    for i, (t, c) in enumerate(items):
        o.append(f'<path d="M {lx} {ly+i*22} L {lx+30} {ly+i*22}" stroke="{c}" stroke-width="3.2" '
                 f'stroke-dasharray="10 7" stroke-linecap="round"/>')
        o.append(f'<text x="{lx+38}" y="{ly+i*22+6}" font-family="{FONT_B}" font-size="14" '
                 f'fill="#4A4436">{esc(t)}</text>')
    o.append(f'<text x="{lx}" y="{ly+74}" font-family="{FONT_B}" font-size="12.5" fill="#8A7F68">'
             f'示意图，非等比地理图，仅示点位与先后</text>')
    # 指北针
    nx, ny = MAP_X + MAP_W - 58, MAP_Y + 58
    o.append(f'<g transform="rotate(-12 {nx} {ny})">'
             f'<path d="M {nx} {ny-28} L {nx+10} {ny+13} L {nx} {ny+4} L {nx-10} {ny+13} Z" '
             f'fill="#6E6552" filter="url(#rough2)"/>'
             f'<text x="{nx}" y="{ny+31}" font-family="{FONT_K}" font-size="16" fill="#6E6552" '
             f'text-anchor="middle">北</text></g>')
    return "".join(o)


# ---------------------------------------------------------------- 横向时间轴
TL_X, TL_Y, TL_W = 60, 0, W - 120
TL_H = 336


def render_timeline():
    o = []
    o.append(wobbly_rect(TL_X, TL_Y, TL_W, TL_H, "#FFFDF7", "#C8BCA0", 2.2, 18, seed=55))
    o.append(f'<text x="{TL_X+24}" y="{TL_Y+40}" font-family="{FONT_K}" font-size="23" fill="#2B2B2B" '
             f'font-weight="700">三日时间轴</text>')
    o.append(f'<text x="{TL_X+158}" y="{TL_Y+40}" font-family="{FONT_B}" font-size="14" fill="#8A7F68">'
             f'横轴为一天内的时间，色块为当日安排，色块之间的虚线为转场车程</text>')
    gx, gw = TL_X + 152, TL_W - 194
    t0, t1 = 8.0, 20.0
    for t in range(8, 21, 2):
        x = gx + (t - t0) / (t1 - t0) * gw
        o.append(f'<path d="M {x:.1f} {TL_Y+52} L {x:.1f} {TL_Y+TL_H-42}" stroke="#E2DAC6" '
                 f'stroke-width="1.2" stroke-dasharray="3 5"/>')
        o.append(f'<text x="{x:.1f}" y="{TL_Y+68}" font-family="{FONT_B}" font-size="12" '
                 f'fill="#A79A80" text-anchor="middle">{t}:00</text>')
    for i, (dn, col, dname, segs) in enumerate(TL_DAYS):
        ry = TL_Y + 88 + i * 76
        o.append(f'<g transform="translate(0 {ry})">')
        o.append(f'<text x="{TL_X+24}" y="16" font-family="{FONT_K}" font-size="19" fill="{col}" '
                 f'font-weight="700">Day {dn}</text>')
        o.append(f'<text x="{TL_X+24}" y="36" font-family="{FONT_B}" font-size="12" fill="#8A7F68">'
                 f'{esc(dname)}</text>')
        prev_end = None
        for (a, b, name, sub) in segs:
            x1 = gx + (a - t0) / (t1 - t0) * gw
            x2 = gx + (b - t0) / (t1 - t0) * gw
            o.append(wobbly_rect(x1, 0, x2 - x1, 40, col, col, 1.4, 8, seed=int(a * 10) + dn))
            o.append(f'<text x="{(x1+x2)/2:.1f}" y="17" font-family="{FONT_K}" font-size="14.5" '
                     f'fill="#FFFFFF" text-anchor="middle" font-weight="700">{esc(name)}</text>')
            o.append(f'<text x="{(x1+x2)/2:.1f}" y="32" font-family="{FONT_B}" font-size="11.5" '
                     f'fill="#FFFFFF" text-anchor="middle" opacity="0.88">{esc(sub)}</text>')
            if prev_end is not None:
                o.append(f'<path d="M {prev_end:.1f} 20 L {x1:.1f} 20" stroke="#8A7F68" '
                         f'stroke-width="2" stroke-dasharray="5 4" marker-end="url(#ah2)"/>')
            prev_end = x2
        o.append('</g>')
    return "".join(o)


def render_cover(y0):
    o = []
    o.append(wobbly_rect(MAP_X, y0, W - 120, 196, "#FFF8E8", "#C0392B", 2.6, 20, seed=13))
    o.append(f'<text x="{MAP_X+34}" y="{y0+64}" font-family="{FONT_K}" font-size="52" fill="#2B2B2B" '
             f'font-weight="700">南京元旦 3 天 2 晚</text>')
    o.append(f'<text x="{MAP_X+36}" y="{y0+104}" font-family="{FONT_K}" font-size="27" fill="#C0392B" '
             f'font-weight="700">手绘自驾攻略图 · 图景点 标路线</text>')
    o.append(f'<text x="{MAP_X+36}" y="{y0+140}" font-family="{FONT_B}" font-size="15.5" fill="#6B6152">'
             f'2027 年 1 月 1 日至 3 日 · 上海松江往返南京 · 外公外婆、父母、3 岁男宝</text>')
    o.append(f'<text x="{MAP_X+36}" y="{y0+166}" font-family="{FONT_B}" font-size="14.5" fill="#6B6152">'
             f'住南京滨江雅高瑞享酒店 2 间 2 晚 · 全程约 770 公里 · 含动物毛发过敏专项动线</text>')
    # 右侧日期章
    sx = W - M - 250
    o.append(f'<g transform="rotate(4 {sx+110} {y0+98})">'
             f'{wobbly_rect(sx, y0+40, 220, 116, "#C0392B", "#C0392B", 2, 14, seed=29)}'
             f'<text x="{sx+110}" y="{y0+84}" font-family="{FONT_K}" font-size="34" fill="#FFFFFF" '
             f'text-anchor="middle" font-weight="700">元旦假期</text>'
             f'<text x="{sx+110}" y="{y0+122}" font-family="{FONT_B}" font-size="21" fill="#FFE0D6" '
             f'text-anchor="middle" font-weight="700">1.1 至 1.3 出发</text></g>')
    return "".join(o), 196 + 18


def render_footer(y0):
    o = []
    o.append(f'<text x="{MAP_X}" y="{y0+22}" font-family="{FONT_K}" font-size="21" fill="#2B2B2B" '
             f'font-weight="700">信息来源</text>')
    o.append(f'<path d="M {MAP_X} {y0+32} L {MAP_X+W-120} {y0+32}" stroke="#C8BCA0" stroke-width="1.8"/>')
    colw = (W - 120) / 2 - 14
    half = (len(SOURCES) + 1) // 2
    for ci in range(2):
        sub = SOURCES[ci * half:(ci + 1) * half]
        x = MAP_X + 6 + ci * ((W - 120) / 2)
        yy = y0 + 58
        for (n, t, u, d) in sub:
            o.append(f'<circle cx="{x+5}" cy="{yy-5}" r="4" fill="#B8A886"/>')
            o.append(f'<text x="{x+18}" y="{yy}" font-family="{FONT_B}" font-size="12.5" fill="#3A3A3A">'
                     f'<tspan font-weight="800">{n}</tspan> {esc(t)}</text>')
            for li, ln in enumerate(wrap(d, colw - 30, 12)):
                o.append(f'<text x="{x+18}" y="{yy+16+li*15}" font-family="{FONT_B}" font-size="12" '
                         f'fill="#7A7263">{esc(ln)}</text>')
            yy += 16 + len(wrap(d, colw - 30, 12)) * 15 + 10
    o.append(f'<path d="M {MAP_X} {y0+400} L {MAP_X+W-120} {y0+400}" stroke="#C8BCA0" stroke-width="1.8"/>')
    note = ("平台报价与游客反馈均为参考，以现场公示、电话确认和实时导航为准。"
            "用药剂量须由医生按孩子体重确定。生成日期 2026 年 12 月 15 日。")
    for i, ln in enumerate(wrap(note, W - 140, 12.5)):
        o.append(f'<text x="{MAP_X+6}" y="{y0+424+i*17}" font-family="{FONT_B}" font-size="12.5" '
                 f'fill="#8A7F68">{esc(ln)}</text>')
    return "".join(o), 460


def render_tips(y0):
    o = []
    o.append(f'<text x="{MAP_X}" y="{y0}" font-family="{FONT_K}" font-size="21" fill="#2B2B2B" '
             f'font-weight="700">出发前确认清单</text>')
    o.append(f'<rect x="{MAP_X}" y="{y0+10}" width="{W-120}" height="1.6" fill="#C8BCA0"/>')
    left = [
        "酒店停车是否免费，电话 +86 25 5281 1888",
        "酒店要求无烟无宠房型，撤走房内毛绒玩具",
        "雨花石公园元旦营业时间与停车，025-57580009",
        "3 岁儿童安全座椅",
        "银杏湖公众号订票，1 月 1 日开园时间看公告，跨年通宵后可能推迟",
        "给孩子备雪地鞋与厚手套，冰雪世界必须穿鞋套",
        "科技馆带全员身份证或公众号二维码，025-58076111",
    ]
    right = [
        "12 月 26 日 18:00 预约南博 1 月 3 日上午场",
        "向儿科医生确认抗组胺药具体剂量并带足三天量",
        "备齐无香湿巾、生理盐水洗鼻、儿童口罩、替换衣物",
        "打印 3 份过敏史提示卡，同行长辈各带一份",
        "急诊信息：南京市儿童医院广州路院区，广州路 72 号，025-83117500",
        "ETC 正常，导航设为避开拥堵",
        "南博与科技馆周一二闭馆，核对每日开放安排",
    ]
    o.append('<g transform="translate(0 26)">')
    for ci, col in enumerate([left, right]):
        x = MAP_X + 8 + ci * ((W - 120) / 2)
        o.append(f'<text x="{x}" y="0" font-family="{FONT_K}" font-size="17" fill="#2B2B2B" '
                 f'font-weight="700">{"必办" if ci == 0 else "复核"}</text>')
        for i, t in enumerate(col):
            o.append(f'<g transform="translate({x} {22+i*26})">'
                     f'<path d="M 2 8 L 8 14 L 20 1" fill="none" stroke="#C0392B" stroke-width="2.6" '
                     f'stroke-linecap="round" stroke-linejoin="round" filter="url(#rough2)"/>'
                     f'<text x="30" y="13" font-family="{FONT_B}" font-size="14" fill="#3A3A3A">'
                     f'{esc(t)}</text></g>')
    o.append('</g>')
    return "".join(o), 26 + 7 * 26 + 30


# ---------------------------------------------------------------- 组装
def build_pages():
    """返回若干页 SVG 字符串（分页打印用）"""
    pages = []
    # 区块序列
    blocks = []
    blocks.append(("cover", None))
    blocks.append(("timeline", None))
    blocks.append(("map", None))
    for i, st in enumerate(STOPS):
        blocks.append(("card", (i, st)))
    blocks.append(("tips", None))
    blocks.append(("footer", None))

    # 分页：按区块高度顺序装箱
    cur = []
    curh = 0
    avail = H - 2 * M
    for kind, payload in blocks:
        if kind == "cover":
            blk = (render_cover(0)[0], 196 + 18)
        elif kind == "timeline":
            blk = (render_timeline(), TL_H + 20)
        elif kind == "map":
            blk = (render_map(), MAP_H + 20)
        elif kind == "card":
            c, ch = render_card(payload[1], payload[0])
            blk = (c, ch + 12)
        elif kind == "tips":
            blk = (render_tips(0)[0], 26 + 7 * 26 + 26)
        else:
            blk = (render_footer(0)[0], 460)
        if curh + blk[1] > avail and cur:
            pages.append(cur)
            cur, curh = [], 0
        cur.append((kind, blk[0], blk[1]))
        curh += blk[1]
    if cur:
        pages.append(cur)

    svgs = []
    for pi, page in enumerate(pages):
        body = []
        y = M
        for kind, content, bh in page:
            body.append(f'<g transform="translate(0 {y})">{content}</g>')
            y += bh
        svgs.append((pi, len(pages), "".join(body)))
    return svgs


def render_page_svg(body, pi, total, out_h):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {out_h}" width="{W}" height="{out_h}" font-family="{FONT_B}">
{defs()}
<rect width="{W}" height="{out_h}" fill="{PAPER}"/>
<rect width="{W}" height="{out_h}" fill="url(#dots)" opacity="0.5"/>
{body}
<text x="{M}" y="{out_h-18}" font-family="{FONT_B}" font-size="13" fill="#A79A80">南京元旦手绘自驾攻略图 · 第 {pi+1} 页 / 共 {total} 页</text>
</svg>"""


def main():
    # ---- 连续长图（一张）
    body = []
    y = M
    body.append(render_cover(y)[0]); y += 196 + 18
    body.append(f'<g transform="translate(0 {y})">{render_timeline()}</g>'); y += TL_H + 20
    body.append(f'<g transform="translate(0 {y})">{render_map()}</g>'); y += MAP_H + 20
    for i, st in enumerate(STOPS):
        c, h = render_card(st, i)
        body.append(f'<g transform="translate(0 {y})">{c}</g>')
        y += h + 12
    body.append(f'<g transform="translate(0 {y})">{render_tips(0)[0]}</g>'); y += 26 + 7 * 26 + 24
    body.append(f'<g transform="translate(0 {y})">{render_footer(0)[0]}</g>'); y += 460 + M
    total_h = int(y)
    svg = render_page_svg("".join(body), 0, 1, total_h)
    p_long = os.path.join(BASE, OUT_NAME + "-长图.svg")
    with open(p_long, "w", encoding="utf-8") as f:
        f.write(svg)
    print("long svg", p_long, total_h)

    # ---- 分页 SVG（PDF 用）
    pages = build_pages()
    for pi, (idx, total, b) in enumerate(pages):
        ph = H
        s = render_page_svg(b, idx, total, ph)
        p = os.path.join(BASE, f"{OUT_NAME}-page_{pi+1}.svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        print("page", pi + 1, p)


if __name__ == "__main__":
    main()
