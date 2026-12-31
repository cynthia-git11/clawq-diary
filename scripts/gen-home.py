#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Homepages index.html / en.html / ja.html (2026-12-31 relaunch): the newest entry in full, the wall of public calls, three misses, recent entries,
the founder block, about. Generated — edit data/home.json, data/founders.json, data/plain.json or scripts/site_brand.py, not the pages.
Reads timeline.html (cards), timeline-en.html / timeline-ja.html (rows), data/{plain,home,founders,ledger,entries-en-map}.json. Deterministic, no network.
Contract (geo-check.py check 14): no id="entry-N"; < 400 KB; canonical = own address; JSON-LD defines #cynthia and #blog; the newest entry is linked as
entries/N.html; the gen-home:hash script forwards links written before the homepage split. Usage: [CLAWQ_ROOT=…] python3 gen-home.py [--root DIR]"""
import html, json, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_brand as SB, plain as PL, entry_dates as ED
ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else os.environ.get("CLAWQ_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = SB.BASE; esc = SB.esc; t = lambda s: html.escape(s or "", quote=False)
def rd(f): return open(os.path.join(ROOT, f), encoding="utf-8").read()
def wr(f, s):
    p = os.path.join(ROOT, f)
    if os.path.exists(p) and open(p, encoding="utf-8").read() == s: return 0
    open(p, "w", encoding="utf-8").write(s); return 1
J = lambda f: json.loads(rd(f))
zh_src, en_src, ja_src = rd("timeline.html"), rd("timeline-en.html"), rd("timeline-ja.html")
CARDS = PL.cards(zh_src); P = PL.load(ROOT); H = J("data/home.json"); F = J("data/founders.json"); L = J("data/ledger.json")
EN = {int(k): v for k, v in J("data/entries-en-map.json").items()}
latest = max(c["n"] for c in CARDS); assert CARDS[0]["n"] == latest and len(CARDS) > 150, "timeline.html: cards not newest first"
plain = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
short = lambda s: re.split(r" — |——", s)[0].strip()
def rows(src):
    """{Day: [(title, rest)]} of an English / Japanese list, in page order"""
    o = {}
    for a, b in re.findall(r'<span class="erow-date">(.*?)</span>\s*<span class="erow-title">(.*?)</span>', src, re.S):
        m = re.search(r"Day (\d+)", a); s = plain(b); k = re.split(r" — |——", s, maxsplit=1)
        o.setdefault(int(m[1]) if m else None, []).append((k[0].strip(), k[1].strip() if len(k) > 1 else ""))
    return o
RJ = rows(ja_src)
def en_title(n):
    p = P.get(n, {}).get("en")
    if p: return p["title"]
    m = re.search(r'<span class="erow-title">((?:(?!</span>).)*)</span>(?:(?!</div>).)*href="entries/en/%d\.html"' % n, en_src, re.S)
    return short(plain(m[1])) if m else ""
def ja_title(c):
    p = P.get(c["n"], {}).get("ja")
    if p: return p["title"]
    r = RJ.get(c["day"]) or []
    return r[0][0] if len(r) == 1 else ""
MON = "January February March April May June July August September October November December".split()
def day(d, lang, year=False):
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", d)
    if not m: return d
    y, mo, da = m[1], int(m[2]), int(m[3])
    return f"{MON[mo-1]} {da}" + (f", {y}" if year else "") if lang == "en" else (f"{y}年" if year else "") + f"{mo}月{da}日"
CALL = {}
for c in L["calls"]: CALL.setdefault(c["entry"], c)
ORD = ["verified", "corrected", "partly", "open", "unresolvable"]
UI = {"zh": dict(no="第 {} 篇", more="来源、怎么算我错、利益披露", all="全部 {} 篇", recent="最近写的", fb="在做 AI 公司？先写五句话", send="写给天际", how="先看写什么、不写什么", about="谁在写", key="点一格看看", read="看这篇", next="{} 到期", later="后来", media="媒体与研究联系", bio="张倩简介", late=" · 补记", cta="在做 AI 公司？写给我"),
      "en": dict(no="Entry {}", more="Sources, what would prove me wrong, disclosures", all="All {} English entries", recent="Recent entries", fb="Building an AI company? Start with five lines", send="Write to FutureX", how="What to put in, what to leave out", about="Who writes this", key="Pick a square", read="Read the entry", next="settles {}", later="What happened", media="Media and research", bio="Cynthia’s bio", late=" · written later", cta="Building in AI? Write to me"),
      "ja": dict(no="第{}回", more="出典・反証条件・利害関係の開示（中国語）", all="全{}回（中国語）", recent="最近の記事", rec_s="記事の本文は英語と中国語です。", fb="AIの会社をつくっている方へ。まずは5行で", send="FutureXに送る", how="書くこと、書かないこと（英語）", about="書いている人", key="マスを選んでください", read="記事を読む", next="{}に答え合わせ", later="その後", media="取材・調査のご連絡", bio="プロフィール", late=" · 後日執筆", cta="AIで起業している方へ")}
JA_H1 = ' style="word-break:keep-all;overflow-wrap:anywhere"'
OLD = ["diary", "timeline", "archive-toc", "entry-stats", "gallery", "newsletter", "channels", "community", "manifesto", "firm", "invest"]
def hash_js(tl, en=False):
    return ("<script>/* gen-home:hash — links written before the homepage split */(function(){var h=location.hash.slice(1),m=/^entry-0*(\\d+)$/.exec(h);"
            + (f"var E={json.dumps(sorted(EN), separators=(',', ':'))};" if en else "") + f"if(m&&+m[1]<={latest})location.replace('entries/'+" + ("(E.indexOf(+m[1])>=0?'en/':'')+" if en else "") + "m[1]+'.html'+location.search);"
            f"else if({json.dumps(OLD)}.indexOf(h.split('?')[0])>=0)location.replace('{tl}'+location.search);}})();</script>")
def link(n, lang): return EN[n] if lang in ("en", "ja") and n in EN else f"entries/{n}.html"
WRITTEN = {}   # backfills: entry number → the day it was written (scripts/entry_dates.py)
for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>', zh_src):
    j = zh_src.find('<div id="entry-', m.end()); b = zh_src[m.start(): j if j > 0 else len(zh_src)]
    dt = ED.strip((re.search(r'<div class="entry-date">(.*?)</div>', b, re.S) or [None, ""])[1])
    w = ED.backfill_written(b, dt, ED.entry_date_d(dt))
    if w: WRITTEN[int(m[1])] = w
def wall_claim(c, lang):
    n = c["entry"]; p = P.get(n) or {}
    if lang == "zh":
        if c["status"] == "corrected" and n in SB.ZH_WALL: return SB.ZH_WALL[n]
        if p: return p["title"] + (("" if p["title"][-1] in "。？！" else "。") + p["hook"] if p.get("hook") else "")
        return PL.short_title(n, next(x["title"] for x in CARDS if x["n"] == n))
    if c["status"] == "corrected" and n in SB.EN_WRONG: return (SB.EN_WRONG if lang == "en" else SB.JA_WRONG)[n]
    en = (p.get("en") or {}).get("title") or SB.EN_WALL.get(n) or en_title(n)
    if lang == "ja": return (p.get("ja") or {}).get("title") or en
    return en
def st(n, lang, always=False):
    c = CALL.get(n)
    if not c or (c["status"] == "open" and not always): return ""
    a, b = SB.STATUS[lang][c["status"]]; return f'<span class="st {c["status"]}">{a + " " if a else ""}{b}</span>'
def page(lang):
    u = UI[lang]; h = H[lang]; f = F.get(lang) or F["en"]; own = BASE + SB.HOME[lang]; tl = {"zh": "timeline.html", "en": "timeline-en.html", "ja": "timeline-ja.html"}[lang]
    who = {"zh": "张倩", "en": "Cynthia Zhang", "ja": "張倩 Cynthia Zhang"}[lang]
    c0 = CARDS[0]; p0 = P.get(latest, {}); title, hook, body, quote = PL.view(c0, P)
    if lang == "en":
        e = p0.get("en") or {}; title, hook, quote = e.get("title") or en_title(latest) or title, e.get("hook", ""), ""
        body = e.get("body") or []
    elif lang == "ja":
        j = p0.get("ja") or {}; title, hook, quote = j.get("title") or ja_title(c0) or title, j.get("hook", ""), ""; body = j.get("body") or [hook]
    text = "".join(f"<p>{t(x)}</p>" for x in body if x) + (f'<p class="qt">{t(quote)}</p>' if quote else "")
    cover = (f'<main><section class="w cv"><article class="cv-t"><p class="cv-m"><time datetime="{c0["date"]}">{day(c0["date"], lang, True)}</time> · {u["no"].format(latest)}</p>'
             f'<h1{JA_H1 if lang == "ja" else ""}><a href="{link(latest, lang)}">{re.sub("(?<=[、。は])", "<wbr>", t(title)) if lang == "ja" else t(title)}</a></h1>{text}<p class="cv-more"><a href="{link(latest, lang)}">{u["more"]} →</a></p></article>'
             f'<div class="pp"><img src="assets/portrait-cover.jpg" width="800" height="1000" alt="{who}" />'
             f'<p class="pp-n">{who}</p><p class="pp-l">{t(h["tagline"])}</p><a class="btn" href="{"founders.html" if lang == "zh" else "founders-en.html"}">{u["cta"]}</a></div></section>')
    calls = sorted(L["calls"], key=lambda c: c["entry"]); n_c = len(calls); n_b = sum(1 for c in calls if c["backfill"]); cnt = {k: sum(1 for c in calls if c["status"] == k) for k in ORD}
    key = "".join(f'<li><span class="sq {k}" aria-hidden="true">{SB.STATUS[lang][k][0]}</span>{SB.STATUS[lang][k][1]} <b>{cnt[k]}</b></li>' for k in ORD)
    sq = []
    for c in calls:
        s, w = SB.STATUS[lang][c["status"]]; n = c["entry"]
        claim = wall_claim(c, lang); assert claim, f"wall: no {lang} claim for ENTRY {n}"
        due = next((d for d in (c.get("resolve_dates") or []) if d >= L["updated"]), "") if c["status"] == "open" else ""
        k = c.get("correction_entry") if c["status"] == "corrected" else None
        data = f' data-d="{day(c["written_date"] or c["event_date"], lang, True)}" data-c="{esc(claim)}"' + (f' data-n="{esc(u["next"].format(day(due, lang, True)))}"' if due else "") + (f' data-k="{link(k, lang)}"' if k else "")
        sq.append(f'<a class="sq {c["status"]}" href="{link(n, lang)}" aria-label="{esc(w)}{": " if lang == "en" else "："}{esc(claim if lang == "en" else claim[:60])}"{data}>{s}</a>')
    wall = (f'<section class="lg"><div class="w"><h2 class="h2">{t(h["ledger_title"])}</h2><p class="lede">{t(h["ledger_intro"].replace("{n}", str(n_c)).replace("{b}", str(n_b)))}</p><ul class="lg-key">{key}</ul>'
            f'<div class="lg-g" id="wall">{"".join(sq)}</div><div class="lg-p" id="wall-p" aria-live="polite"><p class="lg-s">{u["key"]}</p></div></div></section>')
    later = lambda m: f' · <a href="{link(m["k"], lang)}">{u["later"]}</a>' if m.get("k") else ""
    miss = (f'<section class="w ms"><h2 class="h2">{t(h["wrong_title"])}</h2><p class="lede">{t(h["wrong_intro"])}</p><ol>'
            + "".join(f'<li><h3><a href="{link(m["n"], lang)}">{t(m["title"])}</a></h3><p>{t(m["text"])}</p><p class="ms-d">{t(m["when"])}{later(m)}</p></li>' for m in h["misses"]) + "</ol></section>")
    li = []
    for c in CARDS[1:]:
        if len(li) == 10: break
        n = c["n"]
        if lang == "zh": tt, hk = PL.view(c, P)[:2]
        elif lang == "en": tt, hk = en_title(n), (P.get(n, {}).get("en") or {}).get("hook", "")
        else: tt, hk = ja_title(c), (P.get(n, {}).get("ja") or {}).get("hook", "")
        if lang == "zh" and n not in P: tt = PL.short_title(n, tt)
        if not tt: continue
        li.append((c, tt, f'<li><time datetime="{c["date"]}">{day(c["date"], lang)}{u["late"] if n in WRITTEN else ""}</time><div><a href="{link(n, lang)}">{t(tt)}</a>{st(n, lang)}{f"<p>{t(hk)}</p>" if hk else ""}</div></li>'))
    total = len(CARDS) if lang != "en" else len(EN)
    rec = f'<section class="w rc"><h2 class="h2">{u["recent"]}</h2>{"<p class=lede>" + u["rec_s"] + "</p>" if u.get("rec_s") else ""}<ul class="ls">{"".join(x[2] for x in li)}</ul><p class="more"><a href="{"entries/en/" if lang == "en" else "entries/"}">{u["all"].format(total)} →</a></p></section>'
    asks = "".join("<li>" + t(x["ask"]) + "</li>" for x in f["letter"])
    about = "".join("<p" + (' style="margin-top:14px"' if i == 0 else "") + ">" + t(x) + "</p>" for i, x in enumerate(h["about"]))
    chans = {"zh": "视频号、公众号、X、领英", "en": "X, LinkedIn, YouTube and more", "ja": "X・LinkedIn・YouTube"}[lang]
    fb = (f'<section class="fb"><div class="w"><div><h2 class="h2">{u["fb"]}</h2><p class="lede">{t(f["intro"][-1])}</p><a class="btn" href="{esc(f["send"]["form_url"])}">{u["send"]}</a>'
          f'<p class="fb-o"><a href="{"founders.html" if lang == "zh" else "founders-en.html"}">{u["how"]} →</a></p></div><ol>{asks}</ol></div></section>')
    at = (f'<section class="w at"><div><h2 class="h2">{u["about"]}</h2>{about}</div>'
          f'<div class="at-r"><p style="margin-top:14px"><a href="{SB.ABOUT}">{u["bio"]}</a></p><p><a href="{SB.MEDIA["zh" if lang == "zh" else "en"]}">{u["media"]}</a></p><p><a href="{SB.FOLLOW}">{chans}</a></p></div></section></main>')
    js = """<script>(function(){var g=document.getElementById("wall"),p=document.getElementById("wall-p"),on=null;if(!g)return;
function show(a){if(on===a)return;if(on)on.classList.remove("on");on=a;a.classList.add("on");var s=a.getAttribute("aria-label").split(/：|: /)[0];p.textContent="";
var h=document.createElement("p");h.className="lg-s";var b=document.createElement("b");b.textContent=s;h.appendChild(b);h.appendChild(document.createTextNode(" · "+a.dataset.d+(a.dataset.n?" · "+a.dataset.n:"")));p.appendChild(h);
var c=document.createElement("p");c.textContent=a.dataset.c;p.appendChild(c);var r=document.createElement("p");[[a.href,"%s"],[a.dataset.k,"%s"]].forEach(function(x,i){if(!x[0])return;if(i)r.appendChild(document.createTextNode("　"));var l=document.createElement("a");l.href=x[0];l.textContent=x[1]+" →";r.appendChild(l);});p.appendChild(r);}
var touch=false;g.addEventListener("pointerdown",function(e){touch=e.pointerType!=="mouse";});g.addEventListener("pointerover",function(e){if(e.pointerType==="mouse"&&e.target.matches("a"))show(e.target);});g.addEventListener("focusin",function(e){if(e.target.matches("a"))show(e.target);});
g.addEventListener("click",function(e){if(touch&&e.target.matches("a")){e.preventDefault();show(e.target);}});var w=g.querySelectorAll(".corrected");if(w.length)show(w[w.length-1]);})();</script>""" % (u["read"], u["later"])
    desc = {"zh": f"{SB.ONE_LINE['zh']}公开写下 {n_c} 个 AI 判断，{cnt['verified']} 个对，{cnt['corrected']} 个错，错的留在墙上。最新一篇：{title}",
            "en": f"Cynthia Zhang, founder of FutureX Capital, on AI companies. {n_c} public calls: {cnt['verified']} right, {cnt['corrected']} wrong, all still on the wall. Latest: {title}",
            "ja": f"FutureX Capital創業者・張倩のAI投資日記。公の判断{n_c}件のうち当たり {cnt['verified']}、外れ {cnt['corrected']}。最新：{title}"}[lang]
    head_t = {"zh": f"{SB.NAME['zh']}：AI 投资人的公开判断和认错", "en": f"{SB.NAME['en']}: an AI investor’s public calls, marked right or wrong", "ja": f"{SB.NAME['ja']}：AI投資家の公開判断と答え合わせ"}[lang]
    ld = {"@context": "https://schema.org", "@graph": [SB.PERSON, {**SB.BLOG, "inLanguage": {"zh": "zh-CN", "en": "en", "ja": "ja"}[lang], "description": h["tagline"], "image": SB.og()},
          {"@type": "WebSite", "@id": f"{BASE}#site", "name": SB.NAME["zh"], "alternateName": [SB.NAME["en"]] + SB.OLD_NAMES, "url": BASE, "publisher": {"@id": f"{BASE}#cynthia"}},
          {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "url": BASE + link(k, lang), "name": nm} for i, (k, nm) in enumerate([(latest, title)] + [(x[0]["n"], x[1]) for x in li[:9]], 1)]}]}
    alts = "".join(f'<link rel="alternate" hreflang="{a}" href="{BASE}{b}" />' for a, b in (("zh-CN", ""), ("en", "en.html"), ("ja", "ja.html"), ("x-default", "")))
    return f"""<!DOCTYPE html>
<html lang="{ {'zh': 'zh-CN', 'en': 'en', 'ja': 'ja'}[lang]}">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />
  {hash_js(tl, lang == "en")}
  <title>{t(head_t)}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{own}" />{alts}
  <meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large" />
  <meta property="og:type" content="website" /><meta property="og:url" content="{own}" /><meta property="og:site_name" content="{esc(SB.NAME[lang])}" /><meta property="og:title" content="{esc(title)}" /><meta property="og:description" content="{esc(h['tagline'])}" /><meta property="og:image" content="{SB.og(latest)}" /><meta property="og:image:width" content="1200" /><meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" /><meta name="twitter:creator" content="@cynthiazhang17" />
{SB.head(0, lang)}
  <link rel="manifest" href="manifest.json" />
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
{SB.masthead(0, lang)}
{cover}
{wall}
{miss}
{rec}
{fb}
{at}
{SB.footer(0, lang)}
{js}
{SB.tracker(0)}
</body>
</html>
"""
n = sum(wr(f, page(l)) for f, l in (("index.html", "zh"), ("en.html", "en"), ("ja.html", "ja")))
print(f"OK · homepages written {n} · newest ENTRY {latest} · calls {len(L['calls'])}")
