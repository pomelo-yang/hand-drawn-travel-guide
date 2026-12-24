# -*- coding: utf-8 -*-
"""把 trip.json 转为渲染器读取的 trip_data.py。"""
import json
import os
import pprint


def convert(config_path, work_dir):
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    os.makedirs(work_dir, exist_ok=True)

    colors = cfg.get("colors", {})
    d1 = colors.get("d1", "#C0392B")
    d2 = colors.get("d2", "#2E5C74")
    d3 = colors.get("d3", "#166534")
    text = cfg.get("text", {})
    overrides = [[k, v] for k, v in text.items() if k and v is not None and k != v]

    def fmt(value):
        return pprint.pformat(value, width=180, sort_dicts=False)

    parts = [
        "# -*- coding: utf-8 -*-",
        "# 由 make_data.py 自动生成。修改行程请改 trip.json 后重新生成。",
        "D1, D2, D3 = %r, %r, %r" % (d1, d2, d3),
        "STOPS = " + fmt(cfg["stops"]),
        "MAP_NODES = " + fmt(cfg["map_nodes"]),
        "MAP_ROUTES = " + fmt(cfg["map_routes"]),
        "TRANSPORT = " + fmt(cfg.get("transport", [])),
        "TRANSIT = " + fmt(cfg.get("transit", [])),
        "PACKING = " + fmt(cfg.get("packing") or {}),
        "RANKING = " + fmt(cfg.get("ranking") or {}),
        "NICHE_SPOTS = " + fmt(cfg.get("niche_spots") or []),
        "HOTELS = " + fmt(cfg.get("hotels") or []),
        "WEATHER = " + fmt(cfg.get("weather") or {}),
        "WEATHER_BACKUPS = " + fmt(cfg.get("weather_backups") or []),
        "TL_DAYS = " + fmt(cfg["timeline_days"]),
        "SOURCES = " + fmt(cfg["sources"]),
        "STYLE_DAYS = " + fmt(cfg.get("style_days") or cfg["timeline_days"]),
        "STYLE_ROUTES = " + fmt(cfg.get("style_routes") or cfg["map_routes"]),
        "OVERRIDES = " + fmt(overrides),
        "",
    ]
    out = os.path.join(work_dir, "trip_data.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    return out, overrides


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    path, ov = convert(a.config, a.work)
    print(path, "overrides", len(ov))
