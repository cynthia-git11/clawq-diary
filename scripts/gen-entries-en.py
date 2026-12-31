#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GEO: English per-entry pages entries/en/<N>.html, built from the verified English rows already published on timeline-en.html.
Mapping row -> ENTRY N is by "Day D" (rows with a Day that has a different number of Chinese entries are skipped);
within a day with several entries, the assignment is chosen by shared number tokens (EN text vs ZH entry text), and
any row whose best match shares too few numbers is skipped rather than guessed. Writes entries/en/index.html,
sitemap-entries-en.xml, data/entries-en-map.json (read by gen-entry-pages.py for hreflang), and per-row
"Read the entry" links on timeline-en.html, then runs scripts/gen-ledger.py on the same root (skip with --no-ledger) and rebuilds
the pages whose ledger status line (from data/ledger.json; template text + ledger fields, never translated) changed.
datePublished = the written date of a backfill (补记), else the entry date, at the frozen time of day (scripts/machine_dates.py, the
rule gen-entry-pages.py uses; the visible date stays the event date and a backfill also shows its written date);
dateModified = max(published, the ledger dates the status line shows); a later dated footnote note on the Chinese original
(read from timeline.html with scripts/entry_dates.py, the same code gen-entry-pages.py uses) is named as not included here.
Reader view (2026-11-23, as on the Chinese pages): a one-line ledger chip under the meta line; the note paragraphs (Disclosure first,
Falsifier, Correction, Ledger update …, the fund disclaimer last) and the full ledger status sit in ONE <details class="entry-fold">
after the body. The row text is unchanged; only paragraph breaks and the fold are added.
Deterministic, idempotent. Usage: python3 scripts/gen-entries-en.py [--root DIR] [--no-ledger]"""
import os, re, sys, json, html, itertools, collections, datetime
sys.dont_write_bytecode = True   # no scripts/__pycache__ in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entry_dates as ED   # shared with gen-entry-pages.py: entry date, footnote items, dated changes, ledger dates
import site_brand as SB, plain as PL
import machine_dates as MD   # shared with gen-entry-pages.py: datePublished rule (backfill written date, frozen time of day)
BASE = "https://cynthia-git11.github.io/clawq-diary/"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if "--root" in sys.argv: ROOT = sys.argv[sys.argv.index("--root") + 1]
def rd(f): return open(os.path.join(ROOT, f), encoding="utf-8").read()
def wr(f, s):
    p = os.path.join(ROOT, f); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p) or open(p, encoding="utf-8").read() != s: open(p, "w", encoding="utf-8").write(s); return 1
    return 0
strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
esc = lambda s: html.escape(s or "", quote=True)
NUM = re.compile(r"\d+(?:\.\d+)?")
def nums(t):
    return {x for x in NUM.findall(t.replace(",", "")) if not re.fullmatch(r"20\d\d|\d", x)}

en = rd("timeline-en.html"); idx = rd("timeline.html")
ROW_RE = re.compile(r'<div class="entry-row">\s*<span class="erow-date">([^<]*)</span>\s*<span class="erow-title">(.*?)</span>\s*<span class="erow-tag">(.*?)</span>(?:\s*<a class="erow-link"[^>]*>[^<]*</a>)?\s*</div>', re.S)
rows = [(m.group(1).strip(), m.group(2), strip(m.group(3)), m) for m in ROW_RE.finditer(en)]
def block_at(s, start):
    i = start; depth = 0; tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
    while True:
        m = tag.search(s, i); depth += -1 if m.group(1) else 1; i = m.end()
        if depth == 0: return i
zh = {}
for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>', idx):
    n = int(m.group(1)); blk = idx[m.start():block_at(idx, m.start())]
    dtxt = strip((re.search(r'<div class="entry-date">(.*?)</div>', blk, re.S) or [None, ""])[1])
    dm = re.search(r"Day (\d+)", dtxt); ymd = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", dtxt)
    date_txt = ED.strip((re.search(r'<div class="entry-date">(.*?)</div>', blk, re.S) or [None, ""])[1])
    date_d = ED.entry_date_d(date_txt)
    try: written = ED.backfill_written(blk, date_txt, date_d)   # "" unless a backfill (补记)
    except ValueError as _e: print(f"gen-entries-en FAILED: ENTRY {n}: {_e}"); sys.exit(1)
    zh[n] = dict(n=n, day=int(dm.group(1)) if dm else None, date=f"{ymd.group(1)}-{int(ymd.group(2)):02d}-{int(ymd.group(3)):02d}" if ymd else "",
                 written=written, title=strip((re.search(r'<h3 class="entry-title">(.*?)</h3>', blk, re.S) or [None, ""])[1]), text=strip(blk),
                 date_d=date_d, foot_mod=ED.modified(date_d, ED.foot_items(ED.foot_of(blk)[1])))   # same footnote date as the Chinese page
# datePublished (scripts/machine_dates.py, same as the Chinese page): the written date of a backfill, else the entry date, at the time
# of day frozen in data/published-times.json (13:00 for entries never seen in timeline.html's top-5 @graph); never read from the @graph
TIMES = MD.load_times(ROOT, idx)
for z in zh.values(): z["pub"] = MD.pub_iso(z["n"], z["date"], z["written"], TIMES) if z["date"] else ""
byday = collections.defaultdict(list)
for z in zh.values(): byday[z["day"]].append(z["n"])
rday = collections.defaultdict(list)
for i, r in enumerate(rows):
    m = re.search(r"Day (\d+)", r[0]); rday[int(m.group(1)) if m else None].append(i)
mapping = {}; skipped = []
for D, ridx in rday.items():
    ns = sorted(byday.get(D, []), reverse=True)
    if D is None or len(ns) != len(ridx): skipped.append((D, len(ridx), ns)); continue
    rn = [nums(strip(rows[i][1])) for i in ridx]; zn = {n: nums(zh[n]["text"]) for n in ns}
    best = max(itertools.permutations(ns), key=lambda perm: (sum(len(rn[k] & zn[perm[k]]) for k in range(len(perm))), perm == tuple(ns)))
    for k, n in enumerate(best):
        shared = len(rn[k] & zn[n]); need = 1 if len(rn[k]) <= 2 else 2
        if shared < need: skipped.append((D, f"row {ridx[k]} low overlap {shared}/{len(rn[k])}", n)); continue
        mapping[n] = ridx[k]

PLAIN = PL.load(ROOT)   # the reader's wording, scripts/plain.py
# entries with an English version in data/plain.json but no row on timeline-en.html that could be matched: page built from plain.json alone
for _n in sorted(zh):
    if _n not in mapping and (PLAIN.get(_n) or {}).get("en", {}).get("body") and zh[_n]["date"]: mapping[_n] = None
MONS = "January February March April May June July August September October November December".split()
def en_day(d): return f"{MONS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}"
FIRST = [(r"\(?:?confirmed by the author from FutureX['’]s records\)", "(I checked FutureX’s records)"), (r"all confirmed by the author from FutureX['’]s records", "all checked against FutureX’s records"),
         (r"\(confirmed by the author on ", "(I confirmed this on "), (r"\(dates calculated by the author\)", "(my own date count)"), (r"[Tt]he author also recants on", "I also take back the call on"),
         (r"[Tt]he author recants on", "I take back the call on"), (r"[Tt]he author recants", "I take it back"), (r"[Tt]he author then retracts", "I then retract"), (r"[Tt]he author retracts if", "I take it back if"),
         (r"\(the author retracts\)", "(I take it back)"), (r"[Tt]he author retracts", "I retract"), (r"[Tt]he author is wrong and retracts", "I’m wrong and I retract"), (r"[Tt]he author is", "I’m"), (r"[Tt]he author was", "I was"),
         (r"[Tt]he author has", "I have"), (r"[Tt]he author['’]s", "my"), (r"[Tt]he author (bet|make|withdraw|admit|drop|change)s\b", r"I \1"), (r"[Tt]he author (may|confirmed|added)\b", r"I \1"),
         (r"\b(against|tilt|make) the author\b", r"\1 me"), (r"\bboth author['’]s calculations", "both my calculations"), (r"(?<![“\"‘'\w])author['’]s (?=calculation|check|count|inference|30-day)", "my "),
         (r"\bmy (?=Aug 29 )", "my "), (r"(I (?:admit|withdraw|retract)\b[^.;]*? and) (publishe|say|withdraw)s\b", lambda m: m[1] + " " + {"publishe": "publish"}.get(m[2], m[2]))]
def first_person(t):
    """display only (timeline-en.html keeps the published wording): the diary is hers, so its English notes speak as I; ISO dates spelled out"""
    for a, b in FIRST: t = re.sub(a, b, t)
    t = re.sub(r"(^|[.:;] )my (?=[a-z])", lambda m: m[1] + ("My " if m[1] != "; " and m[1] != ": " else "my "), t)
    return re.sub(r"(?<![\w/.-])(20\d\d-\d\d-\d\d)(?![\d-])", lambda m: en_day(m[1]), t)
def head(title, desc, url, alt_zh, depth=2, og="article", n=None):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{url}" />
  <link rel="alternate" hreflang="en" href="{url}" />{f'<link rel="alternate" hreflang="zh-CN" href="{alt_zh}" /><link rel="alternate" hreflang="x-default" href="{alt_zh}" />' if alt_zh else ''}
  <meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large" />
  <meta property="og:type" content="{og}" /><meta property="og:site_name" content="{SB.NAME['en']}" /><meta property="og:title" content="{esc(title)}" /><meta property="og:description" content="{esc(desc)}" /><meta property="og:url" content="{url}" /><meta property="og:image" content="{SB.og(f'en-{n}' if n else None)}" /><meta property="og:image:width" content="1200" /><meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" /><meta name="twitter:creator" content="@cynthiazhang17" />
{SB.head(depth, "en")}"""
FOLD_JS = """
<script>(function(){function o(){var i=location.hash.slice(1),t=i&&document.getElementById(i),d=t&&t.closest("details");if(d&&!d.open){d.open=true;t.scrollIntoView();}}o();addEventListener("hashchange",o);
addEventListener("beforeprint",function(){document.querySelectorAll("details:not([open])").forEach(function(d){d.dataset.pr="1";d.open=true;});});addEventListener("afterprint",function(){document.querySelectorAll("details[data-pr]").forEach(function(d){d.open=false;delete d.dataset.pr;});});})();</script>"""
LABELS = ["Investors:", "Founders:", "Falsifier:", "Ledger update", "Disclosure:", "Correction", "Verification point:", "Cross-reference:"]
# reader fold (2026-11-23, as on the Chinese pages): note paragraphs go behind one <details> after the body; the text is the row's
NOTE_KINDS = [("Disclosure:", "Disclosure"), ("Falsifier", "Falsifier"), ("Correction", "Correction"),
              ("Ledger update", "Ledger update"), ("Verification point:", "Verification point"), ("Cross-reference:", "Cross-reference")]
NOTE_ORDER = ["Disclosure", "Falsifier", "Ledger update", "Ledger status", "Verification point", "Cross-reference"]   # Correction: always shown, after Disclosure
FALSIFIER_HINT = "What would prove me wrong"   # = 「证伪口：什么情况下我认错」 on the Chinese pages; a small label line above the paragraph
DISCLAIMER = "This diary does not constitute"
def fold_label(kinds):
    """at most three kinds in NOTE_ORDER, plus Correction right after Disclosure whenever there is one (as entry_fold.label)"""
    picked = [k for k in NOTE_ORDER if k in kinds][:3]
    if "Correction" in kinds: picked.insert(1 if picked[:1] == ["Disclosure"] else 0, "Correction")
    return picked
def paragraphs(text):
    """English row text → (body <p> list, note <p> list, note kinds). Paragraph breaks at the labels; a falsifier written inline
    ("… product. Falsifier (from 2026-11-13): …") starts its own paragraph, so it can go into the fold with the other notes.
    Notes in reading order: Disclosure first, the fund disclaimer last, the rest as written."""
    t = text
    for lab in LABELS: t = t.replace(" " + lab, "\n" + lab)
    t = re.sub(r"\. (?=Falsifier\b)", ".\n", t)   # inline falsifiers: 「. Falsifier (from …):」「. Falsifier for this entry's new judgment (…):」
    t = t.replace(" This diary does not constitute", "\nThis diary does not constitute")
    body, notes, kinds = [], [], []
    for i, para in enumerate(p.strip() for p in t.split("\n") if p.strip()):
        e = esc(para)
        for lab in LABELS:
            if para.startswith(lab): e = f"<b>{esc(lab)}</b>" + esc(para[len(lab):]); break
        else:
            if para.startswith("Falsifier"): e = "<b>Falsifier</b>" + esc(para[len("Falsifier"):])
        kind = next((k for pre, k in NOTE_KINDS if para.startswith(pre)), "") if i else ""
        if kind == "Falsifier": e = f'<span class="ef-kh">{FALSIFIER_HINT}</span>' + re.sub(r"^<b>Falsifier</b>\s*(\([^)]*\))?:?\s*", lambda m: (m[1][1:-1][:1].upper() + m[1][2:-1] + ": ") if m[1] else "", e)
        if kind and kind not in kinds: kinds.append(kind)
        line = f'  <p class="ee-p">{e}</p>'
        if kind or (i and para.startswith(DISCLAIMER)): notes.append((0 if kind == "Disclosure" else 2 if not kind else 1, line))
        else: body.append(line)
    return body, [x for _, x in sorted(notes, key=lambda t: t[0])], kinds

# judgment ledger status (2026-11-21): one line per data/ledger.json card, template text + ledger fields only (no translation;
# the author's Chinese wording is quoted as Chinese). Pages are built twice: before gen-ledger.py (which reads the English h1s
# written here) and again after it with the fresh ledger.json, so a status change reaches the English pages in the same run.
LE = {"verified": "✓ Right", "corrected": "✗ Marked wrong", "partly": "◐ Partly right", "open": "Not settled", "unresolvable": "– Can’t be settled"}
def load_ledger():
    L = {}
    try:
        for c in json.load(open(os.path.join(ROOT, "data/ledger.json"), encoding="utf-8"))["calls"]: L.setdefault(int(c["entry"]), []).append(c)
    except FileNotFoundError:
        print("WARN gen-entries-en: data/ledger.json missing — ledger status lines skipped (run scripts/gen-ledger.py)")
    return L
def split_row(n):
    """English row of ENTRY n → (title, body, full text); the title is what the page's h1 shows"""
    if mapping[n] is None: v = PLAIN[n]["en"]; return v["title"].rstrip("."), " ".join(v["body"]), " ".join(v["body"])
    text = strip(rows[mapping[n]][1])
    if " — " in text[:420]: title, body = text.split(" — ", 1)
    else:
        cut = re.search(r"[.!?](\s|$)", text[:300]); title = text[:cut.end()].strip() if cut else text[:120]; body = text[len(title):].strip()
    return title.strip().rstrip("."), body, text
def ledger_line_en(c):
    """→ (html, plain text of the status part, CorrectionComment date or None); links are relative to entries/en/"""
    n, st, k = c["entry"], c["status"], c["correction_entry"]
    if st == "corrected" and c["corrected_on"]:
        # the correction entry is named by its own title: the English h1 when it has an English edition, else the Chinese h1, in Chinese
        if not k: where = " at the dated ledger reconciliation"
        elif k in mapping: where = f' in <a href="{k}.html">ENTRY {k} “{esc(split_row(k)[0])}”</a>'
        else: where = (f' in <a href="../{k}.html" hreflang="zh-CN">ENTRY {k}' + (f' <span lang="zh-CN">《{esc(zh[k]["title"])}》</span>' if k in zh else "") + "</a> (Chinese)")
        head = f'{LE[st]} on {c["corrected_on"]}{where}'
    elif c.get("source_missing") and c["reconciled"]: head = f'{LE[st]} · resolution source missing (reconciled {c["reconciled"]})'
    elif c["reconciled"]: head = f'{LE[st]} (reconciled {c["reconciled"]})'
    else: head = LE[st]
    if st == "corrected" and c["corrected_on"]:
        s = f'Marked wrong on {en_day(c["corrected_on"])}' + (f' (<a href="{k}.html">Entry {k}</a>)' if k in mapping else f' (<a href="../{k}.html" hreflang="zh-CN">Entry {k}</a>, in Chinese)' if k else "") + "."
    elif st == "partly": s = "Partly right" + (f' as of {en_day(c["reconciled"])}' if c["reconciled"] else "") + "."
    elif st == "verified": s = "Right" + (f', checked {en_day(c["reconciled"])}' if c["reconciled"] else "") + "."
    elif st == "unresolvable": s = "Can’t be settled: neither right nor wrong, and not counted."
    else: s = "Not settled."
    if st == "open" and c["resolve_dates"]:
        nxt = next((x for x in c["resolve_dates"] if x >= LEDGER_UPD), None); s += f" Settles {en_day(nxt)}." if nxt else " Overdue." if c["overdue"] else " The window is over; I’m waiting for the data."
    if c["backfill"]: s += f' Written {en_day(c["written_date"])}, after the event, filed under {en_day(c["event_date"])}, and counted separately.'
    status = s; h = s + f' <a href="../../theses-en.html#call-{n}">See it on the scorecard.</a>'
    if c.get("first_commit"):
        lag = c.get("commit_lag_days")
        h += (f' First public version: <a href="{esc(c["first_commit_url"])}" title="Commit in which this entry first appeared in the public repository (Beijing time)">{en_day(c["first_commit_date"])}</a>'
              + (f", {lag} days after the date above" if lag and lag > 1 and not c["backfill"] else "") + ".")
    return h, strip(status), (c["corrected_on"] if st == "corrected" else (c["reconciled"] if st == "partly" else None))

def later_en(cs):
    if not cs: return ""
    c = cs[0]; st = c["status"]; a, w = SB.STATUS["en"][st]; k = c.get("correction_entry"); more = f'<a href="../../theses-en.html#call-{c["entry"]}">Record</a>'
    if st == "corrected":
        kt = ((PLAIN[k].get("en") or {}).get("title") if k in PLAIN else None) or (split_row(k)[0] if k in mapping else "") if k else ""
        tail = f'I took it back on {en_day(c["corrected_on"])}' + (f', in <a href="{k}.html">“{esc(kt)}”</a>' if kt and k in mapping else "") + f". {more}"
    elif st == "open":
        due = next((d for d in (c.get("resolve_dates") or []) if d >= LEDGER_UPD), "")
        tail = (f"It settles on {en_day(due)}; I’ll come back and mark it. " if due else "No verdict yet. ") + more
    elif st == "unresolvable": tail = f"I never wrote down what would make it wrong, so it counts as neither. {more}"
    else: tail = (f'Checked on {en_day(c["reconciled"])}. ' if c.get("reconciled") else "") + more
    return f'<p class="later"><span class="st {st}">{a + " " if a else ""}{w}</span>{tail}</p>'
LEDGER_UPD = ""; THIRD = []
def _d(x): return f"{MONS[int(x[5:7]) - 1][:3]} {int(x[8:10])}" if len(x) == 10 else x
REF = '<p class="ar-m" style="margin-top:18px">The <a href="../{n}.html" hreflang="zh-CN">Chinese original</a> has the full source notes and is the reference text.</p>'
def build_pages(LG):
  global LEDGER_UPD
  pages = []; written = 0
  try: LEDGER_UPD = json.load(open(os.path.join(ROOT, "data/ledger.json"), encoding="utf-8"))["updated"]
  except FileNotFoundError: pass
  for n in sorted(mapping, reverse=True):
    z = zh[n]; own_row = mapping[n] is not None
    d, raw, tag, _ = rows[mapping[n]] if own_row else (_d(z["date"]) + (f' · Day {z["day"]}' if z["day"] is not None else ""), "", "", None)
    title, body, text = split_row(n)
    cs = LG.get(n, []); lines = [ledger_line_en(c) for c in cs]
    c0 = next((c for c in cs if c["status"] == "corrected"), None) or next((c for c in cs if c["status"] == "partly"), None)
    suf = ""   # ✗ / ◐: dated status at the end of the summary, cut from the English text, never from the suffix
    if c0 and c0["status"] == "corrected": suf = f' (publicly corrected{" on " + c0["corrected_on"] if c0["corrected_on"] else ""}; see the judgment ledger)'
    elif c0: suf = f' (reconciled{" " + c0["reconciled"] if c0["reconciled"] else ""}: partly right; see the judgment ledger)'
    # rows that are all title (ENTRY 36, 42) had an empty description; a body that opens mid-sentence in lowercase (the title split
    # at a dash) reads as broken, so those summaries start at the title
    lead = text if (body and body[:1].islower()) else (body or title)
    desc = (lead[:157 - len(suf)] + "…" if len(lead) > 160 - len(suf) else lead) + suf
    pv = (PLAIN.get(n) or {}).get("en"); native = (PLAIN.get(n) or {}).get("kind") == "native"
    shown = pv["title"] if pv else title
    if pv:
        lead = ((pv["hook"] + " ") if pv.get("hook") else "") + pv["body"][0]
        desc = (lead[:157 - len(suf)] + "…" if len(lead) > 160 - len(suf) else lead) + suf
    url = f"{BASE}entries/en/{n}.html"; zurl = f"{BASE}entries/{n}.html"
    pub = z["pub"]
    # dateModified = max(published, the ledger dates this page's status line shows; same filter as the Chinese page: <= today,
    # full-date entries only). The Chinese page's later footnote dates are not claimed for this edition, which has no footnotes.
    # A backfill was published on its written date: ledger dates up to that day (its 补记 write date included) are not changes.
    lds = [dd for c in cs for dd in ED.ledger_dates(c) if not (z["written"] and dd <= z["written"])] if len(z["date_d"]) == 10 else []
    if pv and not native and PLAIN[n]["date"] > max([pub[:10]] + lds): lds.append(PLAIN[n]["date"]); reworded = True
    else: reworded = False
    lds += [datetime.datetime.strptime(x, "%b %d, %Y").date().isoformat() for x in re.findall(r"Correction \(([A-Z][a-z]{2} \d{1,2}, \d{4})\)", text)]   # a dated correction in the English text itself
    mod = ""
    for x in [pub] + [dd + "T13:00:00+08:00" for dd in lds]: mod = MD.later(mod, x)
    corr = [{"@type": "CorrectionComment", "text": t, **({"datePublished": w} if w else {}), "url": f"{BASE}theses-en.html#{c['call_id']}"}
            for c, (_, t, w) in zip(cs, lines) if c["status"] in ("corrected", "partly")]
    strip_html = (f'<div class="ee-ledger" id="ledger-status" role="note" aria-label="Judgment ledger status">'
                  + "".join(f'<p class="st-{c["status"]}">{h}</p>' for c, (h, _, _) in zip(cs, lines)) + "</div>") if cs else ""
    # one light line under the meta line (status chip + Ledger link); the full status strip goes into the reader fold
    line_html = (f'\n  <p class="ee-ledger-line" role="note" aria-label="Judgment ledger status">'
                 + "".join(f'<span class="ee-chip st-{c["status"]}">{LE[c["status"]]}</span>' for c in cs)
                 + f'<a href="../../theses-en.html#call-{n}">Ledger</a></p>') if cs else ""
    body_ps, note_ps, note_kinds = paragraphs(first_person(body)) if own_row else ([], [], [])
    THIRD.extend((n, x) for x in re.findall(r"[^.;]*\b(?:[Tt]he author|Zhang)\b[^.;]*", " ".join(body_ps + note_ps)) if own_row)
    k = len(note_ps) - (1 if note_ps and DISCLAIMER in note_ps[-1] else 0)
    inner = note_ps[:k] + ([f"  {strip_html}"] if strip_html else [])   # the fund disclaimer is in the page footer now
    folds = ('<details class="fold entry-fold" id="notes"><summary>What would prove me wrong, disclosures</summary><div class="fold-in">\n' + "\n".join(inner) + "\n</div></details>") if inner else ""
    if pv and not native:
        folds += (f'\n<p class="ee-zh">I wrote this one in Chinese; <a href="../{n}.html" hreflang="zh-CN">the original is here</a>. This English version dates from {en_day(PLAIN[n]["date"])}.</p>' if not own_row else
                  f'\n<details class="fold" id="original"><summary>Earlier English version</summary><div class="fold-in"><p>I reworded this entry on {en_day(PLAIN[n]["date"])}: the call is unchanged, and I added what happened later and any correction. This is the earlier English summary.</p>'
                  f'<h3>{esc(title)}</h3>\n' + "\n".join(body_ps) + "\n</div></details>")
    main_html = "".join(f"<p>{html.escape(x, quote=False)}</p>\n" for x in pv["body"]) if pv else "\n".join(body_ps)
    # visible date: only a date the status line explains ("updated", not "corrected": it can be a reconciliation that kept ⏳,
    # a later reading or a 补记 write date); a later dated note in the Chinese footnotes is named as not included here
    last = (f' · Written <time datetime="{pub}">{en_day(pub[:10])}</time>, after the event' if z["written"] else "")   # the event date stays the entry's date
    # the timeline-en.html row's date of a backfill can already say "· backfilled Aug 24" (126/127): that is the same written date, now in
    # the "Written" part with its machine timestamp, so the event-date <time> keeps only the event date and Day
    d_shown = re.sub(r"\s*·\s*backfilled [A-Z][a-z]{2,8}\.? \d{1,2}\s*$", "", d) if z["written"] else d
    last += f' · {("Reworded" if own_row else "English version") if reworded and mod[:10] == PLAIN[n]["date"] else "Last updated"} <time datetime="{mod[:10]}">{en_day(mod[:10])}</time>' if pub and mod[:10] > pub[:10] else ""
    zf = z["foot_mod"] if (pub and len(z["date_d"]) == 10) else ""
    if zf and zf > max(pub[:10], mod[:10]):
        last += (f' · The Chinese version has an extra note dated <time datetime="{zf}">{en_day(zf)}</time>'
                 f' → <a href="../{n}.html" hreflang="zh-CN">Read it (in Chinese)</a>')
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BlogPosting", "@id": url, "mainEntityOfPage": url, "url": url, "headline": shown[:110], **({"alternativeHeadline": title} if shown != title else {}), "description": desc, "inLanguage": "en",
         "datePublished": pub, "dateModified": mod or pub, **({"correction": corr[0] if len(corr) == 1 else corr} if corr else {}),
         "author": {"@id": f"{BASE}#cynthia"}, "isPartOf": {"@id": f"{BASE}#blog"},
         "translationOfWork": {"@id": zurl}, "articleBody": " ".join(pv["body"]) if pv else text, "image": SB.og(f"en-{n}")},
        SB.PERSON, {**SB.BLOG, "inLanguage": "en"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SB.NAME["en"], "item": f"{BASE}en.html"},
            {"@type": "ListItem", "position": 2, "name": "All entries (English)", "item": f"{BASE}entries/en/"},
            {"@type": "ListItem", "position": 3, "name": f"ENTRY {n}", "item": url}]}]}
    pages.append(dict(n=n, reader=bool(pv), late=bool(z["written"]), title=shown, hook=(pv or {}).get("hook", ""), st=(cs[0]["status"] if cs else ""), date=z["date"], day=z["day"], tag=tag, mod=(mod or pub)[:10], pub=(pub[:10] if z["written"] else z["date"])))
    older = next((m for m in sorted(mapping, reverse=True) if m < n), None); newer = next((m for m in sorted(mapping) if m > n), None)
    ttl = lambda m: ((PLAIN.get(m) or {}).get("en") or {}).get("title") or split_row(m)[0]
    pn = (f'<a rel="prev" href="{older}.html"><span>Earlier</span>{esc(ttl(older))}</a>' if older else "<span></span>") + (f'<a class="nx" rel="next" href="{newer}.html"><span>Later</span>{esc(ttl(newer))}</a>' if newer else "")
    page = head(f"{shown} · {SB.NAME['en']}", desc, url, zurl, n=n) + f"""
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
  </script>
</head>
<body>
{SB.masthead(2, "en", "", [("中文", f"../{n}.html", "zh-CN")])}
<main class="ar">
<article>
<p class="ar-m"><time datetime="{esc(z['date'])}">{esc(re.sub(r" · Day [0-9]+", "", d_shown))}, {z['date'][:4]}</time> · Entry {n}{last}</p>
<h1 class="ee-h1" data-first="{esc(title)}">{SB.tt(shown)}</h1>
<div class="ar-b">
{main_html}
</div>
{later_en(cs)}
<div class="folds">
{folds}
</div>
{REF.format(n=n) if own_row else ""}
</article>
{SB.author_box(2, "en")}
<nav class="pn" aria-label="Previous and next">{pn}</nav>
</main>
{SB.footer(2, "en")}{FOLD_JS}
{SB.tracker(2)}
</body>
</html>
"""
    written += wr(f"entries/en/{n}.html", page)
  return pages, written
pages, written = build_pages(load_ledger())
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
def _st(x): return "" if x in ("", "open") else f'<span class="st {x}">{SB.STATUS["en"][x][0]} {SB.STATUS["en"][x][1]}</span>'
LATE = ' <span style="white-space:nowrap">· written later</span>'
def li(p): return (f'<li><span class="ls-d">{_d(p["date"])}{LATE if p["late"] else ""}</span><div><a href="{p["n"]}.html">{esc(p["title"])}</a>{_st(p["st"])}' + (f'<p>{esc(p["hook"])}</p>' if p["hook"] else "") + "</div></li>")
rowsli = "\n".join(li(p) for p in pages if p["reader"]); older_rows = [p for p in pages if not p["reader"]]; oldli = "\n".join(li(p) for p in older_rows)
ld_idx = {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"All entries in English · {SB.NAME['en']}", "url": f"{BASE}entries/en/", "inLanguage": "en",
          "isPartOf": {"@id": f"{BASE}#blog"}, "hasPart": [{"@type": "BlogPosting", "@id": f"{BASE}entries/en/{p['n']}.html", "headline": p["title"][:110], "datePublished": p["pub"]} for p in pages]}
written += wr("entries/en/index.html", head(f"All {len(pages)} entries in English · {SB.NAME['en']}", f"{len(pages)} entries in English by Cynthia Zhang, founder of FutureX Capital, newest first. Each call is marked right or wrong once it settles.", f"{BASE}entries/en/", f"{BASE}entries/", og="website") + f"""
  <script type="application/ld+json">
{json.dumps(ld_idx, ensure_ascii=False)}
  </script>
</head>
<body>
{SB.masthead(2, "en", "entries", [("中文", "../", "zh-CN")])}
<main class="pg">
<h1>All entries in English</h1>
<p class="sub">Newest first. A mark after the title means the call has been settled. Entries without an English version are in the <a href="../" hreflang="zh-CN">Chinese list</a>.</p>
<ul class="ls">
{rowsli}
</ul>
<details class="fold"><summary>Older entries, as first written ({len(older_rows)})</summary><div class="fold-in"><p>I haven’t reworded these yet. They read like notes, because they were.</p><ul class="ls">
{oldli}
</ul></div></details>
{SB.author_box(2, "en")}
</main>
{SB.footer(2, "en")}
{SB.tracker(2)}
</body>
</html>
""")
urls = [f"  <url><loc>{BASE}entries/en/</loc><lastmod>{max(p['mod'] or p['date'] for p in pages)}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>"]
urls += [f"  <url><loc>{BASE}entries/en/{p['n']}.html</loc><lastmod>{p['mod'] or p['date']}</lastmod><changefreq>monthly</changefreq><priority>0.6</priority></url>" for p in pages if p["date"]]   # lastmod = dateModified date
written += wr("sitemap-entries-en.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
written += wr("data/entries-en-map.json", json.dumps({str(p["n"]): f"entries/en/{p['n']}.html" for p in pages}, ensure_ascii=False, indent=1) + "\n")
# timeline-en.html: give each mapped row a crawlable link to its page (idempotent)
inv = {i: n for n, i in mapping.items() if i is not None}
def addlink(m):
    i = next((k for k, r in enumerate(rows) if r[3].start() == m.start()), None)
    blk = m.group(0); blk = re.sub(r'\s*<a class="erow-link"[^>]*>[^<]*</a>', "", blk)
    if i is None or i not in inv: return blk
    return blk.replace("</span>\n    </div>", f'</span>\n      <a class="erow-link" href="entries/en/{inv[i]}.html">Read the entry →</a>\n    </div>', 1) if "</span>\n    </div>" in blk else blk
en2 = ROW_RE.sub(addlink, en)
written += wr("timeline-en.html", en2)
if THIRD: print("NOTE third person left on English pages:", sorted({(n, x.strip()[:140]) for n, x in THIRD})[:20])
print(f"OK · EN pages {len(pages)} of {len(rows)} rows · skipped {len(skipped)}: {skipped} · files changed {written}")
# judgment ledger (2026-11-21): gen-ledger.py reads the data/entries-en-map.json and the English h1s written above, so it runs here —
# buildN.py runs this script at its end (and asserts exit 0), and publish_daily.sh / publish_backfill.sh / ledger_apply.sh run it
# again; gen-entry-pages.py runs after this script and reads the same fresh ledger.json. Idempotent.
if "--no-ledger" not in sys.argv:
    import subprocess
    sys.stdout.flush()
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen-ledger.py"), "--root", ROOT])
    if r.returncode: sys.exit(r.returncode)
    # second pass: the English status lines now read the ledger.json gen-ledger.py just wrote (no-op when nothing changed)
    _, w2 = build_pages(load_ledger())
    if w2: print(f"OK · EN pages refreshed from the fresh ledger: {w2}")
