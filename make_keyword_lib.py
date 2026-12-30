# -*- coding: utf-8 -*-
"""生成 y60.cn 的 SEO 长尾词库 CSV。

词条来源三类：
  通用词 12 个（content/*.md 手写）
  商用词 9 个（daily_rotation.py 轮询发布）
  区域/城市词：由 region_logic.build_regions() 的真实放号范围推导，
    已合并到省页的城市标「并入省页」并给出跳转后的 URL，避免词库指向已失效的城市页。

状态取值：已发布 / 并入省页 / 随省页 / 待写 / 轮询发布
"""
import json
import os
import csv
from collections import Counter

from region_logic import build_regions, city_slug

ROOT = os.path.dirname(os.path.abspath(__file__))
TODAY = "2026-12-31"

GENERAL = [
    ("kuandai-banli", "宽带办理"),
    ("kuandai-duoshao-qian", "宽带多少钱"),
    ("taocan-jiagebiao", "宽带套餐价格表"),
    ("qianzhao-baonian", "千兆宽带包年多少钱"),
    ("300m-yinian", "300M宽带一年多少钱"),
    ("sanjia-bijia", "电信联通移动宽带哪个便宜"),
    ("quanguo-najia-pianyi", "全国宽带哪家便宜"),
    ("dan-vs-ronghe", "单宽带和融合宽带哪个划算"),
    ("guangdian-kuandai", "广电宽带怎么样"),
    ("changcheng-kuandai", "长城宽带怎么样"),
    ("taocan-zenme-xuan", "宽带套餐怎么选"),
    ("yuefei-yiban-duoshao", "宽带月费一般多少"),
]

BUSINESS = [
    ("qiye-kuandai-banli", "企业宽带怎么办理"),
    ("qiye-kuandai-duoshao", "企业宽带多少钱一年"),
    ("guding-ip-kuandai", "固定IP宽带多少钱"),
    ("gongwang-ip-shenqing", "公网IP怎么申请"),
    ("kuandai-vs-zhuanxian", "宽带和专线有什么区别"),
    ("qiye-zhuanxian-duoshao", "企业专线多少钱"),
    ("shangpu-kuandai-anzhuang", "商铺宽带安装"),
    ("jiankong-huichuan", "监控回传用宽带还是专线"),
    ("jiudian-kuandai-jieru", "酒店宾馆宽带接入"),
]

PRICE_MIN_PRODUCTS = 6

# 实务词：围绕安装、续费、退网、移机等办理环节的长尾疑问，手写发布
SERVICE = [
    ("kuandai-anzhuang-fei-duoshao", "宽带安装费多少钱"),
    ("kuandai-xufei-duoshao", "宽带续费多少钱"),
    ("zufang-kuandai-zenme-ban", "租房宽带怎么办理"),
    ("kuandai-zhuxiao-liucheng", "宽带不用了怎么注销"),
    ("kuandai-qianyi-zenme-ban", "宽带移机怎么办理"),
    ("kuandai-weiyuejin-duoshao", "宽带违约金"),
]


def main():
    products = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))["products"]
    regions = json.load(open(os.path.join(ROOT, "data", "regions.json"), encoding="utf-8"))
    live_provs = {p["region"] for p in products if p["region"]}
    orders = {"高": 0, "中": 1, "低": 2}
    cat_order = {"通用词": 0, "实务词": 1, "商用词": 2, "区域词": 3, "城市词": 4}
    rows = []

    for slug, kw in GENERAL:
        rows.append({"优先级": "高", "分类": "通用词", "关键词": kw, "城市": "", "省份": "",
                     "slug": slug, "URL": "/news/%s.html" % slug, "状态": "已发布", "备注": ""})

    for slug, kw in BUSINESS:
        rows.append({"优先级": "中", "分类": "商用词", "关键词": kw, "城市": "", "省份": "",
                     "slug": slug, "URL": "/news/%s.html" % slug, "状态": "轮询发布",
                     "备注": "每日长尾词轮询队列（每天 3 篇、7 天一轮），由 daily_rotation.py 发布与刷新"})

    for slug, kw in SERVICE:
        rows.append({"优先级": "高", "分类": "实务词", "关键词": kw, "城市": "", "省份": "",
                     "slug": slug, "URL": "/news/%s.html" % slug, "状态": "已发布",
                     "备注": "安装/续费/退网/移机等办理环节，数字由 data/products.json 实算"})

    live_regions, _redirects = build_regions()
    region_by_city = {}
    for r in live_regions:
        for c in r["targets"]:
            region_by_city[c] = r

    def price_slug(r):
        return r["slug"].replace("-kuandai-banli", "-kuandai-duoshao")

    # 区域词：省页/市页本身（含已合并的省名）
    for r in live_regions:
        n = len(r["products"])
        rows.append({"优先级": "高", "分类": "区域词", "关键词": r["name"] + "宽带办理",
                     "城市": "", "省份": r["prov"], "slug": r["slug"],
                     "URL": "/news/%s.html" % r["slug"], "状态": "已发布",
                     "备注": "按发货范围核对，可办 %d 款" % n})
        if n >= PRICE_MIN_PRODUCTS:
            rows.append({"优先级": "高", "分类": "区域词", "关键词": r["name"] + "宽带多少钱",
                         "城市": "", "省份": r["prov"], "slug": price_slug(r),
                         "URL": "/news/%s.html" % price_slug(r), "状态": "已发布",
                         "备注": "价格页：分档区间、各速率最低价、按合约期支出"})

    # 城市词：337 个地级市 × 2 类
    for city, prov in [(x["city"], x["province"]) for x in regions]:
        short = city.replace("市", "")
        live = prov in live_provs
        cslug = city_slug(city)
        r = region_by_city.get(city)
        for kind, suffix, note in (
            ("宽带办理", "-kuandai-banli", "交易型；含可办套餐表、价格、办理条件"),
            ("宽带多少钱", "-kuandai-duoshao", "信息型；按速率拆价、看合约期支出"),
        ):
            kw = short + kind
            if r is None:
                status, pri, url, slug = "待写", ("中" if live else "低"), "", ""
                if live:
                    note2 = "；该省有在售套餐，但该市未纳入当前区域清单（可加进 region_logic.CITY_TARGETS）"
                else:
                    note2 = "；该省暂无在售套餐，等有货再写"
            else:
                own = r["kind"] == "city"
                if kind == "宽带办理":
                    url, slug = "/news/%s.html" % r["slug"], r["slug"]
                    status = "已发布" if own else "并入省页"
                    note2 = "；独立城市页" if own else "；与同省其他城市放号范围一致，已合并为「%s」页" % r["name"]
                else:
                    if len(r["products"]) >= PRICE_MIN_PRODUCTS:
                        url, slug = "/news/%s.html" % price_slug(r), price_slug(r)
                        status = "已发布" if own else "随省页"
                        note2 = "；独立价格页" if own else "；价格与「%s」省页一致" % r["name"]
                    else:
                        url, slug, status = "", "", "待写"
                        note2 = "；该区域可办仅 %d 款，暂不单独出价格页（低于 %d 款）" % (len(r["products"]), PRICE_MIN_PRODUCTS)
                pri = "高" if status in ("已发布", "并入省页", "随省页") else "中"
            rows.append({
                "优先级": pri, "分类": "城市词", "关键词": kw, "城市": city, "省份": prov,
                "slug": slug, "URL": url, "状态": status, "备注": note + note2,
            })

    rows.sort(key=lambda r: (orders[r["优先级"]], cat_order[r["分类"]], r["城市"]))
    out = os.path.join(ROOT, "content", "y60-SEO词库.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["优先级", "分类", "关键词", "城市", "省份", "slug", "URL", "状态", "备注"])
        w.writeheader()
        w.writerows(rows)

    print("total", len(rows), dict(Counter(r["优先级"] for r in rows)),
          dict(Counter(r["状态"] for r in rows)))
    print("out", out)


if __name__ == "__main__":
    main()
