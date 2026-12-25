#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 kuandai-raw.json（号易微店接口原始数据）清洗成站点使用的 products.json"""
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "data", "kuandai-raw.json")
OUT = os.path.join(ROOT, "data", "products.json")

ISP_RE = re.compile(r"(电信|联通|移动|广电)")
SPEED_RE = re.compile(r"(\d{2,4})\s*M")

# 接口未给省份时，按城市名回填
CITY2PROV = {
    "咸宁": "湖北省",
    "绵阳": "四川省",
    "成都": "四川省",
    "惠州": "广东省",
    "宝鸡": "陕西省",
    "洛阳": "河南省",
}
TOTAL_RE = re.compile(r"(\d+(?:\.\d+)?)\s*元\s*包\s*(年|(\d+)\s*年|(\d+)\s*个月|(\d+)\s*月)")


def parse_term(name):
    """返回 (总价, 月数, 合约文案)"""
    m = TOTAL_RE.search(name)
    if not m:
        return None, None, "月付"
    total = float(m.group(1))
    unit = m.group(2)
    if unit == "年":
        months = 12
    elif m.group(3):
        months = int(m.group(3)) * 12
    elif m.group(4):
        months = int(m.group(4))
    else:
        months = int(m.group(5))
    term_text = "包 %d 年" % (months // 12) if months % 12 == 0 else "包 %d 个月" % months
    return total, months, term_text


def main():
    with open(RAW, encoding="utf-8-sig") as f:
        raw = json.load(f)

    products = []
    warn = []
    for r in raw:
        if r.get("category_name") != "宽带":
            continue
        name = (r.get("p_goods_name") or "").strip()
        cfg = r.get("config") or {}
        tags = [t for t in (r.get("settle_accounts_msg") or []) if t]
        isp_m = ISP_RE.search(name)
        isp = isp_m.group(1) if isp_m else "其他"
        # 速率以套餐名为准（接口字段常缺省或错填）
        speed = 0
        for m in SPEED_RE.finditer(name):
            v = int(m.group(1))
            if v in (50, 100, 200, 300, 500, 1000, 2000):
                speed = v
        if not speed:
            try:
                api_speed = int(r.get("broadband_speed") or 0)
            except Exception:
                api_speed = 0
            if api_speed in (50, 100, 200, 300, 500, 1000):
                speed = api_speed

        total, months, term_text = parse_term(name)
        monthly = cfg.get("current_monthly")
        try:
            monthly = float(monthly) if monthly not in (None, "") else 0.0
        except Exception:
            monthly = 0.0
        original = cfg.get("original_monthly")
        try:
            original = float(original) if original not in (None, "") else 0.0
        except Exception:
            original = 0.0

        # 折算月租
        if total and months:
            avg = round(total / months, 1)
        elif monthly:
            avg = monthly
        else:
            avg = None
            warn.append(name)

        # 省份：优先 province_tag，缺失时按副标题里的城市名回填
        region = (r.get("province_tag") or "").strip()
        sub_txt = cfg.get("goods_subtitle") or ""
        if not region:
            for city, prov in CITY2PROV.items():
                if city in name or city in sub_txt:
                    region = prov
                    break

        if "单宽带" in name:
            gtype = "单宽带"
        elif "融合" in name:
            gtype = "融合宽带"
        elif "宽带" in name:
            gtype = "单宽带"
        else:
            gtype = "其他"

        try:
            fee = float(r.get("broadband_debugging_fee") or 0)
        except Exception:
            fee = 0.0

        title = re.sub(r"【[^】]*】", "", name).strip()
        title = re.sub(r"^[A-Za-z]{1,2}\d{0,2}\s*", "", title)  # 去掉 G1/N3 之类的内部编号
        title = re.sub(r"\s+", " ", title)

        products.append({
            "id": str(r.get("goods_id")),
            "name": name,
            "title": title,
            "isp": isp,
            "type": gtype,
            "region": region,
            "subtitle": cfg.get("goods_subtitle") or "",
            "speed": speed,
            "total": total,
            "months": months,
            "termText": term_text,
            "monthly": monthly or None,
            "originalMonthly": original or None,
            "avg": avg,
            "debugFee": fee,
            "tags": tags[:3],
            "condition": cfg.get("charge_description") or "",
            "img": (r.get("p_goods_image") or "").split("?")[0],
            "url": r.get("copy") or ("https://ec.haomifi.com/#/pages/goods/details?goods_id=%s&share_id=263475" % r.get("goods_id")),
        })

    products.sort(key=lambda p: (p["avg"] is None, p["avg"] or 0, -p["speed"]))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({
            "source": "https://ec.haomifi.com/#/pages/micro_store/index?agent_id=fdef2c8d91da4c9fb967e505d8255dd7",
            "shopName": "卡卡速联流量卡",
            "collectedAt": "2026-12-25",
            "count": len(products),
            "products": products,
        }, f, ensure_ascii=False, indent=1)

    # 统计
    provs = {}
    for p in products:
        provs[p["region"]] = provs.get(p["region"], 0) + 1
    print("products:", len(products))
    print("no-price:", len(warn), warn[:5])
    print("types:", {t: sum(1 for p in products if p["type"] == t) for t in set(p["type"] for p in products)})
    print("isps:", {t: sum(1 for p in products if p["isp"] == t) for t in set(p["isp"] for p in products)})
    print("speeds:", sorted({p["speed"] for p in products}))
    print("avg range:", min(p["avg"] for p in products if p["avg"]), max(p["avg"] for p in products if p["avg"]))
    print("provinces:", len(provs), sorted(provs.items(), key=lambda x: -x[1])[:12])


if __name__ == "__main__":
    main()
