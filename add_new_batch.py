# -*- coding: utf-8 -*-
"""把本轮新增的 3 篇实务长尾词登记进轮询队列与词库 CSV。"""
import json
import os
import csv

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
QUEUE = "content/rotation_queue.json"
CSV = "content/y60-SEO词库.csv"
TODAY = "2027-01-01"

NEW = [
    ("宽带到期不续费会怎样", "kuandai-daoqi-buxufei"),
    ("宽带提速怎么办理", "kuandai-tisu-zenme-ban"),
    ("老小区能装千兆宽带吗", "laoxiaoju-qianzhao-kuandai"),
]

q = json.load(open(QUEUE, encoding="utf-8"))
have = {i["slug"] for i in q["items"]}
added = []
for kw, slug in NEW:
    if slug in have:
        continue
    q["items"].append({"kw": kw, "slug": slug, "category": "general", "rounds": 1, "last_run": TODAY})
    added.append(kw)
q["updated"] = TODAY
json.dump(q, open(QUEUE, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
open(QUEUE, "a", encoding="utf-8").write("\n")

rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig")))
fields = list(rows[0].keys())
exists = {r["slug"] for r in rows}
for kw, slug in NEW:
    if slug in exists:
        continue
    rows.append({"优先级": "高", "分类": "实务词", "关键词": kw, "城市": "", "省份": "",
                 "slug": slug, "URL": "/news/%s.html" % slug, "状态": "已发布",
                 "备注": "2027-01-01 新增；家用实务型"})
with open(CSV, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

print("队列新增", added, "队列总数", len(q["items"]), "词库总数", len(rows))
