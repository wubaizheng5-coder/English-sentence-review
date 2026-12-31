# -*- coding: utf-8 -*-
"""给「每日话题练习」备料：今天到期的句子 + 全库高频词/搭配。

用法：
  python scripts/topic_seed.py              # 出备料
  python scripts/topic_seed.py --log "标题"  # 记一条今天出过的话题（防重复）

只读 sentences.csv，不改任何排期字段。
"""
import argparse
import csv
import re
from collections import Counter
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CSV = BASE / "data" / "sentences.csv"
LOG = BASE / "data" / "practice_log.csv"

STOP = set("""
a an the and or but if so then than that this these those there here
i me my we our you your he him his she her it its they them their
is am are was were be been being do does did done have has had
to of in on at for with from by about into over after before as
not no nor too very just only also even still much many more most
what which who whom whose when where why how all any both each few
can could will would shall should may might must
up down out off again once about above below between during
one thing things get got go going went come came make made
""".split())

WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def load():
    with open(CSV, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def todays(rows):
    t = date.today().isoformat()
    out = []
    for r in rows:
        nd = (r.get("next_due") or "").strip()
        if nd and nd <= t:
            out.append(r)
    return out


def keywords(rows, top=14):
    uni, bi = Counter(), Counter()
    for r in rows:
        ws = [w.lower() for w in WORD.findall(r["sentence"])]
        for w in ws:
            if w in STOP or len(w) < 3:
                continue
            uni[w] += 1
        for a, b in zip(ws, ws[1:]):
            if (a in STOP or b in STOP) and a not in ("used", "think", "made", "make"):
                continue
            if len(a) < 2 or len(b) < 2:
                continue
            bi[a + " " + b] += 1
    return uni.most_common(top), [(k, v) for k, v in bi.most_common(top) if v > 1][:top]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", metavar="TITLE", help="记录今天出过的话题标题")
    ap.add_argument("--top", type=int, default=14)
    a = ap.parse_args()

    if a.log:
        new = not LOG.exists()
        with open(LOG, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date", "topic"])
            w.writerow([date.today().isoformat(), a.log])
        print("已记话题：%s（%s）" % (a.log, date.today().isoformat()))
        return

    if not CSV.exists():
        print("还没有句子库：先运行 python scripts/review.py add 加几句，再来备料。")
        return
    rows = load()
    due = todays(rows)
    print("今天到期 %d 句（全库 %d 句）" % (len(due), len(rows)))
    for r in due:
        print("[%s] %s\n     EN: %s\n     tags: %s" % (
            r["id"], r["meaning_ref"], r["sentence"], r.get("tags") or "-"))

    uni, bi = keywords(rows, a.top)
    print("\n全库高频词：")
    print("  " + " / ".join("%s(%d)" % (k, v) for k, v in uni))
    print("\n全库高频搭配：")
    print("  " + " / ".join("%s(%d)" % (k, v) for k, v in bi))

    if LOG.exists():
        with open(LOG, encoding="utf-8-sig") as f:
            past = [r["topic"] for r in csv.DictReader(f) if r.get("topic")]
        if past:
            print("\n最近出过的话题（别重复）：")
            for t in past[-6:]:
                print("  - " + t)


if __name__ == "__main__":
    main()
