#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""founders.html / founders-en.html — the page a founder lands on after reading an entry. Copy: data/founders.json (author-approved
facts with their public source next to each story). Entry titles come from data/plain.json, never typed here.
Never on this page: fund products, sizes, returns, a promised reply time, a personal address. Usage: python3 scripts/gen-founders.py"""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import site_brand as SB, plain as PL
ROOT = os.environ.get("CLAWQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = json.load(open(os.path.join(ROOT, "data/founders.json"), encoding="utf-8")); P = PL.load(ROOT); esc = SB.esc
EN = json.load(open(os.path.join(ROOT, "data/entries-en-map.json"), encoding="utf-8"))
NQ = sum(1 for q in json.load(open(os.path.join(ROOT, "data/answers.json"), encoding="utf-8")) if q.get("persona_group") == "创业者")
UI = {"zh": dict(file="founders.html", letter="第一封信，五句话", letter_s="灰字是编的例子，照着写就行。写好了整段贴进表单里「你在做什么」那一格，别的格能空就空。", q="聊起来，我会先问这四个问题", off="这几种信，我会放下", st="我怎么拿主意的，三件真事", rd="写信之前，值得先读这几篇", src="出处", d="第一封信写哪五句、我会先问什么、哪些信会放下。天际资本创始人张倩写给做 AI 公司的人。"),
      "en": dict(file="founders-en.html", letter="The five lines", letter_s="The examples in grey are made up. Copy the shape, then paste all five lines into the form’s “What are you building” box. Leave the rest blank if you like.", q="Four things I’ll ask first", off="What makes me pass", st="How I decide: three true stories", rd="Worth reading before you write", src="Source", d="What to put in a first note, what I’ll ask, and what makes me pass. From Cynthia Zhang, founder of FutureX Capital, to people building AI companies.")}
for lg in ("zh", "en"):
    x, u = D[lg], UI[lg]; url = SB.BASE + u["file"]; other = UI["en" if lg == "zh" else "zh"]["file"]
    strip_eg = lambda t: re.sub(r"^(举例，非真实公司：|Made-up example, not a real company: )", "", t)
    title = lambda n: P[n]["title"] if lg == "zh" else P[n]["en"]["title"]
    link = lambda n: f"entries/{n}.html" if lg == "zh" else EN[str(n)]
    form = f'<a class="btn" href="{esc(x["send"]["form_url"])}">{esc(x["send"]["form_label"])}</a><a class="how" href="{esc(x["send"]["how_url"])}">{esc(x["send"]["how_label"])} →</a>'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": url, "url": url, "name": x["title"], "description": u["d"], "inLanguage": "zh-CN" if lg == "zh" else "en", "isPartOf": {"@id": f"{SB.BASE}#blog"},
         "author": {"@id": f"{SB.BASE}#cynthia"}, "datePublished": "2026-12-31", "audience": {"@type": "Audience", "audienceType": "AI startup founders"}}, SB.PERSON, SB.BLOG]}
    page = f"""<!DOCTYPE html>
<html lang="{'zh-CN' if lg == 'zh' else 'en'}">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(x['title'])} · {SB.NAME[lg]}</title>
  <meta name="description" content="{esc(u['d'])}" />
  <link rel="canonical" href="{url}" />
  <link rel="alternate" hreflang="zh-CN" href="{SB.BASE}founders.html" /><link rel="alternate" hreflang="en" href="{SB.BASE}founders-en.html" /><link rel="alternate" hreflang="x-default" href="{SB.BASE}founders.html" />
  <meta name="robots" content="index,follow,max-snippet:-1" />
  <meta property="og:type" content="website" /><meta property="og:title" content="{esc(x['title'])}" /><meta property="og:description" content="{esc(u['d'])}" /><meta property="og:url" content="{url}" /><meta property="og:image" content="{SB.og('founders' if lg == 'zh' else 'en-founders')}" />
  <meta name="twitter:card" content="summary_large_image" />
{SB.head(0, lg)}
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
  </script>
</head>
<body>
{SB.masthead(0, lg, 'founders', [("EN" if lg == "zh" else "中文", other, "en" if lg == "zh" else "zh-CN")])}
<main class="pg">
<h1>{esc(x['title'])}</h1>
<div class="fd-in"><img src="assets/portrait-160.jpg" width="80" height="80" alt="{'张倩' if lg == 'zh' else 'Cynthia Zhang'}" /><div>{"".join(f'<p class="big">{esc(t)}</p>' for t in x['intro'])}</div></div>
<h2>{esc(u['letter'])}</h2>
<p class="sub">{esc(u['letter_s'])}</p>
<ol class="fl">{"".join(f'<li><b>{esc(i["ask"])}</b><p class="eg">{esc(strip_eg(i["example"]))}</p></li>' for i in x['letter'])}</ol>
<div class="sendb">{form}</div>
<h2>{esc(u['st'])}</h2>
{"".join(f'<div class="sy"><h3>{esc(i["title"])}</h3><p>{esc(i["text"])}</p><p class="src">{esc(u["src"])}{"：" if lg == "zh" else ": "}<a href="{esc(i["source_url"])}">{esc(i["source_label"])}</a></p></div>' for i in x['stories'])}
<h2>{esc(u['q'])}</h2>
<ul class="qa">{"".join(f'<li><b>{esc(i["q"])}</b><p>{esc(i["why"])}</p></li>' for i in x['questions'])}</ul>
<h2>{esc(u['off'])}</h2>
<ul class="tn">{"".join(f'<li>{esc(i)}</li>' for i in x['turnoffs'])}</ul>
<h2>{esc(u['rd'])}</h2>
<ul class="ls ls-q">{"".join(f'<li><div><a href="{link(i["n"])}">{esc(title(i["n"]))}</a><p>{esc(i["why"])}</p></div></li>' for i in x['reads'] if lg == "zh" or str(i["n"]) in EN)}</ul>
<p class="more"><a href="answers/{'' if lg == 'zh' else 'en/'}#founders">{f"做公司的人会问的 {NQ} 个问题，我都直接答了" if lg == "zh" else f"{NQ} questions founders ask, answered straight"} →</a></p>
<div class="sendb">{form}</div>
</main>
{SB.footer(0, lg)}
{SB.tracker(0)}
</body>
</html>
"""
    open(os.path.join(ROOT, u["file"]), "w", encoding="utf-8").write(page)
print("OK · founders pages 2")
