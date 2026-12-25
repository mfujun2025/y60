#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日长尾词轮询更新（每天 3 篇）

从 content/rotation_queue.json 按游标取 3 个长尾词：
  - 尚未建页的词：从 content/topics/<slug>.md 底稿发布新文章
  - 已有文章的词：按 data/products.json 当期数据与轮换 FAQ 刷新正文
然后重跑全站构建、发布前自检、量化验收，并自动提交推送到 main。

用法：
  python daily_rotation.py                # 完整执行并推送
  python daily_rotation.py --dry-run      # 只看本次会轮到哪 3 个词
  python daily_rotation.py --no-push      # 本地生成与校验，不提交推送
"""
import json
import os
import re
import subprocess
import sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(ROOT, "content", "rotation_queue.json")
LOG = os.path.join(ROOT, "data", "rotation_log.json")
TOPICS = os.path.join(ROOT, "content", "topics")
CONTENT = os.path.join(ROOT, "content")
TODAY = date.today().isoformat()


def num(v):
    if v is None:
        return "—"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return ("%.1f" % v).rstrip("0").rstrip(".")


def load_products():
    d = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))
    return d["products"], d.get("collectedAt", "")


def data_section():
    """基于当期 products.json 生成真实数据核对区块（随数据自动变化）。"""
    ps, collected = load_products()
    valid = [p for p in ps if p.get("avg") is not None]
    lo = min(valid, key=lambda x: x["avg"])
    hi = max(valid, key=lambda x: x["avg"])
    provs = sorted({p["region"] for p in ps if p.get("region")})
    speed_min = {}
    for p in valid:
        s = p.get("speed")
        if s and (s not in speed_min or p["avg"] < speed_min[s]["avg"]):
            speed_min[s] = p
    speed_txt = "、".join("%dM %s 元" % (s, num(speed_min[s]["avg"])) for s in sorted(speed_min))
    lo_pay = ("%s 元%s" % (num(lo["total"]), lo["termText"])) if lo.get("total") else ("%s 元/月" % num(lo["monthly"]))
    return (
        "## 本期在售数据核对\n\n"
        "截至 %s（数据样本采集于 %s），本站收录 **%d 款**在售宽带、覆盖 **%d 个省市**，折算月租 %s-%s 元/月。"
        "最低一档为「%s」（实付 %s，折合 %s 元/月）；按速率看最低折算月租：%s。"
        "以上为家用/共享带宽口径，企业宽带、固定 IP 与专线的实际报价以运营商政企渠道当期书面报价为准。"
        % (TODAY, collected or "以采集日为准", len(ps), len(provs), num(lo["avg"]), num(hi["avg"]),
           lo["title"], lo_pay, num(lo["avg"]), speed_txt)
    )


FAQ_POOL = {
    "general": [
        ("折算月租和实付总价有什么区别？",
         "实付总价是下单时一次要交或首月要付的钱，例如 360 元包 3 年；折算月租是总价除以合约月数，例如 360÷36=10 元/月。前者看现金流压力，后者用于跨不同合约期比价，两者不能混着比。"),
        ("合约期没到想退网或搬家怎么办？",
         "先查合同里的在网期限与迁址条款：同运营商同区域迁址多数可申请移机，跨区或提前退网可能不退剩余费用或需付违约金。搬家频繁的用户优先选 1 年期或无合约方案。"),
        ("装机当天怎么验收才不吃亏？",
         "用有线直连光猫或路由器测速，分别在白天与 20:00-22:00 高峰各测一次，记录下行、上行、延迟和丢包；核对速率、调试费、光猫归属与首充要求，并把工单与凭证留存。"),
        ("为什么同一个城市不同小区报价不一样？",
         "宽带价格除城市政策外，还受小区光纤入户运营商、线路资源竞争、融合手机套餐绑定和楼龄影响。同一城市内价差一倍并不少见，下单前先查自己地址实际能装哪几家。"),
    ],
    "business": [
        ("企业宽带报价单必须写清哪几项？",
         "至少写清：下行/上行速率、是否独享、静态公网 IP 个数与费用、一次性安装调测费、设备买断或押金、含税口径与票种、SLA 故障响应与赔付、合约期与提前退网条款。只给一个「月租数字」无法比价。"),
        ("对公开票与合同主体要注意什么？",
         "签约主体应与营业执照一致，经办人需授权委托；确认月租和一次性施工费是否分别开票、票种与开票周期。转租铺位或即将变更法人的主体，要提前约定过户方式。"),
        ("SLA 里的可用性和赔付怎么理解？",
         "可用性（如 99.5%、99.9%）按合同约定口径统计，通常扣除计划维护；赔付多为减免当月部分月租或服务时长，且常有上限。签之前把「响应时间」和「修复时间」分别写进条款。"),
        ("业务高峰掉线，该找运营商还是集成商？",
         "先用有线直连光猫复测：直连正常多为内部路由、WiFi 或设备负载问题，找集成商/网管；直连也丢包或速率不达标，则按工单号找运营商查上联与线路，有 SLA 的同步报障留痕。"),
    ],
}


def faq_section(slug, category, rounds):
    pool = FAQ_POOL.get(category, FAQ_POOL["general"])
    idx = (rounds - 1 + sum(ord(c) for c in slug)) % len(pool)
    q, a = pool[idx]
    return "### %s\n\n%s" % (q, a)


def replace_last_faq(text, new_faq):
    """替换「常见问题」小节内最后一个 ### 问答，保证与 FAQPage 结构化数据同步。"""
    m = re.search(r"^## 常见问题\s*$", text, re.M)
    if not m:
        # 原文无 FAQ 区块：新增一个，保证每轮刷新都有实质内容增量并覆盖 FAQPage
        section = "## 常见问题\n\n" + new_faq + "\n\n"
        nxt = re.search(r"^## 下一步\s*$", text, re.M)
        if nxt:
            return text[:nxt.start()] + section + text[nxt.start():]
        return text.rstrip() + "\n\n" + section
    start = m.start()
    nxt = re.search(r"^## ", text[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(text)
    sub = text[start:end]
    hits = list(re.finditer(r"### [^\n]+\n\n[^\n]+", sub))
    if not hits:
        return text[:end].rstrip() + "\n\n" + new_faq + "\n\n" + text[end:]
    h = hits[-1]
    return text[:start] + sub[:h.start()] + new_faq + sub[h.end():] + text[end:]


def refresh_md(text, slug, category, rounds, is_new):
    text = re.sub(r"^updated:\s*\S+", "updated: " + TODAY, text, count=1, flags=re.M)
    ds = data_section()
    fq = faq_section(slug, category, rounds)
    if is_new:
        text = text.replace("{{ROT_DATA}}", ds).replace("{{ROT_FAQ}}", fq)
    # 已存在的数据区块替换，否则插到第一个 H2 之前
    d_re = r"## 本期在售数据核对.*?(?=\n## |\Z)"
    if re.search(d_re, text, re.S):
        text = re.sub(d_re, ds.rstrip(), text, flags=re.S)
    elif "{{ROT_DATA}}" not in text:
        pos = text.find("\n## ")
        if pos == -1:
            pos = len(text)
        text = text[:pos].rstrip() + "\n\n" + ds + "\n" + text[pos:]
    if not is_new:
        text = replace_last_faq(text, fq)
    return text.strip() + "\n"


def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError("命令失败 %s\n%s\n%s" % (" ".join(cmd), p.stdout[-2000:], p.stderr[-2000:]))
    return p.stdout.strip()


def main():
    dry = "--dry-run" in sys.argv
    no_push = "--no-push" in sys.argv
    q = json.load(open(QUEUE, encoding="utf-8"))
    items = q["items"]
    n = q["daily_count"]
    cursor = q["cursor"] % len(items)
    picked = [items[(cursor + i) % len(items)] for i in range(n)]

    if dry:
        print("本次轮转（第 %d 轮，游标 %d）：" % (q["round"], cursor))
        for it in picked:
            exists = os.path.exists(os.path.join(CONTENT, it["slug"] + ".md"))
            print("  - %s -> %s（%s）" % (it["kw"], it["slug"], "刷新" if exists else "新发布"))
        return

    updated_files = []
    print("=== 每日长尾词轮询 %s（第 %d 轮）===" % (TODAY, q["round"]))
    for it in picked:
        slug = it["slug"]
        dest = os.path.join(CONTENT, slug + ".md")
        is_new = not os.path.exists(dest)
        src = os.path.join(TOPICS, slug + ".md") if is_new else dest
        if not os.path.exists(src):
            raise RuntimeError("缺少底稿或正文：%s" % src)
        raw = open(src, encoding="utf-8").read()
        it["rounds"] = it.get("rounds", 0) + 1
        new_text = refresh_md(raw, slug, it["category"], it["rounds"], is_new)
        open(dest, "w", encoding="utf-8", newline="\n").write(new_text)
        updated_files.append("content/%s.md" % slug)
        print("  [%s] %s -> %s" % ("新发布" if is_new else "刷新", it["kw"], slug))
        it["last_run"] = TODAY

    # 游标推进：跨过队列尾部时轮次 +1
    next_cursor = cursor + n
    if next_cursor >= len(items):
        q["round"] = q.get("round", 1) + 1
    q["cursor"] = next_cursor % len(items)
    q["updated"] = TODAY
    with open(QUEUE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(q, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("=== 重建全站 ===")
    for script in ("build.py", "build_articles.py", "check_site.py", "verify_p1.py"):
        out = run([sys.executable, script])
        if script == "check_site.py" and "问题数 0" not in out:
            raise RuntimeError("发布前自检未通过：\n" + out)
        print("[%s] %s" % (script, out.replace("\n", " | ")[:400]))
        if script == "verify_p1.py" and "0 入链 0" not in out:
            raise RuntimeError("内链验收未通过：\n" + out)

    log = []
    if os.path.exists(LOG):
        log = json.load(open(LOG, encoding="utf-8"))
    log = [r for r in log
           if not (r.get("date") == TODAY and r.get("round") == q["round"] and r.get("cursor") == cursor)]
    log.append({
        "date": TODAY, "round": q["round"], "cursor": cursor,
        "items": [{"kw": it["kw"], "slug": it["slug"]} for it in picked],
    })
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(log[-90:], f, ensure_ascii=False, indent=2)
        f.write("\n")

    changed = updated_files + ["content/rotation_queue.json", "data/rotation_log.json",
                               "index.html", "sitemap.xml", "news"]
    if no_push:
        print("--no-push：已生成并校验，未提交推送")
        return

    print("=== 提交推送 ===")
    run(["git", "add"] + changed)
    st = run(["git", "status", "--short"])
    if not st:
        print("无文件变更，跳过提交")
        return
    msg = "每日长尾词更新(%s)：%s" % (TODAY, "、".join(it["kw"] for it in picked))
    run(["git", "commit", "-m", msg])
    run(["git", "push", "origin", "main"])
    print("完成：" + msg)


if __name__ == "__main__":
    main()
