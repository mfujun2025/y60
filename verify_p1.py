# -*- coding: utf-8 -*-
"""P1 验收：区域页相似度、内链分布、结构化数据覆盖、URL 规范。"""
import glob
import json
import os
import re
import statistics
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from html.parser import HTMLParser

import rankings
from region_logic import build_regions

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
SITE = "https://y60.cn"

regions, redirects = build_regions()
reg_slugs = {r["slug"] for r in regions}
art_slugs = {os.path.basename(f)[:-3] for f in glob.glob("content/*.md")}
red_slugs = {r["from_slug"] for r in redirects}
rank_slugs = {m["slug"] for m, _, _ in rankings.build_rankings()}
price_slugs = {os.path.basename(f)[:-5] for f in glob.glob("news/*-kuandai-duoshao.html")}
formal = reg_slugs | art_slugs | rank_slugs | price_slugs

# 1) 区域页正文相似度（去掉表格数字和地区名后按文本 token 比较，同时给出去地区名版本）
def clean_text(path):
    s = open(path, encoding="utf-8").read()
    s = s.split('<div class="container prose">', 1)[-1].split('</main>', 1)[0]
    s = re.sub(r"<script.*?</script>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&[a-z]+;", " ", s)
    # 去掉数字和标点，只留中文词元（2-gram）
    txt = "".join(re.findall(r"[\u4e00-\u9fa5]+", s))
    return set(txt[i:i + 2] for i in range(len(txt) - 1))

texts = {r["slug"]: clean_text("news/%s.html" % r["slug"]) for r in regions}
sims = []
for i, a in enumerate(sorted(texts)):
    for b in sorted(texts)[i + 1:]:
        A, B = texts[a], texts[b]
        sims.append(len(A & B) / max(1, len(A | B)))
print("区域页两两相似度: 中位数 %.3f  均值 %.3f  最大 %.3f  样本 %d"
      % (statistics.median(sims), statistics.mean(sims), max(sims), len(sims)))

# 2) 全站内链（排除跳转页与自身）
hrefs = Counter()
sources = defaultdict(set)
for f in glob.glob("*.html") + glob.glob("news/*.html"):
    if f.startswith("news/") and f[5:-5] in red_slugs:
        continue
    s = open(f, encoding="utf-8").read()
    for m in re.findall(r'href="(?:https?://y60\.cn)?(/[^"#?]*)"', s):
        slug = m.rstrip("/").split("/")[-1]
        if slug.endswith(".html"):
            slug = slug[:-5]
        elif slug == "":
            slug = "index"
        if os.path.basename(f)[:-5] == slug and f.startswith("news/"):
            continue
        hrefs[slug] += 1
        sources[slug].add(f)

off = sorted(formal)
zero = [x for x in off if hrefs[x] == 0]
low = [(x, hrefs[x]) for x in off if 0 < hrefs[x] <= 2]
print("正式页面", len(off), "0 入链", len(zero), zero, "低入链(<=2)", len(low), low)
print("区域页入链范围", min(hrefs[x] for x in reg_slugs), "-", max(hrefs[x] for x in reg_slugs))
print("文章页入链范围", min(hrefs[x] for x in art_slugs), "-", max(hrefs[x] for x in art_slugs))

# 3) 结构化数据
faq_n = bread_n = art_n = ds_n = 0
for s in formal:
    t = open("news/%s.html" % s, encoding="utf-8").read()
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    if not m:
        continue
    g = json.loads(m.group(1))["@graph"]
    types = {x["@type"] for x in g}
    faq_n += "FAQPage" in types
    bread_n += "BreadcrumbList" in types
    art_n += "Article" in types
    ds_n += "Dataset" in types
print("schema: Article %d, BreadcrumbList %d, FAQPage %d, Dataset %d" % (art_n, bread_n, faq_n, ds_n))

# 4) sitemap 与规范 URL
tree = ET.parse("sitemap.xml")
locs = [e.text for e in tree.getroot().iter() if e.tag.endswith("loc")]
sm_slugs = {u.rsplit("/", 1)[-1][:-5] for u in locs
            if "/news/" in u and u.endswith(".html") and not re.search(r"/index(?:-\d+)?\.html$", u)}
print("sitemap", len(locs), "正式 news 页", len(formal),
      "缺失", sorted(formal - sm_slugs),
      "多余", sorted(sm_slugs - formal))
print("跳转页", len(red_slugs), "全部有 canonical 与 refresh",
      all('rel="canonical"' in open("news/%s.html" % s, encoding="utf-8").read()
          and 'http-equiv="refresh"' in open("news/%s.html" % s, encoding="utf-8").read()
          for s in red_slugs))

# 5) 区域页标题与描述长度
bad = []
for s in formal:
    t = open("news/%s.html" % s, encoding="utf-8").read()
    ti = re.search(r"<title>(.*?)</title>", t).group(1)
    de = re.search(r'name="description" content="(.*?)"', t).group(1)
    if len(ti) > 60 or len(de) > 155:
        bad.append((s, len(ti), len(de)))
print("标题/描述超长", bad)
