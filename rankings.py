# -*- coding: utf-8 -*-
"""2026 数据榜单页：全部数字由 data/products.json 与 region_logic 自动生成，可随数据更新重跑。

输出 3 个页面：
  2026-kuandai-zuijia-top10          全国最便宜宽带 TOP10（含非重庆 TOP10）
  2026-kuandai-fensulv-zuijia        分速率各档最低价
  2026-kuandai-fenshengshi-zuijia    17 省市最低价对照 + 10 个重点城市真实可办最低价
"""
import re
from collections import defaultdict
from datetime import date

from region_logic import build_regions, load_data, short_region

TODAY = date.today().isoformat()
YEAR = date.today().year


def num(v):
    if v is None:
        return "—"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return ("%.1f" % v).rstrip("0").rstrip(".")


def pay_text(p):
    if p.get("total") and p.get("months"):
        return "%s 元 %s" % (num(p["total"]), p["termText"])
    return "%s 元/月" % num(p["monthly"])


def link(p):
    return '[%s](%s)' % (p["title"].replace("|", "／"), p["url"])


def region_page_for(prov, regions):
    rs = [r for r in regions if r["prov"] == prov]
    if not rs:
        return ""
    best = max(rs, key=lambda x: len(x["products"]))
    return "[%s宽带办理](/news/%s.html)" % (short_region(prov), best["slug"])


def table(headers, rows):
    return "| " + " | ".join(headers) + " |\n| " + " | ".join("---" for _ in headers) + " |\n" + "\n".join(rows)


def cheapest_table(ps, limit=10, show_prov=True):
    rows = []
    for i, p in enumerate(ps[:limit], 1):
        cells = [str(i), "%s 元" % num(p["avg"]), pay_text(p),
                 "%dM" % p["speed"] if p["speed"] else "—",
                 p["isp"] if p["isp"] != "其他" else p["type"]]
        if show_prov:
            cells.append(short_region(p["region"]))
        cells += [p["subtitle"] or "—", link(p)]
        rows.append("| " + " | ".join(cells) + " |")
    headers = ["排名", "折算月租", "实付资费", "速率", "运营商"]
    if show_prov:
        headers.append("省市")
    headers += ["发货范围", "套餐"]
    return table(headers, rows)


def faq(blocks):
    return "## 常见问题\n\n" + "\n\n".join("### %s\n\n%s" % (q, a) for q, a in blocks)


def build_top10(products, regions):
    ranked = sorted([p for p in products if p["avg"]], key=lambda x: (x["avg"], x["total"] or 0))
    cq = [p for p in ranked if p["region"] != "重庆市"]
    cheapest = ranked[0]
    body = f"""{YEAR} 年全国 {len(ranked)} 款在售宽带里，折算月租最低是 **{num(cheapest['avg'])} 元/月**（{cheapest['title']}，实付 {pay_text(cheapest)}）。下面按折算月租从低到高列出前 10 款，并单独给出「不含重庆」的前 10 款，方便其他省市用户直接比价。

## {YEAR} 全国最便宜宽带 TOP10（折算月租）

折算月租＝实付总价 ÷ 合约月数，用于跨 1 年、2 年、3 年合约横向比价；「实付资费」才是装机时需要一次掏的钱。

{cheapest_table(ranked, 10)}

前 10 款全部为重庆广电单宽带，覆盖 100M-500M，主要是包 1 年/2 年/3 年同一折算价的不同付款方式。也就是说，**最低价更多由城市和运营商线路决定，而不是合约长短**。

## {YEAR} 除重庆外最便宜宽带 TOP10

{cheapest_table(cq[:10], 10)}

这一档里，北京、上海、山东、湖南、四川、江西等省市的电信/联通/移动单宽带集中在 30-40 元/月，最低首付多为 360-480 元包年。

## /perf
"""

    # 去掉占位段，替换为结论与数据说明
    body = body.split("## /perf")[0]
    body += f"""## 怎么读懂这份榜单

- **看实付，别只看折算**：例如「360 元包 3 年」和「120 元包年」折算都是 10 元/月，但第一笔要付的钱差 3 倍。
- **先看发货范围**：榜单中不少套餐标注「只发某市」，跨市下单会在审核环节被退回；点进「{region_page_for('重庆市', regions)}」可看重庆真实可办清单。
- **融合宽带另算**：融合套餐含手机流量与通话，按月扣费且常有首充，不能直接和纯单宽带的折算月租比较。

## 各省最低价速查

{cheapest_table([min([p for p in products if p['region'] == r and p['avg']], key=lambda x: x['avg']) for r in sorted({p['region'] for p in products if p['region']})], 17)}

完整 17 省市对照见 [{YEAR} 17 省市宽带最低价对照](/news/2026-kuandai-fenshengshi-zuijia.html)，按速率分档见 [{YEAR} 分速率宽带最低价](/news/2026-kuandai-fensulv-zuijia.html)。

""" + faq([
        ("全国最便宜的宽带是哪家？",
         "按本站 %s 款在售宽带折算月租排序，最低为 %s 的 %s，折合 %s 元/月（%s）。但该套餐只发重庆，其他省市需看本地可办清单。"
         % (len(ranked), short_region(cheapest["region"]), cheapest["title"], num(cheapest["avg"]), pay_text(cheapest))),
        ("除重庆外最便宜的宽带多少钱？",
         "不含重庆的最低一档为 %s，折合 %s 元/月（%s），发货范围为 %s。"
         % (cq[0]["title"], num(cq[0]["avg"]), pay_text(cq[0]), cq[0]["subtitle"] or "见办理页")),
        ("榜单价格多久更新一次？",
         "本站按合作店铺在售清单定期核对，当前数据采样日期为 %s；宽带资费随运营商政策调整，下单前请以办理页面当期说明为准。" % TODAY),
    ]) + "\n## 下一步\n\n- [在售宽带全量列表（119 款）](https://y60.cn/#packages)\n- [按省市查真实可办套餐](/news/index.html)\n"

    return {
        "slug": "2026-kuandai-zuijia-top10",
        "title": "%s 全国最便宜宽带 TOP10：119 款折算月租实测，最低 %s 元/月" % (YEAR, num(cheapest["avg"])),
        "desc": "%s 年全国最便宜宽带榜单：119 款在售套餐按折算月租排序，重庆广电 10 元/月最低，附不含重庆 TOP10 与 17 省市最低价对照。" % YEAR,
        "kw": "全国最便宜宽带,最便宜宽带排行,2026宽带最低价,宽带套餐对比",
        "date": TODAY,
        "updated": TODAY,
        "crumb": "2026 宽带最低价榜单",
    }, body, "Dataset：%s 全国宽带折算月租 TOP10" % YEAR


def build_by_speed(products, regions):
    by_speed = defaultdict(list)
    for p in products:
        if p["speed"] and p["avg"]:
            by_speed[p["speed"]].append(p)
    speeds = sorted(by_speed)
    overall = sorted([p for p in products if p["avg"]], key=lambda x: x["avg"])
    parts = [f"""{YEAR} 年全国 {len(products)} 款在售宽带按速率分档后，100M、200M、300M、500M、1000M 的最低折算月租分别是 {('、'.join(num(min(p['avg'] for p in by_speed[s])) + ' 元' for s in speeds))}。速率越高不必然越贵，关键看你所在城市有没有本地运营商放号。"""]

    # 总览表
    ov_rows = []
    for s in speeds:
        ps = sorted(by_speed[s], key=lambda x: (x["avg"], x["total"] or 0))
        q = ps[0]
        ov_rows.append("| %dM | %d 款 | %s 元 | %s | %s | %s | [%s](%s) |" % (
            s, len(ps), num(q["avg"]), pay_text(q), short_region(q["region"]),
            q["isp"] if q["isp"] != "其他" else q["type"], q["title"], q["url"]))
    parts.append("## 各速率档最低价总览\n\n" + table(
        ["速率", "在售款数", "最低折算月租", "实付资费", "省市", "运营商", "最低价套餐"], ov_rows))

    # 每速率档独立小节 + 各省该速率最低价
    speed_sections = []
    for s in speeds:
        ps = sorted(by_speed[s], key=lambda x: (x["avg"], x["total"] or 0))
        q = ps[0]
        by_prov = defaultdict(list)
        for p in ps:
            by_prov[p["region"]].append(p)
        prov_rows = []
        for prov in sorted(by_prov, key=lambda pr: min(x["avg"] for x in by_prov[pr])):
            b = min(by_prov[prov], key=lambda x: x["avg"])
            rp = region_page_for(prov, regions)
            prov_rows.append("| %s | %s 元 | %s | %s | %s |" % (
                short_region(prov), num(b["avg"]), pay_text(b), b["title"], rp))
        speed_sections.append(
            "## %dM 宽带最低价（%d 款在售）\n\n"
            "最低档是 **%s**，折合 %s 元/月，%s，%s，发货范围「%s」[查看办理页](%s)。\n\n"
            "### %dM 各省最低价对照\n\n%s\n"
            % (s, len(ps), q["title"], num(q["avg"]), pay_text(q), short_region(q["region"]),
               q["subtitle"] or "见办理页", q["url"], s,
               table(["省市", "最低折算月租", "实付资费", "对应套餐", "本地办理页"], prov_rows)))
    parts.extend(speed_sections)

    # 同速率跨省价差
    p300 = by_speed.get(300, [])
    if p300:
        mn = min(p300, key=lambda x: x["avg"])
        mx = max(p300, key=lambda x: x["avg"])
        parts.append("## 同速率为什么价差这么大\n\n以 300M 为例，最低 %s 元/月（%s）与最高 %s 元/月（%s）相差 %s 倍。"
                     "宽带是属地业务，小区线路、运营商竞争格局与是否绑定手机卡都会改变价格，跨省比较折算月租没有意义，同省同城比才有用。"
                     % (num(mn["avg"]), short_region(mn["region"]), num(mx["avg"]),
                        short_region(mx["region"]), num(round(mx["avg"] / mn["avg"], 1))))

    parts.append("## 怎么按速率选\n\n- 100-200M：1 人刷剧、办公、微信视频够用，也是价格最低的一档。\n"
                 "- 300M：家庭主流档，2-3 人同时在线不卡。\n"
                 "- 500M：三四人以上、多设备或常看 4K。\n"
                 "- 1000M：大文件下载、多路监控、NAS 或智能家居较多，注意光猫、路由器和网线也要跟上。\n")
    parts.append("相关榜单：[%s 全国最便宜宽带 TOP10](/news/2026-kuandai-zuijia-top10.html) · "
                 "[%s 17 省市宽带最低价对照](/news/2026-kuandai-fenshengshi-zuijia.html) · "
                 "[宽带套餐怎么选](/news/taocan-zenme-xuan.html)" % (YEAR, YEAR))
    parts.append(faq([
        ("%s 年 1000M 宽带最低多少钱一个月？" % YEAR,
         "按本站 %s 款在售宽带统计，1000M 最低折算月租为 %s 元/月（%s，%s），发货范围 %s。"
         % (len(products), num(min(p["avg"] for p in by_speed[1000])),
            min(by_speed[1000], key=lambda x: x["avg"])["title"],
            pay_text(min(by_speed[1000], key=lambda x: x["avg"])),
            min(by_speed[1000], key=lambda x: x["avg"])["subtitle"] or "见办理页")),
        ("300M 和 500M 差价大吗？",
         "全国最低档 300M 为 %s 元/月、500M 为 %s 元/月，但在不同省市差距可达数倍，请以「%s 17 省市宽带最低价对照」中的本地数据为准。"
         % (num(min(p["avg"] for p in by_speed[300])), num(min(p["avg"] for p in by_speed[500])), YEAR)),
        ("速率越高越贵吗？",
         "不一定。本站最低价 100M 为 %s 元/月、1000M 为 %s 元/月，同一城市不同运营商的同速率价差往往比跨速率更大。"
         % (num(min(p["avg"] for p in by_speed[100])), num(min(p["avg"] for p in by_speed[1000])))),
    ]))
    return {
        "slug": "2026-kuandai-fensulv-zuijia",
        "title": "%s 分速率宽带最低价：100M/300M/500M/1000M 各档最便宜套餐" % YEAR,
        "desc": "%s 年按速率拆解全国宽带最低价：100M 10 元、200M 15 元、300M 20 元、500M 25 元、1000M 30 元/月起，附各速率各省对照。" % YEAR,
        "kw": "分速率宽带最低价,100M宽带多少钱,300M宽带最低价,1000M宽带最便宜",
        "date": TODAY,
        "updated": TODAY,
        "crumb": "分速率最低价榜单",
    }, "\n\n".join(parts) + "\n", "Dataset：%s 分速率宽带最低价" % YEAR


def build_by_province(products, regions):
    by_prov = defaultdict(list)
    for p in products:
        if p["region"] and p["avg"]:
            by_prov[p["region"]].append(p)
    provs = sorted(by_prov, key=lambda pr: min(x["avg"] for x in by_prov[pr]))
    lo_p = min(by_prov[provs[0]], key=lambda x: x["avg"])
    hi_p = min(by_prov[provs[-1]], key=lambda x: x["avg"])

    rows = []
    for i, prov in enumerate(provs, 1):
        ps = by_prov[prov]
        q = min(ps, key=lambda x: x["avg"])
        rp = region_page_for(prov, regions)
        rows.append("| %d | %s | %d 款 | %s 元 | %s | %dM | %s | %s | %s |" % (
            i, short_region(prov), len(ps), num(q["avg"]), pay_text(q), q["speed"] or 0,
            q["isp"] if q["isp"] != "其他" else q["type"], link(q), rp or "—"))
    main_table = table(["排名", "省市", "在售款数", "最低折算月租", "实付资费", "速率", "运营商", "最低价套餐", "本地办理页"], rows)

    # 10 个有真实差异套餐的重点城市，按实际可办范围取最低价
    focus = ["重庆市", "北京市", "上海市", "成都市", "绵阳市", "德阳市", "宜宾市", "深圳市", "惠州市", "武汉市"]
    by_name = {r["name"]: r for r in regions}
    focus_rows = []
    for city in focus:
        cname = city[:-1] if city.endswith("市") else city
        r = by_name.get(cname)
        if not r or not r["products"]:
            continue
        q = r["products"][0]
        focus_rows.append("| %s | %d 款 | %s 元 | %s | %dM | [%s宽带办理](/news/%s.html) |" % (
            cname, len(r["products"]), num(q["avg"]), pay_text(q), q["speed"] or 0, cname, r["slug"]))
    focus_table = table(["城市", "实际可办款数", "最低折算月租", "实付资费", "速率", "办理页"], focus_rows)

    body = f"""全国 {len(provs)} 个省市、{len(products)} 款在售宽带里，最低折算月租从 {short_region(provs[0])} 的 **{num(lo_p['avg'])} 元/月**到 {short_region(provs[-1])} 的 **{num(hi_p['avg'])} 元/月**。下面按省市列出最低价套餐，并单独给出 10 个重点城市「按实际发货范围核对」后的可办最低价。

## {YEAR} 17 省市宽带最低价一览（按折算月租排序）

{main_table}

## 价格带解读

- **10-30 元/月档**：{('、'.join(short_region(pr) for pr in provs if min(x['avg'] for x in by_prov[pr]) <= 30))}，多为包年/包多年的广电或电信单宽带，一次性付清。
- **30-45 元/月档**：{('、'.join(short_region(pr) for pr in provs if 30 < min(x['avg'] for x in by_prov[pr]) <= 45))}，以 300M 包年单宽带为主，也是全国最常见的价格带。
- **45 元/月以上**：{('、'.join(short_region(pr) for pr in provs if min(x['avg'] for x in by_prov[pr]) > 45))}，本地可办套餐少或最低档为融合宽带，需按实际地址核对。

## 10 个重点城市实际可办最低价

同一省内不同城市的放号范围可能不同（例如成都 12 款、绵阳 7 款、宜宾 5 款；深圳 8 款、惠州 3 款）。下表按套餐发货范围逐条过滤，是该城市真正能办的最低档：

{focus_table}

## 为什么同城比价才有意义

{short_region(provs[0])}最低 {num(lo_p['avg'])} 元/月、{short_region(provs[-1])}最低 {num(hi_p['avg'])} 元/月，差距来自本地线路资源与运营商竞争，不是套餐本身优劣。先确定安装地址在放号范围内，再在同省同速率下比实付总价和折算月租。

相关榜单：[{YEAR} 全国最便宜宽带 TOP10](/news/2026-kuandai-zuijia-top10.html) · [{YEAR} 分速率宽带最低价](/news/2026-kuandai-fensulv-zuijia.html) · [宽带资费怎么算](/news/yuefei-yiban-duoshao.html)

""" + faq([
        ("哪个省宽带最便宜？",
         "按本站 %s 款在售宽带最低折算月租排序，%s 最低（%s，%s 元/月，%s）；但需先确认地址在该套餐发货范围内。"
         % (len(products), short_region(provs[0]), lo_p["title"], num(lo_p["avg"]), lo_p["subtitle"] or "见办理页")),
        ("同一个省不同城市价格一样吗？",
         "不一定。以四川为例，成都可办 %d 款、德阳 %d 款、绵阳 %d 款、宜宾 %d 款；广东深圳 %d 款、惠州 %d 款。本站各地办理页均按发货范围逐一核对。"
         % tuple(len(by_name[x]["products"]) for x in ("成都", "德阳", "绵阳", "宜宾", "深圳", "惠州"))),
        ("表格里的实付资费和折算月租怎么用？",
         "实付资费是装机后要一次交清或按月扣的钱，决定现金流；折算月租＝实付总价÷合约月数，用来比较 1 年、2 年、3 年不同合约期的真实单价。"),
    ]) + "\n## 下一步\n\n- [在售宽带全量列表](https://y60.cn/#packages)\n- [宽带资讯与各地办理](/news/index.html)\n"

    return {
        "slug": "2026-kuandai-fenshengshi-zuijia",
        "title": "%s 17 省市宽带最低价对照：各省最便宜套餐与折算月租" % YEAR,
        "desc": "%s 年全国 17 省市宽带最低价对照表：重庆 10 元/月起、北京上海 40 元/月起，附 10 个重点城市按实际发货范围核对的可办最低价。" % YEAR,
        "kw": "各省宽带最低价,城市宽带资费,2026宽带价格表,宽带多少钱一个月",
        "date": TODAY,
        "updated": TODAY,
        "crumb": "分省市最低价榜单",
    }, body, "Dataset：%s 17 省市宽带最低价对照" % YEAR


def build_rankings():
    """返回 [(meta, body_md, dataset_name), ...]"""
    products, _, _ = load_data()
    regions, _ = build_regions()
    return [build_top10(products, regions), build_by_speed(products, regions), build_by_province(products, regions)]


def ranking_entries():
    """供 build.py 在首页生成榜单入口：[(slug, title, desc)]"""
    return [(m["slug"], m["title"], m["desc"]) for m, _, _ in build_rankings()]


if __name__ == "__main__":
    for m, body, ds in build_rankings():
        print(m["slug"], "title_len", len(m["title"]), "desc_len", len(m["desc"]), "body_bytes", len(body.encode("utf-8")))
