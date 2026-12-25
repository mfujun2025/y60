#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 products.json 中的套餐海报本地化并转为 WebP，同时输出真实尺寸表。
用法：python optimize_images.py（数据更新后先跑 normalize.py，再跑本脚本，最后 build.py）
"""
import concurrent.futures
import io
import json
import os
import re
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "assets", "posters")
SIZES = os.path.join(ROOT, "data", "img_sizes.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def clean_url(u):
    """修正接口返回的 https://host//public/... 双斜杠"""
    return re.sub(r"^(https?://[^/]+)/+", r"\1/", u or "")


def process(p):
    pid = str(p["id"])
    dst = os.path.join(OUT_DIR, pid + ".webp")
    url = clean_url(p["img"])
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
        im = Image.open(io.BytesIO(raw))
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        w, h = im.size
        im.save(dst, "WEBP", quality=84, method=6)
        return pid, [w, h], len(raw), os.path.getsize(dst), None
    except Exception as e:
        return pid, None, 0, 0, str(e)[:80]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    products = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))["products"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        results = list(ex.map(process, products))
    sizes = {pid: wh for pid, wh, _, _, err in results if wh}
    errors = [(pid, err) for pid, _, _, _, err in results if err]
    with open(SIZES, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sizes, f, ensure_ascii=False, indent=1, sort_keys=True)
    before = sum(x[2] for x in results)
    after = sum(x[3] for x in results)
    print("webp:", len(sizes), "/", len(products), "errors:", len(errors))
    print("total bytes: %d -> %d (%.1f%%)" % (before, after, 100 * after / max(before, 1)))
    for e in errors[:5]:
        print("!", e)


if __name__ == "__main__":
    main()
