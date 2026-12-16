# -*- coding: utf-8 -*-
"""用本机 Edge 无头模式导出长图 PNG 与 A4 PDF。"""
import argparse
import os
import re
import shutil
import subprocess
import tempfile


def svg_size(src):
    with open(src, "r", encoding="utf-8") as f:
        head = f.read(4096)
    m = re.search(r'viewBox="\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)"', head)
    if m:
        return int(float(m.group(1))), int(float(m.group(2)))
    m = re.search(r'\bwidth="([\d.]+)"[^>]*\bheight="([\d.]+)"', head)
    if m:
        return int(float(m.group(1))), int(float(m.group(2)))
    raise RuntimeError("无法从 SVG 读取画布尺寸")


def edge_path(explicit=None):
    if explicit and os.path.exists(explicit):
        return explicit
    found = shutil.which("msedge.exe") or shutil.which("msedge")
    if found:
        return found
    candidates = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise RuntimeError("未找到 Edge 浏览器，请用 --edge 指定可执行文件路径")


def to_png(src, dst, edge=None):
    if not os.path.isabs(src):
        src = os.path.abspath(src)
    if not os.path.isabs(dst):
        dst = os.path.abspath(dst)
    if os.path.exists(dst):
        os.remove(dst)
    profile = tempfile.mkdtemp(prefix="guide_png_")
    w, h = svg_size(src)
    cmd = [edge_path(edge), "--headless=new", "--disable-gpu", "--hide-scrollbars",
           "--force-device-scale-factor=1", "--window-size=%d,%d" % (w, h),
           "--screenshot=" + dst, "--user-data-dir=" + profile, "file:///" + src.replace("\\", "/")]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return dst


def to_pdf(src, dst, edge=None):
    if not os.path.isabs(src):
        src = os.path.abspath(src)
    if not os.path.isabs(dst):
        dst = os.path.abspath(dst)
    if os.path.exists(dst):
        os.remove(dst)
    profile = tempfile.mkdtemp(prefix="guide_pdf_")
    cmd = [edge_path(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--print-to-pdf=" + dst, "--user-data-dir=" + profile, "file:///" + src.replace("\\", "/")]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return dst


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["png", "pdf"], required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--edge", default=None)
    a = ap.parse_args()
    out = to_png(a.src, a.dst, a.edge) if a.mode == "png" else to_pdf(a.src, a.dst, a.edge)
    print(out, os.path.getsize(out) // 1024, "KB")
