# -*- coding: utf-8 -*-
"""目的地 TOP10 与小众彩蛋评选打分器。标准库实现，权重与 references/spot-selection.md 一致。

用法：
  python rank_spots.py --candidates candidates.json --audience 亲子 --tags allergy,stroller
  python rank_spots.py --candidates candidates.json --audience 老人 --weights '{"fit":30}'
  python rank_spots.py --candidates candidates.json --out ranking.json

候选条目字段：
  name, scores{fit,season,time,crowd,rarity,risk,value,scene}, evidence, source,
  best_window, niche(bool), hard_block([tag]), avoid(bool), reason
旧六维分数缺 season/crowd 时自动由 time/risk 补齐。
"""
import argparse
import json
import sys

DIMS = [
    ("fit", "人群适配"),
    ("season", "季节时令"),
    ("time", "时段效率"),
    ("crowd", "拥挤预约"),
    ("rarity", "稀缺度"),
    ("risk", "风险可控"),
    ("value", "性价比"),
    ("scene", "场景表现"),
]

WEIGHTS = {
    "亲子": {"fit": 24, "season": 12, "time": 14, "crowd": 14,
             "rarity": 14, "risk": 12, "value": 6, "scene": 4},
    "老人": {"fit": 26, "season": 12, "time": 14, "crowd": 14,
             "rarity": 12, "risk": 12, "value": 6, "scene": 4},
    "情侣": {"fit": 16, "season": 14, "time": 12, "crowd": 12,
             "rarity": 20, "risk": 10, "value": 10, "scene": 6},
    "普通": {"fit": 18, "season": 13, "time": 14, "crowd": 12,
             "rarity": 17, "risk": 10, "value": 10, "scene": 6},
}


def normalize(item):
    """兼容旧六维：缺 season 借 time，缺 crowd 借 risk。"""
    sc = dict(item.get("scores") or {})
    if "season" not in sc:
        sc["season"] = sc.get("time", 3)
    if "crowd" not in sc:
        sc["crowd"] = sc.get("risk", 3)
    return sc


def score(item, weights):
    sc = normalize(item)
    total = 0.0
    for k, _ in DIMS:
        v = float(sc.get(k, 0))
        if not 0 <= v <= 5:
            raise ValueError("维度分须在 0 至 5 之间：%s %s=%s" % (item.get("name"), k, v))
        total += v * weights[k] / 20.0
    return round(total, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True, help="候选景点 JSON 数组")
    ap.add_argument("--audience", default="亲子", choices=list(WEIGHTS.keys()))
    ap.add_argument("--tags", default="", help="人群硬门槛标签，逗号分隔，如 allergy,stroller")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--niche", type=int, default=2, help="小众彩蛋席位数")
    ap.add_argument("--weights", default="", help="JSON 覆盖默认权重")
    ap.add_argument("--out", default="", help="可选，输出排序结果 JSON")
    a = ap.parse_args()

    weights = dict(WEIGHTS[a.audience])
    if a.weights:
        weights.update(json.loads(a.weights))
    if abs(sum(weights.values()) - 100) > 0.01:
        raise ValueError("权重之和须为 100，当前为 %s" % sum(weights.values()))

    tags = {x.strip() for x in a.tags.split(",") if x.strip()}
    with open(a.candidates, "r", encoding="utf-8") as f:
        items = json.load(f)
    if not isinstance(items, list) or len(items) < a.top:
        raise ValueError("候选数须不少于 TOP %d，当前 %d" % (a.top, len(items)))

    avoid = [x for x in items if x.get("avoid")]
    blocked = []
    pool = []
    for x in items:
        if x.get("avoid"):
            continue
        hit = tags.intersection(set(x.get("hard_block") or []))
        if hit:
            blocked.append((x, sorted(hit)))
            continue
        x["_score"] = score(x, weights)
        pool.append(x)
    pool.sort(key=lambda x: (-x["_score"], x.get("name", "")))

    top = pool[:a.top]
    niche_pool = [x for x in pool if x.get("niche") and x not in top]
    niche = niche_pool[:a.niche]
    backup = [x for x in pool[a.top:] if x not in niche][:3]

    print("人群口径：%s" % a.audience)
    if tags:
        print("硬门槛标签：" + "、".join(sorted(tags)))
    print("权重：" + " ".join("%s=%s" % (k, weights[k]) for k, _ in DIMS))
    print("候选 %d，硬门槛排除 %d，主动反推荐 %d，入选 %d，小众彩蛋 %d，备选 %d"
          % (len(items), len(blocked), len(avoid), len(top), len(niche), len(backup)))

    def line(x, prefix=""):
        win = (" · 最佳时段 " + x["best_window"]) if x.get("best_window") else ""
        return "%s%s %5.2f  %s%s" % (prefix, x["name"], x["_score"], x.get("evidence", ""), win)

    print("\nTOP %d" % a.top)
    for i, x in enumerate(top, 1):
        print(" %2d. %s" % (i, line(x)))
    if niche:
        print("\n小众彩蛋")
        for x in niche:
            print("    " + line(x))
    if backup:
        print("\n备选")
        for x in backup:
            print("    " + line(x))
    if blocked or avoid:
        print("\n反推荐")
        for x, hit in blocked:
            print("    %s 门槛命中 %s · %s" % (x["name"], "/".join(hit), x.get("reason", "与人群冲突")))
        for x in avoid:
            print("    %s %s" % (x["name"], x.get("reason", "")))

    if a.out:
        out = {
            "audience": a.audience,
            "tags": sorted(tags),
            "weights": weights,
            "top": [{"name": x["name"], "score": x["_score"],
                     "source": x.get("source", ""), "best_window": x.get("best_window", "")} for x in top],
            "niche": [{"name": x["name"], "score": x["_score"],
                       "source": x.get("source", ""), "best_window": x.get("best_window", "")} for x in niche],
            "backup": [{"name": x["name"], "score": x["_score"]} for x in backup],
            "avoid": ([{"name": x["name"], "reason": x.get("reason", ""), "blocked": hit}
                       for x, hit in blocked]
                      + [{"name": x["name"], "reason": x.get("reason", ""), "blocked": []}
                         for x in avoid]),
        }
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print("\n已输出：%s" % a.out)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("评选失败：%s" % e, file=sys.stderr)
        sys.exit(1)
