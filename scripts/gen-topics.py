#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GEO: entity hub pages — one URL per company/theme, aggregating every ENTRY that mentions it.

Input : data/topics.json  [{slug, name, name_en, aliases[], blurb(optional, verified prose), blurb_en(optional),
                           entities(optional: holdings-record names for the disclosure), disclosure(optional, non-holdings only)}]
Reads : timeline.html (entries), theses.html (ledger cards), holdings.json via scripts/holdings_lib.py (every holdings sentence:
        fixed table, TOPIC_ENTITIES[slug] + the topic's entities; names not in the record are printed as PENDING and nothing
        is said about holding them — no fallback sentence)
Writes: topics/<slug>.html, topics/index.html, sitemap-topics.xml (robots.txt Sitemap line added if missing), and the llms.txt
        topic-hub list (only its own <!-- gen:topics --> block, through scripts/llms_sections.py: the topics index rows)
Matching: a topic's name / aliases must appear in the entry outside its 利益披露 clauses (a company named only in the disclosure
        is not a mention) and outside dated 「更新」 footnote notes.

Machine dates (2026-11-22, scripts/machine_dates.py): hasPart datePublished is a backfill's written date (else the entry date), the
page's dateModified and sitemap lastmod the latest such date among its entries; the visible lists keep the event date.
Deterministic: the timeline items are the entry's own title + first sentence (verbatim, no paraphrase);
the optional blurb is the only authored prose and must be verified before it lands in data/topics.json.
Guard: a banned disclosure phrase in any rendered page → exit 1 before anything is written (a clause quoted verbatim from
ENTRY 131–139 is exempt).
Usage: python3 scripts/gen-topics.py [--root DIR] [--dry]   (root: --root, else $CLAWQ_ROOT)
"""
import re, os, sys, json, html, shutil, tempfile

BASE = "https://cynthia-git11.github.io/clawq-diary/"
ROOT = os.environ.get("CLAWQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if "--root" in sys.argv: ROOT = sys.argv[sys.argv.index("--root") + 1]
DRY = "--dry" in sys.argv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True   # no scripts/__pycache__ in the repo
import holdings_lib as HL
import site_brand as SB, plain as PL
import llms_sections as LS
import entry_dates as ED
import topic_match
HOLD = HL.load()
if DRY:
    W = tempfile.mkdtemp(prefix="topics-")
    for f in ["timeline.html", "theses.html", "robots.txt", "llms.txt"]:
        if os.path.exists(os.path.join(ROOT, f)): shutil.copy(os.path.join(ROOT, f), W)
    os.makedirs(os.path.join(W, "data")); shutil.copy(os.path.join(ROOT, "data/topics.json"), os.path.join(W, "data"))
    ROOT = W
def rd(f): return open(os.path.join(ROOT, f), encoding="utf-8").read()
def wr(f, s):
    p = os.path.join(ROOT, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(s)
def strip(s): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()
def esc(s): return html.escape(s, quote=True)

topics = json.load(open(os.path.join(ROOT, "data/topics.json"), encoding="utf-8"))
idx = rd("timeline.html"); th = rd("theses.html")
if idx.count('<div id="entry-') < 150: raise SystemExit("timeline.html holds no diary cards — wrong source page?")

def block_at(s, start):
    i = start; depth = 0; tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
    while True:
        m = tag.search(s, i); depth += -1 if m.group(1) else 1; i = m.end()
        if depth == 0: return i
entries = []; ORIG = []
for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>', idx):
    n = int(m.group(1)); blk = idx[m.start():block_at(idx, m.start())]
    if 131 <= n <= 139: ORIG.append(html.unescape(strip(blk)))
    title = strip((re.search(r'<h3 class="entry-title">(.*?)</h3>', blk, re.S) or [None, ""])[1])
    date_txt = strip((re.search(r'<div class="entry-date">(.*?)</div>', blk, re.S) or [None, ""])[1]).replace(" ¶", "")
    dm = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", date_txt); ym = re.search(r"(\d{4})年(\d{1,2})月", date_txt)
    date_d = f"{dm.group(1)}-{int(dm.group(2)):02d}-{int(dm.group(3)):02d}" if dm else (f"{ym.group(1)}-{int(ym.group(2)):02d}" if ym else "")
    body = (re.search(r'<div class="entry-body">(.*?)$', blk, re.S) or [None, ""])[1]
    paras = [strip(p) for p in re.findall(r"<p>(.*?)</p>", body, re.S)]
    first = re.split(r"(?<=[。！？])", paras[0])[0] if paras else ""
    quote = strip((re.search(r'<div class="entry-quote">(.*?)</div>', body, re.S) or [None, ""])[1])
    text = ED.topic_text(blk)   # 利益披露 clauses and dated 「更新」 notes are not mentions (scripts/entry_dates.py, shared with gen-entry-pages.py)
    # written date of a backfill (补记): scripts/entry_dates.py written_of, the rule gen-ledger.py and the machine timestamps use
    try: written = ED.backfill_written(blk, date_txt, date_d)
    except ValueError as _e: print(f"gen-topics FAILED: ENTRY {n}: {_e}"); sys.exit(1)
    entries.append(dict(n=n, title=title, date_txt=date_txt, date_d=date_d, first=first, quote=quote, text=text,
                        written=written, pub=written or date_d))   # pub: publication date for machine timestamps (scripts/machine_dates.py)
entries.sort(key=lambda e: -e["n"])

# ledger cards: (claim text, badge, entry n)
cards = []
for m in re.finditer(r'<div class="call"[^>]*>(.*?)</div>\s*</div>\s*</div>', th, re.S):   # cards carry id="call-N" since 2026-11-21 (gen-ledger.py)
    c = m.group(1); n = re.search(r'(?:(?:index|timeline)\.html#entry-|entries/)(\d+)(?:\.html)?"', c); claim = re.search(r'<div class="claim"><a[^>]*>(.*?)</a>', c, re.S); badge = re.search(r'<span class="badge[^"]*">(.*?)</span>', c, re.S)
    when = re.search(r'<div class="when"><b>([^<]*)</b>', c)
    if n and claim: cards.append(dict(n=int(n.group(1)), claim=strip(claim.group(1)), badge=strip(badge.group(1)) if badge else "", when=when.group(1) if when else ""))

PLAIN = PL.load(ROOT)
strip_t = lambda e: PLAIN[e["n"]]["title"] if e["n"] in PLAIN else PL.short_title(e["n"], html.unescape(e["title"]))
hook_t = lambda e: PLAIN[e["n"]].get("hook", "") if e["n"] in PLAIN else html.unescape(e["first"])

def match(t, e):
    return topic_match.matches(t, e["text"])   # ASCII aliases on word boundaries, 字节 not the byte unit (scripts/topic_match.py)

ans_p = os.path.join(ROOT, "data/answers.json")
answers = json.load(open(ans_p, encoding="utf-8")) if os.path.exists(ans_p) else []
made = []; PENDING = []; OUT = {}
for t in topics:
    hits = [e for e in entries if match(t, e)]
    if len(hits) < t.get("min_entries", 3): continue
    hit_ns = {e["n"] for e in hits}; lcards = [c for c in cards if c["n"] in hit_ns]
    url = f"{BASE}topics/{t['slug']}.html"
    # machine timestamps: an entry is dated by its publication date (a backfill's written date); the page changed when the latest one landed
    last_pub = max((e["pub"] for e in hits), key=lambda d: d if len(d) == 10 else d + "-01")
    desc = t.get("blurb") or f"张倩写过 {len(hits)} 篇提到 {t['name']} 的日记，新的在前，说对说错都标着。"
    if len(desc) > 150: desc = desc[:147] + "…"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url, "url": url, "name": f"{t['name']} · {SB.NAME['zh']}", "description": desc, "inLanguage": "zh-CN",
         "about": ({"@type": "Organization", "name": t["name"], "alternateName": t.get("aliases", [])[:6], "url": t["url"]} if t.get("url") else {"@type": "Thing", "name": t["name"], "alternateName": t.get("aliases", [])[:6]}),
         "isPartOf": {"@id": f"{BASE}#blog"}, "dateModified": last_pub,
         "hasPart": [{"@type": "BlogPosting", "@id": f"{BASE}entries/{e['n']}.html", "headline": strip_t(e), "datePublished": e["pub"]} for e in hits]},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": SB.NAME["zh"], "item": BASE}, {"@type": "ListItem", "position": 2, "name": "主题", "item": f"{BASE}topics/"}, {"@type": "ListItem", "position": 3, "name": t["name"], "item": url}]}]}
    st_of = {c["n"]: c["badge"][:1] for c in lcards}; KEY = {"✓": "verified", "✗": "corrected", "◐": "partly", "⊘": "unresolvable"}
    def mark(n):
        k = KEY.get(st_of.get(n, "")); return f'<span class="st {k}">{SB.STATUS["zh"][k][0]} {SB.STATUS["zh"][k][1]}</span>' if k else ""
    rows = "\n".join(f'<li><span class="ls-d">{esc(e["date_d"] or e["date_txt"])}</span><div><a href="../entries/{e["n"]}.html">{esc(strip_t(e))}</a>{mark(e["n"])}' + (f'<p>{esc(hook_t(e))}</p>' if hook_t(e) else "") + "</div></li>" for e in hits)
    n_ok = sum(v == "✓" for v in st_of.values()); n_bad = sum(v == "✗" for v in st_of.values())
    score = "，".join(x for x in [f"{n_ok} 条说对了" if n_ok else "", f"{n_bad} 条说错了" if n_bad else ""] if x)
    blurb = f'  <p class="sub">{esc(t["blurb"])}</p>' if t.get("blurb") else ""
    hs, pend = HL.statement(HOLD, HL.TOPIC_ENTITIES.get(t["slug"], []) + t.get("entities", []), True)
    PENDING.extend(f"PENDING disclosure topic {t['slug']}: {p}" for p in pend)
    extra = t.get("disclosure") or ""
    if re.search(r"天际|FutureX", extra) or HL.banned_hits(extra):     # holdings wording comes only from holdings.json
        print(f"WARN topics.json {t['slug']}: disclosure carries holdings wording — ignored"); extra = ""
    head = "本日记由 Claude 系工具写作与核实"
    if re.match(r"本日记由 Claude 系工具写作(与核实)?，", extra): head += "，" + re.sub(r"^本日记由 Claude 系工具写作(与核实)?，", "", extra); extra = ""   # a Claude sentence stays with its subject
    disc = "利益披露：" + "；".join([head] + hs + ([extra] if extra else [])) + "。"
    qa = [q for q in answers if t["slug"] in q.get("topics", [])]
    qblock = ("<h2>相关问题</h2>\n<ul class=\"ls ls-q\">" + "".join(f'<li><div><a href="../answers/{q["slug"]}.html">{esc(q["q_zh"])}</a></div></li>' for q in qa) + "</ul>\n") if qa else ""
    OUT[f"topics/{t['slug']}.html"] = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(t['name'])}：写过的 {len(hits)} 篇 · {SB.NAME['zh']}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{url}" />
  <meta name="robots" content="index,follow,max-snippet:-1" />
  <meta property="og:type" content="website" /><meta property="og:title" content="{esc(t['name'])}：张倩写过的 {len(hits)} 篇" /><meta property="og:description" content="{esc(desc)}" /><meta property="og:url" content="{url}" /><meta property="og:image" content="{SB.og()}" />
{SB.head(1)}
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
  </script>
</head>
<body>
{SB.masthead(1, "zh", "", [("EN", "../en.html", "en")])}
<main class="pg">
<h1>{esc(t['name'])}</h1>
<p class="sub">我写过 {len(hits)} 篇提到它的日记{("，" + str(len(lcards)) + " 条判断挂着账") if lcards else ""}{("，其中 " + score) if score else ""}。</p>
{blurb}
<ul class="ls">
{rows}
</ul>
{qblock}<div class="folds"><details class="fold"><summary>利益披露</summary><div class="fold-in"><p>{esc(disc)}</p></div></details></div>
<p class="more"><a href="./">其他公司和议题 →</a></p>
{SB.author_box(1)}
</main>
{SB.footer(1)}
{SB.tracker(1)}
</body>
</html>
"""
    made.append(dict(slug=t["slug"], name=t["name"], name_en=t.get("name_en", ""), n=len(hits), last=hits[0]["date_d"], last_written=hits[0]["written"], last_pub=last_pub))

rows = "\n".join(f'<li><span class="ls-d">{m["n"]} 篇</span><div><a href="{m["slug"]}.html">{esc(m["name"])}</a>{("<p>" + esc(m["name_en"]) + "</p>") if m["name_en"] and m["name_en"] not in m["name"] else ""}</div></li>' for m in made)
OUT["topics/index.html"] = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>按公司和议题找 · {SB.NAME['zh']}</title>
  <meta name="description" content="{esc('、'.join(m['name'] for m in made[:10]))} 等 {len(made)} 个公司和议题，张倩写过的日记各列一页。" />
  <link rel="canonical" href="{BASE}topics/" /><meta name="robots" content="index,follow" /><meta property="og:image" content="{SB.og()}" />
{SB.head(1)}
  <script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{SB.NAME['zh']} · 按公司和议题", "url": f"{BASE}topics/", "inLanguage": "zh-CN", "hasPart": [{"@type": "CollectionPage", "@id": f"{BASE}topics/{m['slug']}.html", "name": m["name"]} for m in made]}, ensure_ascii=False)}</script>
</head>
<body>
{SB.masthead(1, "zh", "", [("EN", "../en.html", "en")])}
<main class="pg">
<h1>按公司和议题找</h1>
<p class="sub">一家公司或一个议题一页，我写过的都列在里面，新的在前。</p>
<ul class="ls">
{rows}
</ul>
{SB.author_box(1)}
</main>
{SB.footer(1)}
{SB.tracker(1)}
</body>
</html>
"""
for p in PENDING: print(p)
bad = [(f, h) for f, s in OUT.items() for h in HL.banned_hits(html.unescape(strip(s)), " ".join(ORIG))]
for f, h in bad: print(f"  ✗ banned phrase in {f}: {h}")
if bad: print("gen-topics FAILED: banned disclosure phrase in output — nothing written"); sys.exit(1)
# llms.txt topic hubs: the same rows as topics/index.html (name · other names — entries · latest date), built before anything is
# written (LS.put refuses a block carrying a buildN.py anchor)
def _alt(m):
    en, nm = m["name_en"], m["name"]
    if not en or en in nm: return ""                                  # 「Mistral AI」「英伟达 NVIDIA」: nothing new to add
    return " · " + (en[len(nm) + 3:] if en.startswith(nm + " · ") else en)   # 「Anthropic · Claude」 → 「Claude」
_ll = _ll2 = None
if os.path.exists(os.path.join(ROOT, "llms.txt")):
    _rows = [f"- [{m['name']}]({BASE}topics/{m['slug']}.html){_alt(m)} — {m['n']} 篇 · 最近 {m['last']}"
             + (f"（补记，写于 {m['last_written']}）" if m["last_written"] else "") for m in made]
    _ll = rd("llms.txt")
    _ll2 = LS.put(_ll, "topics", f"## 主题页 Topic hubs\n\n{len(made)} 个公司与议题各一页（中文），列出正文提到它的全部日记（新→旧）与挂账判断的当前状态；"
                  "每行：主题 · 其他名称 — 相关日记篇数（只在利益披露里出现的不计）· 最近一篇的标注日期（补记篇为事件日，另注写作日）。"
                  f"总索引 [topics/]({BASE}topics/)，站点地图 [sitemap-topics.xml]({BASE}sitemap-topics.xml)。\n\n" + "\n".join(_rows))
else: print("WARN llms.txt not found — topic hubs not listed there")
for f, s in OUT.items(): wr(f, s)
def _lm(d): return d if len(d) == 10 else d + "-01"
urls = [f"  <url><loc>{BASE}topics/</loc><lastmod>{max(_lm(m['last_pub']) for m in made) if made else ''}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>"]
urls += [f"  <url><loc>{BASE}topics/{m['slug']}.html</loc><lastmod>{_lm(m['last_pub'])}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>" for m in made]
wr("sitemap-topics.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
rb = rd("robots.txt")
if "sitemap-topics.xml" not in rb: wr("robots.txt", rb.rstrip("\n") + f"\nSitemap: {BASE}sitemap-topics.xml\n")
if _ll2 is not None and _ll2 != _ll: wr("llms.txt", _ll2)
print(f"{'DRY RUN in ' + ROOT if DRY else 'OK'} · topics {len(made)}/{len(topics)} · " + ", ".join(f"{m['slug']}={m['n']}" for m in made))
