# -*- coding: utf-8 -*-
"""列出成品 SVG/HTML 中的中文文本节点，用于制作 trip.json 的 text 替换表。"""
import argparse
import collections
import os
import re

HAN = re.compile(r"[\u4e00-\u9fff]")
TEXT = re.compile(r"<text\b[^>]*>(.*?)</text>", re.S)
TAG = re.compile(r"<[^>]+>")


def scan(folder):
    counter = collections.Counter()
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith((".svg", ".html")):
            continue
        with open(os.path.join(folder, fn), "r", encoding="utf-8") as f:
            s = f.read()
        for m in TEXT.finditer(s):
            t = TAG.sub("", m.group(1)).strip()
            if HAN.search(t):
                counter[t] += 1
    for text, n in counter.most_common():
        print("%3d  %s" % (n, text))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    scan(a.work)
