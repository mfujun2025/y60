# -*- coding: utf-8 -*-
"""分析各城市真实可办套餐集合，判断哪些城市需要独立页、哪些应合并为省级页。"""
import json
import re
from collections import defaultdict

from build_articles import short_region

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


def covers(subtitle, city, prov):
    """根据套餐的发货范围字段，判断该套餐是否可在指定城市办理。"""
    s = (subtitle or "").strip()
    cs = city[:-1] if city.endswith("市") else city
    ps = short_region(prov)
    if not s or "发全国" in s:
        return True
    # 排除地区，如「广东（除惠州地区）」
    m = re.search(r"除(.+?)地区", s)
    if m and cs in m.group(1):
        return False
    # 明确城市列表，如「成都/德阳/资阳/眉山」
    if "/" in s:
        return any(cs in seg for seg in s.split("/"))
    # 城市名直接出现，如「只发四川绵阳」「湖北咸宁」「成都单宽带」「只发深圳」
    if cs and cs in s:
        return True
    # 省级放号，如「只发山东」「只发重庆」
    if ps and ps in s and "只发" in s:
        return True
    return False


def main():
    data = json.load(open("data/products.json", encoding="utf-8"))
    products = data["products"]
    regions = json.load(open("data/regions.json", encoding="utf-8"))
    prov_of = {c["city"]: c["province"] for c in regions}
    by_prov = defaultdict(list)
    for p in products:
        if p["region"]:
            by_prov[p["region"]].append(p)

    groups = defaultdict(list)
    for city in CITY_TARGETS:
        prov = prov_of.get(city)
        if not prov or prov not in by_prov:
            continue
        ids = tuple(sorted(p["id"] for p in by_prov[prov] if covers(p["subtitle"], city, prov)))
        groups[(prov, ids)].append(city)

    print("=== 城市分组（同一组内套餐集合完全相同）===")
    for (prov, ids), cities in sorted(groups.items(), key=lambda x: (x[0][0], -len(x[1]))):
        ps = [p for p in products if p["id"] in ids]
        avgs = sorted(p["avg"] for p in ps if p["avg"])
        span = ("%s-%s" % (avgs[0], avgs[-1])) if avgs else "—"
        print("%-10s %2d款 %-12s %s" % (short_region(prov), len(ids), span, "、".join(cities)))
    print("=== 分组总数", len(groups), "城市总数", sum(len(v) for v in groups.values()))


if __name__ == "__main__":
    main()
