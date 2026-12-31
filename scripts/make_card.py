#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成当天的可点击复习卡（单文件 HTML）。

用法:
    python make_card.py                 # 输出到 data/cards/YYYY-MM-DD.html
    python make_card.py --out a.html

页面里每句：中文 + 「看原文」开关 + 100% / 70% / 50% 三个按钮。
点完底部会拼出一行 "9=70,10=50"，复制发给助手即可写库。
选择存在浏览器 localStorage，重开还在。
"""

import argparse
import csv
import os
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
DATA = os.path.join(SKILL_DIR, "data")
DB = os.path.join(DATA, "sentences.csv")
CARDS = os.path.join(DATA, "cards")

FIELDS = ["id", "sentence", "meaning_ref", "tags", "stage",
          "next_due", "last_review", "total_reviews", "lapses", "added_on"]


def load():
    with open(DB, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def due_rows(rows, t):
    out = []
    for r in rows:
        try:
            nd = datetime.strptime(r["next_due"], "%Y-%m-%d").date() if r.get("next_due") else t
        except Exception:
            nd = t
        if nd <= t:
            r["_overdue"] = (t - nd).days
            out.append(r)
    out.sort(key=lambda x: (-x["_overdue"], int(x["stage"] or 0)))
    return out


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>英语复习 · __DATE__</title>
<style>
  :root{
    --bg:#f6f7f9; --card:#ffffff; --text:#1f2328; --muted:#6b7280;
    --line:#e5e7eb; --accent:#2563eb; --good:#16a34a; --mid:#d97706; --low:#dc2626;
  }
  *{box-sizing:border-box}
  body{
    margin:0; padding:28px 16px 120px; background:var(--bg); color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
    -webkit-font-smoothing:antialiased;
  }
  main{max-width:720px;margin:0 auto}
  h1{font-size:20px;margin:0 0 4px;font-weight:600;letter-spacing:.2px}
  .sub{color:var(--muted);font-size:13px;margin-bottom:22px}
  .card{
    background:var(--card); border:1px solid var(--line); border-radius:14px;
    padding:16px 18px; margin-bottom:12px; transition:border-color .15s, box-shadow .15s;
  }
  .card.done{border-color:#c7d2fe; box-shadow:0 1px 0 rgba(37,99,235,.06)}
  .head{display:flex; gap:10px; align-items:flex-start}
  .idx{
    flex:0 0 auto; min-width:30px; height:24px; padding:0 7px; border-radius:7px;
    background:#eef2ff; color:#3730a3; font-size:12.5px; font-weight:600;
    display:inline-flex; align-items:center; justify-content:center; margin-top:2px;
  }
  .zh{font-size:15.5px;line-height:1.7}
  .reveal{
    margin:10px 0 0 40px; border:0; background:none; color:var(--accent);
    font-size:13px; padding:4px 0; cursor:pointer;
  }
  .reveal:hover{text-decoration:underline}
  .en{
    margin:6px 0 0 40px; padding:10px 12px; border-left:3px solid #dbeafe;
    background:#f8fafc; border-radius:0 8px 8px 0; font-size:14.5px; line-height:1.65;
    color:#334155; display:none;
  }
  .en.show{display:block}
  .opts{display:flex; gap:8px; margin:12px 0 0 40px}
  .opts button{
    flex:1; min-height:42px; border:1px solid var(--line); background:#fff;
    border-radius:10px; font-size:14px; font-weight:600; color:#4b5563;
    cursor:pointer; transition:all .12s;
  }
  .opts button:hover{border-color:#c7d2fe; background:#f8faff}
  .opts button[data-v="100"].on{background:#ecfdf5;border-color:var(--good);color:#15803d}
  .opts button[data-v="70"].on{background:#fffbeb;border-color:var(--mid);color:#b45309}
  .opts button[data-v="50"].on{background:#fef2f2;border-color:var(--low);color:#b91c1c}
  .bar{
    position:fixed; left:0; right:0; bottom:0; background:rgba(255,255,255,.94);
    backdrop-filter:blur(10px); border-top:1px solid var(--line);
    padding:12px 16px calc(12px + env(safe-area-inset-bottom));
  }
  .bar-in{max-width:720px;margin:0 auto;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
  #count{font-size:13px;color:var(--muted);white-space:nowrap}
  #out{
    flex:1 1 200px; min-width:0; font-size:13px; color:#334155;
    background:#f8fafc; border:1px solid var(--line); border-radius:8px;
    padding:8px 10px; overflow:auto; white-space:nowrap; font-family:ui-monospace,Menlo,monospace;
  }
  .bar button{
    min-height:38px; padding:0 14px; border-radius:9px; border:1px solid var(--line);
    background:#fff; font-size:13px; font-weight:600; color:#374151; cursor:pointer;
  }
  .bar button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
  .bar button:disabled{opacity:.45;cursor:default}
</style>
</head>
<body>
<main>
  <h1>今天到期 __TOTAL__ 句</h1>
  <div class="sub">共 __ALL__ 句 · __DATE__ · 每句选一档，底部会拼出结果行</div>
  __CARDS__
</main>
<div class="bar">
  <div class="bar-in">
    <span id="count">已选 0 / __TOTAL__</span>
    <code id="out">选完点复制，发给我就行</code>
    <button id="copy" class="primary">复制</button>
  </div>
</div>
<script>
(function(){
  var KEY = "review-" + "__DATE__";
  var state = {};
  try { state = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch(e) { state = {}; }

  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));

  function ids(){
    return cards.map(function(c){ return parseInt(c.dataset.id, 10); }).sort(function(a,b){ return a-b; });
  }
  function render(){
    var picked = 0, parts = [];
    ids().forEach(function(i){
      var c = cards.filter(function(x){ return parseInt(x.dataset.id,10) === i; })[0];
      var v = state[i];
      c.querySelectorAll(".opts button").forEach(function(b){
        b.classList.toggle("on", String(v) === b.dataset.v);
      });
      c.classList.toggle("done", !!v);
      if (v){ picked++; parts.push(i + "=" + v); }
    });
    document.getElementById("count").textContent = "已选 " + picked + " / " + cards.length;
    var out = document.getElementById("out");
    out.textContent = parts.length ? parts.join(",") : "选完点复制，发给我就行";
  }
  function save(){
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch(e){}
  }

  cards.forEach(function(c){
    var id = c.dataset.id;
    c.querySelectorAll(".opts button").forEach(function(b){
      b.addEventListener("click", function(){
        var v = b.dataset.v;
        if (String(state[id]) === v) { delete state[id]; }
        else { state[id] = v; }
        save(); render();
      });
    });
    var rv = c.querySelector(".reveal");
    var en = c.querySelector(".en");
    rv.addEventListener("click", function(){
      var on = en.classList.toggle("show");
      rv.textContent = on ? "收起原文" : "看原文";
    });
  });

  document.getElementById("copy").addEventListener("click", function(){
    var txt = document.getElementById("out").textContent;
    var btn = this;
    function done(){ btn.textContent = "已复制"; setTimeout(function(){ btn.textContent = "复制"; }, 1400); }
    if (navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(done, fallback);
    } else { fallback(); }
    function fallback(){
      var ta = document.createElement("textarea");
      ta.value = txt; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); done(); } catch(e){ alert("手动复制这行：\\n" + txt); }
      document.body.removeChild(ta);
    }
  });

  render();
})();
</script>
</body>
</html>
"""

CARD_TMPL = """  <div class="card" data-id="__ID__">
    <div class="head">
      <span class="idx">__ID__</span>
      <span class="zh">__ZH__</span>
    </div>
    <button class="reveal">看原文</button>
    <p class="en">__EN__</p>
    <div class="opts">
      <button type="button" data-v="100">100%</button>
      <button type="button" data-v="70">70%</button>
      <button type="button" data-v="50">50%</button>
    </div>
  </div>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()

    if not os.path.exists(DB):
        print("还没有句子库：先运行 python scripts/review.py add 加几句，再来出卡。")
        return
    rows = load()
    t = date.today()
    due = due_rows(rows, t)
    if a.limit:
        due = due[: a.limit]
    if not due:
        print("今天没有到期句子。")
        return

    cards = "\n".join(
        CARD_TMPL
        .replace("__ID__", esc(r["id"]))
        .replace("__ZH__", esc(r["meaning_ref"] or "（没写参考）"))
        .replace("__EN__", esc(r["sentence"]))
        for r in due
    )
    html = (TEMPLATE
            .replace("__CARDS__", cards)
            .replace("__TOTAL__", str(len(due)))
            .replace("__ALL__", str(len(rows)))
            .replace("__DATE__", t.isoformat()))

    out = a.out or os.path.join(CARDS, t.isoformat() + ".html")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(out)

    # 固定入口 latest.html：浏览器收藏一个路径，每天刷新即可（无需换文件）
    latest = os.path.join(os.path.dirname(os.path.abspath(out)), "latest.html")
    try:
        with open(latest, "w", encoding="utf-8") as f:
            f.write(html)
        print(latest)
    except Exception:
        pass


if __name__ == "__main__":
    main()
