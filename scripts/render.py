# -*- coding: utf-8 -*-
"""统一渲染入口：读 trip.json，输出两风格长图 SVG 与 A4 打印 HTML。"""
import argparse
import importlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import make_data  # noqa: E402


def prepare_sources(work_dir, overrides):
    """按 text 表替换脚本内的固定文案，再复制到工作目录。"""
    for name in ("core.py", "styles.py", "icons.py"):
        src = os.path.join(HERE, name)
        with open(src, "r", encoding="utf-8") as f:
            code = f.read()
        for old, new in overrides:
            code = code.replace(old, str(new))
        dst = os.path.join(work_dir, name)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(code)


def run(config_path, work_dir, style="both", tone="color"):
    if style in ("neon", "b", "夜行霓虹版", "霓虹"):
        raise ValueError("夜行霓虹版已取消，请选用 journal（复古手账版）或 ink（宋代水墨风）")
    config_path = os.path.abspath(config_path)
    work_dir = os.path.abspath(work_dir)
    os.makedirs(work_dir, exist_ok=True)
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    data_path, overrides = make_data.convert(config_path, work_dir)
    prepare_sources(work_dir, overrides)

    art = cfg.get("art_dir", "art")
    if not os.path.isabs(art):
        art = os.path.join(os.path.dirname(config_path), art)
    if not os.path.isdir(art):
        art = os.path.join(work_dir, art)

    os.environ["GUIDE_WORK_DIR"] = work_dir
    os.environ["GUIDE_ART_DIR"] = art
    os.environ["GUIDE_NAME"] = cfg.get("out_name", "手绘攻略图")

    for mod in ("core", "styles", "trip_data"):
        sys.modules.pop(mod, None)
    sys.path.insert(0, work_dir)

    styles = importlib.import_module("styles")
    if style == "both":
        core = importlib.import_module("core")
        core.main()
    styles.main(style, tone)

    touched = []
    for fn in sorted(os.listdir(work_dir)):
        if not (fn.endswith(".svg") or fn.endswith(".html")):
            continue
        p = os.path.join(work_dir, fn)
        with open(p, "r", encoding="utf-8") as f:
            s = f.read()
        changed = False
        for old, new in overrides:
            if old in s:
                s = s.replace(old, str(new))
                changed = True
        if changed:
            with open(p, "w", encoding="utf-8") as f:
                f.write(s)
        touched.append(p)

    print("data:", data_path)
    print("art:", art, "exists:", os.path.isdir(art))
    print("overrides:", len(overrides))
    for p in touched:
        print("out:", p, os.path.getsize(p) // 1024, "KB")
    return touched


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, help="trip.json 绝对路径")
    ap.add_argument("--work", required=True, help="输出工作目录，脚本与数据写入此处")
    ap.add_argument("--style", default="both",
                    help="both / journal(复古手账版) / ink(宋代水墨风)，默认 both")
    ap.add_argument("--tone", default="color",
                    help="宋代水墨风配色：color(青绿设色，默认) / mono(纯墨素雅)")
    a = ap.parse_args()
    run(a.config, a.work, a.style, a.tone)
