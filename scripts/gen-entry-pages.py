#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GEO: give every ENTRY its own URL.

Reads timeline.html (the single-page hub) and writes, idempotently:
  entries/<N>.html        one static page per ENTRY (same markup/classes as the hub, so main.css applies),
                          with BlogPosting + BreadcrumbList JSON-LD, canonical, og/twitter, speakable,
                          and a machine-readable breakdown of the footnote (来源｜证伪口｜口径注｜更正｜利益披露);
                          entries with a judgment-ledger card get a one-line status chip above .entry-body from data/ledger.json
                          (✗ / ◐ also get a CorrectionComment and a dated suffix on the description; title and body unchanged);
                          reader fold (2026-11-23): the footnote, the structured breakdown and the full ledger status sit in ONE
                          <details class="entry-fold"> right after the quote (scripts/entry_fold.py); the reader sees title, date,
                          body and quote first
  entries/index.html      archive list, newest first
  sitemap-entries.xml     one <url> per entry, lastmod = the page's dateModified date
  timeline.html              wraps every footnote in the reader fold (scripts/entry_fold.py; the footnote markup stays byte for byte);
                          adds a ¶ permalink inside each entry header (internal links = crawl discovery); a backfill's top-5
                          BlogPosting @graph datePublished / dateModified get its written date (scripts/machine_dates.py)
  atom.xml                per-entry page as the alternate link; a backfill's <published> / <updated> get its written date and
                          the feed <updated> follows the latest entry <updated> (entry order unchanged)
  sitemap.xml             when the newest entry is a backfill, buildN.py's page <lastmod> stamps (its event date) → its written date
  data/published-times.json  the time of day of each entry seen in the top-5 @graph, frozen (scripts/machine_dates.py)
  llms.txt                appends " · 单页 <url>" to each ENTRY list line that lacks it
  llms-full.txt           adds "URL: <url>" under each "## ENTRY N" header that lacks it; month headings follow each
                          section's own date (scripts/llms_sections.py months())
  robots.txt              adds Sitemap: line for sitemap-entries.xml if missing

Machine timestamps (2026-11-22): datePublished is the written date of a backfill (补记), else the entry date, at the frozen time of
day; the visible timeline date, Day and order stay on the event date. See scripts/machine_dates.py. A page's meta line reads
「发布 DATE」, or for a backfill 「写于 W（补记，事件日 E）」 (the English edition: "Written W (retrospective entry)", theses.html:
「补记 · 写于 W」): W is when it was written, which can be earlier than its first public commit (162–165: written 11-21, committed 11-22).
Deterministic — no LLM, nothing is paraphrased. Safe to run after every build.
Usage: python3 scripts/gen-entry-pages.py [--root DIR] [--dry]
"""
import re, os, sys, json, html, shutil, tempfile, datetime
sys.dont_write_bytecode = True   # no scripts/__pycache__ in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topic_match
from entry_dates import TODAY, entry_date_d, foot_of, foot_items, modified, ledger_dates, later_reading, topic_text, backfill_written
import llms_sections as LS
import machine_dates as MD   # datePublished / dateModified rule, backfill written dates, the frozen time of day, hub/atom post-processing
import site_brand as SB, plain as PL
import entry_fold as EF      # reader fold: the footnote behind one <details> after the quote (timeline.html and the single pages)

BASE = "https://cynthia-git11.github.io/clawq-diary/"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if "--root" in sys.argv: ROOT = sys.argv[sys.argv.index("--root") + 1]
DRY = "--dry" in sys.argv
SRC_ROOT = ROOT
if DRY:
    W = tempfile.mkdtemp(prefix="entrypages-")
    for f in ["timeline.html", "llms.txt", "llms-full.txt", "robots.txt", "sitemap.xml", "atom.xml", "assets/css/feed.css", "timeline-en.html", "timeline-ja.html", "theses.html"]:
        shutil.copy(os.path.join(ROOT, f), W)
    shutil.copytree(os.path.join(ROOT, "scripts"), os.path.join(W, "scripts"))
    ROOT = W

def rd(f): return open(os.path.join(ROOT, f), encoding="utf-8").read()
def wr(f, s):
    p = os.path.join(ROOT, f); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(s)
def strip(s): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()
def esc(s): return html.escape(s, quote=True)

idx0 = rd("timeline.html")
# reader fold first (2026-11-23): buildN.py writes the bare footnote; wrapping it here, before the blocks are read, gives the single
# pages the same wrapper in the same run. Idempotent: the wrapper is rebuilt from the footnote each time (label follows the segments).
idx, FOLDED = EF.fold_hub(idx0)

# ---------- locate every entry block (div id="entry-N" ... matching close) ----------
def block_at(s, start):
    """return end index of the div starting at s[start:] (start points at '<div')."""
    i = start; depth = 0
    tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
    while True:
        m = tag.search(s, i)
        if not m: raise ValueError("unbalanced div")
        depth += -1 if m.group(1) else 1
        i = m.end()
        if depth == 0: return i

entries = []
for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>', idx):
    n = int(m.group(1)); a = m.start(); b = block_at(idx, a)
    blk = idx[a:b]
    cat = (re.search(r'data-cat="([a-z]+)"', m.group(0)) or [None, "insight"])[1]
    title = strip((re.search(r'<h3 class="entry-title">(.*?)</h3>', blk, re.S) or [None, f"ENTRY {n}"])[1])
    date_txt = strip((re.search(r'<div class="entry-date">(.*?)</div>', blk, re.S) or [None, ""])[1])
    day = (re.search(r"Day (\d+)", date_txt) or [None, ""])[1]
    date_d = entry_date_d(date_txt)   # full date, or "2026-02" for early month-only entries
    badge = strip((re.search(r'entry-date-badge">(.*?)</span>', blk, re.S) or [None, ""])[1])
    body = (re.search(r'<div class="entry-body">(.*?)$', blk, re.S) or [None, ""])[1]
    paras = [strip(p) for p in re.findall(r"<p>(.*?)</p>", body, re.S)]
    quote = strip((re.search(r'<div class="entry-quote">(.*?)</div>', body, re.S) or [None, ""])[1])
    foot_html, foot = foot_of(blk)
    try: written = backfill_written(blk, date_txt, date_d)   # "" unless a backfill (补记): scripts/entry_dates.py written_of
    except ValueError as _e: print(f"gen-entry-pages FAILED: ENTRY {n}: {_e}"); sys.exit(1)
    entries.append(dict(n=n, a=a, b=b, blk=blk, cat=cat, title=title, date_txt=date_txt, date_d=date_d, day=day,
                        badge=badge, paras=paras, quote=quote, foot=foot, foot_html=foot_html, written=written))
entries.sort(key=lambda e: -e["n"])
assert len({e["n"] for e in entries}) == len(entries), "duplicate entry ids"
byn = {e["n"]: e for e in entries}

# datePublished (scripts/machine_dates.py): publication date = the written date of a backfill (补记), else the entry date; time of day
# frozen in data/published-times.json the first time the entry is seen in timeline.html's top-5 @graph, else 13:00 — no longer read
# from the @graph on every run (until 2026-11-22 the time jumped from the @graph's 08:00 to 13:00 once an entry left the top 5)
TIMES = MD.load_times(SRC_ROOT, idx, ROOT)
def pdate(e): return MD.pub_date(e["date_d"], e["written"])
def iso(e): return MD.pub_iso(e["n"], e["date_d"], e["written"], TIMES)
def lastmod(e): return e["date_d"] if len(e["date_d"]) == 10 else (e["date_d"] + "-01" if len(e["date_d"]) == 7 else (e["date_d"] + "-01-01" if e["date_d"] else ""))

# ---------- footnote → machine-readable items, dateModified (scripts/entry_dates.py, shared with gen-entries-en.py) ----------
# foot_items(foot) → [(kind, text)]; modified(date_d, items) → latest dated change named in the footnote; ledger_dates(card)

# keywords / about: entities from data/topics.json whose aliases appear in the entry
try:
    TOPICS = json.load(open(os.path.join(SRC_ROOT, "data/topics.json"), encoding="utf-8"))
except Exception:
    TOPICS = []
try:
    EN_MAP = json.load(open(os.path.join(SRC_ROOT, "data/entries-en-map.json"), encoding="utf-8"))
except Exception:
    EN_MAP = {}
try:
    ANSWERS = json.load(open(os.path.join(SRC_ROOT, "data/answers.json"), encoding="utf-8"))
except Exception:
    ANSWERS = []
# judgment ledger (2026-11-21): data/ledger.json is written by scripts/gen-ledger.py, which gen-entries-en.py runs just before
# this script, so the status is fresh. Every word of the status strip is template text; every value is a ledger.json field.
LEDGER = {}; LEDGER_UPD = ""
try:
    _lj = json.load(open(os.path.join(SRC_ROOT, "data/ledger.json"), encoding="utf-8")); LEDGER_UPD = _lj["updated"]
    for _c in _lj["calls"]: LEDGER.setdefault(int(_c["entry"]), []).append(_c)
except FileNotFoundError:
    print("WARN gen-entry-pages: data/ledger.json missing — ledger status strips skipped (run scripts/gen-ledger.py)")
# a ledger edit to theses.html without gen-ledger.py (gen-entries-en.py runs it) leaves data/ledger.json stale: say so, the strips would be outdated
if LEDGER and os.path.exists(os.path.join(SRC_ROOT, "theses.html")):
    _th = open(os.path.join(SRC_ROOT, "theses.html"), encoding="utf-8").read(); _bad = []
    _ST = {"b-ok": "verified", "b-bad": "corrected", "b-part": "partly", "b-open": "open", "b-void": "unresolvable"}
    _cards = re.split(r'(?=<div class="call"[^>]*>)', _th)[1:]
    for _c in _cards:
        _n = re.search(r'<div class="claim"><a href="(?:(?:index|timeline)\.html#entry-|entries/)(\d+)', _c); _b = re.search(r'<span class="badge (b-ok|b-bad|b-part|b-open|b-void)">', _c)
        if _n and _b and [x["status"] for x in LEDGER.get(int(_n.group(1)), [])] != [_ST[_b.group(1)]]: _bad.append(_n.group(1))
    if _bad or len(_cards) != sum(len(v) for v in LEDGER.values()):
        print(f"WARN gen-entry-pages: data/ledger.json disagrees with theses.html (cards {len(_cards)} vs {sum(len(v) for v in LEDGER.values())}; "
              f"status differs for ENTRY {', '.join(_bad) or '—'}) — run scripts/gen-entries-en.py (it runs gen-ledger.py) before this script")
LZ = {"verified": "✓ 已验证", "corrected": "✗ 已公开修正", "partly": "◐ 部分成立", "open": "⏳ 进行中", "unresolvable": "⊘ 无法裁定"}
def ledger_line(c):
    """one status line per ledger card → (html, plain text of the status part, CorrectionComment date or None)"""
    n, st, k = c["entry"], c["status"], c["correction_entry"]
    if st == "corrected" and c["corrected_on"]:
        # the correction entry is named by its own h1 (author text), so the strip says what was corrected
        kt = f'《{esc(html.unescape(byn[k]["title"]))}》' if k in byn else ""
        head = f'{LZ[st]}（{c["corrected_on"]}；更正见 <a href="{k}.html">ENTRY {k}{kt}</a>）' if k else f'{LZ[st]}（{c["corrected_on"]} 对账）'
    elif c.get("source_missing") and c["reconciled"]: head = f'{LZ[st]} · 裁定源缺失（{c["reconciled"]} 对账）'
    elif c["reconciled"]: head = f'{LZ[st]}（{c["reconciled"]} 对账）'
    else: head = LZ[st]
    bits = [f"<b>{head}</b>"]
    if later_reading(c): bits.append(f'最近读数 {c["last_reading"]}（见台账卡片）')
    if c["retracted"]: bits.append(f'对账收回的说法「{esc(c["retracted"])}」')
    if c["subclaim_judged_wrong"]: bits.append(f'对账判错的子判断「{esc(c["subclaim_judged_wrong"])}」')
    if st == "unresolvable": bits.append("不算对也不算错，不计入已裁定")
    if st in ("corrected", "partly", "unresolvable"): bits.append("原文折叠在下面" if n > 130 else "最早的原文在 Git 历史里")
    if st == "open" and c["resolve_dates"]: bits.append("卡片所列裁定日 " + "、".join(c["resolve_dates"]) + ("（已过期，待对账）" if c["overdue"] else ""))
    if c["backfill"]: bits.append(f'补记：写于 {c["written_date"]}（归在 {c["event_date"]}），单独计数，不计入事前命中')
    status = "台账状态：" + " · ".join(bits)
    h = "⚖️ " + status + f' → <a href="../theses.html#call-{n}">判断台账 #call-{n}</a>'
    if c.get("first_commit"):
        lag = c.get("commit_lag_days")
        h += (f' · 首次公开提交 <a href="{esc(c["first_commit_url"])}" title="本篇首次出现在公开仓库的提交（北京时间）" '
              f'aria-label="首次公开提交 git {c["first_commit"][:7]}，{c["first_commit_date"]}">'
              f'git {c["first_commit"][:7]}</a>（{c["first_commit_date"]}' + (f'，晚于标注日 {lag} 天' if lag and lag > 1 and not c["backfill"] else "") + "）")
    when = c["corrected_on"] if st == "corrected" else (c["reconciled"] if st == "partly" else None)
    return h, html.unescape(strip(status)), when
def ledger_bits(e):
    """light line html, strip html, CorrectionComment list, description suffix, the ledger dates the strip shows, and the subset
    that are correction dates (✗ corrected_on; the reconciliation date of a ◐ call or of a sub-claim judged wrong), for one entry
    ("" / "" / [] / "" / [] / [] without cards)"""
    cs = LEDGER.get(e["n"], [])
    if not cs: return "", "", [], "", [], []
    lines = [ledger_line(c) for c in cs]
    strip_html = ('<div class="ep-ledger" id="ledger-status" role="note" aria-label="判断台账状态">'
                  + "".join(f'<p class="st-{c["status"]}">{h}</p>' for c, (h, _, _) in zip(cs, lines)) + "</div>")
    # one light line above the body (2026-11-23): status chip + 判断台账 link; the full strip above moves into the reader fold
    line_html = ('<p class="ep-ledger-line" role="note" aria-label="判断台账状态">'
                 + "".join(f'<span class="ep-chip st-{c["status"]}">{LZ[c["status"]]}</span>' for c in cs)
                 + f'<a href="../theses.html#call-{cs[0]["entry"]}">判断台账</a></p>')
    corr = [{"@type": "CorrectionComment", "text": t, **({"datePublished": w} if w else {}), "url": f"{BASE}theses.html#{c['call_id']}"}
            for c, (_, t, w) in zip(cs, lines) if c["status"] in ("corrected", "partly")]
    suf = ""
    c0 = next((c for c in cs if c["status"] == "corrected"), None) or next((c for c in cs if c["status"] == "partly"), None)
    if c0 and c0["status"] == "corrected": suf = f'（{c0["corrected_on"] + " " if c0["corrected_on"] else ""}已公开修正，见判断台账）'
    elif c0 and c0["reconciled"]: suf = f'（{c0["reconciled"]} 对账：部分成立）'
    elif c0: suf = "（对账：部分成立，见判断台账）"
    dates = [d for c in cs for d in ledger_dates(c)]
    corr_dates = ([c["corrected_on"] for c in cs if c["status"] == "corrected" and c["corrected_on"]]
                  + [c["reconciled"] for c in cs if c["reconciled"] and (c["status"] == "partly" or c.get("subclaim_judged_wrong"))])
    return line_html, strip_html, corr, suf, dates, corr_dates

def later_html(e):
    """what became of the call, in one line under the text (from data/ledger.json)"""
    cs = LEDGER.get(e["n"], [])
    if not cs: return ""
    c = cs[0]; st = c["status"]; a, w = SB.STATUS["zh"][st]; k = c.get("correction_entry"); more = f'<a href="../theses.html#call-{c["entry"]}">对账记录</a>'
    if st == "corrected":
        kt = (PLAIN[k]["title"] if k in PLAIN else html.unescape(byn[k]["title"])) if k in byn else ""
        tail = f'{c["corrected_on"]} 认错' + (f'，写在<a href="{k}.html">《{esc(kt)}》</a>' if kt else "") + f'。{more}'
    elif st == "open":
        due = next((d for d in (c.get("resolve_dates") or []) if d >= LEDGER_UPD), "")
        tail = (f'{due} 到期，到时候回来对。' if due else "还没有定论。") + more
    elif st == "unresolvable": tail = f'这一条当初没写清怎么算错，不算对也不算错。{more}'
    else: tail = (f'{c["reconciled"]} 对过账。' if c.get("reconciled") else "") + more
    return f'<p class="later"><span class="st {st}">{a + " " if a else ""}{w}</span>{tail}</p>'
def topics_for(e):
    txt = topic_text(e["blk"])   # same mention rule as the topic hubs (gen-topics.py): disclosure clauses do not count
    return [t for t in TOPICS if topic_match.matches(t, txt)]   # shared matcher (scripts/topic_match.py)

# ---------- page template ----------
PLAIN = PL.load(SRC_ROOT)   # the reader's wording (data/plain.json, scripts/plain.py)

DESC_FIX = {  # n → [(原句, 摘要里的替换句)]：只用于搜索/社交摘要，正文与尾注保留原文
    135: [("天际持有被点名的小米，打折读。", "天际原持有被点名的小米（作者 2026-10-10 确认已全部退出，见尾注更新），打折读。")],
}

def date_clean(e):
    """the date line of an early entry without its badge text and the ¶ mark"""
    b = strip((re.search(r'<span class="entry-date-badge"[^>]*>(.*?)</span>', e["blk"], re.S) or [None, ""])[1])
    return re.sub(r"\s+", " ", (e["date_txt"].replace(b, "") if b else e["date_txt"]).replace("¶", "")).strip(" ·")
def page(e, prev_e, next_e):
    url = f"{BASE}entries/{e['n']}.html"
    pv = PLAIN.get(e["n"]); title = pv["title"] if pv else e["title"]
    desc = ((pv.get("hook", "") + "。" if pv.get("hook") else "") + pv["body"][0]) if pv else (e["paras"][0] if e["paras"] else e["title"])
    # 摘要字段（description/og/twitter）不复述已更正的事实；正文 articleBody 保留原文
    for old, new in DESC_FIX.get(e["n"], []): desc = desc.replace(old, new)
    lg_line, lg_html, lg_corr, lg_suf, lg_dates, lg_corr_dates = ledger_bits(e)
    # ✗ / ◐: the summary keeps the original opening and ends with the dated ledger status (cut from the original, never from the suffix)
    if len(desc) > 150 - len(lg_suf): desc = desc[:147 - len(lg_suf)] + "…"
    desc += lg_suf
    body_txt = " ".join(pv["body"] + ([pv["quote"]] if pv.get("quote") else [])) if pv else " ".join(e["paras"] + ([e["quote"]] if e["quote"] else []))
    items = foot_items(e["foot"])
    tops = topics_for(e)
    kw = [t["name"] for t in tops][:8] + [e["cat"]]
    mod = modified(e["date_d"], items)
    # 「最后更正」 only when the date shown is a correction: a footnote 更正 / 勘误 / 纠偏 / 认错 / 后续修正 segment (foot_items
    # files a dated segment under 更正 only when a correction word is in its first 40 characters) or a ledger correction date; a 补记 write date,
    # a reading or a reconciliation that kept the status is 「最后更新」 (2026-11-21: 35 pages said 最后更正 with nothing corrected)
    mod_corr = modified(e["date_d"], [(k, v) for k, v in items if k in ("更正", "勘误", "纠偏", "认错", "后续修正")])
    mod_lab = "最后更正" if mod and (mod in lg_corr_dates or mod_corr == mod != modified(e["date_d"], [])) else "最后更新"
    if lg_dates and len(e["date_d"]) == 10 and max(lg_dates) > (mod or e["date_d"]):   # dates the ledger strip shows on this page
        mod = max(lg_dates)
        mod_lab = "最后更正" if mod in lg_corr_dates else "最后更新"   # a reconciliation that kept ⏳, a later reading or a 补记 write date is not a correction
    if pv and pv["kind"] != "native" and pv["date"] > (mod or e["date_d"]): mod, mod_lab = pv["date"], "改写"
    if e["written"]:   # a backfill: dates up to its written date (the 补记 write date included) are not changes after publication
        if mod and mod <= e["written"]: mod = ""
        MODS[e["n"]] = max(mod or e["written"], e["written"])
        mod_iso = MD.later(iso(e), mod + "T13:00:00+08:00") if mod else iso(e)
    else:
        MODS[e["n"]] = mod or lastmod(e)
        mod_iso = MD.later(iso(e), (mod + "T13:00:00+08:00") if (mod and mod != e["date_d"]) else iso(e))
    ld = {"@context": "https://schema.org", "@graph": [
        SB.PERSON, {**SB.BLOG, "inLanguage": "zh-CN"},
        {"@type": "BlogPosting", "@id": url, "mainEntityOfPage": url, "url": url, "headline": title, **({"alternativeHeadline": e["title"]} if title != e["title"] else {}),
         "datePublished": iso(e), "dateModified": mod_iso, **({"correction": lg_corr[0] if len(lg_corr) == 1 else lg_corr} if lg_corr else {}),
         "inLanguage": "zh-CN", "articleSection": e["cat"],
         "about": [({"@type": "Organization", "name": t["name"], "url": t["url"]} if t.get("url") else {"@type": "Thing", "name": t["name"]}) for t in tops][:8],
         "keywords": kw, "description": desc, "articleBody": body_txt, "wordCount": len(re.sub(r"\s", "", body_txt)),
         "author": {"@id": f"{BASE}#cynthia"}, "publisher": {"@id": f"{BASE}#blog"}, "isPartOf": {"@id": f"{BASE}#blog"},
         "image": SB.og(e["n"]),
         "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".ar-b > p:first-of-type"]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SB.NAME["zh"], "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "全部日记", "item": f"{BASE}entries/"},
            {"@type": "ListItem", "position": 3, "name": f"ENTRY {e['n']}", "item": url}]}]}
    # structured footnote (shown inside the reader fold): the plain text keeps a literal "<6.5%" and decodes &amp; once (entry_dates.strip
    # did neither); 利益披露 first, the fund disclaimer last; data-kind keeps the machine label
    def dt(k): return ("附注" if k == "其他" else esc(k)) + (f'<span class="ef-kh">：{EF.FALSIFIER_HINT}</span>' if k == "证伪口" else "")
    A = []   # the sources stay clickable: <a> tags go through the plain-text step as markers
    def mk(m): A.append(m[1]); return f"\ue000{len(A)-1}\ue001{m[2]}\ue002"
    marked = re.sub(r'(?s)<a [^>]*?href="([^"]+)"[^>]*>(.*?)</a>', mk, e["foot_html"])
    facts = "\n".join(f"    <dt>{dt(k)}</dt><dd data-kind=\"{esc(k)}\">{esc(v if not v.startswith(k) else v[len(k):].lstrip('：: '))}</dd>"
                      for k, v in EF.ordered(foot_items(EF.plain(marked))))
    facts = re.sub("\ue000(\\d+)\ue001(.*?)\ue002", lambda m: f'<a href="{A[int(m[1])]}">{m[2]}</a>', facts)
    facts_html = '<section class="ep-facts" aria-label="尾注结构化">\n  <h2>尾注 · 可核对项</h2>\n  <dl>\n' + facts + "\n  </dl>\n</section>"   # indented where placed
    rel_t = [t for t in tops if os.path.exists(os.path.join(SRC_ROOT, "topics", t["slug"] + ".html"))][:8]
    rel_q = [q for q in ANSWERS if e["n"] in [int(x) for x in q.get("entries", [])]][:8]
    related = ""
    if rel_t or rel_q:
        related = '<section class="rel">'
        if rel_q: related += "<h2>相关问题</h2><ul>" + "".join(f'<li><a href="../answers/{q["slug"]}.html">{esc(q["q_zh"])}</a></li>' for q in rel_q[:4] if q.get("slug")) + "</ul>"
        if rel_t: related += '<p style="margin-top:12px">' + " · ".join(f'<a href="../topics/{t["slug"]}.html">{esc(t["name"])}</a>' for t in rel_t) + "</p>"
        related += "</section>"
    vt = lambda x: (PLAIN[x["n"]]["title"] if x["n"] in PLAIN else PL.short_title(x["n"], x["title"]))
    pn = (f'<a rel="prev" href="{prev_e["n"]}.html"><span>上一篇</span>{esc(vt(prev_e))}</a>' if prev_e else "<span></span>")
    if next_e: pn += f'<a class="nx" rel="next" href="{next_e["n"]}.html"><span>下一篇</span>{esc(vt(next_e))}</a>'
    # the card: its own text (title, body, quote) and its fold (footnote), both byte-identical to timeline.html
    blk = e["blk"].replace('src="assets/', 'src="../assets/')
    bi = blk.index('<div class="entry-body">') + len('<div class="entry-body">'); fi = blk.find('<details class="entry-fold">')
    if fi < 0: fi = blk.rfind('<div class="entry-foot">')
    own = blk[bi:fi if fi > 0 else len(blk)].strip()
    foot_raw = (re.search(r'<div class="entry-foot">.*?</div>', blk[bi:], re.S) or [""])[0]
    folds = f'<details class="fold entry-fold" id="notes"><summary>来源、怎么算我错、利益披露</summary><div class="fold-in">\n{facts_html}\n{foot_raw}\n{lg_html}\n</div></details>'
    if pv and pv["kind"] != "native":
        note = ((f'{pv["date"]} 重写过：旧判断没改，补了后来的结果和更正。' + ('下面是当时发出来的版本。' if e['n'] > 130 else '下面是 2026 年 8 月改短的版本，最早的长文在 Git 历史里。')) if pv["kind"] == "rewrite"
                else f'{pv["date"]} 换回我最早的写法，删了几处，补了几句说明（出处、持仓）。下面是 8 月改写过的版本。')
        lab0 = "旧版（8 月改写的，上面是我最早的写法）" if pv["kind"] == "original" else ("原文" if e["n"] > 130 else "旧版") + f'（上面是 {pv["date"]} 重写的）'
        folds += f'\n<details class="fold" id="original"><summary>{lab0}</summary><div class="fold-in"><p>{note}</p><h3>{esc(e["title"])}</h3>\n{own}\n</div></details>'
    body_html = ("".join(f"<p>{html.escape(x, quote=False)}</p>\n" for x in pv["body"]) + (f'<p class="qt">{html.escape(pv["quote"], quote=False)}</p>' if pv.get("quote") else "")) if pv else own
    later = later_html(e)
    lm = lastmod(e); dlab = f'{e["date_d"][:4]}年{int(e["date_d"][5:7])}月{int(e["date_d"][8:10])}日' if len(e["date_d"]) == 10 else date_clean(e)
    bf = f'（补记，写于 {e["written"]}）' if e["written"] else ""
    upd = f' · {mod_lab} <time datetime="{mod}">{mod}</time>' if mod and mod != (e["written"] or lastmod(e)) else ""
    alts = [("EN", f"en/{e['n']}.html", "en")] if str(e["n"]) in EN_MAP else [("EN", "../en.html", "en")]
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)} · {SB.NAME["zh"]}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{url}" />{(chr(10) + f'  <link rel="alternate" hreflang="zh-CN" href="{url}" /><link rel="alternate" hreflang="en" href="{BASE}{EN_MAP[str(e["n"])]}" /><link rel="alternate" hreflang="x-default" href="{url}" />') if str(e["n"]) in EN_MAP else ""}
  <meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc((pv or {}).get('hook') or desc)}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:site_name" content="{SB.NAME['zh']}" />
  <meta property="og:image" content="{SB.og(e['n'])}" /><meta property="og:image:width" content="1200" /><meta property="og:image:height" content="630" />
  <meta property="article:published_time" content="{iso(e)}" />
  <meta property="article:modified_time" content="{mod_iso}" />
  <meta property="article:author" content="张倩 Cynthia Zhang" />
  <meta name="twitter:card" content="summary_large_image" /><meta name="twitter:creator" content="@cynthiazhang17" />
{SB.head(1)}
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
  </script>
</head>
<body>
{SB.masthead(1, "zh", "", alts)}
<main class="ar">
<article>
<p class="ar-m"><time datetime="{lm}">{esc(dlab)}</time> · 第 {e['n']} 篇{bf}{upd}</p>
<h1>{SB.tt(title)}</h1>
<div class="ar-b">
{body_html}
</div>
{later}
<div class="folds">
{folds}
</div>
</article>
{SB.author_box(1)}
{related}
<nav class="pn" aria-label="前后篇">{pn}</nav>
</main>
{SB.footer(1)}
<script>(function(){{function o(){{var i=location.hash.slice(1),t=i&&document.getElementById(i),d=t&&t.closest("details");if(d&&!d.open){{d.open=true;t.scrollIntoView();}}}}o();addEventListener("hashchange",o);
addEventListener("beforeprint",function(){{document.querySelectorAll("details:not([open])").forEach(function(d){{d.dataset.pr="1";d.open=true;}});}});addEventListener("afterprint",function(){{document.querySelectorAll("details[data-pr]").forEach(function(d){{d.open=false;delete d.dataset.pr;}});}});}})();</script>
{SB.tracker(1)}
</body>
</html>
"""

# ---------- write pages ----------
written = 0; MODS = {}   # n → dateModified date (YYYY-MM-DD), for sitemap-entries.xml
for i, e in enumerate(entries):
    newer = entries[i - 1] if i > 0 else None      # list is newest-first: index i-1 is newer
    older = entries[i + 1] if i + 1 < len(entries) else None
    html_out = page(e, older, newer)
    p = f"entries/{e['n']}.html"
    if not os.path.exists(os.path.join(ROOT, p)) or rd(p) != html_out: wr(p, html_out); written += 1

# ---------- archive index ----------
def row(e):
    p = PLAIN.get(e["n"]); c = (LEDGER.get(e["n"]) or [None])[0]; st = ""
    if c and c["status"] != "open": a, w = SB.STATUS["zh"][c["status"]]; st = f'<span class="st {c["status"]}">{a} {w}</span>'
    return (f'<li><span class="ls-d">{esc(e["date_d"] if len(e["date_d"]) == 10 else date_clean(e))}{" · 补记" if e["written"] else ""}</span><div><a href="{e["n"]}.html">{esc(p["title"] if p else PL.short_title(e["n"], e["title"]))}</a>{st}' + (f'<p>{esc(p["hook"])}</p>' if p and p.get("hook") else "") + "</div></li>")
rows = "\n".join(row(e) for e in entries)
ld_idx = {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"全部日记 · {SB.NAME['zh']}", "url": f"{BASE}entries/", "inLanguage": "zh-CN",
          "isPartOf": {"@id": f"{BASE}#blog"}, "hasPart": [{"@type": "BlogPosting", "@id": f"{BASE}entries/{e['n']}.html", "headline": PLAIN[e["n"]]["title"] if e["n"] in PLAIN else e["title"], "datePublished": iso(e)} for e in entries]}
wr("entries/index.html", f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>全部 {len(entries)} 篇 · {SB.NAME['zh']}</title>
  <meta name="description" content="张倩写的全部 {len(entries)} 篇 AI 投资日记，新的在前，说对说错都标着。" />
  <link rel="canonical" href="{BASE}entries/" />
  <link rel="alternate" hreflang="zh-CN" href="{BASE}entries/" /><link rel="alternate" hreflang="en" href="{BASE}entries/en/" /><link rel="alternate" hreflang="x-default" href="{BASE}entries/" />
  <meta name="robots" content="index,follow" />
  <meta property="og:url" content="{BASE}entries/" /><meta property="og:image" content="{SB.og()}" />
{SB.head(1)}
  <script type="application/ld+json">
{json.dumps(ld_idx, ensure_ascii=False)}
  </script>
</head>
<body>
{SB.masthead(1, "zh", "entries", [("EN", "en/", "en")])}
<main class="pg">
<h1>全部 {len(entries)} 篇</h1>
<p class="sub">新的在前。说对了、说错了都标在标题后面，没标的还没定论，或者没有挂账。日期后面写着「补记」的，是事后补写的。找某家公司，去<a href="../topics/">按公司和议题</a>。</p>
<ul class="ls">
{rows}
</ul>
{SB.author_box(1)}
</main>
{SB.footer(1)}
{SB.tracker(1)}
</body>
</html>
""")

# ---------- sitemap-entries.xml ----------
# lastmod = the page's dateModified date (ledger strips and dated corrections are changes crawlers should re-fetch)
urls = [f"  <url><loc>{BASE}entries/</loc><lastmod>{max(MODS.values())}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>"]
urls += [f"  <url><loc>{BASE}entries/{e['n']}.html</loc><lastmod>{MODS[e['n']]}</lastmod><changefreq>monthly</changefreq><priority>{'0.9' if i < 10 else '0.6'}</priority></url>" for i, e in enumerate(entries) if e["date_d"]]
wr("sitemap-entries.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")

# ---------- hub: ¶ permalink inside each entry header (idempotent) ----------
added = 0
def add_link(m):
    global added
    n = m.group(1); head = m.group(0)
    if 'class="ep-link"' in head: return head
    added += 1
    return head.replace("</div>", f' <a class="ep-link" href="entries/{n}.html" title="本篇独立页面 ENTRY {n}">¶</a></div>', 1)
idx2 = re.sub(r'<div id="entry-(\d+)"[^>]*>\s*<div class="entry-date">.*?</div>', add_link, idx, flags=re.S)   # idx: already folded
if "ep-link{" not in idx2:
    idx2 = idx2.replace("</head>", "  <style>.ep-link{margin-left:10px;color:var(--muted2);text-decoration:none;font-family:var(--sans);font-size:12px}.ep-link:hover{color:var(--claw2)}</style>\n</head>", 1)
# ---------- hub: a backfill's top-5 @graph datePublished / dateModified carry its written date (buildN.py writes the event date) ----------
DATES = {e["n"]: (e["date_d"], e["written"]) for e in entries}
idx2, hub_fixed = MD.fix_hub(idx2, DATES, TIMES)
if idx2 != idx0: wr("timeline.html", idx2)

# ---------- atom.xml: per-entry page becomes the alternate link; the hub anchor stays as rel="related" (geo-check keeps finding #entry-N) ----------
if os.path.exists(os.path.join(ROOT, "atom.xml")):
    at = rd("atom.xml")
    at2 = re.sub(r'<link href="' + re.escape(BASE) + r'(?:timeline\.html)?#entry-(\d+)" ?/>',
                 lambda m: f'<link rel="alternate" type="text/html" href="{BASE}entries/{m.group(1)}.html" />\n    <link rel="related" href="{BASE}timeline.html#entry-{m.group(1)}" />', at)
    # a few 2026-05 entries linked the hub section (#diary) instead of their anchor: use the <id> number
    def fix_diary(m):
        blk = m.group(0); idm = re.search(r"<id>" + re.escape(BASE) + r"entries/(\d+)</id>", blk)
        if not idm or 'href="' + BASE + '#diary"' not in blk: return blk
        n = idm.group(1)
        return re.sub(r'<link href="' + re.escape(BASE) + r'#diary" ?/>', f'<link rel="alternate" type="text/html" href="{BASE}entries/{n}.html" />\n    <link rel="related" href="{BASE}timeline.html#entry-{n}" />', blk, count=1)
    at2 = re.sub(r"<entry>.*?</entry>", fix_diary, at2, flags=re.S)
    # a backfill's <published> / <updated> carry its written date; the feed <updated> = the latest entry <updated> (order unchanged)
    at2, atom_fixed = MD.fix_atom(at2, DATES, TIMES)
    if atom_fixed: print(f"atom.xml: backfill timestamps set for {', '.join(str(x) for x in atom_fixed)}")
    if at2 != at: wr("atom.xml", at2)
# ---------- sitemap.xml: buildN.py's page stamps carry a newest backfill's written date, not its event date ----------
if os.path.exists(os.path.join(ROOT, "sitemap.xml")):
    _sm = rd("sitemap.xml"); _sm2, _smf = MD.fix_sitemap(_sm, DATES)
    if _smf and _sm2 != _sm: wr("sitemap.xml", _sm2); print(f"sitemap.xml: page <lastmod> stamps moved to the newest backfill's written date")
# ---------- theses.html: ledger cards link to the single page ----------
if os.path.exists(os.path.join(ROOT, "theses.html")):
    th = rd("theses.html"); th2 = re.sub(r'href="(?:index|timeline)\.html#entry-(\d+)"', r'href="entries/\1.html"', th)
    if th2 != th: wr("theses.html", th2)

# ---------- llms.txt / llms-full.txt / robots.txt ----------
l = rd("llms.txt"); l2 = re.sub(r"(- \[ENTRY (\d+) · [^\]]*\]\([^)]*#entry-\2\)[^\n]*?)(?<! 单页 )$",
    lambda m: m.group(1) if ("entries/" in m.group(1)) else m.group(1) + f" · 单页 {BASE}entries/{m.group(2)}.html", l, flags=re.M)
if "**单篇页面 Per-entry pages**" not in l2:   # 2026-10-11 修：原守卫查「## 单篇页面」永不命中，每次运行都多插一行
    l2 = l2.replace("⚖️ **判断总账", f"📄 **单篇页面 Per-entry pages**: [entries/]({BASE}entries/) — 每篇日记一个独立 URL（`entries/<N>.html`），含 BlogPosting JSON-LD 与结构化尾注；单篇引用请用这些 URL。站点地图 [sitemap-entries.xml]({BASE}sitemap-entries.xml)。\n\n⚖️ **判断总账", 1)
if l2 != l: wr("llms.txt", l2)
lf = rd("llms-full.txt"); lf2 = re.sub(r"(^## ENTRY (\d+) · [^\n]*\n)(?!URL: )", lambda m: m.group(1) + f"URL: {BASE}entries/{m.group(2)}.html\n", lf, flags=re.M)
lf2 = LS.months(lf2)   # month headings from each section's own date (scripts/llms_sections.py)
if lf2 != lf: wr("llms-full.txt", lf2)
rb = rd("robots.txt")
if "sitemap-entries.xml" not in rb: wr("robots.txt", rb.rstrip("\n") + f"\nSitemap: {BASE}sitemap-entries.xml\n")

if hub_fixed: print(f"timeline.html: backfill @graph timestamps set for ENTRY {', '.join(str(x) for x in hub_fixed)}")
print(f"{'DRY RUN in ' + ROOT if DRY else 'OK'} · entries {len(entries)} · pages (re)written {written} · hub permalinks added {added} · footnotes folded {FOLDED} · sitemap-entries {len(urls)} urls")
