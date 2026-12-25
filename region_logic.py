# -*- coding: utf-8 -*-
"""区域页规则：按套餐真实发货范围过滤，并合并可办套餐完全相同的城市。

供 build_articles.py（生成区域页）与 build.py（首页内链）共同引用，确保 URL 一致。
"""
import json
import os
import re
from collections import defaultdict

from pypinyin import lazy_pinyin

ROOT = os.path.dirname(os.path.abspath(__file__))

CITY_TARGETS = [
    "重庆市", "北京市", "天津市", "上海市",
    "成都市", "绵阳市", "德阳市", "宜宾市",
    "济南市", "青岛市", "烟台市",
    "长沙市", "株洲市", "衡阳市",
    "广州市", "深圳市", "东莞市", "惠州市",
    "杭州市", "宁波市", "温州市",
    "南昌市", "赣州市",
    "南宁市", "桂林市", "柳州市",
    "福州市", "厦门市", "泉州市",
    "海口市", "三亚市",
    "合肥市", "芜湖市",
    "昆明市", "曲靖市",
    "郑州市", "洛阳市",
    "武汉市", "咸宁市", "宜昌市",
]

CITY_SLUG_OVERRIDE = {"重庆市": "chongqing", "北京市": "beijing", "上海市": "shanghai", "天津市": "tianjin"}


def short_region(r):
    r = (r or "").replace("壮族自治区", "").replace("回族自治区", "").replace("维吾尔自治区", "")
    r = r.replace("自治区", "").replace("特别行政区", "")
    if r.endswith("省") or r.endswith("市"):
        r = r[:-1]
    return r


def city_slug(city):
    if city in CITY_SLUG_OVERRIDE:
        return CITY_SLUG_OVERRIDE[city]
    s = "".join(lazy_pinyin(city.replace("市", "")))
    return re.sub(r"[^a-z0-9]", "", s)


def prov_slug(prov):
    s = "".join(lazy_pinyin(short_region(prov)))
    return re.sub(r"[^a-z0-9]", "", s)


def covers(subtitle, city, prov):
    """根据套餐的发货范围字段，判断该套餐是否真的可在指定城市办理。"""
    s = (subtitle or "").strip()
    cs = city[:-1] if city.endswith("市") else city
    ps = short_region(prov)
    if not s or "发全国" in s:
        return True
    m = re.search(r"除(.+?)地区", s)
    if m and cs in m.group(1):
        return False
    if "/" in s:
        return any(cs in seg for seg in s.split("/"))
    if cs and cs in s:
        return True
    if ps and ps in s and "只发" in s:
        return True
    return False


def load_data():
    products = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))["products"]
    regions = json.load(open(os.path.join(ROOT, "data", "regions.json"), encoding="utf-8"))
    prov_of = {c["city"]: c["province"] for c in regions}
    by_prov = defaultdict(list)
    for p in products:
        if p["region"]:
            by_prov[p["region"]].append(p)
    return products, prov_of, by_prov


def build_regions():
    """返回 (regions, redirects)：
    regions: [{slug, name, prov, cities, targets, products, kind, ...}]
    redirects: [{from_slug, to_slug, city, prov}]
    """
    products, prov_of, by_prov = load_data()
    groups = defaultdict(list)
    for city in CITY_TARGETS:
        prov = prov_of.get(city)
        if not prov or prov not in by_prov:
            continue
        ids = tuple(sorted(p["id"] for p in by_prov[prov]
                           if covers(p["subtitle"], city, prov)))
        groups[(prov, ids)].append(city)

    regions, redirects = [], []
    for (prov, ids), cities in groups.items():
        ps = sorted([p for p in products if p["id"] in ids], key=lambda x: x["avg"] or 9999)
        if len(cities) == 1:
            city = cities[0]
            regions.append({
                "slug": city_slug(city) + "-kuandai-banli",
                "name": city[:-1] if city.endswith("市") else city,
                "prov": prov,
                "cities": cities,
                "targets": [city],
                "products": ps,
                "kind": "city",
            })
        else:
            slug = prov_slug(prov) + "-kuandai-banli"
            regions.append({
                "slug": slug,
                "name": short_region(prov),
                "prov": prov,
                "cities": cities,
                "targets": cities,
                "products": ps,
                "kind": "prov",
            })
            for city in cities:
                redirects.append({
                    "from_slug": city_slug(city) + "-kuandai-banli",
                    "to_slug": slug,
                    "city": city,
                    "prov": prov,
                })
    regions.sort(key=lambda r: (r["prov"], -len(r["products"]), r["name"]))
    return regions, redirects


if __name__ == "__main__":
    regions, redirects = build_regions()
    print("regions", len(regions), "redirects", len(redirects))
    for r in regions:
        print("  %-26s %-6s %2d款 %s" % (r["slug"], r["name"], len(r["products"]), "、".join(r["cities"])))
