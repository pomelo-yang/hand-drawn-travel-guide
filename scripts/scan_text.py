# -*- coding: utf-8 -*-
"""列出成品 SVG/HTML 中的中文文本节点，用于制作 trip.json 的 text 替换表。
加 --check-domestic 可对国内行程做日本元素与纪念地礼仪校验。"""
import argparse
import collections
import json
import os
import re

HAN = re.compile(r"[\u4e00-\u9fff]")
TEXT = re.compile(r"<text\b[^>]*>(.*?)</text>", re.S)
TAG = re.compile(r"<[^>]+>")
KANA = re.compile(r"[\u3040-\u30ff]")
JP_WORDS = ["日本", "日式", "和风", "和服", "神社", "鸟居", "榻榻米", "日料",
            "寿司", "刺身", "富士山", "武士", "忍者", "日文", "日系", "日资", "日企"]
MEMORIAL = ["纪念馆", "遇难同胞", "烈士陵园", "革命烈士", "大屠杀", "惨案",
            "抗战纪念", "纪念碑", "红色教育"]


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
    return counter


def check_domestic(folder, config=None):
    texts = []
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith((".svg", ".html")):
            continue
        with open(os.path.join(folder, fn), "r", encoding="utf-8") as f:
            s = f.read()
        for m in TEXT.finditer(s):
            t = TAG.sub("", m.group(1)).strip()
            if t:
                texts.append((fn, t))
    hits = []
    for fn, t in texts:
        if KANA.search(t) or any(w in t for w in JP_WORDS):
            hits.append((fn, "日本相关元素", t))
    memorials = [(fn, t) for fn, t in texts if any(w in t for w in MEMORIAL)]
    etq = []
    if config and os.path.exists(config):
        with open(config, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        etq = [x.get("etiquette") for x in (cfg.get("stops") or []) if x.get("etiquette")]
    has_etq_box = any("衣着" in t or "礼仪" in t or "红线" in t for _, t in texts)
    print("日本元素命中：%d" % len(hits))
    for fn, kind, t in hits[:20]:
        print("  [%s] %s：%s" % (fn, kind, t))
    print("纪念地文本命中：%d，礼仪字段：%d，礼仪框：%s"
          % (len(memorials), len(etq), "有" if has_etq_box else "无"))
    for fn, t in memorials[:10]:
        print("  [%s] %s" % (fn, t))
    return len(hits) == 0 and (not memorials or (len(etq) > 0 and has_etq_box))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--check-domestic", action="store_true")
    ap.add_argument("--config", default="")
    a = ap.parse_args()
    scan(a.work)
    if a.check_domestic:
        ok = check_domestic(a.work, a.config)
        print("DOMESTIC_CHECK:", "PASS" if ok else "FAIL")
