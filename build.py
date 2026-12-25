#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""优乐林宽带优选网 静态站构建脚本
用法：python normalize.py && python build.py
"""
import json
import os
import html
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://y60.cn"


def short_region(r):
    r = (r or "").replace("壮族自治区", "").replace("回族自治区", "").replace("维吾尔自治区", "")
    r = r.replace("自治区", "").replace("特别行政区", "")
    if r.endswith("省") or r.endswith("市"):
        r = r[:-1]
    return r


def num(v):
    if v is None:
        return "—"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return ("%.1f" % v).rstrip("0").rstrip(".")


def card_html(p):
    isp = p["isp"] if p["isp"] != "其他" else p["type"]
    region = short_region(p["region"])
    speed_txt = ("%dM" % p["speed"]) if p["speed"] else "以页面为准"
    if p["total"] and p["months"]:
        # 一次性付费：主数字=实付总价，小字=折算月租
        big, unit = num(p["total"]), "元"
        chip = "实付总价"
        sub_bits = [p["termText"], "折合 %s 元/月" % num(p["avg"])]
    else:
        # 按月付费：主数字=月租
        big, unit = num(p["monthly"]), "元/月"
        chip = "月付"
        sub_bits = []
        if p["originalMonthly"] and p["originalMonthly"] > (p["monthly"] or 0):
            sub_bits.append("原价 %s 元/月" % num(p["originalMonthly"]))
        if p["condition"] and "首充" in p["condition"]:
            sub_bits.append("需首充 200 元")
        sub_bits.append("按月扣费")
        if len(sub_bits) == 1 and p["condition"]:
            cond = p["condition"]
            sub_bits.insert(0, html.escape(cond[:14]) + ("…" if len(cond) > 14 else ""))
    price_sub = " · ".join(sub_bits)
    tags = "".join("<span>%s</span>" % html.escape(t) for t in p["tags"][:2])
    fee = "%s 元" % num(p["debugFee"])
    hot = ''
    hotprice = '<span class="hot-inline">热门</span>' if p.get("hot") else ""
    meta_right = html.escape(p["condition"]) if p["condition"] else "详情见办理页"
    if len(meta_right) > 16:
        meta_right = meta_right[:16] + "…"
    return f"""        <article class="card" data-isp="{html.escape(p['isp'])}" data-region="{html.escape(p['region'])}" data-speed="{p['speed']}" data-type="{p['type']}" data-avg="{p['avg']}" data-total="{p['total'] or p['monthly'] or 0}" data-name="{html.escape(p['title'])}">
          <div class="card-media">
            <img src="{p['img']}" alt="{html.escape(p['title'])} 套餐海报" loading="lazy">
            <span class="badge-isp">{html.escape(isp)}</span>
            <span class="badge-region">{html.escape(region)}</span>{hot}
          </div>
          <div class="card-body">
            <h3>{html.escape(p['title'])}</h3>
            <div class="price-row">
              <span class="num">{big}</span><span class="unit">{unit}</span><span class="save">{chip}</span>{hotprice}
            </div>
            <p class="price-sub">{price_sub}</p>
            <div class="specs">
              <div><b>{speed_txt}</b><span>速率</span></div>
              <div><b>{p['termText'].replace(' ', '')}</b><span>合约</span></div>
              <div><b>{fee}</b><span>调试费</span></div>
            </div>
            <div class="tagline">{tags}</div>
            <div class="card-meta">
              <span>{html.escape(p['subtitle']) or html.escape(region)}</span>
              <span>{meta_right}</span>
            </div>
            <div class="card-actions">
              <a class="btn-buy" href="{p['url']}" target="_blank" rel="noopener nofollow sponsored">查看详情并办理 →</a>
            </div>
          </div>
        </article>"""


def main():
    with open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8") as f:
        data = json.load(f)

    products = data["products"]
    updated = data["collectedAt"]

    # 标记最便宜的几款为热门
    ranked = sorted([p for p in products if p["avg"]], key=lambda x: x["avg"])
    hot_ids = {p["id"] for p in ranked[:6]}
    for p in products:
        p["hot"] = p["id"] in hot_ids

    cards = "\n".join(card_html(p) for p in products)

    # 地区聚合
    by_prov = defaultdict(list)
    for p in products:
        by_prov[p["region"] or "其他"].append(p)
    prov_rows = []
    prov_opts = []
    for prov, items in sorted(by_prov.items(), key=lambda kv: -len(kv[1])):
        sr = short_region(prov)
        avg_min = min(i["avg"] for i in items if i["avg"])
        avg_max = max(i["avg"] for i in items if i["avg"])
        speeds = sorted({i["speed"] for i in items if i["speed"]})
        isps = sorted({i["isp"] for i in items if i["isp"] != "其他"})
        speed_txt = " / ".join("%dM" % s for s in speeds) if speeds else "以页面为准"
        price_txt = ("%s 元" % num(avg_min)) if avg_min == avg_max else ("%s-%s 元" % (num(avg_min), num(avg_max)))
        prov_rows.append(
            "            <tr><td><strong>%s</strong></td><td>%d 款</td><td>%s</td><td>%s</td><td><strong>%s</strong></td></tr>"
            % (html.escape(sr), len(items), "、".join(isps) or "—", speed_txt, price_txt)
        )
        prov_opts.append('            <option value="%s">%s（%d 款）</option>' % (html.escape(prov), html.escape(sr), len(items)))

    # 结构化数据
    jsonld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "优乐林宽带优选网 在售宽带清单",
        "numberOfItems": len(products),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": {
                    "@type": "Product",
                    "name": p["title"],
                    "description": "%s；%s；%s" % (p["subtitle"], p["termText"], p["condition"]),
                    "brand": {"@type": "Brand", "name": p["isp"]},
                    "offers": {
                        "@type": "Offer",
                        "price": num(p["avg"]),
                        "priceCurrency": "CNY",
                        "availability": "https://schema.org/InStock",
                        "url": p["url"],
                    },
                },
            }
            for i, p in enumerate(products[:40])
        ],
    }

    with open(os.path.join(ROOT, "templates", "home.html"), encoding="utf-8") as f:
        tpl = f.read()

    out = (
        tpl.replace("{{CARDS}}", cards)
        .replace("{{REGIONROWS}}", "\n".join(prov_rows))
        .replace("{{REGIONOPTIONS}}", "\n".join(prov_opts))
        .replace("{{COUNT}}", str(len(products)))
        .replace("{{PROVCOUNT}}", str(len(by_prov)))
        .replace("{{MINAVG}}", num(min(p["avg"] for p in products if p["avg"])))
        .replace("{{UPDATED}}", updated)
        .replace("{{JSONLD}}", json.dumps(jsonld, ensure_ascii=False, separators=(",", ":")))
    )

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(out)

    pages = [
        ("/", "1.0", "daily"),
        ("/guide.html", "0.8", "weekly"),
        ("/process.html", "0.8", "weekly"),
        ("/about.html", "0.5", "monthly"),
    ]
    items = "".join(
        "  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n"
        "    <changefreq>%s</changefreq>\n    <priority>%s</priority>\n  </url>\n"
        % (SITE, loc, updated, freq, prio)
        for loc, prio, freq in pages
    )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + items + "</urlset>\n"
    )
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sitemap)

    print("index.html: %d cards, %d regions, sitemap %d urls" % (len(products), len(by_prov), len(pages)))


if __name__ == "__main__":
    main()
