#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""优乐林宽带优选网 文章站构建
用法：python build_articles.py
输入：content/*.md（front matter + markdown 子集）、data/products.json、data/regions.json
输出：news/*.html、news/index.html、sitemap.xml（含首页与内容页）
"""
import html
import json
import os
import re
from collections import Counter, defaultdict
from datetime import date

from pypinyin import lazy_pinyin

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://y60.cn"
TODAY = date.today().isoformat()

# ---------------------------------------------------------------- markdown

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def md_to_html(md):
    lines = md.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("### "):
            out.append("<h3>%s</h3>" % inline(s[4:]))
            i += 1
        elif s.startswith("## "):
            out.append("<h2>%s</h2>" % inline(s[3:]))
            i += 1
        elif s.startswith("#### "):
            out.append("<h4>%s</h4>" % inline(s[5:]))
            i += 1
        elif s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i].strip())
                i += 1
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in block]
            head, body = rows[0], [r for r in rows[1:] if not re.match(r"^[-: ]+$", "".join(r))]
            t = ['<div class="table-wrap"><table><thead><tr>']
            t += ["<th>%s</th>" % inline(c) for c in head]
            t.append("</tr></thead><tbody>")
            for r in body:
                t.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t))
        elif s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append("<li>%s</li>" % inline(lines[i].strip()[2:]))
                i += 1
            out.append("<ul>%s</ul>" % "".join(items))
        elif re.match(r"^\d+\. ", s):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                items.append("<li>%s</li>" % inline(re.sub(r"^\d+\. ", "", lines[i].strip())))
                i += 1
            out.append("<ol>%s</ol>" % "".join(items))
        else:
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4} |\| |- |\d+\. )", lines[i].strip()):
                buf.append(lines[i].strip())
                i += 1
            out.append("<p>%s</p>" % inline("".join(buf)))
    return "\n".join(out)


def parse_md(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    meta_raw, body = m.group(1), m.group(2)
    meta = {}
    for line in meta_raw.split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body.strip()


# ---------------------------------------------------------------- 页面外壳

NAV = """    <nav class="nav-links">
      <a href="/index.html">首页</a>
      <a href="/index.html#packages">宽带套餐</a>
      <a href="/news/index.html">宽带资讯</a>
      <a href="/guide.html">怎么选宽带</a>
      <a href="/process.html">办理流程</a>
      <a href="/about.html">关于我们</a>
      <a class="nav-cta" href="/index.html#packages">立即办理</a>
    </nav>"""

HEADER = """<header class="site-header">
  <div class="container nav">
    <a class="logo" href="/index.html"><span class="logo-mark">优</span><span>优乐林宽带优选网<small>Y60.CN</small></span></a>
    <button class="nav-toggle" aria-label="展开菜单">☰</button>
""" + NAV + """
  </div>
</header>"""

FOOTER = """<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div>
        <h4>优乐林宽带优选网</h4>
        <p>整理各地在售的单宽带与融合宽带，把折算月租、调试费、合约期和光猫归属写清楚，帮你下单前少踩坑。</p>
        <p class="small">域名：y60.cn</p>
      </div>
      <div>
        <h4>热门阅读</h4>
        <ul>
          <li><a href="/news/taocan-jiagebiao.html">宽带套餐价格表</a></li>
          <li><a href="/news/quanguo-najia-pianyi.html">全国宽带哪家便宜</a></li>
          <li><a href="/news/dan-vs-ronghe.html">单宽带和融合宽带哪个划算</a></li>
          <li><a href="/news/guangdian-kuandai.html">广电宽带怎么样</a></li>
        </ul>
      </div>
      <div>
        <h4>站点导航</h4>
        <ul>
          <li><a href="/index.html#packages">在售宽带列表</a></li>
          <li><a href="/news/index.html">宽带资讯</a></li>
          <li><a href="/process.html">办理流程</a></li>
          <li><a href="/about.html">关于我们</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© <span id="year">2026</span> 优乐林宽带优选网 · 数据更新于 2026-12-25</span>
      <span>本站仅提供套餐信息展示，宽带业务由对应运营商受理与安装</span>
    </div>
  </div>
</footer>
<button class="to-top" aria-label="回到顶部">↑</button>
<script src="/assets/main.js"></script>"""

ARTICLE_TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title_tag}</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="{keywords}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="优乐林宽带优选网">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
<link rel="stylesheet" href="/assets/extra.css">
<script type="application/ld+json">{jsonld}</script>
</head>
<body>
{header}
<main class="page">
  <div class="container prose">
    <p class="crumb"><a href="/index.html">首页</a> / <a href="/news/index.html">宽带资讯</a> / {crumb}</p>
    <h1>{title}</h1>
    <p class="meta">更新于 {updated} · 数据口径：本站 119 款在售宽带</p>
{body}
{related}
  </div>
</main>
{footer}
</body>
</html>
"""


def render_article(meta, body_md, related_html=""):
    body = md_to_html(body_md)
    slug = meta["slug"]
    url = "%s/news/%s.html" % (SITE, slug)
    title = meta["title"]
    title_tag = title if len(title) <= 26 else title[:26] + " - 优乐林宽带优选网"
    if len(title_tag) < 18:
        title_tag = title + " - 优乐林宽带优选网"
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": meta["desc"],
        "datePublished": meta.get("date", TODAY),
        "dateModified": meta.get("updated", TODAY),
        "author": {"@type": "Organization", "name": "优乐林宽带优选网"},
        "publisher": {"@type": "Organization", "name": "优乐林宽带优选网"},
        "mainEntityOfPage": url,
        "inLanguage": "zh-CN",
    }, ensure_ascii=False, separators=(",", ":"))
    return ARTICLE_TPL.format(
        title_tag=html.escape(title_tag), title=html.escape(title), desc=html.escape(meta["desc"]),
        keywords=html.escape(meta.get("kw", "")), url=url, jsonld=jsonld,
        header=HEADER, footer=FOOTER, body=body, updated=meta.get("updated", TODAY),
        crumb=html.escape(meta.get("crumb") or title.split("：")[0]), related=related_html,
    )


# ---------------------------------------------------------------- 城市页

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


CITY_SLUG_OVERRIDE = {"重庆市": "chongqing", "北京市": "beijing", "上海市": "shanghai", "天津市": "tianjin"}


def city_slug(city):
    if city in CITY_SLUG_OVERRIDE:
        return CITY_SLUG_OVERRIDE[city]
    s = "".join(lazy_pinyin(city.replace("市", "")))
    return re.sub(r"[^a-z0-9]", "", s)


def build_city_article(city, prov, items, all_by_prov):
    ps = sorted([p for p in items if p["avg"]], key=lambda x: x["avg"])
    prov_short = short_region(prov)
    city_short = city.replace("市", "")
    n = len(ps)
    lo, hi = ps[0]["avg"], ps[-1]["avg"]
    local = [p for p in ps if city_short and city_short in (p["subtitle"] or "") + (p["title"] or "")]
    isp_set = sorted({p["isp"] for p in ps if p["isp"] != "其他"})
    speeds = sorted({p["speed"] for p in ps if p["speed"]})

    rows = []
    for p in ps[:10]:
        rows.append("| %s | %s | %s | %s | %s |" % (
            p["isp"] if p["isp"] != "其他" else "融合",
            "%dM" % p["speed"] if p["speed"] else "—",
            "%s 元 %s" % (num(p["total"]), p["termText"]) if p["total"] else "%s 元/月" % num(p["monthly"]),
            "%s 元" % num(p["avg"]),
            p["subtitle"] or prov_short,
        ))
    table = "| 运营商 | 速率 | 资费 | 折算月租 | 发货范围 |\n| --- | --- | --- | --- | --- |\n" + "\n".join(rows)

    speed_min = {}
    for p in ps:
        if p["speed"] and (p["speed"] not in speed_min or p["avg"] < speed_min[p["speed"]]["avg"]):
            speed_min[p["speed"]] = p
    speed_rows = ["| 速率 | 最低折算月租 | 对应套餐 |", "| --- | --- | --- |"]
    for s in sorted(speed_min):
        q = speed_min[s]
        speed_rows.append("| %dM | %s 元 | %s |" % (s, num(q["avg"]), q["title"]))
    speed_table = "\n".join(speed_rows)

    conds = []
    for p in ps:
        c = p["condition"]
        if c and c not in conds:
            conds.append(c)
    cond_txt = "；".join(conds[:3]) if conds else "以办理页面当期说明为准"

    if local and len(local) >= n:
        local_txt = "这些套餐全部标注只发%s本地：%s。" % (
            city_short, "、".join(p["title"] for p in local[:3]))
    elif local:
        local_txt = "其中 %d 款明确标注只发%s本地：%s。" % (
            len(local), city_short, "、".join(p["title"] for p in local[:3]))
    else:
        local_txt = ("目前这些套餐按%s全省放号，%s市区地址在范围内即可下单；下单前仍建议核对套餐说明里的「只发」范围。" % (prov_short, city_short))

    title = "%s宽带办理：在售套餐、价格与下单流程" % city_short
    desc = "%s宽带办理：%s在售 %d 款宽带，折算月租 %s-%s 元，含%s；先确认地址在放号范围，再下单装机。" % (
        city_short, prov_short, n, num(lo), num(hi), "、".join(isp_set) or "运营商")

    first_title = ps[0]["title"]
    first_avg = num(ps[0]["avg"])
    isp_txt = "、".join(isp_set) if isp_set else "以页面在售为准"
    lo_txt, hi_txt = num(lo), num(hi)

    body = f"""在{city_short}办宽带，先看清两件事：本地有哪些套餐真的能发到你家、折算下来每月多少钱。本站收录{prov_short}在售宽带 {n} 款，折算月租 {lo_txt}-{hi_txt} 元，最低一档是{first_title}（{first_avg} 元/月）。

{local_txt}

## {city_short}宽带在售套餐一览

挑前 10 款按折算月租排序列出，完整清单可在[在售宽带列表](https://y60.cn/#packages)按{city_short}筛。

{table}

单价最便宜不代表首付最低：包年套餐第一笔要付全额，融合宽带按月扣，但常有首充要求。

## {city_short}宽带多少钱一个月

按速率拆开看最低价，同速率下再比运营商：

{speed_table}

如果预算卡得紧，100-300M 就能覆盖 1-2 人的日常刷剧和办公；家里三四个人同时在线，直接上 300-500M 更省心。

## {city_short}能办哪些运营商

{isp_txt}。同一城市里不同运营商的价差可能到一倍，原因在小区线路资源和本地竞争，不在品牌本身。
## 办理条件与流程

当前在售套餐的办理条件主要有：{cond_txt}。

办理顺序是：确认地址在放号范围 → 线上实名下单 → 等运营商（或合作渠道）预约装机 → 竣工后付费或首充生效 → 留存凭证按期续约。装机当场用有线测速，速率不达标当场提工单。

## 常见问题

### 在{city_short}下单后多久能装好？

资源齐备的地址一般 1-3 个工作日出装维联系，需要重新布线的会慢一些。

### 套餐写着「只发{prov_short}」，我在{city_short}能办吗？

可以，省内放号的套餐在{city_short}市区范围内通常都能下单；但如果是「只发某市」的另一地市套餐，你在{city_short}就办不了。

### 折算月租和实付总价有什么区别？

实付总价是一次性要交的钱（如 480 元包年），折算月租是总价除以月数（40 元/月）。前者看现金流，后者用来跨合约期比价。

## 下一步

- 按{city_short}筛选并查看全部套餐：[在售宽带列表](https://y60.cn/#packages)
- 不确定选多大速率：[宽带套餐怎么选](https://y60.cn/news/taocan-zenme-xuan.html)
- 想看{prov_short}整体价格分布：[宽带套餐价格表](https://y60.cn/news/taocan-jiagebiao.html)
"""
    return {
        "slug": "%s-kuandai-banli" % city_slug(city),
        "title": title,
        "desc": desc,
        "kw": "%s宽带办理" % city_short,
        "date": TODAY,
        "updated": TODAY,
        "city": city,
        "prov": prov,
    }, body


# ---------------------------------------------------------------- 主流程

def main():
    data = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))
    products = data["products"]
    by_prov = defaultdict(list)
    for p in products:
        if p["region"]:
            by_prov[p["region"]].append(p)

    os.makedirs(os.path.join(ROOT, "news"), exist_ok=True)
    pages = []  # (slug, title, group, date)

    # 1. 通用词文章
    art_dir = os.path.join(ROOT, "content")
    arts = []
    for fn in sorted(os.listdir(art_dir)):
        if not fn.endswith(".md"):
            continue
        meta, body = parse_md(os.path.join(art_dir, fn))
        arts.append((meta, body))
    arts.sort(key=lambda x: int(x[0].get("order", 99)))

    for idx, (meta, body) in enumerate(arts):
        rel = []
        for j in range(1, 4):
            other = arts[(idx + j) % len(arts)][0]
            rel.append('<li><a href="/news/%s.html">%s</a></li>' % (other["slug"], html.escape(other["title"])))
        related = ('<div class="related"><h2>继续阅读</h2><ul>%s</ul></div>' % "".join(rel)) if rel else ""
        html_doc = render_article(meta, body, related)
        open(os.path.join(ROOT, "news", meta["slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(html_doc)
        pages.append((meta["slug"], meta["title"], "guide", meta.get("kw", "")))

    # 2. 城市页
    cities = json.load(open(os.path.join(ROOT, "data", "regions.json"), encoding="utf-8"))
    city_targets = [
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
    prov_of = {c["city"]: c["province"] for c in cities}
    city_done = []
    for city in city_targets:
        prov = prov_of.get(city)
        if not prov or prov not in by_prov:
            continue
        meta, body = build_city_article(city, prov, by_prov[prov], by_prov)
        rel = ['<li><a href="/news/taocan-jiagebiao.html">宽带套餐价格表：各地包年价对照</a></li>',
               '<li><a href="/news/taocan-zenme-xuan.html">宽带套餐怎么选：四步法</a></li>',
               '<li><a href="/news/dan-vs-ronghe.html">单宽带和融合宽带哪个划算</a></li>']
        related = '<div class="related"><h2>继续阅读</h2><ul>%s</ul></div>' % "".join(rel)
        doc = render_article(meta, body, related)
        open(os.path.join(ROOT, "news", meta["slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(doc)
        pages.append((meta["slug"], meta["title"], "city:" + prov, meta["kw"]))
        city_done.append((city, prov, meta["slug"]))

    # 3. 列表页
    groups = defaultdict(list)
    for slug, title, group, kw in pages:
        groups[group].append((slug, title))
    order = ["guide"] + ["city:" + p for p in sorted({g.split(":", 1)[1] for g in groups if g.startswith("city:")},
                                                     key=lambda x: -len(by_prov[x]))]
    blocks = []
    section_title = {"guide": "选套餐、比价格、看运营商"}
    for g in order:
        if g not in groups:
            continue
        if g == "guide":
            head = section_title["guide"]
        else:
            head = "%s各地宽带办理（按城查价）" % short_region(g.split(":", 1)[1])
        items = "".join('<li><a href="/news/%s.html">%s</a></li>' % (s, html.escape(t)) for s, t in groups[g])
        blocks.append('<div class="news-block"><h2>%s</h2><ul class="news-list">%s</ul></div>' % (head, items))

    list_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>宽带资讯：资费、套餐对比与各地办理指南 - 优乐林宽带优选网</title>
<meta name="description" content="宽带资费与办理指南合集：套餐价格表、千兆与300M包年价、三大运营商比价、单宽带与融合宽带对比，以及各城市宽带办理说明。">
<link rel="canonical" href="{SITE}/news/index.html">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
<link rel="stylesheet" href="/assets/extra.css">
</head>
<body>
{HEADER}
<main class="page">
  <div class="container prose">
    <p class="crumb"><a href="/index.html">首页</a> / 宽带资讯</p>
    <h1>宽带资讯：资费、套餐对比与各地办理指南</h1>
    <p class="meta">共 {len(pages)} 篇 · 更新于 {TODAY}</p>
    <p>这里按主题整理宽带相关的实用文章：先看价格怎么算，再看你所在城市能办什么。所有数字来自本站收录的 119 款在售宽带，按月更新。</p>
    {"".join(blocks)}
    <p class="notice">※ 资费随运营商政策调整，下单前以办理页面当期说明为准。</p>
  </div>
</main>
{FOOTER}
</body>
</html>
"""
    open(os.path.join(ROOT, "news", "index.html"), "w", encoding="utf-8", newline="\n").write(list_doc)

    # 4. sitemap
    base = [("/", "1.0", "daily"), ("/guide.html", "0.8", "weekly"),
            ("/process.html", "0.8", "weekly"), ("/about.html", "0.5", "monthly"),
            ("/news/index.html", "0.9", "daily")]
    items = "".join(
        '  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n    <changefreq>%s</changefreq>\n    <priority>%s</priority>\n  </url>\n'
        % (SITE, loc, TODAY, freq, prio) for loc, prio, freq in base
    )
    art_items = "".join(
        '  <url>\n    <loc>%s/news/%s.html</loc>\n    <lastmod>%s</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n'
        % (SITE, slug, TODAY) for slug, _, _, _ in pages
    )
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + items + art_items + "</urlset>\n")

    print("articles:", len(arts), "cities:", len(city_done), "total pages:", len(pages))
    print("sitemap urls:", len(base) + len(pages))


if __name__ == "__main__":
    main()
