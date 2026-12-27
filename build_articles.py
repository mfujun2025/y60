#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""优乐林宽带优选网 文章与区域页构建
用法：python build_articles.py
输入：content/*.md、data/products.json、data/regions.json、region_logic.py
输出：news/*.html、news/index.html、news/index-N.html、sitemap.xml
"""
import html
import json
import math
import os
import re
from collections import defaultdict
from datetime import date

import rankings
from region_logic import build_regions, short_region, load_data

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
        <p class="small">域名：y60.cn · 数据更新于 2026-12-25</p>
      </div>
      <div>
        <h4>热门阅读</h4>
        <ul>
          <li><a href="/news/quanguo-najia-pianyi.html">全国宽带哪家便宜</a></li>
          <li><a href="/news/taocan-jiagebiao.html">宽带套餐价格表</a></li>
          <li><a href="/news/kuandai-duoshao-qian.html">宽带多少钱一个月</a></li>
          <li><a href="/news/sanjia-bijia.html">电信联通移动宽带比价</a></li>
          <li><a href="/news/dan-vs-ronghe.html">单宽带和融合宽带哪个划算</a></li>
          <li><a href="/news/taocan-zenme-xuan.html">宽带套餐怎么选</a></li>
        </ul>
      </div>
      <div>
        <h4>站点导航</h4>
        <ul>
          <li><a href="/index.html#packages">在售宽带列表</a></li>
          <li><a href="/news/index.html">宽带资讯与各地办理</a></li>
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
    <p class="meta">更新于 {updated} · 数据口径：本站 119 款在售宽带，按实际发货范围核对</p>
{body}
{related}
  </div>
</main>
{footer}
</body>
</html>
"""


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def extract_faq(body_html):
    """从「常见问题」区块解析 FAQPage 所需的问答对，保证结构化数据与页面可见文本一致。"""
    m = re.search(r"<h2>常见问题</h2>(.*?)(?=<h2>|$)", body_html, re.S)
    if not m:
        return []
    pairs = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", m.group(1), re.S)
    return [{"@type": "Question", "name": strip_tags(q),
             "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}}
            for q, a in pairs if strip_tags(q) and strip_tags(a)]


def render_article(meta, body_md, related_html="", crumb=None, jsonld_type="Article",
                   dataset_name=None, full_title_tag=False):
    body = md_to_html(body_md)
    # 站外分销/办理链接统一加 nofollow sponsored，与首页卡片口径一致
    body = re.sub(r'<a href="(https?://(?!y60\.cn)[^"]+)"(?!\s+target=|\s+rel=)',
                  r'<a href="\1" target="_blank" rel="noopener nofollow sponsored"', body)
    slug = meta["slug"]
    url = "%s/news/%s.html" % (SITE, slug)
    title = meta["title"]
    if full_title_tag:
        title_tag = title if len(title) <= 58 else title[:57] + "…"
    else:
        title_tag = title if len(title) <= 26 else title[:26] + " - 优乐林宽带优选网"
        if len(title_tag) < 18:
            title_tag = title + " - 优乐林宽带优选网"
    crumb_txt = crumb or meta.get("crumb") or title.split("：")[0]
    faq = extract_faq(body)
    graph = [{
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
    }, {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "宽带资讯", "item": SITE + "/news/index.html"},
            {"@type": "ListItem", "position": 3, "name": crumb_txt, "item": url},
        ],
    }]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": faq})
    if dataset_name:
        graph.append({
            "@type": "Dataset",
            "name": dataset_name,
            "description": meta["desc"],
            "datePublished": meta.get("date", TODAY),
            "dateModified": meta.get("updated", TODAY),
            "creator": {"@type": "Organization", "name": "优乐林宽带优选网"},
            "url": url,
            "inLanguage": "zh-CN",
        })
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": graph},
                        ensure_ascii=False, separators=(",", ":"))
    return ARTICLE_TPL.format(
        title_tag=html.escape(title_tag), title=html.escape(title), desc=html.escape(meta["desc"]),
        keywords=html.escape(meta.get("kw", "")), url=url, jsonld=jsonld,
        header=HEADER, footer=FOOTER, body=body, updated=meta.get("updated", TODAY),
        crumb=html.escape(crumb_txt), related=related_html,
    )


def num(v):
    if v is None:
        return "—"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return ("%.1f" % v).rstrip("0").rstrip(".")


def scope_name(r):
    return r["name"]


def build_region_article(r, all_regions):
    """按真实可办套餐生成区域页：套餐、价格、运营商、放号差异全部基于该区域实际数据。"""
    ps = r["products"]
    n = len(ps)
    name = scope_name(r)
    prov_short = short_region(r["prov"])
    cities = r["cities"]
    scope = "、".join(c[:-1] if c.endswith("市") else c for c in cities) if r["kind"] == "prov" else name
    lo, hi = ps[0]["avg"], ps[-1]["avg"]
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
    table = "| 运营商 | 速率 | 实付资费 | 折算月租 | 发货范围 |\n| --- | --- | --- | --- | --- |\n" + "\n".join(rows)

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
    isp_txt = "、".join(isp_set) if isp_set else "以页面在售为准"

    # 真实放号范围构成：全国放号 / 省级放号 / 指定城市放号
    nationwide = [p for p in ps if "发全国" in (p["subtitle"] or "")]
    prov_only = [p for p in ps if (p["subtitle"] or "").startswith("只发" + prov_short)]
    city_specific = [p for p in ps if p not in nationwide and p not in prov_only]

    # 同省各区域真实可办款数对照（独有的数据化内容）
    same_prov = [x for x in all_regions if x["prov"] == r["prov"]]
    if len(same_prov) > 1:
        cmp_txt = "；".join("%s %d 款" % (x["name"], len(x["products"])) for x in same_prov)
        diff_txt = ("同一省份内不同城市的放号范围并不一样，本站按套餐发货范围逐一核对后，%s实际可办 %d 款。"
                    "同省对照：%s。差异主要来自市区/区县线路资源和「只发某市」的限定套餐。" % (scope, n, cmp_txt))
    else:
        diff_txt = ("%s各可办城市发货范围一致，本站按套餐标注核对后共 %d 款实际可办，价格与速率可直接横向比较。" % (scope, n))

    if city_specific:
        names = "、".join(p["title"] for p in city_specific[:3])
        spec_txt = ("其中 %d 款为限定城市/区县放号，%s明确可办的有：%s。" % (
            len(city_specific), scope, names))
    else:
        spec_txt = ("本区域没有额外的市级限定套餐，可办清单以%s全省放号及全国放号套餐为主。" % prov_short)

    if r["kind"] == "prov":
        title = "%s宽带办理：%s在售套餐与价格" % (prov_short, "、".join(x[:-1] if x.endswith("市") else x for x in cities))
        if len(title) > 26:
            title = "%s宽带办理：在售套餐、价格与下单流程" % prov_short
        faq_scope_q = "在%s能办哪些宽带套餐？" % scope
        faq_scope_a = ("按发货范围核对，%s当前实际可办 %d 款，折算月租 %s-%s 元，涉及%s。"
                       % (scope, n, num(lo), num(hi), isp_txt))
    else:
        title = "%s宽带办理：在售套餐、价格与下单流程" % name
        faq_scope_q = "在%s能办哪些宽带套餐？" % name
        faq_scope_a = ("按发货范围核对，%s当前实际可办 %d 款，折算月租 %s-%s 元，涉及%s。"
                       % (name, n, num(lo), num(hi), isp_txt))

    desc = ("%s宽带办理：按实际发货范围核对，可办 %d 款，折算月租 %s-%s 元，含%s；"
            "先确认地址在放号范围，再下单装机。" % (scope, n, num(lo), num(hi), isp_txt or "运营商"))

    first_title, first_avg = ps[0]["title"], num(ps[0]["avg"])
    first_pay = ("实付 %s 元 %s，一次性付清" % (num(ps[0]["total"]), ps[0]["termText"])
                 if ps[0].get("total") else "月租 %s 元，按月扣费" % num(ps[0]["monthly"]))
    fusion_n = sum(1 for p in ps if "融合" in (p["type"] or ""))
    pay_txt = ("首付口径要看清：本区域折算最低的「%s」%s，折合 %s 元/月；%s"
               % (first_title, first_pay, first_avg,
                  ("另有 %d 款融合宽带按月扣费，常见需首充 200 元。" % fusion_n) if fusion_n
                  else "本区域在售均为一次性付清的单宽带，无月扣融合套餐。"))
    speed_list = " / ".join("%dM" % s for s in speeds) if speeds else "以办理页为准"
    low_s = speed_min[min(speed_min)]["speed"] if speed_min else None
    high_s = speed_min[max(speed_min)]["speed"] if speed_min else None
    low_price = num(speed_min[min(speed_min)]["avg"]) if speed_min else "—"
    high_price = num(speed_min[max(speed_min)]["avg"]) if speed_min else "—"
    speed_advice = ("本区域可选速率为 %s：入门 %dM 最低 %s 元/月，适合 1-2 人刷剧办公；"
                    "最高 %dM 最低 %s 元/月，适合多设备、4K 视频或大文件下载。"
                    % (speed_list, low_s, low_price, high_s, high_price)) if speed_min else "速率以办理页标注为准。"
    free_fee = sum(1 for p in ps if not p["debugFee"])
    paid_fees = sorted({p["debugFee"] for p in ps if p["debugFee"]})
    fee_txt = ("调试费方面，%d 款标注免调测费%s。"
               % (free_fee, ("，其余收 %s 元" % "、".join(num(f) for f in paid_fees)) if paid_fees else ""))
    price_link = ("- 只关心价格和各速率最低价：[%s宽带多少钱](https://y60.cn/news/%s.html)\n"
                  % (name, price_slug(r))) if n >= PRICE_MIN_PRODUCTS else ""
    body = f"""在{scope}办宽带，先看清两件事：这个地址实际能发哪些套餐、折算下来每月多少钱。本站按套餐标注的发货范围逐条核对，{scope}当前可办 {n} 款，折算月租 {num(lo)}-{num(hi)} 元；最低一档是{first_title}（{first_avg} 元/月，{first_pay}）。

{diff_txt}

{spec_txt}

## {scope}宽带在售套餐一览

按折算月租从低到高列出前 10 款，「发货范围」为套餐原始标注；完整清单可在[在售宽带列表](https://y60.cn/#packages)按地区筛。

{table}

{pay_txt}

## {scope}宽带多少钱一个月

按速率拆开看最低价，同速率下再比运营商：

{speed_table}

{speed_advice}

## {scope}能办哪些运营商与专属套餐

{isp_txt}。其中全国放号 {len(nationwide)} 款、{prov_short}全省放号 {len(prov_only)} 款、限定城市/区县放号 {len(city_specific)} 款。同一城市里不同运营商的价差可能到一倍，原因在小区线路资源和本地竞争，不在品牌本身。{fee_txt}

## 办理条件与流程

当前可办套餐的办理条件主要有：{cond_txt}。

办理顺序是：确认地址在放号范围 → 线上实名下单 → 等运营商（或合作渠道）预约装机 → 竣工后付费或首充生效 → 留存凭证按期续约。装机当场用有线测速，速率不达标当场提工单。

## 常见问题

### {faq_scope_q}

{faq_scope_a}

### {scope}和省内其他城市能办的套餐一样吗？

{diff_txt}

### 「{first_title}」的实付和折算月租怎么算？

{first_title} 是{scope}当前折算最低的一档：{first_pay}，折合 {first_avg} 元/月。实付总价看装机时要一次掏多少钱，折算月租用来跨不同合约期比价，两者不能混着比。

## 下一步

{price_link}- 按{scope}筛选并查看全部套餐：[在售宽带列表](https://y60.cn/#packages)
- 不确定选多大速率：[宽带套餐怎么选](https://y60.cn/news/taocan-zenme-xuan.html)
- 想看{prov_short}及周边价格分布：[宽带套餐价格表](https://y60.cn/news/taocan-jiagebiao.html)
"""
    return {
        "slug": r["slug"],
        "title": title,
        "desc": desc,
        "kw": "%s宽带办理" % (name if r["kind"] == "city" else prov_short),
        "date": TODAY,
        "updated": TODAY,
        "city": cities[0],
        "prov": r["prov"],
    }, body, crumb_for(r)


def crumb_for(r):
    return "%s宽带办理" % (r["name"] if r["kind"] == "city" else short_region(r["prov"]))


# ---------------------------------------------------------------- 价格页（XX宽带多少钱）

PRICE_MIN_PRODUCTS = 6  # 可办款数不足的区域不生成价格页，避免页面过薄


def quantile(vals, q):
    vals = sorted(vals)
    if not vals:
        return None
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(vals) - 1)
    return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)


def price_slug(r):
    return r["slug"].replace("-kuandai-banli", "-kuandai-duoshao")


def build_region_price_article(r, national):
    """「XX宽带多少钱」价格页：只讲价格结构与各速率报价，与「办理」页分工不重复。"""
    ps = r["products"]
    n = len(ps)
    name = scope_name(r)
    prov_short = short_region(r["prov"])
    avgs = [p["avg"] for p in ps if p["avg"]]
    lo, hi = avgs[0], avgs[-1]
    med = quantile(avgs, 0.5)
    q1, q3 = quantile(avgs, 0.25), quantile(avgs, 0.75)

    nat = sorted([p["avg"] for p in national if p["avg"]])
    nat_med = quantile(nat, 0.5)
    diff = med - nat_med
    if abs(diff) < 3:
        cmp_txt = "和全国中位数 %s 元基本持平" % num(nat_med)
    elif diff < 0:
        cmp_txt = "比全国中位数 %s 元低 %s 元" % (num(nat_med), num(abs(diff)))
    else:
        cmp_txt = "比全国中位数 %s 元高 %s 元" % (num(nat_med), num(diff))

    speed_all = defaultdict(list)
    speed_min = {}
    for p in ps:
        if p["speed"]:
            speed_all[p["speed"]].append(p)
            if p["speed"] not in speed_min or p["avg"] < speed_min[p["speed"]]["avg"]:
                speed_min[p["speed"]] = p

    srows = ["| 速率 | 最低折算月租 | 最低一次性支出 | 对应套餐 |", "| --- | --- | --- | --- |"]
    for s in sorted(speed_min):
        q = speed_min[s]
        pay = ("%s 元 %s" % (num(q["total"]), q["termText"])) if q["total"] else ("%s 元/月" % num(q["monthly"]))
        srows.append("| %dM | %s 元 | %s | %s |" % (s, num(q["avg"]), pay, q["title"]))
    speed_table = "\n".join(srows)

    rrows = ["| 速率 | 可办款数 | 折算月租区间 |", "| --- | --- | --- |"]
    for s in sorted(speed_all):
        g = speed_all[s]
        rrows.append("| %dM | %d 款 | %s-%s 元 |" % (
            s, len(g), num(min(x["avg"] for x in g)), num(max(x["avg"] for x in g))))
    range_table = "\n".join(rrows)

    by_isp = defaultdict(list)
    for p in ps:
        by_isp["融合套餐" if p["isp"] == "其他" else p["isp"] + "宽带"].append(p)
    irows = ["| 类型 | 可办款数 | 最低 | 最高 |", "| --- | --- | --- | --- |"]
    for k in sorted(by_isp, key=lambda x: min(p["avg"] for p in by_isp[x])):
        g = by_isp[k]
        irows.append("| %s | %d 款 | %s 元 | %s 元 |" % (
            k, len(g), num(min(x["avg"] for x in g)), num(max(x["avg"] for x in g))))
    isp_table = "\n".join(irows)
    cheap_isp = min(by_isp, key=lambda x: min(p["avg"] for p in by_isp[x]))
    cheap_lo = num(min(p["avg"] for p in by_isp[cheap_isp]))
    if len(by_isp) >= 2:
        isp_note = ("当前最低价出在%s，%s 元/月起。同一区域不同运营商的价差主要来自小区线路资源，多问一家不吃亏。"
                    % (cheap_isp, cheap_lo))
    else:
        isp_note = ("当前可办套餐全部来自%s，%s 元/月起；可选运营商单一，价格弹性小，遇到限时包年活动可以直接下手。"
                    % (cheap_isp, cheap_lo))
    if "融合套餐" in by_isp:
        isp_note += "融合套餐月租看着高，但把手机流量和通话折算进去，往往比「单宽带 + 单独手机套餐」便宜。"

    by_term = defaultdict(list)
    for p in ps:
        if p["total"]:
            by_term[p["termText"] or "月付"].append(p)
    trows = ["| 合约期 | 可办款数 | 一次性最低 | 一次性最高 |", "| --- | --- | --- | --- |"]
    for k in sorted(by_term, key=lambda x: min(p["total"] for p in by_term[x])):
        g = by_term[k]
        trows.append("| %s | %d 款 | %s 元 | %s 元 |" % (
            k, len(g), num(min(x["total"] for x in g)), num(max(x["total"] for x in g))))
    term_table = "\n".join(trows) if by_term else "本区域在售均按月扣费，无一次性付清的包年档。"

    first = ps[0]
    first_isp = "融合套餐" if first["isp"] == "其他" else first["isp"]
    first_speed = ("%dM" % first["speed"]) if first["speed"] else "小带宽"
    first_pay = ("一次性付 %s 元，%s" % (num(first["total"]), first["termText"])) if first["total"] else ("按 %s 元/月计费" % num(first["monthly"]))

    def band_desc(lo_v, hi_v, label):
        g = [p for p in ps if lo_v <= p["avg"] <= hi_v]
        if not g:
            return ""
        isps = sorted({("融合套餐" if p["isp"] == "其他" else p["isp"]) for p in g})
        sps = sorted({p["speed"] for p in g if p["speed"]})
        if not sps:
            sp_txt = ""
        elif len(sps) == 1:
            sp_txt = "，速率 %dM" % sps[0]
        else:
            sp_txt = "，速率 %d-%dM" % (sps[0], sps[-1])
        return "- **%s（%s-%s 元/月）**：可办 %d 款，%s%s。" % (
            label, num(lo_v), num(hi_v), len(g), "、".join(isps), sp_txt)

    bands = "\n".join(x for x in (
        band_desc(lo, q1, "便宜档"),
        band_desc(q1, q3, "主流档"),
        band_desc(q3, hi, "高配档"),
    ) if x)

    title = "%s宽带多少钱一个月：%d 款可办套餐报价" % (name, n)
    desc = ("%s宽带多少钱？按发货范围核对可办 %d 款，折算月租 %s-%s 元，中位数 %s 元。"
            "含各速率最低价、运营商报价与按合约期的一次性支出。" % (name, n, num(lo), num(hi), num(med)))

    p300 = speed_min.get(300)
    if p300 is None:
        s300_txt = "暂无 300M 档可办"
    else:
        pay300 = ("%s 元 %s" % (num(p300["total"]), p300["termText"])) if p300["total"] else ("%s 元/月" % num(p300["monthly"]))
        s300_txt = ":%s（%s，折合 %s 元/月）" % (pay300, p300["title"], num(p300["avg"]))
    y1 = [p for p in ps if p["speed"] == 300 and p["total"] and "1 年" in (p["termText"] or "")]
    s300y1 = ""
    if y1:
        c1 = min(y1, key=lambda x: x["total"])
        s300y1 = "；只算包 1 年的，最低一次付 %s 元（%s）" % (num(c1["total"]), c1["title"])

    body = f"""直接给结论：{name}宽带折算月租在 {num(lo)}-{num(hi)} 元/月之间，中位数 {num(med)} 元/月，{cmp_txt}。可办套餐里最便宜的一档是{first["title"]}，{first_pay}，折下来 {num(first["avg"])} 元/月。

「多少钱一个月」有两种算法：包年套餐一次性付全额、再除以 12；融合套餐按月扣费。两种口径混着看，容易把便宜的算成贵的。

## {name}宽带价格分三档

{bands}

同省内不同城市的放号范围不完全一样，价格相同、能否装机不同：套餐写「只发某市」的，跨市就办不了。

## 按速率看：{name}各速率最低多少钱

{speed_table}

同一速率下不同套餐能差出一倍，原因在合约期长短和小区线路资源，不在品牌本身。下单前把自己小区能装的先查一遍，比只看某一款的标价更有用。

## {name}各速率的价格区间

{range_table}

区间宽说明该速率下有高价和低价同时在售，可以挑；区间窄说明该速率只有一两款，选择少。

## {name}各运营商报价

{isp_table}

{isp_note}

## 按合约期看一次要付多少

{term_table}

合约期越长单价越低，但第一笔支出越大。手里现金不宽裕时，包 1 年 + 到期再续更稳；确定长期住、又能一次拿出几千元，包 3 年的折算月租通常最低。

## 三个容易多花钱的地方

1. **首年价不等于续费价**：页面标的多是首年优惠价，第二年按标准资费续，续费前记得重新比一次价。
2. **调试费只有两档**：本站收录的套餐里，调试费要么 0 元、要么 100 元，遇到收 200 元以上的要问清依据。
3. **包多年要算总支出**：包 3 年看着便宜，但提前搬家、换运营商时剩余期限通常不退。

## 常见问题

### {name}宽带最便宜多少钱一个月？

目前最低 {num(lo)} 元/月：{first["title"]}，{first_pay}。属于{first_isp}的 {first_speed} 档，下单前先确认小区有对应线路。

### {name}300M 宽带一年多少钱？

按{prov_short}可办数据，300M 折算下来最低的是{s300_txt}{s300y1}。包 1 年的首笔支出更小，包 2-3 年的单价更低，看你更在意现金流还是总支出。

### {name}宽带要不要选融合套餐？

每月手机流量用不到 20G、通话少于 100 分钟，选单宽带更省；反之融合套餐把两项合并，长期更划算。

## 下一步

- 看{name}能办哪些套餐、怎么下单：[{name}宽带办理](https://y60.cn/news/{r["slug"]}.html)
- 全国各城市横向比价：[全国宽带哪家便宜](https://y60.cn/news/quanguo-najia-pianyi.html)
- 单宽带和融合怎么算账：[单宽带和融合宽带哪个划算](https://y60.cn/news/dan-vs-ronghe.html)
"""
    return {
        "slug": price_slug(r),
        "title": title,
        "desc": desc,
        "kw": "%s宽带多少钱" % name,
        "date": TODAY,
        "updated": TODAY,
        "city": r["cities"][0],
        "prov": r["prov"],
    }, body, "%s宽带多少钱" % name


# ---------------------------------------------------------------- 相关阅读分发

TOPICS = {
    "300m-yinian": {"价格", "速率"},
    "changcheng-kuandai": {"运营商", "避坑"},
    "dan-vs-ronghe": {"类型", "价格"},
    "guangdian-kuandai": {"运营商", "价格"},
    "kuandai-banli": {"流程", "选购"},
    "kuandai-duoshao-qian": {"价格", "地区"},
    "qianzhao-baonian": {"速率", "价格"},
    "quanguo-najia-pianyi": {"价格", "地区"},
    "sanjia-bijia": {"运营商", "价格"},
    "taocan-jiagebiao": {"价格", "地区"},
    "taocan-zenme-xuan": {"选购", "流程"},
    "yuefei-yiban-duoshao": {"价格", "地区"},
    "qiye-kuandai-banli": {"流程", "企业"},
    "qiye-kuandai-duoshao": {"价格", "企业"},
    "guding-ip-kuandai": {"企业", "价格"},
    "gongwang-ip-shenqing": {"企业", "流程"},
    "kuandai-vs-zhuanxian": {"企业", "类型"},
    "qiye-zhuanxian-duoshao": {"企业", "价格"},
    "shangpu-kuandai-anzhuang": {"企业", "流程", "选购"},
    "jiankong-huichuan": {"企业", "类型", "选购"},
    "jiudian-kuandai-jieru": {"企业", "流程", "选购"},
}

PROV_HINT = {
    "changcheng-kuandai": ["北京", "上海", "广东", "重庆"],
    "guangdian-kuandai": ["重庆", "四川", "湖南"],
    "qianzhao-baonian": ["重庆", "北京", "湖南", "广西"],
    "300m-yinian": ["重庆", "湖南", "北京", "海南"],
}


def recent_updates_block(arts):
    """从每日轮询日志生成「最近更新」置顶区块，按日期列出当天发布的 3 个长尾词。"""
    log_path = os.path.join(ROOT, "data", "rotation_log.json")
    if not os.path.exists(log_path):
        return ""
    try:
        log = json.load(open(log_path, encoding="utf-8"))
    except Exception:
        return ""
    by_date = {}
    for rec in log:
        if isinstance(rec, dict) and rec.get("date") and rec.get("items"):
            by_date[rec["date"]] = rec
    days = [by_date[d] for d in sorted(by_date, reverse=True)[:7]]
    if not days:
        return ""
    titles = {m["slug"]: m["title"] for m, _ in arts}
    out = ['<div class="update-log"><h2>最近更新</h2>']
    for i, rec in enumerate(days):
        lis = []
        for it in rec["items"]:
            slug, kw = it.get("slug", ""), it.get("kw", "")
            if not slug or not os.path.exists(os.path.join(ROOT, "news", slug + ".html")):
                continue
            label = html.escape(re.sub(r"^XX", "", kw) or titles.get(slug, slug))
            tip = html.escape(titles.get(slug, ""))
            lis.append('<li><a href="/news/%s.html" title="%s">%s</a></li>' % (slug, tip, label))
        if not lis:
            continue
        badge = '<span class="update-today">今日</span>' if i == 0 and rec["date"] == TODAY else ''
        out.append('<div class="update-day"><div class="update-date">%s%s</div><ul>%s</ul></div>'
                   % (rec["date"], badge, "".join(lis)))
    out.append("</div>")
    return "\n".join(out)


def paginate_blocks(blocks, per_page=16, max_items=24):
    """按整组均衡分配到若干页，保持分组顺序且不把一组拆散。"""
    counts = [b[1] for b in blocks]
    total = sum(counts)
    n_pages = max(1, math.ceil(total / per_page))
    if n_pages == 1:
        return [blocks]
    target = total / n_pages
    n = len(blocks)
    inf = float("inf")
    dp = [[inf] * (n_pages + 1) for _ in range(n + 1)]
    par = [[-1] * (n_pages + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for p in range(1, n_pages + 1):
        for j in range(1, n + 1):
            s = 0
            for i in range(j, 0, -1):
                s += counts[i - 1]
                if s > max_items:
                    break
                if dp[i - 1][p - 1] < inf:
                    cost = dp[i - 1][p - 1] + (s - target) ** 2
                    if cost < dp[j][p]:
                        dp[j][p] = cost
                        par[j][p] = i - 1
    if dp[n][n_pages] == inf:
        return [blocks]
    out = []
    j, p = n, n_pages
    while p > 0:
        i = par[j][p]
        out.append(blocks[i:j])
        j, p = i, p - 1
    return list(reversed(out))


def list_url(page):
    return "/news/index.html" if page == 1 else "/news/index-%d.html" % page


def pagination_nav(page, n_pages):
    if n_pages <= 1:
        return ""
    parts = ['<nav class="pagination" aria-label="资讯列表分页">']
    if page > 1:
        parts.append('<a class="pg-step" href="%s" rel="prev">上一页</a>' % list_url(page - 1))
    else:
        parts.append('<span class="pg-step disabled">上一页</span>')
    for p in range(1, n_pages + 1):
        if p == page:
            parts.append('<span class="pg-num current" aria-current="page">%d</span>' % p)
        else:
            parts.append('<a class="pg-num" href="%s">%d</a>' % (list_url(p), p))
    if page < n_pages:
        parts.append('<a class="pg-step" href="%s" rel="next">下一页</a>' % list_url(page + 1))
    else:
        parts.append('<span class="pg-step disabled">下一页</span>')
    parts.append("</nav>")
    return "\n".join(parts)


def ranking_box(ranking_pages, slugs):
    by_slug = {m["slug"]: m["title"] for m, _, _ in ranking_pages}
    lis = "".join('<li><a href="/news/%s.html">%s</a></li>' % (s, html.escape(by_slug[s]))
                  for s in slugs if s in by_slug)
    return '<div class="related"><h2>%s 数据榜单（自动更新）</h2><ul>%s</ul></div>' % (
        rankings.YEAR, lis)


def art_related(slug, arts, regions, inbound, ranking_pages):
    """按主题标签相关度推荐主题文章，并附 2 个有真实数据支撑的区域页。"""
    tags = TOPICS.get(slug, set())
    scored = []
    for meta, _ in arts:
        s = meta["slug"]
        if s == slug:
            continue
        score = len(tags & TOPICS.get(s, set())) * 10
        # 同主题词命中加权，避免总推荐同一批文章
        kw = set(re.findall(r"[\u4e00-\u9fa5]{2,3}", meta.get("title", "")))
        my_kw = set(re.findall(r"[\u4e00-\u9fa5]{2,3}", next(m["title"] for m, _ in arts if m["slug"] == slug)))
        score += len(kw & my_kw)
        # 优先推荐入链偏少的文章，均衡全站内链
        score -= min(inbound.get(s, 0), 8) * 0.6
        scored.append((score, s, meta["title"]))
    scored.sort(reverse=True)
    picked = [(s, t) for _, s, t in scored[:3]]
    for s, _ in picked:
        inbound[s] = inbound.get(s, 0) + 1

    # 区域页推荐：按文章涉及地区优先，否则取套餐数最多的代表区域
    hints = PROV_HINT.get(slug, [])
    cand = [r for r in regions if r["prov"] in hints or r["name"] in hints]
    if len(cand) < 2:
        cand += sorted(regions, key=lambda x: -len(x["products"]))
    seen, area = set(), []
    for r in cand:
        if r["slug"] in seen:
            continue
        seen.add(r["slug"])
        area.append(r)
        if len(area) == 2:
            break
    area_li = "".join(
        '<li><a href="/news/%s.html">%s宽带办理：%d 款在售套餐</a></li>'
        % (r["slug"], r["name"], len(r["products"])) for r in area)
    art_li = "".join('<li><a href="/news/%s.html">%s</a></li>' % (s, html.escape(t)) for s, t in picked)
    rank_slugs = ["2026-kuandai-fensulv-zuijia", "2026-kuandai-zuijia-top10"] if "速率" in TOPICS.get(slug, set()) \
        else ["2026-kuandai-zuijia-top10", "2026-kuandai-fenshengshi-zuijia"]
    return ('<div class="related"><h2>继续阅读</h2><ul>%s</ul></div>'
            '<div class="related"><h2>按地区查在售套餐</h2><ul>%s</ul></div>%s'
            % (art_li, area_li, ranking_box(ranking_pages, rank_slugs)))


def region_related(r, arts, regions, area_inbound, ranking_pages):
    """区域页：优先同省相邻区域，不足时用全站低入链区域补齐，再推荐主题文章。"""
    same = [x for x in regions if x["prov"] == r["prov"] and x["slug"] != r["slug"]]
    picked = same[:2]
    if len(picked) < 2:
        chosen = {x["slug"] for x in picked} | {r["slug"]}
        extra = [x for x in regions if x["slug"] not in chosen]
        extra.sort(key=lambda x: (area_inbound.get(x["slug"], 0), -len(x["products"])))
        picked += extra[:2 - len(picked)]
    for x in picked:
        area_inbound[x["slug"]] = area_inbound.get(x["slug"], 0) + 1
    area_li = "".join(
        '<li><a href="/news/%s.html">%s宽带办理：%d 款在售套餐</a></li>'
        % (x["slug"], x["name"], len(x["products"])) for x in picked)

    names = {s: m["title"] for m, _ in arts for s in [m["slug"]]}
    if len(r["products"]) >= 10:
        topics = ["quanguo-najia-pianyi", "taocan-jiagebiao", "sanjia-bijia"]
    elif any("融合" in (p["type"] or "") for p in r["products"]):
        topics = ["dan-vs-ronghe", "kuandai-duoshao-qian", "taocan-zenme-xuan"]
    else:
        topics = ["kuandai-duoshao-qian", "taocan-zenme-xuan", "kuandai-banli"]
    art_li = "".join('<li><a href="/news/%s.html">%s</a></li>' % (s, html.escape(names[s]))
                     for s in topics if s in names)
    return ('<div class="related"><h2>周边地区宽带办理</h2><ul>%s</ul></div>'
            '<div class="related"><h2>继续阅读</h2><ul>%s</ul></div>%s'
            % (area_li, art_li, ranking_box(ranking_pages,
               ["2026-kuandai-zuijia-top10", "2026-kuandai-fenshengshi-zuijia"])))


REDIRECT_TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{city}宽带办理 - 已合并至{prov}宽带办理</title>
<meta name="description" content="{city}与省内其他城市可办套餐一致，宽带办理说明已合并至{prov}宽带办理页面。">
<link rel="canonical" href="{SITE}/news/{to_slug}.html">
<meta http-equiv="refresh" content="0;url=/news/{to_slug}.html">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
</head>
<body>
<p>{city}与省内其他城市在售套餐及放号范围相同，内容已合并至 <a href="/news/{to_slug}.html">{prov}宽带办理：在售套餐、价格与下单流程</a>。</p>
</body>
</html>
"""


def main():
    regions, redirects = build_regions()
    ranking_pages = rankings.build_rankings()
    os.makedirs(os.path.join(ROOT, "news"), exist_ok=True)
    pages = []  # (slug, title, group, kw)

    # 1. 通用词文章
    art_dir = os.path.join(ROOT, "content")
    arts = []
    for fn in sorted(os.listdir(art_dir)):
        if not fn.endswith(".md"):
            continue
        meta, body = parse_md(os.path.join(art_dir, fn))
        arts.append((meta, body))
    arts.sort(key=lambda x: int(x[0].get("order", 99)))

    # 预估每篇主题文章的基础入链（页脚 6 篇），用于相关度分发时做均衡
    inbound = defaultdict(int)
    for s in ("quanguo-najia-pianyi", "taocan-jiagebiao", "kuandai-duoshao-qian",
              "sanjia-bijia", "dan-vs-ronghe", "taocan-zenme-xuan"):
        inbound[s] += 1

    for meta, body in arts:
        related = art_related(meta["slug"], arts, regions, inbound, ranking_pages)
        html_doc = render_article(meta, body, related)
        open(os.path.join(ROOT, "news", meta["slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(html_doc)
        pages.append((meta["slug"], meta["title"], "guide", meta.get("kw", "")))

    # 2. 区域页（按真实可办套餐，合并无差异城市）
    area_inbound = defaultdict(int)
    for r in regions:
        meta, body, crumb = build_region_article(r, regions)
        related = region_related(r, arts, regions, area_inbound, ranking_pages)
        doc = render_article(meta, body, related, crumb=crumb)
        open(os.path.join(ROOT, "news", meta["slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(doc)
        pages.append((meta["slug"], meta["title"], "city:" + r["prov"], meta["kw"]))

    # 2a. 价格页（XX宽带多少钱）：只对可办款数足够的区域生成，与办理页分工
    national = load_data()[0]
    price_slugs = set()
    for r in regions:
        if len(r["products"]) < PRICE_MIN_PRODUCTS:
            continue
        meta, body, crumb = build_region_price_article(r, national)
        name = scope_name(r)
        rel = ['<li><a href="/news/%s.html">%s宽带办理：可办套餐与下单流程</a></li>' % (r["slug"], name),
               '<li><a href="/news/quanguo-najia-pianyi.html">全国宽带哪家便宜</a></li>',
               '<li><a href="/news/taocan-jiagebiao.html">宽带套餐价格表</a></li>']
        related = '<div class="related"><h2>继续阅读</h2><ul>%s</ul></div>' % "".join(rel)
        doc = render_article(meta, body, related, crumb=crumb)
        open(os.path.join(ROOT, "news", meta["slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(doc)
        pages.append((meta["slug"], meta["title"], "city:" + r["prov"], meta["kw"]))
        price_slugs.add(meta["slug"])

    # 清理已不再生成的价格页，避免孤儿文件（排除同名后缀的主题文章）
    art_slugs = {m["slug"] for m, _ in arts}
    for fn in os.listdir(os.path.join(ROOT, "news")):
        if fn.endswith("-kuandai-duoshao.html") and fn[:-5] not in price_slugs and fn[:-5] not in art_slugs:
            os.remove(os.path.join(ROOT, "news", fn))

    # 2b. 数据榜单页（随 data/products.json 自动更新，带 Dataset schema）
    for meta, body_md, dataset_name in ranking_pages:
        rk_related = ['<li><a href="/news/%s.html">%s</a></li>'
                      % (m["slug"], html.escape(m["title"]))
                      for m, _, _ in ranking_pages if m["slug"] != meta["slug"]]
        related = '<div class="related"><h2>更多 %s 数据榜单</h2><ul>%s</ul></div>' % (
            rankings.YEAR, "".join(rk_related))
        doc = render_article(meta, body_md, related, crumb=meta["crumb"],
                             dataset_name=dataset_name, full_title_tag=True)
        open(os.path.join(ROOT, "news", meta["slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(doc)
        pages.append((meta["slug"], meta["title"], "ranking", meta["kw"]))

    # 3. 旧城市 URL 的静态跳转页（不进 sitemap，避免死链与重复收录）
    for red in redirects:
        doc = REDIRECT_TPL.format(
            city=red["city"][:-1] if red["city"].endswith("市") else red["city"],
            prov=short_region(red["prov"]),
            to_slug=red["to_slug"], SITE=SITE,
        )
        open(os.path.join(ROOT, "news", red["from_slug"] + ".html"), "w", encoding="utf-8", newline="\n").write(doc)

    # 4. 列表页
    groups = defaultdict(list)
    for slug, title, group, kw in pages:
        groups[group].append((slug, title))
    prov_order = sorted({g.split(":", 1)[1] for g in groups if g.startswith("city:")},
                        key=lambda x: -sum(len(r["products"]) for r in regions if r["prov"] == x))
    order = ["ranking", "guide"] + ["city:" + p for p in prov_order]
    blocks = []
    section_title = {"ranking": "%s 数据榜单（按在售清单自动更新）" % rankings.YEAR,
                     "guide": "选套餐、比价格、看运营商"}
    for g in order:
        if g not in groups:
            continue
        if g in section_title:
            head = section_title[g]
        else:
            head = "%s宽带办理（按实际放号范围核对）" % short_region(g.split(":", 1)[1])
        items = "".join('<li><a href="/news/%s.html">%s</a></li>' % (s, html.escape(t)) for s, t in groups[g])
        blocks.append(('<div class="news-block"><h2>%s</h2><ul class="news-list">%s</ul></div>' % (head, items),
                       len(groups[g])))

    paged = paginate_blocks(blocks, per_page=16)
    n_pages = len(paged)
    for page, page_blocks in enumerate(paged, 1):
        url = list_url(page)
        page_title = ("宽带资讯：资费、套餐对比与各地办理指南 - 优乐林宽带优选网"
                      if page == 1 else
                      "宽带资讯（第%d页）：资费与各地办理指南 - 优乐林宽带优选网" % page)
        page_desc = ("宽带资费与办理指南合集：套餐价格表、千兆与300M包年价、三大运营商比价、单宽带与融合宽带对比，以及各省市按实际放号范围核对的办理说明。"
                     if page == 1 else
                     "宽带资讯列表第%d页：按主题与省市分组整理的资费对比、套餐选择与各地按实际放号范围核对的宽带办理指南，共 %d 篇。" % (page, len(pages)))
        intro = ("这里按主题整理宽带相关的实用文章：先看价格怎么算，再看你所在城市实际能办什么。各地办理页均按套餐发货范围逐一核对，同一放号范围的城市已合并，避免看到「套城市名」的重复内容。所有数字来自本站收录的 119 款在售宽带，按月更新。"
                 if page == 1 else
                 '本页继续展示宽带资讯列表（第 %d / %d 页），按省市分组列出办理页与价格页，均按套餐实际放号范围核对。可返回<a href="%s">第一页</a>查看最新更新与主题指南。'
                 % (page, n_pages, list_url(1)))
        list_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<meta name="description" content="{page_desc}">
<link rel="canonical" href="{SITE}{url}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
<link rel="stylesheet" href="/assets/extra.css">
</head>
<body>
{HEADER}
<main class="page">
  <div class="container prose">
    <p class="crumb"><a href="/index.html">首页</a> / <a href="/news/index.html">宽带资讯</a>{"" if page == 1 else " / 第%d页" % page}</p>
    <h1>宽带资讯：资费、套餐对比与各地办理指南</h1>
    <p class="meta">共 {len(pages)} 篇 · 第 {page} / {n_pages} 页 · 更新于 {TODAY}</p>
    <p>{intro}</p>
    {recent_updates_block(arts) if page == 1 else ""}
    {"".join(b for b, _ in page_blocks)}
    {pagination_nav(page, n_pages)}
    <p class="notice">※ 资费随运营商政策调整，下单前以办理页面当期说明为准。</p>
  </div>
</main>
{FOOTER}
</body>
</html>
"""
        open(os.path.join(ROOT, "news", os.path.basename(url)), "w", encoding="utf-8", newline="\n").write(list_doc)

    # 清理分页减少后遗留的旧分页文件
    for fn in os.listdir(os.path.join(ROOT, "news")):
        if re.fullmatch(r"index-\d+\.html", fn) and fn not in {"index-%d.html" % p for p in range(2, n_pages + 1)}:
            os.remove(os.path.join(ROOT, "news", fn))

    # 5. sitemap（只收录正式页面，不含跳转页）
    base = [("/", "1.0", "daily"), ("/guide.html", "0.8", "weekly"),
            ("/process.html", "0.8", "weekly"), ("/about.html", "0.5", "monthly"),
            ("/news/index.html", "0.9", "daily")]
    base += [("/news/index-%d.html" % p, "0.8", "daily") for p in range(2, n_pages + 1)]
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

    print("articles:", len(arts), "regions:", len(regions), "redirects:", len(redirects),
          "sitemap urls:", len(base) + len(pages))
    print("article inbound:", dict(sorted(inbound.items(), key=lambda x: x[1])))


if __name__ == "__main__":
    main()
