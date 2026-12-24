# -*- coding: utf-8 -*-
"""手绘信息图标库。纯 SVG 路径，不含任何文字，供两风格与基础渲染器共用。"""
import math

# 24x24 坐标系内的手绘笔触路径
PATHS = {
    "clock": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M 12 6.5 L 12 12.3 L 16.4 14.6"/>'
    ),
    "ticket": (
        '<path d="M 3 7 L 21 7 L 21 10 Q 19.4 12 21 14 L 21 17 L 3 17 '
        'L 3 14 Q 4.6 12 3 10 Z"/>'
        '<path d="M 9 7 L 9 17" stroke-dasharray="2 2"/>'
    ),
    "parking": (
        '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/>'
        '<path d="M 9.5 17 L 9.5 7.2 L 13.2 7.2 Q 16.2 7.2 16.2 10 '
        'Q 16.2 12.8 13.2 12.8 L 9.5 12.8"/>'
    ),
    "people": (
        '<circle cx="9" cy="8.5" r="3.2"/>'
        '<path d="M 3.4 19.5 Q 3.8 14.4 9 14.4 Q 14.2 14.4 14.6 19.5"/>'
        '<circle cx="17.4" cy="10.2" r="2.4"/>'
        '<path d="M 14.6 19.5 Q 15 15.6 18.2 15.6 Q 20.6 15.6 21 19.5"/>'
    ),
    "shield": (
        '<path d="M 12 2.8 L 20 6 L 19.4 13.2 Q 18.6 18.6 12 21.2 '
        'Q 5.4 18.6 4.6 13.2 L 4 6 Z"/>'
        '<path d="M 12 8 L 12 13.8"/>'
        '<circle cx="12" cy="17" r="0.8" fill="currentColor" stroke="none"/>'
    ),
    "sun": (
        '<circle cx="12" cy="12" r="4.2"/>'
        '<path d="M 12 2.5 L 12 5 M 12 19 L 12 21.5 M 2.5 12 L 5 12 '
        'M 19 12 L 21.5 12 M 5.3 5.3 L 7.1 7.1 M 16.9 16.9 L 18.7 18.7 '
        'M 18.7 5.3 L 16.9 7.1 M 7.1 16.9 L 5.3 18.7"/>'
    ),
    "rain": (
        '<path d="M 6 15.5 Q 3.2 15.4 3.4 12.4 Q 3.6 9.6 6.5 9.6 '
        'Q 7.4 6.2 11 6.2 Q 14.6 6.2 15.4 9.6 Q 18.6 9.4 19.2 12.4 '
        'Q 19.8 15.4 16.8 15.5 Z"/>'
        '<path d="M 8 18.2 L 7.2 20.8 M 12.4 18.2 L 11.6 20.8 M 16.8 18.2 L 16 20.8"/>'
    ),
    "wind": (
        '<path d="M 3 9 L 15 9 Q 18 9 18 6.8 Q 18 5 16 5"/>'
        '<path d="M 3 13 L 19 13 Q 21.5 13 21.5 15.3 Q 21.5 17.4 19.2 17.4"/>'
        '<path d="M 3 17 L 11 17"/>'
    ),
    "calendar": (
        '<rect x="3.5" y="5.5" width="17" height="15" rx="2.5"/>'
        '<path d="M 3.5 10 L 20.5 10 M 8 3.5 L 8 7.5 M 16 3.5 L 16 7.5"/>'
        '<path d="M 8 14 L 10.5 16.5 L 15.5 12.5"/>'
    ),
    "route": (
        '<circle cx="5.5" cy="18.5" r="2.5"/>'
        '<circle cx="18.5" cy="5.5" r="2.5"/>'
        '<path d="M 7.5 17.4 Q 12 15 11 11.5 Q 10 8.5 16.4 6.6"/>'
    ),
    "star": (
        '<path d="M 12 3 L 14.6 8.8 L 21 9.6 L 16.2 14 L 17.4 20.4 '
        'L 12 17.2 L 6.6 20.4 L 7.8 14 L 3 9.6 L 9.4 8.8 Z"/>'
    ),
    "price": (
        '<circle cx="12" cy="12" r="8.8"/>'
        '<path d="M 8.4 8.6 L 12 12.4 L 15.6 8.6 M 12 12.4 L 12 17.4 '
        'M 9.4 13.8 L 14.6 13.8 M 9.4 15.8 L 14.6 15.8"/>'
    ),
    "avoid": (
        '<circle cx="12" cy="12" r="8.8"/>'
        '<path d="M 8.5 8.5 L 15.5 15.5 M 15.5 8.5 L 8.5 15.5"/>'
    ),
    "check": (
        '<circle cx="12" cy="12" r="8.8"/>'
        '<path d="M 7.8 12.2 L 10.8 15.2 L 16.4 9"/>'
    ),
    "bag": (
        '<path d="M 4.5 8.5 L 19.5 8.5 L 18.4 20 L 5.6 20 Z"/>'
        '<path d="M 8.8 8.5 L 8.8 6.4 Q 8.8 4 12 4 Q 15.2 4 15.2 6.4 L 15.2 8.5"/>'
    ),
    "camera": (
        '<path d="M 3.5 8.5 L 8 8.5 L 9.6 6 L 14.4 6 L 16 8.5 L 20.5 8.5 '
        'L 20.5 18.5 L 3.5 18.5 Z"/>'
        '<circle cx="12" cy="13.5" r="3.2"/>'
    ),
    "heart": (
        '<path d="M 12 20 Q 3.5 14.2 3.5 9.2 Q 3.5 5.6 6.6 5.2 '
        'Q 9.4 4.9 12 8.2 Q 14.6 4.9 17.4 5.2 Q 20.5 5.6 20.5 9.2 '
        'Q 20.5 14.2 12 20 Z"/>'
    ),
    "pin": (
        '<path d="M 12 21 Q 5.5 14.5 5.5 10 Q 5.5 5.2 12 5.2 '
        'Q 18.5 5.2 18.5 10 Q 18.5 14.5 12 21 Z"/>'
        '<circle cx="12" cy="10" r="2.4"/>'
    ),
    "meal": (
        '<path d="M 5 4 L 5 11 Q 5 13.5 7.5 13.5 Q 10 13.5 10 11 L 10 4 '
        'M 7.5 4 L 7.5 20 M 15.5 4 Q 18.8 6.5 18.8 11 L 15.5 11 L 15.5 20"/>'
    ),
    "info": (
        '<circle cx="12" cy="12" r="8.8"/>'
        '<path d="M 12 10.8 L 12 16.6"/>'
        '<circle cx="12" cy="7.6" r="0.8" fill="currentColor" stroke="none"/>'
    ),
}

ALIASES = {
    "time": "clock",
    "duration": "clock",
    "ticket": "ticket",
    "fare": "price",
    "fee": "price",
    "cost": "price",
    "park": "parking",
    "parking": "parking",
    "crowd": "people",
    "audience": "people",
    "family": "heart",
    "allergy": "shield",
    "warning": "shield",
    "weather": "sun",
    "sunny": "sun",
    "rainy": "rain",
    "windy": "wind",
    "booking": "calendar",
    "reserve": "calendar",
    "direction": "route",
    "transport": "route",
    "highlight": "star",
    "rank": "star",
    "packing": "bag",
    "photo": "camera",
    "scene": "camera",
    "location": "pin",
    "spot": "pin",
    "food": "meal",
    "dining": "meal",
    "note": "info",
}


def icon(name, x, y, size=22, color="#B4452F", filt="pen2", op=1.0, sw=1.7):
    """返回中心位于 (x, y) 的手绘图标 SVG。"""
    key = ALIASES.get(name, name)
    p = PATHS.get(key)
    if not p:
        return ""
    sc = float(size) / 24.0
    return (
        f'<g transform="translate({x-sc*12:.1f} {y-sc*12:.1f}) scale({sc:.3f})" '
        f'color="{color}" opacity="{op}">'
        f'<g fill="none" stroke="{color}" stroke-width="{sw}" '
        f'stroke-linecap="round" stroke-linejoin="round"'
        + (f' filter="url(#{filt})"' if filt else "")
        + f'>{p}</g></g>'
    )
