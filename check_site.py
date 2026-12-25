# -*- coding: utf-8 -*-
"""发布前自检：未渲染的 markdown 残留、标题/描述长度、内链是否落地、sitemap 是否可解析。"""
import os
import re
import glob
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

problems = []

# 1) 残留 markdown
for f in glob.glob("news/*.html"):
    s = open(f, encoding="utf-8").read()
    body = s.split('<div class="container prose">', 1)[-1]
    if "**" in body:
        problems.append(("残留**", f))
    if re.search(r"^\|", body, re.M):
        problems.append(("残留表格管道", f))
    if "](/news/" in body or re.search(r"\]\(https?://", body):
        problems.append(("残留markdown链接", f))
    # 标题与描述长度
    t = re.search(r"<title>(.*?)</title>", s)
    d = re.search(r'name="description" content="(.*?)"', s)
    if t and len(t.group(1)) > 60:
        problems.append(("title超60", f, len(t.group(1)), t.group(1)))
    if d and len(d.group(1)) > 155:
        problems.append(("desc超155", f, len(d.group(1))))
    if not d:
        problems.append(("缺description", f))
    # 内链落地
    for m in re.findall(r'href="(/[^"#]*?)"', s):
        if m.endswith("/"):
            m = m + "index.html"
        p = m.lstrip("/")
        if not os.path.exists(p):
            problems.append(("死链", f, m))

# 2) sitemap
try:
    tree = ET.parse("sitemap.xml")
    urls = [e.text for e in tree.getroot().iter() if e.tag.endswith("loc")]
except Exception as e:
    problems.append(("sitemap解析失败", str(e)))
    urls = []

print("页面数", len(glob.glob("news/*.html")), "sitemap 条数", len(urls))
for p in problems[:40]:
    print("!", p)
print("问题数", len(problems))
