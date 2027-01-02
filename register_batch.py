# -*- coding: utf-8 -*-
"""把本轮新增的 5 篇实务长尾词登记进轮询队列与词库 CSV。"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
TODAY = "2027-01-02"

NEW = [
    ("kuandai-guohu-zenme-ban", "宽带过户怎么办理", "户主变更、租房过户、合约是否重算"),
    ("kuandai-baoting-zenme-ban", "宽带可以报停吗", "停机保号/暂停/销户三种口径与费用"),
    ("kuandai-cesu-budabiao", "宽带测速不达标", "测速方法、达标判断、报障话术"),
    ("guangmao-yajin-tiaoshifei", "光猫押金", "调试费与光猫押金结构、退网归还"),
    ("1000m-kuandai-jige-ren", "1000兆宽带几个人够用", "并发占用模型与千兆瓶颈"),
]

q_path = os.path.join(ROOT, "content", "rotation_queue.json")
q = json.load(open(q_path, encoding="utf-8"))
have = {it["slug"] for it in q["items"]}
added = 0
for slug, kw, note in NEW:
    if slug in have:
        continue
    q["items"].append({"slug": slug, "kw": kw, "category": "general", "rounds": 0,
                       "last_run": TODAY, "note": note})
    added += 1
q["updated"] = TODAY
with open(q_path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(q, f, ensure_ascii=False, indent=2)
    f.write("\n")
print("queue items", len(q["items"]), "added", added)

csv_path = os.path.join(ROOT, "content", "y60-SEO词库.csv")
rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
fields = list(rows[0].keys())
known = {r["slug"] for r in rows}
n = 0
for slug, kw, note in NEW:
    if slug in known:
        continue
    rows.append({"优先级": "高", "分类": "实务词", "关键词": kw, "城市": "", "省份": "",
                 "slug": slug, "URL": "/news/%s.html" % slug, "状态": "已发布",
                 "备注": "%s 新增；家用实务型（%s）" % (TODAY, note)})
    n += 1
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print("csv rows", len(rows), "added", n)
