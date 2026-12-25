# -*- coding: utf-8 -*-
"""把 html 正文转纯文本，便于逐字校对。用法：python dump_text.py news/guangdong-kuandai-duoshao.html"""
import re
import sys
import io

path = sys.argv[1]
s = io.open(path, encoding="utf-8").read()
m = s.split('<div class="container prose">', 1)[1].split('<div class="related"', 1)[0]
t = re.sub(r"<[^>]+>", " ", m)
t = re.sub(r"[ \t]+", " ", t)
t = re.sub(r"\n\s*\n+", "\n\n", t)
print(t.strip())
