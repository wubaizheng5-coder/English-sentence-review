#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""英语句子复习排期器（遗忘曲线）。

不依赖第三方库。数据库是一个 CSV，直接用 Excel 打开也能改。

用法:
    python review.py due [--limit N] [--brief] [--zh]   # --zh 按编号输出中文大意
    python review.py grade --id 3 --result good|partial|fail
    python review.py bulk [--fail 3,7] [--weak 9] [--partial 6] [--rest good|skip]
    python review.py read --id 3 [--answer]
    python review.py add --sentence "..." --meaning "..."
    python review.py add --file new.txt          # 每行一句，用 ||| 分隔句子和参考译文
    python review.py stats
    python review.py list [--all]
"""

import argparse
import csv
import os
import re
import sys
from datetime import date, datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
DATA = os.path.join(SKILL_DIR, "data")
DB = os.path.join(DATA, "sentences.csv")
LOG = os.path.join(DATA, "review_log.csv")

FIELDS = ["id", "sentence", "meaning_ref", "tags", "stage",
          "next_due", "last_review", "total_reviews", "lapses", "added_on"]
LOG_FIELDS = ["date", "id", "answer", "result", "stage_before", "stage_after", "next_due"]

# 遗忘曲线间隔（天）：每成功回忆一次往后跳一级
LADDER = [1, 2, 4, 7, 15, 30, 60, 120]


def today():
    return date.today()


def d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def ensure():
    os.makedirs(DATA, exist_ok=True)
    if not os.path.exists(DB):
        with open(DB, "w", newline="", encoding="utf-8-sig") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()
    if not os.path.exists(LOG):
        with open(LOG, "w", newline="", encoding="utf-8-sig") as f:
            csv.DictWriter(f, fieldnames=LOG_FIELDS).writeheader()


def load():
    ensure()
    with open(DB, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(rows):
    ensure()
    with open(DB, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def log_write(entry):
    ensure()
    with open(LOG, "a", newline="", encoding="utf-8-sig") as f:
        csv.DictWriter(f, fieldnames=LOG_FIELDS).writerow(entry)


def interval_for(stage, result):
    """返回 (新 stage, 间隔天数)。

    stage 表示已经成功回忆几次：1 次后隔 1 天，2 次后隔 2 天，3 次后隔 4 天……
    """
    st = int(stage)
    if result == "good":
        st += 1
        days = LADDER[min(st - 1, len(LADDER) - 1)]
    elif result == "partial":
        days = max(1, LADDER[max(0, min(st - 1, len(LADDER) - 1))] // 2)
        st = max(0, st)
    elif result == "weak":
        # 50% 档：降一级，明天再来（不归零，避免从头开始）
        st = max(0, st - 1)
        days = 1
    elif result == "fail":
        st = 0
        days = 1
    else:
        raise SystemExit("result 只能是 good / partial / weak / fail")
    return st, days


def cmd_due(args):
    rows = load()
    t = today()
    out = []
    for r in rows:
        try:
            nd = d(r["next_due"]) if r.get("next_due") else t
        except Exception:
            nd = t
        if nd <= t:
            r["_overdue"] = (t - nd).days
            out.append(r)
    out.sort(key=lambda x: (-x["_overdue"], int(x["stage"] or 0)))
    if args.limit:
        out = out[: args.limit]

    if not out:
        future = []
        for r in rows:
            try:
                future.append(d(r["next_due"]))
            except Exception:
                pass
        nxt = min(future) if future else None
        print("今天没有到期句子。共 %d 句。" % len(rows))
        if nxt:
            print("最近一批到期：%s（还有 %d 天）" % (nxt.isoformat(), (nxt - t).days))
        return

    if getattr(args, "zh", False):
        # 中文模式：只给中文大意，让用户自己回想英文
        print("今天到期 %d 句（共 %d 句）：" % (len(out), len(rows)))
        for r in out:
            print("[%s] %s" % (r["id"], r["meaning_ref"] or "（没写参考）"))
        if args.brief:
            print("----")
            print("看一遍，试着回想英文；需要哪句原文，把编号告诉我。")
        return

    print("今天到期 %d 句（共 %d 句）：" % (len(out), len(rows)))
    for r in out:
        if args.brief:
            print("[%s] %s" % (r["id"], r["sentence"]))
        else:
            print("[%s] %s" % (r["id"], r["sentence"]))
            print("     stage=%s  逾期 %d 天  累计复习 %s 次"
                  % (r["stage"], r["_overdue"], r["total_reviews"] or 0))
    if args.brief:
        print("----")
        print("看一遍，记住的说声就行；忘了的把编号告诉我。")


def cmd_read(args):
    """单条读取：默认只返回句子，加 --answer 才给参考译文。"""
    rows = load()
    for r in rows:
        if r["id"] == str(args.id):
            print(r["sentence"])
            if args.answer:
                print("参考：" + (r["meaning_ref"] or "（没写参考）"))
            return
    raise SystemExit("找不到 id=%s" % args.id)


def cmd_grade(args):
    rows = load()
    hit = None
    for r in rows:
        if r["id"] == str(args.id):
            hit = r
            break
    if not hit:
        raise SystemExit("找不到 id=%s" % args.id)

    before = int(hit["stage"] or 0)
    st, days = interval_for(before, args.result)
    nd = today() + timedelta(days=days)

    hit["stage"] = str(st)
    hit["next_due"] = nd.isoformat()
    hit["last_review"] = today().isoformat()
    hit["total_reviews"] = str(int(hit["total_reviews"] or 0) + 1)
    if args.result == "fail":
        hit["lapses"] = str(int(hit["lapses"] or 0) + 1)

    save(rows)
    log_write({
        "date": today().isoformat(), "id": hit["id"], "answer": args.answer or "",
        "result": args.result, "stage_before": before, "stage_after": st,
        "next_due": nd.isoformat(),
    })
    print("id=%s  %s  stage %d→%d  下次复习 %s（%d 天后）"
          % (hit["id"], args.result, before, st, nd.isoformat(), days))


def _id_set(s):
    if not s:
        return set()
    out = set()
    for part in re.split(r"[,，\s]+", s.strip()):
        if part:
            out.add(part)
    return out


def cmd_bulk(args):
    """一次处理今天全部到期句子：指定 fail / partial 的编号，其余按 --rest（默认 good）。"""
    rows = load()
    t = today()
    due = []
    for r in rows:
        try:
            nd = d(r["next_due"]) if r.get("next_due") else t
        except Exception:
            nd = t
        if nd <= t:
            due.append(r)
    if not due:
        print("今天没有到期句子。")
        return

    fail = _id_set(args.fail)
    partial = _id_set(args.partial)
    weak = _id_set(getattr(args, "weak", ""))
    known = {r["id"] for r in due}
    for bad in (fail | partial | weak):
        if bad not in known:
            print("注意：id=%s 今天不到期或不存在，忽略" % bad)

    counts = {"good": 0, "partial": 0, "weak": 0, "fail": 0, "skip": 0}
    for r in due:
        i = r["id"]
        if i in fail:
            res = "fail"
        elif i in weak:
            res = "weak"
        elif i in partial:
            res = "partial"
        else:
            res = args.rest
        if res == "skip":
            counts["skip"] += 1
            print("[%s] 跳过，不动排期" % i)
            continue
        before = int(r["stage"] or 0)
        st, days = interval_for(before, res)
        nd = t + timedelta(days=days)
        r["stage"] = str(st)
        r["next_due"] = nd.isoformat()
        r["last_review"] = t.isoformat()
        r["total_reviews"] = str(int(r["total_reviews"] or 0) + 1)
        if res == "fail":
            r["lapses"] = str(int(r["lapses"] or 0) + 1)
        counts[res] += 1
        print("[%s] %s  stage %d→%d  下次 %s（%d 天后）"
              % (i, res, before, st, nd.isoformat(), days))
        log_write({
            "date": t.isoformat(), "id": i, "answer": "",
            "result": res, "stage_before": before, "stage_after": st,
            "next_due": nd.isoformat(),
        })

    save(rows)
    print("----")
    print("记住 %d 句，模糊 %d 句，半数 %d 句，忘了 %d 句，跳过 %d 句。"
          % (counts["good"], counts["partial"], counts["weak"], counts["fail"], counts["skip"]))
    fut = []
    for r in rows:
        try:
            fut.append(d(r["next_due"]))
        except Exception:
            pass
    if fut:
        nxt = min(fut)
        print("下一批到期：%s（%d 天后）" % (nxt.isoformat(), (nxt - t).days))


def _next_id(rows):
    if not rows:
        return 1
    return max(int(r["id"]) for r in rows) + 1


def cmd_add(args):
    items = []
    if args.file:
        with open(args.file, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                if "|||" in line:
                    s, m = line.split("|||", 1)
                else:
                    s, m = line, ""
                items.append((s.strip(), m.strip()))
    elif args.sentence:
        items.append((args.sentence.strip(), (args.meaning or "").strip()))
    else:
        raise SystemExit("需要 --sentence 或 --file")

    rows = load()
    nid = _next_id(rows)
    t = today().isoformat()
    added = 0
    for s, m in items:
        if not s:
            continue
        if any(r["sentence"].strip() == s for r in rows):
            print("跳过重复：%s" % s)
            continue
        rows.append({
            "id": str(nid), "sentence": s, "meaning_ref": m,
            "tags": args.tags or "", "stage": "0", "next_due": t,
            "last_review": "", "total_reviews": "0", "lapses": "0", "added_on": t,
        })
        print("+ [%d] %s" % (nid, s))
        nid += 1
        added += 1
    save(rows)
    print("新增 %d 句，库内共 %d 句。" % (added, len(rows)))


def cmd_stats(args):
    rows = load()
    if not rows:
        print("库是空的。")
        return
    t = today()
    due = 0
    stages = {}
    for r in rows:
        st = int(r["stage"] or 0)
        stages[st] = stages.get(st, 0) + 1
        try:
            if not r["next_due"] or d(r["next_due"]) <= t:
                due += 1
        except Exception:
            due += 1
    print("总句数: %d   今天到期: %d" % (len(rows), due))
    print("分布: " + "  ".join("stage%s:%d" % (k, stages[k]) for k in sorted(stages)))
    mastered = sum(v for k, v in stages.items() if k >= 5)
    print("stage>=5（基本长期记住）: %d 句" % mastered)


def cmd_list(args):
    rows = load()
    for r in rows:
        if not args.all:
            try:
                if r["next_due"] and d(r["next_due"]) > today():
                    continue
            except Exception:
                pass
        print("[%s] stage=%s next=%s  %s" % (r["id"], r["stage"], r["next_due"], r["sentence"]))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("due"); p.add_argument("--limit", type=int)
    p.add_argument("--brief", action="store_true")
    p.add_argument("--zh", action="store_true", help="中文模式：按编号输出参考译文")
    p.set_defaults(func=cmd_due)

    p = sub.add_parser("read"); p.add_argument("--id", required=True)
    p.add_argument("--answer", action="store_true")
    p.set_defaults(func=cmd_read)

    p = sub.add_parser("grade")
    p.add_argument("--id", required=True)
    p.add_argument("--result", required=True, choices=["good", "partial", "weak", "fail"])
    p.add_argument("--answer", default="")
    p.set_defaults(func=cmd_grade)

    p = sub.add_parser("bulk")
    p.add_argument("--fail", default="")
    p.add_argument("--weak", default="")
    p.add_argument("--partial", default="")
    p.add_argument("--rest", default="good", choices=["good", "partial", "skip"])
    p.set_defaults(func=cmd_bulk)

    p = sub.add_parser("add")
    p.add_argument("--sentence"); p.add_argument("--meaning")
    p.add_argument("--file"); p.add_argument("--tags")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("stats"); p.set_defaults(func=cmd_stats)
    p = sub.add_parser("list"); p.add_argument("--all", action="store_true"); p.set_defaults(func=cmd_list)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
