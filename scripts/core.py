# -*- coding: utf-8 -*-
"""生成手绘风南京元旦攻略图：SVG（连续长图 + 分页 PDF 用页面）"""
import base64, os, math, json

import icons as ICON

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


def hhmm(t):
    """把浮点小时（如 8.5）转成 24 小时制 HH:MM（如 08:30）。"""
    total = int(round(float(t) * 60))
    return f"{total // 60:02d}:{total % 60:02d}"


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
try:
    from trip_data import TRANSPORT
except ImportError:
    TRANSPORT = []
try:
    from trip_data import TRANSIT
except ImportError:
    TRANSIT = []
try:
    from trip_data import PACKING
except ImportError:
    PACKING = {}
try:
    from trip_data import WEATHER, WEATHER_BACKUPS
except ImportError:
    WEATHER, WEATHER_BACKUPS = {}, []
try:
    from trip_data import RANKING
except ImportError:
    RANKING = {}
try:
    from trip_data import NICHE_SPOTS
except ImportError:
    NICHE_SPOTS = []
try:
    from trip_data import HOTELS
except ImportError:
    HOTELS = []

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


def dashed_arrow(pts, color, label=None, lx=None, ly=None, fs=14, dash=None):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    s = (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3.2" '
         f'stroke-dasharray="{dash or "11 8"}" stroke-linecap="round" marker-end="url(#ah2)" '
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



# ---------------------------------------------------------------- 交通方式
MODES = {
    "car": ("自驾", "#8A6A48"),
    "charter": ("包车", "#A06B3E"),
    "rail": ("高铁", "#2E5C74"),
    "flight": ("飞机", "#1F6FB2"),
    "metro": ("地铁", "#7B5EA7"),
    "taxi": ("出租", "#C9872B"),
    "bus": ("公交", "#3F7D4B"),
    "coach": ("大巴", "#4E7D5A"),
    "ferry": ("轮渡", "#3B8FA3"),
    "walk": ("步行", "#8A7F68"),
    "bike": ("骑行", "#6B8E23"),
}
DARK_MODES = {
    "car": "#FFD84D", "charter": "#FFD84D", "rail": "#38E1FF",
    "flight": "#6EF2A0", "metro": "#B08CFF", "taxi": "#FFB454",
    "bus": "#6EF2A0", "coach": "#6EF2A0", "ferry": "#38E1FF",
    "walk": "#E9F0F8", "bike": "#FF6B8A",
}
MODE_DASH = {
    "car": "11 8", "charter": "11 8", "rail": "16 6 3 6",
    "flight": "4 8", "metro": "2 6", "taxi": "8 6",
    "bus": "10 6 2 6", "coach": "10 6 2 6", "ferry": "14 7",
    "walk": "2 7", "bike": "5 6",
}


def mode_name(mode):
    return MODES.get(mode, (mode or "自驾", ""))[0]


def mode_color(mode, fallback=None, dark=False):
    if dark:
        return DARK_MODES.get(mode, fallback or "#FFD84D")
    return MODES.get(mode, (None, fallback or "#8A6A48"))[1]


def mode_icon(mode, cx, cy, size=18, color=None, dark=False):
    """以 cx,cy 为中心的手绘交通图标，纯路径，无文字。"""
    m = (mode or "car").lower()
    col = color or mode_color(m, dark=dark)
    s = size / 20.0
    o = ['<g transform="translate(%.1f %.1f) scale(%.4f)" fill="none" stroke="%s" '
         'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' %
         (cx, cy, s, col)]
    if m == "flight":
        o.append('<path d="M -9 0 L 10 -9 L 5 9 L 0 3 L -5 7 Z"/>')
        o.append('<path d="M -5 7 L -1 -1 L 10 -9"/>')
    elif m in ("rail", "metro"):
        o.append('<path d="M -6 -8 Q -6 -11 -3 -11 L 3 -11 Q 6 -11 6 -8 L 6 5 '
                 'Q 6 8 3 8 L -3 8 Q -6 8 -6 5 Z"/>')
        o.append('<path d="M -4 -4 L 4 -4 M -4 1 L 4 1"/>')
        o.append('<path d="M -5 8 L -7 11 M 5 8 L 7 11 M -9 11 L 9 11"/>')
    elif m == "walk":
        o.append('<circle cx="-1" cy="-8" r="3.2"/>')
        o.append('<path d="M -1 -4 L -1 3 L -6 10 M -1 3 L 5 9 M -6 -1 L -10 3 M -1 -2 L 5 1"/>')
    elif m in ("ferry", "bike"):
        o.append('<path d="M -10 3 L 10 3 L 6 9 L -6 9 Z"/>')
        o.append('<path d="M -3 3 L -3 -6 L 5 -6 M -3 -6 L 5 2 M -11 12 Q -7 9 -3 12 '
                 'T 5 12 T 11 12"/>')
    elif m in ("bus", "coach"):
        o.append('<path d="M -9 -8 L 9 -8 L 9 6 L -9 6 Z"/>')
        o.append('<path d="M -6 -4 L -1 -4 M 1 -4 L 6 -4 M -6 2 L 6 2"/>')
        o.append('<circle cx="-5" cy="8" r="2.4"/><circle cx="5" cy="8" r="2.4"/>')
    elif m == "taxi":
        o.append('<path d="M -9 5 L -9 -1 L -6 -1 L -3 -6 L 4 -6 L 7 -1 L 9 -1 L 9 5 Z"/>')
        o.append('<path d="M -2 -7 L 2 -7 L 2 -10 L -2 -10 Z"/>')
        o.append('<path d="M -3 -3 L 3 -3 M -4 1 L 4 1"/>')
        o.append('<circle cx="-5" cy="7" r="2.2"/><circle cx="5" cy="7" r="2.2"/>')
    else:
        o.append('<path d="M -10 5 L -10 -1 L -7 -1 L -4 -6 L 4 -6 L 7 -1 L 10 -1 L 10 5 Z"/>')
        o.append('<path d="M -3 -4 L -1 -7 L 3 -7 L 5 -1 L -5 -1 Z"/>')
        o.append('<circle cx="-5.5" cy="7" r="2.4"/><circle cx="5.5" cy="7" r="2.4"/>')
    o.append('</g>')
    return "".join(o)


def transport_legs():
    out = []
    for leg in TRANSPORT:
        if isinstance(leg, dict):
            out.append(leg)
        elif isinstance(leg, (list, tuple)) and len(leg) >= 3:
            out.append({"mode": leg[0], "from": leg[1], "to": leg[2],
                        "depart": leg[3] if len(leg) > 3 else "",
                        "arrive": leg[4] if len(leg) > 4 else "",
                        "duration": leg[5] if len(leg) > 5 else "",
                        "detail": leg[6] if len(leg) > 6 else ""})
    return out


def arc_points(x1, y1, x2, y2, lift=48, n=14):
    """高铁/飞机以外的跨城段可用轻微弧线表示，返回折线点列。"""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - lift
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        px = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t ** 2 * x2
        py = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t ** 2 * y2
        pts.append((px, py))
    return pts


def transport_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                    sub="#7A6E56", dark=False, box=None):
    """跨城交通与落地短驳一览。返回 (svg, height)。"""
    legs = transport_legs()
    if not legs:
        return "", 0
    box = box or wobbly_rect
    rows = int(math.ceil(len(legs) / 2.0))
    hh = 70 + rows * 116 + 34
    cw = (MAP_W - 60) / 2
    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=157)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">交通衔接</text>' %
             (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '跨城与落地短驳一览</text>' %
             (MAP_X + 196, y0 + 36, FONT_B, sub))
    for i, leg in enumerate(legs):
        col, row = i % 2, i // 2
        x = MAP_X + 20 + col * (cw + 20)
        y = y0 + 70 + row * 116
        mode = (leg.get("mode") or "car").lower()
        colr = mode_color(mode, dark=dark)
        o.append(box(x, y, cw, 104, fill, colr, 1.4, 10, seed=170 + i))
        o.append(mode_icon(mode, x + 30, y + 30, 24, colr, dark))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="15" fill="%s" '
                 'font-weight="700">%s</text>' %
                 (x + 52, y + 24, FONT_K, colr, esc(mode_name(mode))))
        dur = leg.get("duration") or ""
        if dur:
            o.append('<text x="%.0f" y="%d" font-family="%s" font-size="12.5" fill="%s" '
                     'text-anchor="end">%s</text>' %
                     (x + cw - 14, y + 24, FONT_B, sub, esc(dur)))
        route = "%s 至 %s" % (leg.get("from", ""), leg.get("to", ""))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="15" fill="%s" '
                 'font-weight="700">%s</text>' %
                 (x + 52, y + 47, FONT_K, ink, esc(route)))
        times = []
        if leg.get("depart"):
            times.append(leg["depart"] + " 发")
        if leg.get("arrive"):
            times.append(leg["arrive"] + " 到")
        if times:
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s">%s</text>' %
                     (x + 52, y + 65, FONT_B, sub, esc(" · ".join(times))))
        for li, ln in enumerate(wrap(leg.get("detail", ""), cw - 78, 12)[:2]):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">%s</text>' %
                     (x + 52, y + 84 + li * 15, FONT_B, sub, esc(ln)))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">'
             '车次、班次与票价以购票页面或现场公示为准。</text>' %
             (MAP_X + 24, y0 + hh - 14, FONT_B, sub))
    return "".join(o), hh


def transit_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                  sub="#7A6E56", dark=False, box=None):
    """按规划行程路线的公共交通指引。每条含线路、换乘、时长、票价、适用日。返回 (svg, height)。"""
    if not TRANSIT:
        return "", 0
    box = box or wobbly_rect
    rows = int(math.ceil(len(TRANSIT) / 2.0))
    hh = 70 + rows * 116 + 34
    cw = (MAP_W - 60) / 2
    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=317)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">公共交通指引</text>' % (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '按行程路线的地铁与公交衔接 · 可替代自驾段</text>' %
             (MAP_X + 196, y0 + 36, FONT_B, sub))
    for i, leg in enumerate(TRANSIT):
        col, row = i % 2, i // 2
        x = MAP_X + 20 + col * (cw + 20)
        y = y0 + 70 + row * 116
        mode = (leg.get("mode") or "metro").lower()
        colr = mode_color(mode, dark=dark)
        o.append(box(x, y, cw, 104, fill, colr, 1.4, 10, seed=340 + i))
        o.append(mode_icon(mode, x + 28, y + 28, 22, colr, dark))
        day = leg.get("day", "")
        head = "%s 至 %s" % (leg.get("from", ""), leg.get("to", ""))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="14.5" fill="%s" '
                 'font-weight="700">%s</text>' % (x + 50, y + 24, FONT_K, ink, esc(head)))
        if day:
            dw = sum(wid(c, 11) for c in str(day)) + 16
            o.append('<text x="%.0f" y="%d" font-family="%s" font-size="11" fill="%s" '
                     'text-anchor="end">%s</text>' % (x + cw - 12, y + 24, FONT_B, colr, esc(str(day))))
        line = leg.get("line", "")
        if line:
            # 实底 chip：避免 rotate+filter 组合导致填充丢失、白字不可读
            chip_w = int(sum(wid(c, 12) for c in line)) + 18
            o.append('<rect x="%d" y="%d" width="%d" height="22" rx="6" fill="%s"/>' %
                     (x + 50, y + 32, chip_w, colr))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="#FFFFFF" '
                     'font-weight="700">%s</text>' %
                     (x + 50 + 9, y + 47, FONT_K, esc(line)))
        dur = leg.get("duration", "")
        fare = leg.get("fare", "")
        tail = " · ".join([s for s in (dur, fare) if s])
        if tail:
            o.append('<text x="%.0f" y="%d" font-family="%s" font-size="12" fill="%s" '
                     'text-anchor="end">%s</text>' % (x + cw - 12, y + 48, FONT_B, sub, esc(tail)))
        transfer = leg.get("transfer", "")
        if transfer:
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">%s</text>' %
                     (x + 50, y + 72, FONT_B, sub, esc("换乘 · " + transfer)))
        detail = leg.get("detail", "")
        for li, ln in enumerate(wrap(detail, cw - 76, 11.5)[:2]):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="11.5" fill="%s">%s</text>' %
                     (x + 50, y + 88 + li * 14, FONT_B, sub, esc(ln)))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">'
             '线路、班次与票价以当地地铁官方 App 或现场公示为准。</text>' %
             (MAP_X + 24, y0 + hh - 14, FONT_B, sub))
    return "".join(o), hh


def packing_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                  sub="#7A6E56", dark=False, box=None):
    """行前物品准备清单。分类分组 + 特殊人群醒目提醒。返回 (svg, height)。"""
    if not PACKING:
        return "", 0
    box = box or wobbly_rect
    groups = PACKING.get("groups", [])
    specials = PACKING.get("special", [])
    # 分类两列排布，每类标题 + 表头 + 条目；特殊人群块整宽置底
    rows = int(math.ceil(len(groups) / 2.0))
    per = 27
    head_h = 24
    unit = 26 + head_h + per * 3 + 12
    group_h = rows * unit
    sp_h = 0
    for sp in specials:
        nl = len(wrap(sp.get("detail", ""), MAP_W - 120, 12))
        sp_h += (34 + nl * 16 + 10) + 12
    hh = 70 + group_h + sp_h + 40
    cw = (MAP_W - 60) / 2
    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=411)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">行前物品准备清单</text>' % (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '勾选已备 · 自填数量 · 特殊人群与事项单独核对</text>' % (MAP_X + 250, y0 + 36, FONT_B, sub))
    gy = y0 + 66
    for i, g in enumerate(groups):
        col, row = i % 2, i // 2
        x = MAP_X + 20 + col * (cw + 20)
        y = gy + row * unit
        o.append('<text x="%d" y="%d" font-family="%s" font-size="16" fill="%s" '
                 'font-weight="700">▍%s</text>' % (x, y + 18, FONT_K, ink, esc(g.get("title", ""))))
        # 表头：勾选 / 物品种类 / 数量（自填）
        hy = y + 42
        o.append('<text x="%d" y="%d" font-family="%s" font-size="11" fill="%s">'
                 '✓</text>' % (x + 8, hy, FONT_B, sub))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="11" fill="%s">'
                 '物品种类</text>' % (x + 30, hy, FONT_B, sub))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="11" fill="%s" '
                 'text-anchor="end">数量</text>' % (x + cw - 12, hy, FONT_B, sub))
        o.append('<path d="M %d %d L %d %d" stroke="%s" stroke-width="1" opacity="0.5"/>' %
                 (x, hy + 6, x + cw, hy + 6, stroke))
        items = g.get("items", [])
        for li, raw in enumerate(items[:3]):
            name = raw.get("name", "") if isinstance(raw, dict) else str(raw)
            preset = raw.get("qty", "") if isinstance(raw, dict) else ""
            iy = y + head_h + 44 + li * per
            # 勾选框（打印后手动勾选）
            o.append('<rect x="%d" y="%d" width="16" height="16" rx="3" fill="none" '
                     'stroke="%s" stroke-width="1.8"/>' % (x + 2, iy - 14, stroke))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' %
                     (x + 30, iy, FONT_B, ink, esc(name)))
            # 数量填写格：右端方框，预填 qty 时显示，否则留空供手写
            qx = x + cw - 62
            qy = iy - 15
            o.append('<rect x="%d" y="%d" width="50" height="20" rx="3" fill="none" '
                     'stroke="%s" stroke-width="1.2" opacity="0.85"/>' % (qx, qy, stroke))
            if preset:
                o.append('<text x="%d" y="%d" font-family="%s" font-size="11" fill="%s" '
                         'text-anchor="middle">%s</text>' %
                         (qx + 25, iy, FONT_B, ink, esc(str(preset))))
    sy = gy + group_h + 6
    for spi, sp in enumerate(specials):
        sptag = sp.get("tag", "特别注意")
        detail = sp.get("detail", "")
        dlines = wrap(detail, MAP_W - 120, 12)
        nlines = len(dlines)
        bh = 34 + nlines * 16 + 10
        o.append(box(MAP_X + 20, sy, MAP_W - 40, bh, fill, D1, 2, 10, seed=430 + spi))
        # 标签用红色粗体直接写在框内首行，避免 chip 压框线导致文字被裁
        o.append('<text x="%d" y="%d" font-family="%s" font-size="15" fill="%s" '
                 'font-weight="700">▍%s</text>' %
                 (MAP_X + 38, sy + 24, FONT_K, D1, esc(sptag)))
        for li, ln in enumerate(dlines):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">%s</text>' %
                     (MAP_X + 44, sy + 44 + li * 16, FONT_B, ink, esc(ln)))
        sy += bh + 12
    o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">'
             '药品剂量、过敏与婴幼儿用品按随行成员实际情况调整。</text>' %
             (MAP_X + 24, y0 + hh - 14, FONT_B, sub))
    return "".join(o), hh


def ranking_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                  sub="#7A6E56", dark=False, box=None):
    """目的地 TOP10 评选口径。出行时间、人群画像、适应度矩阵、硬门槛与反推荐。"""
    if not RANKING:
        return "", 0
    box = box or wobbly_rect
    filt = "rough2" if not dark else "pen2"
    accent = "#C0392B" if not dark else "#38E1FF"
    accent2 = "#2E5C74" if not dark else "#6EF2A0"
    avoid_c = D1 if not dark else "#FF6B8A"
    has_img = bool(RANKING.get("img")) and art_exists(RANKING["img"])
    img_w = 216 if has_img else 0
    text_w = MAP_W - 96 - img_w
    rows = []

    def add(ic, label, text, col):
        if not text:
            return
        rows.append((ic, label, wrap(str(text), text_w - 120, 13), col))

    add("people", "人群", RANKING.get("audience"), accent)
    add("calendar", "时间", RANKING.get("time_profile"), accent2)
    add("star", "维度", RANKING.get("criteria") or
        "人群适配 · 季节时令 · 时段效率 · 拥挤预约 · 稀缺度 · 风险可控 · 性价比 · 场景表现", accent2)
    add("info", "假设", RANKING.get("assumption"), sub)
    for gt in (RANKING.get("hard_gates") or [])[:3]:
        add("shield", "门槛", gt, avoid_c)
    for ex in (RANKING.get("excluded") or [])[:3]:
        add("avoid", "避开", ex, avoid_c)
    if not rows:
        return "", 0
    row_hs = [max(26, len(lns) * 19 + 8) for _, _, lns, _ in rows]
    rows_h = sum(row_hs)
    matrix = RANKING.get("fit_matrix") or []
    matrix_h = 0
    if matrix:
        n = min(len(matrix), 6)
        matrix_h = 44 + ((n + 1) // 2) * 30 + 12
    hh = 74 + max(rows_h, 220 if has_img else 0) + matrix_h + 26
    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=477)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">TOP10 内部评选口径</text>'
             % (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '按出行时间与人群筛选 · 入选 10 处 + 小众彩蛋 · 依据见信息来源</text>'
             % (MAP_X + 260, y0 + 36, FONT_B, sub))
    yy = y0 + 60
    for (ic, label, lns, col), rh in zip(rows, row_hs):
        o.append(ICON.icon(ic, MAP_X + 36, yy + 10, 21, col, filt=filt))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s" '
                 'font-weight="700">%s</text>'
                 % (MAP_X + 54, yy + 15, FONT_K, col, esc(label)))
        for li, ln in enumerate(lns):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>'
                     % (MAP_X + 118, yy + 15 + li * 19, FONT_B, ink, esc(ln)))
        yy += rh
    if has_img:
        ix = MAP_X + MAP_W - img_w - 22
        ih = max(90, rows_h + 4)
        o.append('<image x="%d" y="%d" width="%d" height="%d" '
                 'preserveAspectRatio="xMidYMid slice" href="%s"/>'
                 % (ix, y0 + 58, img_w, ih, sketch_b64(RANKING["img"], wpx=420, tag="rk")))
        o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="none" '
                 'stroke="%s" stroke-width="1.6" filter="url(#%s)"/>'
                 % (ix, y0 + 58, img_w, ih, stroke, filt))
    if matrix:
        my = y0 + 74 + max(rows_h, 220 if has_img else 0)
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" '
                 'stroke-width="1.2" stroke-dasharray="5 5" opacity="0.7"/>'
                 % (MAP_X + 20, my, MAP_X + MAP_W - 20, my, stroke))
        o.append(ICON.icon("check", MAP_X + 36, my + 22, 18, accent2, filt=filt))
        o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s" '
                 'font-weight="700">人群适应度矩阵</text>'
                 % (MAP_X + 54, my + 27, FONT_K, accent2))
        colw = (MAP_W - 48) // 2
        for i, raw in enumerate(matrix[:6]):
            if isinstance(raw, dict):
                ic = raw.get("icon") or "people"
                label = str(raw.get("label") or "")
                val = str(raw.get("value") or "")
            else:
                parts = str(raw).split(":", 2)
                ic = parts[0] if len(parts) > 0 else "people"
                label = parts[1] if len(parts) > 1 else ""
                val = parts[2] if len(parts) > 2 else ""
            cx = MAP_X + 24 + (i % 2) * colw
            cy = my + 42 + (i // 2) * 30
            o.append(ICON.icon(ic, cx + 10, cy + 10, 17, accent if i % 2 else accent2, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s" '
                     'font-weight="700">%s</text>'
                     % (cx + 26, cy + 15, FONT_K, ink, esc(label)))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>'
                     % (cx + 26 + min(96, len(label) * 13 + 8), cy + 15, FONT_B, sub, esc(val)))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="11.5" fill="%s">'
             '票价、开放时间、预约与停车以信息来源为准，建议按实际情况调整。</text>'
             % (MAP_X + 24, y0 + hh - 14, FONT_B, sub))
    return "".join(o), hh


def niche_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                sub="#7A6E56", dark=False, box=None):
    """小众彩蛋栏。最多 2 席，独立于 TOP10，空数组时隐藏。"""
    items = (NICHE_SPOTS or [])[:2]
    if not items:
        return "", 0
    box = box or wobbly_rect
    filt = "rough2" if not dark else "pen2"
    accent = "#2E5C74" if not dark else "#6EF2A0"
    warn = "#C0392B" if not dark else "#FF6B8A"
    pad = 20
    gap = 20
    cw = (MAP_W - pad * 2 - gap) // 2
    ch = 316
    hh = 68 + ch + 24
    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=577)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">小众彩蛋 · 顺路加插</text>'
             % (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '低热度高辨识度 · 可作为替换或加插</text>'
             % (MAP_X + 266, y0 + 36, FONT_B, sub))
    for i, sp in enumerate(items):
        cx = MAP_X + pad + i * (cw + gap)
        cy = y0 + 56
        col = sp.get("color") or (D2 if i == 0 else D3)
        o.append(box(cx, cy, cw, ch, fill, stroke, 1.6, 12, seed=580 + i))
        iw, ih = cw - 28, 146
        ix, iy = cx + 14, cy + 14
        img = sp.get("img")
        if img and art_exists(img):
            cid = "niche%d" % i
            o.append('<clipPath id="%s"><rect x="%d" y="%d" width="%d" height="%d" rx="8"/></clipPath>'
                     % (cid, ix, iy, iw, ih))
            o.append('<image x="%d" y="%d" width="%d" height="%d" '
                     'preserveAspectRatio="xMidYMid slice" clip-path="url(#%s)" href="%s"/>'
                     % (ix, iy, iw, ih, cid, sketch_b64(img, wpx=420, tag="ni%d" % i)))
        else:
            o.append(wobbly_rect(ix, iy, iw, ih, fill, stroke, 1.4, 8, seed=590 + i))
            o.append(ICON.icon("star", ix + iw / 2, iy + ih / 2 - 8, 44, col, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s" '
                     'text-anchor="middle">%s</text>'
                     % (ix + iw / 2, iy + ih / 2 + 36, FONT_B, sub, esc(sp.get("title") or "")))
        o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="none" '
                 'stroke="%s" stroke-width="1.6" filter="url(#%s)"/>'
                 % (ix, iy, iw, ih, stroke, filt))
        ty = cy + 180
        o.append('<text x="%d" y="%d" font-family="%s" font-size="21" fill="%s" '
                 'font-weight="700">%s</text>'
                 % (cx + 16, ty, FONT_K, ink, esc(sp.get("title") or "")))
        if sp.get("tag"):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s" '
                     'font-weight="700">[%s]</text>'
                     % (cx + cw - 16 - len(sp["tag"]) * 12, ty, FONT_B, warn, esc(sp["tag"])))
        sy = ty + 24
        for li, ln in enumerate(wrap(str(sp.get("sub") or ""), cw - 34, 13)[:2]):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>'
                     % (cx + 16, sy + li * 18, FONT_B, sub, esc(ln)))
        iy2 = sy + 42
        icx = cx + 20
        for raw in (sp.get("icons") or [])[:3]:
            if isinstance(raw, dict):
                ic, val = raw.get("icon", "star"), str(raw.get("value", ""))
            else:
                p = str(raw).split(":", 1)
                ic, val = (p[0], p[1]) if len(p) > 1 else ("star", p[0])
            if not val:
                continue
            o.append(ICON.icon(ic, icx + 9, iy2 + 9, 17, col, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s" '
                     'font-weight="700">%s</text>'
                     % (icx + 22, iy2 + 14, FONT_B, ink, esc(val)))
            icx += 22 + sum(wid(c, 12.5) for c in val) + 16
            if icx > cx + cw - 90:
                break
        if sp.get("time_window"):
            o.append(ICON.icon("calendar", cx + 20, cy + ch - 22, 16, accent, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">%s</text>'
                     % (cx + 36, cy + ch - 17, FONT_B, sub, esc(sp["time_window"])))
    return "".join(o), hh


def hotel_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                sub="#7A6E56", dark=False, box=None):
    """住宿推荐面板。区域类型、距景点距离、周边交通、基础信息与未预订提醒。"""
    items = (HOTELS or [])[:2]
    if not items:
        return "", 0
    box = box or wobbly_rect
    filt = "rough2" if not dark else "pen2"
    accent = "#C0392B" if not dark else "#38E1FF"
    accent2 = "#2E5C74" if not dark else "#6EF2A0"
    warn = "#B4452F" if not dark else "#FF6B8A"
    area_colors = {
        "金融区": "#2E5C74", "工业区": "#6B7280", "居民区": "#4E6E42",
        "科创区": "#37558A", "文旅区": "#B4452F", "郊县": "#855274",
    }
    header_h = 64
    card_hs = []
    for hp in items:
        h = 220
        if hp.get("distances"):
            h += 26 + len(hp["distances"][:3]) * 22
        if hp.get("nearby"):
            h += 22 + len(wrap(str(hp["nearby"]), MAP_W - 150, 13)) * 19
        if hp.get("transport"):
            h += 22 + len(wrap(str(hp["transport"]), MAP_W - 150, 13)) * 19
        if hp.get("basic"):
            h += 22 + len(wrap(str(hp["basic"]), MAP_W - 150, 13)) * 19
        if not hp.get("booked") and hp.get("pending"):
            h += 44 + len(wrap(str(hp["pending"]), MAP_W - 150, 13)) * 18
        card_hs.append(h)
    hh = header_h + sum(card_hs) + 24 + (len(card_hs) - 1) * 16
    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=677)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">住宿推荐 · 区域与动线</text>'
             % (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '按人群与出行时间匹配 · 标注距景点距离与城市区域</text>'
             % (MAP_X + 290, y0 + 36, FONT_B, sub))
    yy = y0 + header_h
    for idx, (hp, ch) in enumerate(zip(items, card_hs)):
        o.append(box(MAP_X + 18, yy, MAP_W - 36, ch, fill, stroke, 1.6, 12, seed=680 + idx))
        col = hp.get("color") or area_colors.get(hp.get("area"), accent2)
        iw, ih = 236, 156
        ix, iy = MAP_X + 34, yy + 16
        img = hp.get("img")
        if img and art_exists(img):
            cid = "hotel%d" % idx
            o.append('<clipPath id="%s"><rect x="%d" y="%d" width="%d" height="%d" rx="8"/></clipPath>'
                     % (cid, ix, iy, iw, ih))
            o.append('<image x="%d" y="%d" width="%d" height="%d" '
                     'preserveAspectRatio="xMidYMid slice" clip-path="url(#%s)" href="%s"/>'
                     % (ix, iy, iw, ih, cid, sketch_b64(img, wpx=420, tag="ho%d" % idx)))
        else:
            o.append(wobbly_rect(ix, iy, iw, ih, fill, stroke, 1.4, 8, seed=690 + idx))
            o.append(ICON.icon("pin", ix + iw / 2, iy + ih / 2 - 10, 42, col, filt=filt))
        o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="none" '
                 'stroke="%s" stroke-width="1.6" filter="url(#%s)"/>'
                 % (ix, iy, iw, ih, stroke, filt))
        tx = ix + iw + 20
        tw = MAP_W - 36 - iw - 56
        ty = yy + 36
        o.append('<text x="%d" y="%d" font-family="%s" font-size="22" fill="%s" '
                 'font-weight="700">%s</text>'
                 % (tx, ty, FONT_K, ink, esc(hp.get("name") or "")))
        area = hp.get("area") or "其他"
        aw = len(area) * 15 + 22
        o.append(f'<rect x="{tx}" y="{ty+10}" width="{aw}" height="24" rx="6" '
                 f'fill="{area_colors.get(area, accent2)}" filter="url(#{filt})"/>')
        o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="#FFFFFF" '
                 'text-anchor="middle" font-weight="700">%s</text>'
                 % (tx + aw / 2, ty + 27, FONT_B, esc(area)))
        if hp.get("tag"):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s" '
                     'font-weight="700">%s</text>'
                     % (tx + aw + 12, ty + 27, FONT_B, warn, esc(hp["tag"])))
        if hp.get("district"):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s">%s</text>'
                     % (tx, ty + 56, FONT_B, sub, esc(hp["district"])))
        if hp.get("price"):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s" '
                     'font-weight="700">%s</text>'
                     % (tx, ty + 76, FONT_B, col, esc(hp["price"])))
        if hp.get("reason"):
            for li, ln in enumerate(wrap(str(hp["reason"]), tw, 13)[:2]):
                o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>'
                         % (tx, ty + 98 + li * 18, FONT_B, ink, esc(ln)))
        ry = iy + ih + 16
        icx = MAP_X + 36
        for raw in (hp.get("icons") or [])[:4]:
            if isinstance(raw, dict):
                ic, val = raw.get("icon", "info"), str(raw.get("value", ""))
            else:
                p = str(raw).split(":", 1)
                ic, val = (p[0], p[1]) if len(p) > 1 else ("info", p[0])
            if not val:
                continue
            o.append(ICON.icon(ic, icx + 9, ry + 9, 17, col, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s" '
                     'font-weight="700">%s</text>'
                     % (icx + 22, ry + 14, FONT_B, ink, esc(val)))
            icx += 22 + sum(wid(c, 13) for c in val) + 18
            if icx > MAP_X + MAP_W - 120:
                break
        ry += 30
        if hp.get("distances"):
            o.append(ICON.icon("route", MAP_X + 42, ry + 8, 18, accent2, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s" '
                     'font-weight="700">距推荐景点</text>'
                     % (MAP_X + 60, ry + 13, FONT_K, accent2))
            dists = hp["distances"][:3]
            colw = (MAP_W - 120) // 2
            for di, d in enumerate(dists):
                dx = MAP_X + 60 + (di % 2) * colw
                dy = ry + 36 + (di // 2) * 22
                o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s">%s</text>'
                         % (dx, dy, FONT_B, ink, esc(d)))
            ry += 42 + ((len(dists) + 1) // 2) * 22
        for ic, label, key in [("pin", "区域周边", "nearby"),
                               ("route", "交通信息", "transport"),
                               ("info", "基础信息", "basic")]:
            val = hp.get(key)
            if not val:
                continue
            o.append(ICON.icon(ic, MAP_X + 42, ry + 8, 17, col, filt=filt))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13.5" fill="%s" '
                     'font-weight="700">%s</text>'
                     % (MAP_X + 60, ry + 13, FONT_K, col, esc(label)))
            for li, ln in enumerate(wrap(str(val), MAP_W - 150, 13)[:3]):
                o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>'
                         % (MAP_X + 150, ry + 13 + li * 19, FONT_B, ink, esc(ln)))
            ry += 22 + len(wrap(str(val), MAP_W - 150, 13)[:3]) * 19
        if not hp.get("booked") and hp.get("pending"):
            o.append(wobbly_rect(MAP_X + 34, ry + 4, MAP_W - 68, 40, fill, warn,
                                 1.4, 8, seed=698 + idx))
            o.append(ICON.icon("calendar", MAP_X + 52, ry + 24, 17, warn, filt=filt))
            pend = wrap(str(hp["pending"]), MAP_W - 260, 13)
            ptxt = pend[0] + ("…" if len(pend) > 1 else "")
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s" '
                     'font-weight="700">未预订 · 下单前核验 %s</text>'
                     % (MAP_X + 70, ry + 29, FONT_B, warn, esc(ptxt)))
        yy += ch + 16
    return "".join(o), hh


def weather_panel(y0=0, fill="#FFFDF7", stroke="#C8BCA0", ink=INK,
                  sub="#6B6152", dark=False, box=None):
    """天气、穿衣建议与坏天气备选。无 weather 数据时整块省略。"""
    if not WEATHER and not WEATHER_BACKUPS:
        return "", 0
    box = box or wobbly_rect
    weather = WEATHER or {}
    days = weather.get("days") or []
    clothing = weather.get("clothing") or []
    backups = WEATHER_BACKUPS or []
    accent = (D1, D2, D3)

    hh = 62
    if days:
        hh += 86
    if weather.get("summary"):
        hh += 30
    if clothing:
        hh += 32 + math.ceil(len(clothing) / 2.0) * 48
    if weather.get("packing"):
        hh += 30
    if weather.get("source"):
        hh += 26
    if backups:
        hh += 42 + len(backups) * 78

    o = [box(MAP_X, y0, MAP_W, hh, fill, stroke, 2.2, 18, seed=181)]
    o.append('<text x="%d" y="%d" font-family="%s" font-size="23" fill="%s" '
             'font-weight="700">天气与穿着</text>' % (MAP_X + 24, y0 + 36, FONT_K, ink))
    o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s">'
             '目的地逐日预报与穿衣推导</text>' % (MAP_X + 200, y0 + 36, FONT_B, sub))

    yy = y0 + 56
    if days:
        gap = 10
        cw = (MAP_W - 40 - gap * (len(days) - 1)) / len(days)
        for i, d in enumerate(days):
            x = MAP_X + 20 + i * (cw + gap)
            colr = accent[i % 3]
            o.append(box(x, yy, cw, 74, fill, colr, 1.4, 10, seed=190 + i))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="15" fill="%s" '
                     'font-weight="700">%s</text>' %
                     (x + 10, yy + 20, FONT_K, colr, esc(str(d.get("date", "")))))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s" '
                     'font-weight="700">%s</text>' %
                     (x + 10, yy + 41, FONT_K, ink, esc(str(d.get("cond", "")))))
            temp = "%s℃ ~ %s℃" % (d.get("low", ""), d.get("high", ""))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">%s</text>' %
                     (x + 10, yy + 58, FONT_B, sub, esc(temp)))
            extra = d.get("feels") or d.get("wind") or ""
            if extra:
                o.append('<text x="%.0f" y="%d" font-family="%s" font-size="11" fill="%s" '
                         'text-anchor="end">%s</text>' %
                         (x + cw - 8, yy + 58, FONT_B, sub, esc(str(extra))))
        yy += 86

    if weather.get("summary"):
        for li, ln in enumerate(wrap("天气小结 " + str(weather["summary"]), MAP_W - 48, 13)[:2]):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' %
                     (MAP_X + 24, yy + 16 + li * 17, FONT_B, sub, esc(ln)))
        yy += 30

    if clothing:
        o.append('<text x="%d" y="%d" font-family="%s" font-size="16" fill="%s" '
                 'font-weight="700">穿衣建议</text>' % (MAP_X + 24, yy + 18, FONT_K, accent[0]))
        yy += 30
        cw = (MAP_W - 60) / 2
        for i, item in enumerate(clothing):
            label, val = (item + ["", ""])[:2] if isinstance(item, (list, tuple)) else ("建议", str(item))
            x = MAP_X + 20 + (i % 2) * (cw + 20)
            cy = yy + (i // 2) * 48
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s" '
                     'font-weight="700">%s</text>' % (x + 6, cy + 16, FONT_K, accent[1], esc(str(label))))
            for li, ln in enumerate(wrap(str(val), cw - 24, 12)[:2]):
                o.append('<text x="%d" y="%d" font-family="%s" font-size="12" fill="%s">%s</text>' %
                         (x + 6, cy + 34 + li * 15, FONT_B, sub, esc(ln)))
        yy += math.ceil(len(clothing) / 2.0) * 48 + 2

    if weather.get("packing"):
        for li, ln in enumerate(wrap("携带清单 " + str(weather["packing"]), MAP_W - 48, 13)[:2]):
            o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' %
                     (MAP_X + 24, yy + 16 + li * 17, FONT_B, sub, esc(ln)))
        yy += 30

    if weather.get("source"):
        o.append('<text x="%d" y="%d" font-family="%s" font-size="11.5" fill="%s">'
                 '天气来源 %s</text>' %
                 (MAP_X + 24, yy + 16, FONT_B, sub, esc(str(weather["source"]))))
        yy += 26

    if backups:
        o.append('<text x="%d" y="%d" font-family="%s" font-size="18" fill="%s" '
                 'font-weight="700">坏天气备选</text>' % (MAP_X + 24, yy + 22, FONT_K, accent[0]))
        yy += 42
        for i, b in enumerate(backups):
            by = yy + i * 78
            colr = accent[i % 3]
            o.append(box(MAP_X + 20, by, MAP_W - 40, 70, fill, colr, 1.4, 10, seed=210 + i))
            o.append('<text x="%d" y="%d" font-family="%s" font-size="14" fill="%s" '
                     'font-weight="700">触发 %s</text>' %
                     (MAP_X + 34, by + 20, FONT_K, colr, esc(str(b.get("trigger", "")))))
            o.append('<text x="%.0f" y="%d" font-family="%s" font-size="12" fill="%s" '
                     'text-anchor="end">影响 %s</text>' %
                     (MAP_X + MAP_W - 34, by + 20, FONT_B, sub, esc(str(b.get("affected", "")))))
            for li, ln in enumerate(wrap("替代 " + str(b.get("plan", "")), MAP_W - 80, 12.5)[:2]):
                o.append('<text x="%d" y="%d" font-family="%s" font-size="12.5" fill="%s">%s</text>' %
                         (MAP_X + 34, by + 40 + li * 15, FONT_B, ink, esc(ln)))
            reason = "理由 %s" % b.get("reason", "") if b.get("reason") else ""
            cost = "费用 %s" % b.get("cost", "") if b.get("cost") else ""
            tail = " · ".join(x for x in (reason, cost) if x)
            if tail:
                o.append('<text x="%d" y="%d" font-family="%s" font-size="11.5" fill="%s">%s</text>' %
                         (MAP_X + 34, by + 64, FONT_B, sub, esc(tail[:110])))
    return "".join(o), hh


# ---------------------------------------------------------------- 卡片
CARD_X = 60
CARD_W = W - 2 * CARD_X
IMG_W = 336
TXT_X = CARD_X + IMG_W + 26
TXT_W = CARD_X + CARD_W - TXT_X - 8


BOX_PAD_X = 14
BOX_TOP = 10
BOX_HEAD_H = 28
BOX_LINE_H = 18
BOX_BOT = 10
BOX_HEAD_Y = BOX_TOP + 16
BOX_LINE_Y = BOX_TOP + BOX_HEAD_H + 13


def box_height(n_lines):
    return BOX_TOP + BOX_HEAD_H + n_lines * BOX_LINE_H + BOX_BOT


def card_height(st):
    h = 96                                   # 标题区
    for lb, txt in st["info"]:
        lines = wrap(txt, TXT_W - 78, 14.5)
        h += max(28, len(lines) * 20 + 8)
    h += box_height(len(wrap(st["allergy"], TXT_W - 2 * BOX_PAD_X, 13))) + 10
    if st.get("etiquette"):
        h += box_height(len(wrap(st["etiquette"], TXT_W - 2 * BOX_PAD_X, 13))) + 10
    h += 20                                   # 底部余量
    return h


def sketch_placeholder(kind, idx, color):
    """无照片卡片的占位手绘小图：出发/返程用小车，酒店等用手绘元素"""
    x, y, w = CARD_X + 22, 22, IMG_W
    h = int(w * 0.75)
    o = []
    o.append(wobbly_rect(x, y, w, h, "#F6F1E4", "#C8BCA0", 2, 12, seed=idx + 101))
    cx, cy = x + w / 2, y + h / 2
    if kind in MODES:
        colr = mode_color(kind, color)
        o.append(mode_icon(kind, cx, cy - 10, 92, colr))
        o.append(f'<text x="{cx}" y="{cy+52}" font-family="{FONT_K}" font-size="18" '
                 f'fill="#4A4436" text-anchor="middle" font-weight="700">{esc(mode_name(kind))}</text>')
        return "".join(o), h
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
    # 过敏提醒框（与礼仪框同宽同边距，上下对称）
    alines = wrap(st["allergy"], TXT_W - 2 * BOX_PAD_X, 13)
    abox = box_height(len(alines))
    o.append(f'<rect x="{TXT_X}" y="{y}" width="{TXT_W}" height="{abox}" rx="8" '
             f'fill="#F3EEFF" stroke="#A78BD6" stroke-width="1.4"/>')
    o.append(f'<text x="{TXT_X+BOX_PAD_X}" y="{y+BOX_HEAD_Y}" font-family="{FONT_K}" '
             f'font-size="14.5" fill="#5B3FA8" font-weight="700">! 过敏提醒</text>')
    for i, ln in enumerate(alines):
        o.append(f'<text x="{TXT_X+BOX_PAD_X}" y="{y+BOX_LINE_Y+i*BOX_LINE_H}" '
                 f'font-family="{FONT_B}" font-size="13" fill="#4A3A78">{esc(ln)}</text>')
    y += abox + 10
    if st.get("etiquette"):
        el = wrap(st["etiquette"], TXT_W - 2 * BOX_PAD_X, 13)
        eb = box_height(len(el))
        o.append(f'<rect x="{TXT_X}" y="{y}" width="{TXT_W}" height="{eb}" rx="8" '
                 f'fill="#F2EFE8" stroke="#8C8578" stroke-width="1.5"/>')
        o.append(f'<text x="{TXT_X+BOX_PAD_X}" y="{y+BOX_HEAD_Y}" font-family="{FONT_K}" '
                 f'font-size="14.5" fill="#4A453D" font-weight="700">场所礼仪 · 衣着与红线</text>')
        for i, ln in enumerate(el):
            o.append(f'<text x="{TXT_X+BOX_PAD_X}" y="{y+BOX_LINE_Y+i*BOX_LINE_H}" '
                     f'font-family="{FONT_B}" font-size="13" fill="#5C564C">{esc(ln)}</text>')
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
    for route in MAP_ROUTES:
        a, b, col, lab, t, off = route[:6]
        mode = route[6] if len(route) > 6 else "car"
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        dash = MODE_DASH.get(mode, "11 8")
        if mode == "flight":
            pts = arc_points(x1, y1, x2, y2, lift=54)
            lx, ly = pts[len(pts) // 2][0], pts[len(pts) // 2][1] + off
        else:
            pts = [(x1, y1), (x2, y2)]
            lx, ly = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + off
        o.append(dashed_arrow(pts, col, None, dash=dash))
        o.append(dashed_arrow([], col, lab, lx=lx, ly=ly, dash="4 4"))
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
    # 四向罗盘：东南西北。位置在地图右上，避开节点与图例
    nx, ny = MAP_X + MAP_W - 96, MAP_Y + MAP_H - 96
    o.append(f'<circle cx="{nx}" cy="{ny}" r="46" fill="#FFFDF7" fill-opacity="0.88" '
             f'stroke="#9DB8A8" stroke-width="1.8" filter="url(#rough2)"/>')
    o.append(f'<circle cx="{nx}" cy="{ny}" r="5" fill="#6E6552"/>')
    o.append(f'<path d="M {nx} {ny-40} L {nx+8} {ny-8} L {nx} {ny-14} L {nx-8} {ny-8} Z" '
             f'fill="#C0392B" filter="url(#rough2)"/>')
    o.append(f'<path d="M {nx} {ny+40} L {nx+8} {ny+8} L {nx} {ny+14} L {nx-8} {ny+8} Z" '
             f'fill="#6E6552" filter="url(#rough2)"/>')
    o.append(f'<path d="M {nx-40} {ny} L {nx-8} {ny+8} L {nx-14} {ny} L {nx-8} {ny-8} Z" '
             f'fill="#6E6552" filter="url(#rough2)"/>')
    o.append(f'<path d="M {nx+40} {ny} L {nx+8} {ny+8} L {nx+14} {ny} L {nx+8} {ny-8} Z" '
             f'fill="#6E6552" filter="url(#rough2)"/>')
    for dx, dy, t in ((0, -50, "北"), (0, 66, "南"), (-58, 6, "西"), (58, 6, "东")):
        o.append(f'<text x="{nx+dx}" y="{ny+dy}" font-family="{FONT_K}" font-size="16" '
                 f'fill="#3E3A2E" text-anchor="middle" font-weight="700">{t}</text>')
    return "".join(o)


# ---------------------------------------------------------------- 横向时间轴
TL_X, TL_Y, TL_W = 60, 0, W - 120
TL_H = 356


def render_timeline():
    o = []
    o.append(wobbly_rect(TL_X, TL_Y, TL_W, TL_H, "#FFFDF7", "#C8BCA0", 2.2, 18, seed=55))
    o.append(f'<text x="{TL_X+24}" y="{TL_Y+40}" font-family="{FONT_K}" font-size="23" fill="#2B2B2B" '
             f'font-weight="700">三日时间轴</text>')
    o.append(f'<text x="{TL_X+158}" y="{TL_Y+40}" font-family="{FONT_B}" font-size="14" fill="#8A7F68">'
             f'每格为一段行程，色块下方为起始时间（24 小时制），色块之间的虚线为转场车程</text>')
    gx, gw = TL_X + 152, TL_W - 194
    for i, (dn, col, dname, segs) in enumerate(TL_DAYS):
        ry = TL_Y + 88 + i * 76
        o.append(f'<g transform="translate(0 {ry})">')
        o.append(f'<text x="{TL_X+24}" y="16" font-family="{FONT_K}" font-size="19" fill="{col}" '
                 f'font-weight="700">Day {dn}</text>')
        _dp = dname.split(" · ", 1)
        _d1 = _dp[0]
        _d2 = _dp[1] if len(_dp) > 1 else ""
        o.append(f'<text x="{TL_X+18}" y="32" font-family="{FONT_B}" font-size="10.5" fill="#8A7F68">'
                 f'{esc(_d1)}</text>')
        if _d2:
            o.append(f'<text x="{TL_X+18}" y="45" font-family="{FONT_B}" font-size="10.5" fill="#8A7F68">'
                     f'{esc(_d2)}</text>')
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
            o.append(wobbly_rect(x1, 0, bw, 40, col, col, 1.4, 8, seed=int(a * 10) + dn))
            o.append(f'<text x="{x1+4:.1f}" y="54" font-family="{FONT_B}" font-size="11" '
                     f'fill="{col}" font-weight="700">{hhmm(a)}</text>')
            o.append(f'<text x="{cx:.1f}" y="17" font-family="{FONT_K}" font-size="14.5" '
                     f'fill="#FFFFFF" text-anchor="middle" font-weight="700">{esc(name)}</text>')
            o.append(f'<text x="{cx:.1f}" y="32" font-family="{FONT_B}" font-size="11.5" '
                     f'fill="#FFFFFF" text-anchor="middle" opacity="0.88">{esc(sub)}</text>')
            if j < nseg - 1:
                nx1 = x2 + gap
                mc = mode_color(mode, "#8A7F68")
                o.append(f'<path d="M {x2:.1f} 20 L {nx1:.1f} 20" stroke="{mc}" '
                         f'stroke-width="2" stroke-dasharray="5 4" marker-end="url(#ah2)"/>')
                if mode in MODES and gap >= 18:
                    mx = (x2 + nx1) / 2
                    o.append(f'<circle cx="{mx:.1f}" cy="20" r="8" fill="#FFFDF7" '
                             f'stroke="{mc}" stroke-width="1.2"/>')
                    o.append(mode_icon(mode, mx, 20, 12, mc))
            curx = nx1 if j < nseg - 1 else x2
        o.append('</g>')
        used = []
        for seg in segs:
            mm = seg[4] if len(seg) > 4 else "car"
            if mm in MODES and mm not in used:
                used.append(mm)
        if used:
            lx = TL_X + 24
            ly = TL_Y + TL_H - 13
            o.append(f'<text x="{lx}" y="{ly}" font-family="{FONT_B}" font-size="12" '
                     f'fill="#8A7F68">交通方式</text>')
            lx += 76
            for mm in used:
                mc = mode_color(mm, "#8A7F68")
                o.append(mode_icon(mm, lx + 9, ly - 5, 13, mc))
                o.append(f'<text x="{lx+20}" y="{ly}" font-family="{FONT_B}" font-size="12" '
                         f'fill="#6B6152">{esc(mode_name(mm))}</text>')
                lx += 20 + len(mode_name(mm)) * 13 + 14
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
    if TRANSPORT:
        tc, th = transport_panel(0)
        blocks.append(("transport", (tc, th)))
    gc, gh = transit_panel(0)
    if gc:
        blocks.append(("transit", (gc, gh)))
    pc, ph = packing_panel(0)
    if pc:
        blocks.append(("packing", (pc, ph)))
    wc, wh = weather_panel(0)
    if wc:
        blocks.append(("weather", (wc, wh)))
    blocks.append(("map", None))
    rk, rh = ranking_panel(0)
    if rk:
        blocks.append(("ranking", (rk, rh)))
    for i, st in enumerate(STOPS):
        blocks.append(("card", (i, st)))
    nc, nh = niche_panel(0)
    if nc:
        blocks.append(("niche", (nc, nh)))
    hc, hh = hotel_panel(0)
    if hc:
        blocks.append(("hotel", (hc, hh)))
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
        elif kind in ("transport", "transit", "packing", "weather", "ranking", "niche", "hotel"):
            blk = (payload[0], payload[1] + 20)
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
    tc, th = transport_panel(0)
    if tc:
        body.append(f'<g transform="translate(0 {y})">{tc}</g>'); y += th + 20
    gc, gh = transit_panel(0)
    if gc:
        body.append(f'<g transform="translate(0 {y})">{gc}</g>'); y += gh + 20
    pc, ph = packing_panel(0)
    if pc:
        body.append(f'<g transform="translate(0 {y})">{pc}</g>'); y += ph + 20
    wc, wh = weather_panel(0)
    if wc:
        body.append(f'<g transform="translate(0 {y})">{wc}</g>'); y += wh + 20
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
