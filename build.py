#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""优乐林宽带优选网 静态站构建脚本
用法：python normalize.py && python build.py
"""
import json
import os
import html
import re
from collections import defaultdict
from datetime import date

import rankings
from region_logic import build_regions, short_region

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://y60.cn"
SIZE_FILE = os.path.join(ROOT, "data", "img_sizes.json")
POSTER_DIR = os.path.join(ROOT, "assets", "posters")


def load_sizes():
    if os.path.exists(SIZE_FILE):
        with open(SIZE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


IMG_SIZES = load_sizes()
POSTER_VER = "20261225"


def poster_for(p):
    """优先使用本地 WebP 海报（带数据版本参数，避免 CDN 缓存旧 404）；回退时修正双斜杠。"""
    pid = str(p["id"])
    if os.path.exists(os.path.join(POSTER_DIR, pid + ".webp")):
        return "/assets/posters/%s.webp?v=%s" % (pid, POSTER_VER)
    return re.sub(r"^(https?://[^/]+)/+", r"\1/", p["img"] or "")


def img_attrs(p):
    wh = IMG_SIZES.get(str(p["id"]))
    if wh and len(wh) == 2:
        return ' width="%d" height="%d"' % (wh[0], wh[1])
    return ' width="800" height="800"'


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


def price_offer(p):
    """Offer.price 必须与卡片大数字一致：包年/多年填实付总价，月付填月租。"""
    offer = {
        "@type": "Offer",
        "priceCurrency": "CNY",
        "availability": "https://schema.org/InStock",
        "url": p["url"],
    }
    if p.get("total") and p.get("months"):
        offer["price"] = num(p["total"])
        desc = "一次性实付总价 %s 元，%s" % (num(p["total"]), p["termText"])
        if p.get("avg"):
            desc += "；折合 %s 元/月" % num(p["avg"])
        offer["description"] = desc
    elif p.get("monthly"):
        offer["price"] = num(p["monthly"])
        desc = "按月扣费，月租 %s 元/月" % num(p["monthly"])
        if p.get("condition"):
            desc += "；" + p["condition"]
        offer["description"] = desc
    else:
        return None
    return offer


def card_html(p, idx=999):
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
    img_loading = ('loading="eager" fetchpriority="high"' if idx < 6
                   else 'loading="lazy" decoding="async"')
    tags = "".join("<span>%s</span>" % html.escape(t) for t in p["tags"][:2])
    fee = "%s 元" % num(p["debugFee"])
    hot = ''
    hotprice = '<span class="hot-inline">热门</span>' if p.get("hot") else ""
    meta_right = html.escape(p["condition"]) if p["condition"] else "详情见办理页"
    if len(meta_right) > 16:
        meta_right = meta_right[:16] + "…"
    return f"""        <article class="card" data-isp="{html.escape(p['isp'])}" data-region="{html.escape(p['region'])}" data-speed="{p['speed']}" data-type="{p['type']}" data-avg="{p['avg']}" data-total="{p['total'] or p['monthly'] or 0}" data-name="{html.escape(p['title'])}">
          <div class="card-media">
            <img src="{poster_for(p)}" alt="{html.escape(p['title'])} 套餐海报"{img_attrs(p)} {img_loading}>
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
    global POSTER_VER
    POSTER_VER = updated.replace("-", "")

    # 标记最便宜的几款为热门
    ranked = sorted([p for p in products if p["avg"]], key=lambda x: x["avg"])
    hot_ids = {p["id"] for p in ranked[:6]}
    for p in products:
        p["hot"] = p["id"] in hot_ids

    cards = "\n".join(card_html(p, i) for i, p in enumerate(products))

    # 地区聚合 + 区域页内链（按真实放号范围分组，与 build_articles.py 共用规则）
    by_prov = defaultdict(list)
    for p in products:
        by_prov[p["region"] or "其他"].append(p)
    regions, _ = build_regions()
    regions_by_prov = defaultdict(list)
    for r in regions:
        regions_by_prov[r["prov"]].append(r)
    prov_page = {prov: max(rs, key=lambda x: len(x["products"]))["slug"]
                 for prov, rs in regions_by_prov.items()}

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
        link = ('<a href="/news/%s.html"><strong>%s</strong></a>' % (prov_page[prov], html.escape(sr))
                if prov in prov_page else "<strong>%s</strong>" % html.escape(sr))
        prov_rows.append(
            "            <tr><td>%s</td><td>%d 款</td><td>%s</td><td>%s</td><td><strong>%s</strong></td></tr>"
            % (link, len(items), "、".join(isps) or "—", speed_txt, price_txt)
        )
        prov_opts.append('            <option value="%s">%s（%d 款）</option>' % (html.escape(prov), html.escape(sr), len(items)))

    # 按省市分组的区域页入口（全部 23 个正式区域页，首页直链）
    area_blocks = []
    for prov in sorted(regions_by_prov, key=lambda p: -sum(len(x["products"]) for x in regions_by_prov[p])):
        rs = sorted(regions_by_prov[prov], key=lambda x: -len(x["products"]))
        head = ("%s各地宽带办理（按实际放号范围）" % short_region(prov)) if len(rs) > 1 else ("%s宽带办理" % short_region(prov))
        def area_label(x):
            if x["kind"] == "city":
                return "%s宽带办理" % x["name"]
            return "%s（%s）宽带办理" % (short_region(x["prov"]), "、".join(
                c[:-1] if c.endswith("市") else c for c in x["cities"]))
        lis = "".join('<li><a href="/news/%s.html">%s：%d 款在售套餐</a></li>'
                      % (r["slug"], html.escape(area_label(r)), len(r["products"])) for r in rs)
        area_blocks.append('<div class="news-block"><h2>%s</h2><ul class="news-list">%s</ul></div>'
                           % (html.escape(head), lis))

    # 首页直链全部主题文章
    art_links = []
    art_dir = os.path.join(ROOT, "content")
    for fn in sorted(os.listdir(art_dir)):
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(art_dir, fn), encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---", raw, re.S)
        meta = dict((k.strip(), v.strip()) for k, v in
                    (line.split(":", 1) for line in m.group(1).split("\n") if ":" in line))
        if meta.get("slug"):
            art_links.append('<li><a href="/news/%s.html">%s</a></li>'
                             % (html.escape(meta["slug"]), html.escape(meta.get("title", meta["slug"]))))
    article_block = '<div class="news-block"><ul class="news-list">%s</ul></div>' % "".join(art_links)

    # 首页直链 3 个随数据自动更新的榜单页
    ranking_block = '<div class="news-block"><ul class="news-list">%s</ul></div>' % "".join(
        '<li><a href="/news/%s.html">%s</a></li>' % (s, html.escape(t))
        for s, t, _ in rankings.ranking_entries())


    # 结构化数据：数量与清单一致，价格与页面展示的实付金额一致（不得用折算月租冒充售价）
    elements = []
    for i, p in enumerate(products):
        offer = price_offer(p)
        bits = [x for x in (p["subtitle"], p["termText"], p["condition"]) if x]
        if offer:
            bits.append(offer["description"])
        item = {
            "@type": "Product",
            "name": p["title"],
            "description": "；".join(bits),
            "brand": {"@type": "Brand", "name": p["isp"]},
        }
        if offer:
            item["offers"] = offer
        elements.append({"@type": "ListItem", "position": i + 1, "item": item})

    jsonld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "优乐林宽带优选网 在售宽带清单",
        "numberOfItems": len(elements),
        "itemListElement": elements,
    }

    with open(os.path.join(ROOT, "templates", "home.html"), encoding="utf-8") as f:
        tpl = f.read()

    out = (
        tpl.replace("{{CARDS}}", cards)
        .replace("{{REGIONROWS}}", "\n".join(prov_rows))
        .replace("{{REGIONOPTIONS}}", "\n".join(prov_opts))
        .replace("{{AREABLOCKS}}", "\n".join(area_blocks))
        .replace("{{RANKINGBLOCK}}", ranking_block)
        .replace("{{YEAR}}", str(date.today().year))
        .replace("{{ARTICLEBLOCK}}", article_block)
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
