#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成可点提交的复习卡片段（给 show_widget 用）。

用法:
    python make_widget.py            # 打印片段，同时写 data/cards/YYYY-MM-DD.widget.html
    python make_widget.py --limit 20

片段特点：每句 = 编号 + 中文 + 「原文」开关（藏英文）+ 下方 100/70/50 三个按钮；
底部「提交结果 ↗」调用 sendPrompt("复习结果：1=100,2=70,...")，直接回到对话里。

聊天客户端不渲染 <details>，所以英文只能用 JS 开关，不要用折叠标签。
"""

import argparse
import csv
import json
import os
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
DATA = os.path.join(SKILL_DIR, "data")
DB = os.path.join(DATA, "sentences.csv")
CARDS = os.path.join(DATA, "cards")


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


FRAGMENT = """<div style="font-family: var(--font-sans);">
<h2 class="sr-only">今日英语复习卡：每句下方三个按钮，选完提交给助手。</h2>
<style>
.r{padding:15px;border:1px solid #e5e7eb;border-radius:10px;margin-bottom:12px;background:#ffffff;box-shadow:0 1px 2px rgba(15,23,42,.04)}
.hd{display:flex;gap:10px;align-items:flex-start}
.b{flex:0 0 auto;min-width:30px;height:26px;padding:0 7px;border-radius:6px;background:#1d4ed8;color:#ffffff;font-size:13.5px;display:inline-flex;align-items:center;justify-content:center;font-weight:700;margin-top:1px}
.zh{flex:1 1 auto;min-width:0;font-size:16.5px;line-height:1.72;color:#111827;font-weight:500}
.op{display:flex;gap:10px;margin:13px 0 0 40px}
.op button{flex:1 1 0;height:46px;font-size:15.5px;padding:0;border-radius:9px;font-weight:600;cursor:pointer;transition:all .12s}
.op button[data-v="100"]{background:#f0fdf4;border:1.5px solid #86efac;color:#15803d}
.op button[data-v="70"]{background:#fffbeb;border:1.5px solid #fcd34d;color:#b45309}
.op button[data-v="50"]{background:#fff1f2;border:1.5px solid #fda4af;color:#be123c}
.op button[data-v="100"].on{background:#16a34a;border-color:#15803d;color:#ffffff;box-shadow:0 2px 6px rgba(22,163,74,.35)}
.op button[data-v="70"].on{background:#f59e0b;border-color:#d97706;color:#ffffff;box-shadow:0 2px 6px rgba(245,158,11,.35)}
.op button[data-v="50"].on{background:#e11d48;border-color:#be123c;color:#ffffff;box-shadow:0 2px 6px rgba(225,29,72,.35)}
.en{display:none;font-size:14px;line-height:1.65;color:#334155;margin-top:9px;padding:8px 11px;border-left:3px solid #94a3b8;background:#f1f5f9;border-radius:0 6px 6px 0}
.en.show{display:block}
.lk{font-size:13.5px;color:#2563eb;cursor:pointer;margin-left:9px;font-weight:500;text-decoration:underline}
#go{font-size:15.5px;height:46px;padding:0 22px;border-radius:9px;background:#1d4ed8;border:1.5px solid #1d4ed8;color:#ffffff;font-weight:600;cursor:pointer}
#go[disabled]{opacity:1;background:#e5e7eb;border-color:#e5e7eb;color:#9ca3af;cursor:default;box-shadow:none}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.sc{max-height:88vh;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding-right:6px;scrollbar-width:thin;scrollbar-color:#a5b4fc transparent}
.sc::-webkit-scrollbar{width:8px}
.sc::-webkit-scrollbar-track{background:transparent}
.sc::-webkit-scrollbar-thumb{background:#a5b4fc;border-radius:4px}
.sc::-webkit-scrollbar-thumb:hover{background:#818cf8}
</style>
<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
<span style="font-size:17.5px;font-weight:700;color:#0f172a;">今天到期 <span style="color:#1d4ed8;font-size:19px;">__N__</span> 句</span>
<span style="font-size:13px;font-weight:600;color:#1d4ed8;background:#eff6ff;border:1px solid #bfdbfe;padding:3px 10px;border-radius:999px;" id="cnt">已选 0 / __N__</span>
</div>
<div id="scroll" class="sc"><div id="rows"></div></div>
<div style="display:flex;gap:10px;align-items:center;margin-top:14px;flex-wrap:wrap;">
<button id="go" disabled>提交结果 ↗</button>
<span id="st" style="font-size:13.5px;color:#b45309;font-weight:500;">还有 __N__ 句没选，选完才能提交</span>
</div>
<script>
(function(){
var D=__DATA__;
var S={};
var rows=document.getElementById("rows");
var html="";
for(var k=0;k<D.length;k++){
  var id=D[k][0];
  html+='<div class="r" data-i="'+id+'"><div class="hd"><span class="b">'+id+'</span><div class="zh">'+D[k][1]+'<span class="lk">原文</span><div class="en">'+D[k][2]+'</div></div></div><div class="op"><button data-v="100">100%</button><button data-v="70">70%</button><button data-v="50">50%</button></div></div>';
}
rows.innerHTML=html;
var sc=document.getElementById("scroll");
sc.addEventListener("wheel",function(e){
  var dy=e.deltaY;
  if(e.deltaMode===1){ dy=dy*18; } else if(e.deltaMode===2){ dy=dy*sc.clientHeight; }
  if(sc.scrollHeight<=sc.clientHeight+1){ return; }
  sc.scrollTop=sc.scrollTop+dy;
  e.preventDefault();
},{passive:false});
function upd(){
  var n=0;
  for(var k=0;k<D.length;k++){ if(S[D[k][0]]) n++; }
  document.getElementById("cnt").textContent="已选 "+n+" / "+D.length;
  var go=document.getElementById("go");
  var st=document.getElementById("st");
  var left=D.length-n;
  go.disabled = left>0;
  st.textContent = left>0 ? ("还有 "+left+" 句没选，选完才能提交") : "都选好了，可以提交";
  st.style.color = left>0 ? "#b45309" : "#15803d";
  document.getElementById("cnt").style.color = left>0 ? "#1d4ed8" : "#15803d";
  document.getElementById("cnt").style.background = left>0 ? "#eff6ff" : "#f0fdf4";
  document.getElementById("cnt").style.borderColor = left>0 ? "#bfdbfe" : "#86efac";
}
rows.addEventListener("click",function(e){
  var t=e.target;
  if(t.classList.contains("lk")){
    var en=t.parentNode.querySelector(".en");
    en.classList.toggle("show");
    t.textContent=en.classList.contains("show")?"收起":"原文";
    return;
  }
  if(t.tagName==="BUTTON"){
    var row=t.closest(".r");
    var id=parseInt(row.getAttribute("data-i"),10);
    var v=t.getAttribute("data-v");
    if(S[id]===v){ delete S[id]; } else { S[id]=v; }
    var bs=row.querySelectorAll(".op button");
    for(var j=0;j<bs.length;j++){
      bs[j].classList.toggle("on", bs[j].getAttribute("data-v")===S[id]);
    }
    upd();
  }
});
document.getElementById("go").addEventListener("click",function(){
  var parts=[];
  for(var k=0;k<D.length;k++){
    var i=D[k][0];
    if(!S[i]){ return; }
    parts.push(i+"="+S[i]);
  }
  var line="复习结果："+parts.join(",");
  if(typeof sendPrompt==="function"){
    document.getElementById("st").textContent="已提交，等助手写库";
    sendPrompt(line);
  } else {
    document.getElementById("st").textContent=line;
  }
});
upd();
})();
</script>
</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--out")
    a = ap.parse_args()

    if not os.path.exists(DB):
        print("还没有句子库：先运行 python scripts/review.py add 加几句，再来出卡。")
        return
    rows = load()
    t = date.today()
    due = due_rows(rows, t)[: a.limit]
    if not due:
        print("今天没有到期句子。")
        return

    data = [[int(r["id"]), r.get("meaning_ref") or "（没写参考）", r["sentence"]] for r in due]
    frag = FRAGMENT.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__N__", str(len(due)))

    out = a.out or os.path.join(CARDS, t.isoformat() + ".widget.html")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(frag)
    print(out)


if __name__ == "__main__":
    main()
