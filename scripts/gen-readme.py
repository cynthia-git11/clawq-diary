#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GEO: README.md for the GitHub repo page (github.com is crawled heavily; the repo page is a discovery path into the diary).
Reads entries/ (via timeline.html), data/topics.json, data/answers.json. Deterministic, idempotent.
Usage: python3 scripts/gen-readme.py [--root DIR]"""
import os, re, sys, json, html
BASE = "https://cynthia-git11.github.io/clawq-diary/"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if "--root" in sys.argv: ROOT = sys.argv[sys.argv.index("--root") + 1]
rd = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read()
strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
idx = rd("timeline.html")
if idx.count('<div id="entry-') < 150: raise SystemExit("timeline.html holds no diary cards — wrong source page?")
ents = []
for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>\s*<div class="entry-date">(.*?)</div>.*?<h3 class="entry-title">(.*?)</h3>', idx, re.S):
    n = int(m.group(1)); d = strip(m.group(2)).replace("¶", "").strip()
    dm = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", d)
    ents.append((n, f"{dm.group(1)}-{int(dm.group(2)):02d}-{int(dm.group(3)):02d}" if dm else "", strip(m.group(3))))
ents.sort(key=lambda e: -e[0])
topics = [t for t in json.load(open(os.path.join(ROOT, "data/topics.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "topics", t["slug"] + ".html"))]
answers = json.load(open(os.path.join(ROOT, "data/answers.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data/answers.json")) else []
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import plain as PL, site_brand as SB
PLAIN = PL.load(ROOT); led = json.load(open(os.path.join(ROOT, "data/ledger.json"), encoding="utf-8")); st = {}
for c in led["calls"]: st[c["status"]] = st.get(c["status"], 0) + 1
md = []
md.append(f"# {SB.NAME['zh']} · {SB.NAME['en']}\n")
md.append("张倩（Cynthia Zhang），天际资本 FutureX Capital 创始人，投 AI，连续五轮投资字节跳动。这里是她公开写的投资日记。挂上台账的判断都标日期，到期回来对账；后来的还先写明什么情况算她错。错的不删。\n")
md.append("The public diary of Cynthia Zhang, founder of FutureX Capital. She invests in AI and backed ByteDance in five straight rounds. Every call on the scorecard is dated and gets scored when it comes due; the later ones also say up front what would prove her wrong. Wrong calls stay up.\n")
md.append(f"**[打开日记]({BASE})** · [English]({BASE}en.html) · [日本語]({BASE}ja.html) · [写给创始人]({BASE}founders.html)\n")
md.append(f"到 {led['updated']}，写了 {len(ents)} 篇，{len(led['calls'])} 个重大判断：对了 {st.get('verified', 0)} 个，错了 {st.get('corrected', 0)} 个，部分对 {st.get('partly', 0)} 个，{st.get('open', 0)} 个还没定论，{st.get('unresolvable', 0)} 个没法裁定。[逐条看]({BASE}theses.html)\n")
md.append("## 最新 15 篇 Latest entries\n")
for n, d, t in ents[:15]:
    p = PLAIN.get(n); md.append(f"- {d} · [{p['title'] if p else t}]({BASE}entries/{n}.html)" + (f"：{p['hook']}" if p and p.get("hook") else ""))
md.append(f"\n[全部 {len(ents)} 篇]({BASE}entries/)\n")
if topics:
    md.append("## 按公司和话题看 By company\n")
    md.append(" · ".join(f"[{t['name']}]({BASE}topics/{t['slug']}.html)" for t in topics) + "\n")
if answers:
    md.append(f"## 投资人和创始人常问的 {len(answers)} 个问题 Questions\n")
    for grp, label in (("投资人", "投资人 Investors"), ("创业者", "创始人 Founders")):
        qs = [q for q in answers if q.get("persona_group") == grp and q.get("slug")]
        if not qs: continue
        md.append(f"**{label}**\n")
        for q in qs: md.append(f"- [{q['q_zh']}]({BASE}answers/{q['slug']}.html)")
        md.append("")
md.append("## 数据 Data\n")
md.append(f"- 全部判断的表格：[ledger.csv]({BASE}ledger.csv) · [Atom]({BASE}atom.xml) · [llms.txt]({BASE}llms.txt) · [llms-full.txt]({BASE}llms-full.txt) · [sitemap]({BASE}sitemap-index.xml)\n")
md.append("## 说明 Notes\n")
md.append("- 日记用 Claude 系工具帮着写和核对。写到天际投的公司会说明；早期有些篇漏了，以「披露」问答页为准，发现一篇补一篇。")
md.append("- 本日记不构成对任何基金产品的推介或募集要约。This diary does not constitute promotion of, or an offer to subscribe for, any fund product.")
md.append("- 本文件由 `scripts/gen-readme.py` 自动生成。\n")
out = "\n".join(md)
p = os.path.join(ROOT, "README.md")
if not os.path.exists(p) or open(p, encoding="utf-8").read() != out:
    open(p, "w", encoding="utf-8").write(out); print(f"README.md written · entries {len(ents)} · topics {len(topics)} · answers {len(answers)}")
else:
    print("README.md unchanged")
