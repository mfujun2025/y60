# -*- coding: utf-8 -*-
"""生成 y60.cn 的 SEO 长尾词库 CSV：12 个通用词 + 337 个地级市 × 2 类城市词。

优先级规则：
  高：12 个通用词（已发布） + 有在售数据的城市「XX宽带办理」（已建 40 个，其余待写）
  中：有在售数据省份的其余城市「XX宽带办理」、有数据城市「XX宽带多少钱」
  低：暂无在售数据省份的城市两类词（先排队，等有货再写）
状态取值：已发布 / 待写
"""
import json
import os
import csv

ROOT = os.path.dirname(os.path.abspath(__file__))
TODAY = "2026-12-25"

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

CITY_SLUG_OVERRIDE = {
    "重庆市": "chongqing", "北京市": "beijing", "上海市": "shanghai", "天津市": "tianjin",
}

PUBLISHED_CITIES = [
    "重庆市", "北京市", "天津市", "上海市", "成都市", "绵阳市", "德阳市", "宜宾市",
    "济南市", "青岛市", "烟台市", "长沙市", "株洲市", "衡阳市", "广州市", "深圳市",
    "东莞市", "惠州市", "杭州市", "宁波市", "温州市", "南昌市", "赣州市", "南宁市",
    "桂林市", "柳州市", "福州市", "厦门市", "泉州市", "海口市", "三亚市", "合肥市",
    "芜湖市", "昆明市", "曲靖市", "郑州市", "洛阳市", "武汉市", "咸宁市", "宜昌市",
]


def city_slug(city):
    if city in CITY_SLUG_OVERRIDE:
        return CITY_SLUG_OVERRIDE[city]
    from pypinyin import lazy_pinyin
    import re
    s = "".join(lazy_pinyin(city.replace("市", "")))
    return re.sub(r"[^a-z0-9]", "", s)


def main():
    products = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))["products"]
    regions = json.load(open(os.path.join(ROOT, "data", "regions.json"), encoding="utf-8"))
    live_provs = {p["region"] for p in products if p["region"]}
    orders = {"高": 0, "中": 1, "低": 2}
    rows = []

    for slug, kw in GENERAL:
        rows.append({"优先级": "高", "分类": "通用词", "关键词": kw, "城市": "", "省份": "",
                     "slug": slug, "URL": "/news/%s.html" % slug, "状态": "已发布", "备注": ""})

    for slug, kw in BUSINESS:
        rows.append({"优先级": "中", "分类": "商用词", "关键词": kw, "城市": "", "省份": "",
                     "slug": slug, "URL": "/news/%s.html" % slug, "状态": "轮询发布",
                     "备注": "每日长尾词轮询队列（每天 3 篇、7 天一轮），由 daily_rotation.py 发布与刷新"})

    for city, prov in [(r["city"], r["province"]) for r in regions]:
        short = city.replace("市", "")
        live = prov in live_provs
        cslug = city_slug(city)
        for kind, suffix, note in (
            ("宽带办理", "-kuandai-banli", "交易型；含在售套餐表、价格、办理条件"),
            ("宽带多少钱", "-kuandai-duoshao", "信息型；按 100/300/500/1000M 拆价"),
        ):
            kw = short + kind
            if kind == "宽带办理":
                done = city in PUBLISHED_CITIES
                url = "/news/%s%s.html" % (cslug, suffix)
                pri = "高" if done else ("中" if live else "低")
                status = "已发布" if done else "待写"
            else:
                done = False
                url = ""
                pri = "中" if live else "低"
                status = "待写"
            rows.append({
                "优先级": pri, "分类": "城市词", "关键词": kw, "城市": city, "省份": prov,
                "slug": (cslug + suffix) if done else "", "URL": url, "状态": status,
                "备注": note + ("；该省有在售套餐" if live else "；该省暂无在售套餐，等有货再写"),
            })

    rows.sort(key=lambda r: (orders[r["优先级"]], 0 if r["分类"] == "通用词" else 1, r["城市"]))
    out = os.path.join(ROOT, "content", "y60-SEO词库.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["优先级", "分类", "关键词", "城市", "省份", "slug", "URL", "状态", "备注"])
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("total", len(rows), dict(Counter(r["优先级"] for r in rows)),
          dict(Counter(r["状态"] for r in rows)))
    print("out", out)


if __name__ == "__main__":
    main()
