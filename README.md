# english-sentence-review

一个「按遗忘曲线管英语句子」的 AI 技能（Skill）：把想记住的英文句子存进 CSV，脚本按艾宾浩斯间隔排期，每天给你一张**可点的复习卡**；点完按钮结果直接回到对话里，顺手再出一个能用到当天词和句式的话题练习。

零依赖（Python 标准库 + CSV），数据随时可以用 Excel 打开改。

## 效果

- **复习卡**：对话里内嵌一张卡片，每句只有中文 + 一个「原文」开关（英文藏着，想看再点）；句子下方是 `100% / 70% / 50%` 三档按钮；全部选完，「提交结果」才亮，点一下自动把 `复习结果：1=100,2=70,...` 发回对话，不用复制。
- **排期**：100% → 记 good（升一级间隔）；70% → 记 partial（间隔减半）；50% → 记 weak（降一级，明天再来）；忘了 → 记 fail（归零，明天再来）。
- **今日话题**：从当天到期句子里抽 2 个词/短语 + 2 个句式，给一个中文话题和三个引导问题，写 3–5 句尽量用上。只轻点评，不打分、不写库。

间隔阶梯：**1 → 2 → 4 → 7 → 15 → 30 → 60 → 120 天**

## 目录结构

```
english-sentence-review/
├── SKILL.md                 # 技能本体：给 AI 读的行为规范（复习卡结构、判定、加句、话题、边界）
├── scripts/
│   ├── review.py            # 排期引擎：due / grade / bulk / add / read / stats / list
│   ├── make_widget.py       # 生成可嵌入对话的复习卡片段（show_widget 用）
│   ├── make_card.py         # 退路：生成单文件网页版复习卡（浏览器打开）
│   └── topic_seed.py        # 今日话题备料：今日句 + 高频词/搭配 + 历史话题去重
├── examples/
│   ├── sentences.example.csv        # 可直接当 data/sentences.csv 用的示例库
│   ├── new-sentences.example.txt    # add --file 用的示例（句子 ||| 译文）
│   └── topics.example.csv           # practice_log.csv 格式示例
└── data/                    # 运行时自动生成，不进 Git（.gitignore）
```

## 快速开始

**1）安装**

- WorkBuddy：把整个 `english-sentence-review` 文件夹放到 `~/.workbuddy/skills/` 下即可，说「复习」就会触发。
- 其他 AI 客户端：把 `SKILL.md` 当角色指令喂给模型，脚本直接命令行调用即可（`show_widget` 不可用时用 `make_card.py` 出网页版）。

**2）加句子**（一句一行，句子和中文之间用 `|||` 分隔）

```bash
python scripts/review.py add --sentence "So the only thing standing between you and a good habit is the first five minutes." --meaning "你和好习惯之间唯一隔着的东西，就是开始的前五分钟。"
# 或者批量：每行 句子 ||| 参考译文
python scripts/review.py add --file examples/new-sentences.example.txt
```

想直接用一份现成的库：`cp examples/sentences.example.csv data/sentences.csv`（已是 `sentences.csv` 的正式格式，新句默认 stage=0、当天到期）。

**3）出今天的卡**

```bash
python scripts/make_widget.py        # 输出 data/cards/YYYY-MM-DD.widget.html
python scripts/make_card.py          # 网页版退路：data/cards/YYYY-MM-DD.html + latest.html
```

**4）判完写库**

```bash
python scripts/review.py due --brief --zh      # 先核对今天到期的编号
python scripts/review.py bulk --partial 6,9 --weak 3 --fail 11   # 其余默认 good
```

> 写库前一定先跑一次 `due` 核对：如果这批已经不在到期列表里，说明今天已经复习过，别重复写库（否则间隔会被越推越远）。

## 命令速查

| 命令 | 作用 |
|---|---|
| `review.py due [--brief] [--zh] [--limit N]` | 列出今天到期的句子（`--zh` 只给中文） |
| `review.py grade --id 3 --result good\|partial\|weak\|fail` | 单句判定 |
| `review.py bulk [--partial 6,9] [--weak 3] [--fail 11] [--rest good\|skip]` | 一次写完当天批次，未点名的默认 good |
| `review.py add --sentence "..." --meaning "..."` | 加一句 |
| `review.py add --file new.txt` | 批量加，每行 `句子 ||| 参考译文` |
| `review.py read --id 3 [--answer]` | 看某句（加 `--answer` 带参考译文） |
| `review.py stats` | 总句数、今日到期、stage 分布、长期记住数 |
| `review.py list [--all]` | 列句（默认只列到期的） |
| `topic_seed.py [--top 14]` | 今日话题备料 |
| `topic_seed.py --log "话题标题"` | 记一条出过的话题，防重复 |
| `make_widget.py [--limit 20] [--out path]` | 生成对话内嵌卡片 |
| `make_card.py [--limit 20] [--out path]` | 生成网页版卡片（附 `latest.html` 固定入口） |

## 数据格式

`data/sentences.csv`（UTF-8 with BOM，Excel 可直接打开；**不要改字段名，日期保持 `YYYY-MM-DD`**）

| 字段 | 含义 |
|---|---|
| id | 编号，复习卡上的编号就是它 |
| sentence | 英文原句（**原样保存**，不改大小写、标点、语法） |
| meaning_ref | 参考中文大意 |
| tags | 标签，可留空 |
| stage | 已成功回忆次数，决定当前间隔 |
| next_due | 下次复习日期 |
| last_review | 上次复习日期 |
| total_reviews | 累计复习次数 |
| lapses | 遗忘次数 |
| added_on | 入库日期 |

`data/review_log.csv`：`date,id,answer,result,stage_before,stage_after,next_due`（每次判定自动追加）
`data/practice_log.csv`：`date,topic`（出过的话题）

## 判定规则

| 卡片按钮 | 记 | 排期效果 |
|---|---|---|
| 100% | good | stage +1，跳到下一级间隔 |
| 70% | partial | stage 不变，间隔减半（最少 1 天） |
| 50% | weak | stage −1（最低 0），明天再来 |
| 忘了 / 完全没印象 | fail | stage 归零，明天再来 |

口语折算：「有点影子但说不上来」→ weak；「半懂 / 漏了否定转折」→ partial；看了原文才想起来 → 也记 partial。

## 每日话题

```bash
python scripts/topic_seed.py
# 输出：今天到期句（含英文原句）+ 全库高频词/搭配 + 最近出过的话题
```

规则（写进 `SKILL.md` 第八节）：挑 **2 个词/短语 + 2 个句式**（必须出自数据库原句），找一个能自然用上它们的中文话题，固定四行，附三个引导问题；不给范文、不讲解、不评分、不写复习库。出完用 `--log "标题"` 记一笔防重复。

## 定时（可选）

WorkBuddy 里可以挂一条每天 08:30 的定时任务，提示词示例：

> 每天早上 08:30 的英语句子复习提醒：读 `english-sentence-review/SKILL.md`，跑 `python scripts/make_widget.py`，把生成的文件内容原样作为 `show_widget` 的 `widget_code` 发给用户；紧接着跑 `topic_seed.py` 给一个今日话题。0 句到期时说「今天没有到期的」并报下一批日期，不硬凑旧句。

## 设计取舍（为什么这么做）

- **先藏英文**：看着中文回想英文才是提取练习；原文一直摆在眼前会变成「认读」，记不住。
- **按钮在句子下方、三档等宽**：右手拇指最好点；选完才亮提交键，杜绝「没选默认 100%」。
- **不设「全 100%」**：逼自己逐句过一遍。
- **缺编号不补**：提交行里少了编号就是没选完，指出来，不替用户补 100%。
- **重复提交只回一句**：同一天同一批写两次会把间隔越推越远。
- **话题只借词不写库**：话题练习是输出，不是回忆测试，不参与排期。

## License

MIT，见 [LICENSE](LICENSE)。
