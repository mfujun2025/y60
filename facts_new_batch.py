# -*- coding: utf-8 -*-
"""为「安装费/续费/租房/注销/移机」等新文章取真实数据基线。"""
import json
import os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
ps = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))["products"]
print("总数", len(ps))

print("\n调试费分布", Counter(p["debugFee"] for p in ps))
print("按月付(months?)", Counter(p["months"] for p in ps))
print("termText 分布", Counter(p["termText"] for p in ps if p["total"]))

by_term = defaultdict(list)
for p in ps:
    if p["total"]:
        by_term[p["termText"]].append(p)
print("\n各合约期款数与一次性总价区间:")
for k, g in sorted(by_term.items(), key=lambda x: min(p["total"] for p in x[1])):
    print("  ", k, len(g), min(x["total"] for x in g), max(x["total"] for x in g))

print("\n月付型(无 total):", len([p for p in ps if not p["total"]]))
for p in ps:
    if not p["total"]:
        print("   ", p["region"], p["isp"], p["speed"], p["monthly"], p["subtitle"][:20], p["title"][:28])

# 按省份最低包年
print("\n各省最低折算月租与对应套餐:")
by_reg = defaultdict(list)
for p in ps:
    if p["avg"] and p["region"]:
        by_reg[p["region"]].append(p)
for r, g in sorted(by_reg.items(), key=lambda x: min(p["avg"] for p in x[1])):
    q = min(g, key=lambda x: x["avg"])
    print("   %-6s %d款 最低%s元/月 %s %s %s" % (r, len(g), round(q["avg"], 1), q["isp"], q["termText"], q["title"][:30]))

# 最短/最低总价（适合短租）
print("\n一次性总价最低的 8 款:")
for p in sorted([p for p in ps if p["total"]], key=lambda x: x["total"])[:8]:
    print("   %s 元 %s %s %s %s %s元/月 %s" % (p["total"], p["termText"], p["region"], p["isp"], p["speed"], round(p["avg"], 1), p["title"][:34]))

# 1000M 包年
print("\n1000M 包年款:")
for p in sorted([p for p in ps if p["speed"] == 1000 and p["total"]], key=lambda x: x["avg"]):
    print("   %s %s %s %s元 %s = %s元/月" % (p["region"], p["isp"], p["termText"], p["total"], p["title"][:18], round(p["avg"], 1)))

# 调试费 100 的都是谁
print("\n收 100 元调试费:", len([p for p in ps if p["debugFee"] == 100]))
for p in [p for p in ps if p["debugFee"] == 100][:6]:
    print("   ", p["region"], p["isp"], p["speed"], p["title"][:30])
