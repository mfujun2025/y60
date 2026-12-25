import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(ROOT, "data")

provs = json.load(open(os.path.join(D, "provinces.json"), encoding="utf-8"))
cities = json.load(open(os.path.join(D, "cities.json"), encoding="utf-8"))
pmap = {p["code"]: p["name"] for p in provs}

rows = []
for c in cities:
    if c["name"] in ("市辖区", "县", "省直辖县级行政区划", "自治区直辖县级行政区划"):
        continue
    prov = pmap.get(c["provinceCode"], "")
    rows.append({"city": c["name"], "province": prov, "code": c["code"]})

# 直辖市补一条同名城市
for name in ("北京市", "天津市", "上海市", "重庆市"):
    rows.insert(0, {"city": name, "province": name, "code": name})

seen = set()
uniq = []
for r in rows:
    k = (r["province"], r["city"])
    if k in seen:
        continue
    seen.add(k)
    uniq.append(r)

json.dump(uniq, open(os.path.join(D, "regions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cities:", len(uniq))
from collections import Counter
cnt = Counter(r["province"] for r in uniq)
for k, v in cnt.most_common():
    print(k, v)
