#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GEO: one page per question, for investors and AI founders (zh + en).

Input : data/answers.json  — list of items:
        {id, slug(optional; frozen on first build), persona_group ("投资人"|"创业者"), persona, q_zh, q_en, date (YYYY-MM-DD),
         entries [int], topics [slug from data/topics.json], related [ids],
         lead_zh, judgment_zh, facts_zh, landing_zh, falsify_zh (verbatim from the ENTRY footnote), status_zh,
         lead_en, judgment_en, facts_en, landing_en, falsify_en,
         optional: verdict_zh (str or list: verbatim quote(s) of a dated reconciliation note on a cited entry), status_en
         (hand-written English status, CJK-free), entities [record names for the holdings disclosure],
         notes_reviewed {entry: date}: a newer dated note that was read and does not bear on this answer (it stays out of
         the lead; the STALE warning comes back as soon as a note newer than that date lands)}
        q20's lead may carry the placeholder {holdings}: it is replaced by holdings_lib.portfolio() (never typed by hand).
Reads : timeline.html (number-fidelity gate: every number in every text field must appear verbatim in a cited ENTRY, allowing
        亿↔B/M unit conversions ×/÷10,100,1000; falsify_zh must be verbatim, clause by clause, after the same normalisation),
        theses.html + timeline.html footnotes (dated notes 「（D 对账/补对账/读数/更正：…）」「｜D 对账：…」), data/ledger.json (status),
        data/entries-en-map.json + entries/en/<N>.html (English h1 for source links), data/topics.json (entity names,
        non-holdings disclosure sentences), holdings.json via scripts/holdings_lib.py (every holdings sentence).
Verdict-first lead (2026-11-21): when a cited card changed after the question's date, the lead opens with the dated note
        「D 对账（ENTRY N）：<verdict_zh>」 and then 「原判断（date）：<lead>」, newest note first. verdict_zh is allowed only as a
        verbatim quote (≥12 characters, starting and ending at a clause boundary of the note) of a 对账 / 补对账 / 读数 / 更正 note
        dated after the question; it is required (else a ledger-template line + WARN, never a failed build) when a cited call's
        status changed to ✗ / ◐ / ✓, or a sub-claim was judged wrong, after the question's date (the change date is the first
        note carrying that verdict, not the last reconciliation). A cited card whose newest dated note (any label) is later
        than both the question and every quoted verdict is listed as 'WARN STALE'. A cited entry written after the question
        gets a 「后续日记」/ 'Later entry' line (its own title / English h1 only). English pages never translate the
        note: the line is a template from data/ledger.json (status, dates; retracted wording quoted as Chinese original), and
        the status bar is status_en or, when no faithful English exists, a ledger.json template (WARN lists those questions);
        a hand-written status_en that no longer shows a cited call's ✗ / ◐ / ✓ is treated as stale and replaced the same way.
        Template text carries only ledger.json fields (dates, ENTRY numbers) and quotes already gated on the Chinese side.
Writes: answers/<slug>.html, answers/en/<slug>.html, answers/index.html, answers/en/index.html, sitemap-answers.xml,
        robots.txt Sitemap line if missing, and the llms.txt Q&A index (only its own <!-- gen:answers --> block, through
        scripts/llms_sections.py: one line per question with the zh + en URL, the question, the index page's dates and each
        cited entry's ledger status from data/ledger.json, as of its 'updated' date; a cited card that data/ledger.json lacks
        or shows with another badge than theses.html is printed 台账待同步 + WARN; the block text is built and checked before
        any page is written). Slugs are frozen into data/answers.json on first build (never renamed after publish).
        Pages that print the portfolio sentence (q20's {holdings}, the two index pages) take holdings.json's 'updated' as a
        modification date.
Guards: number / verdict / falsifier gate → exit 1 before writing; a banned phrase in any rendered page → exit 1 before
        anything is written; a record name / alias the question's text names but its disclosure omits → WARN (never printed);
        companies a question names that are not in holdings.json are printed as 'PENDING disclosure qNN: X' and nothing is
        said about holding them (--strict-disclosure makes that exit 1). geo-check.py repeats the page checks hourly in CI.
Usage : python3 scripts/gen-answers.py [--root DIR] [--dry] [--no-verify] [--strict-disclosure]   (root: --root, else $CLAWQ_ROOT)
"""
import re, os, sys, json, html, shutil, tempfile

BASE = "https://cynthia-git11.github.io/clawq-diary/"
ROOT = os.environ.get("CLAWQ_ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if "--root" in sys.argv: ROOT = sys.argv[sys.argv.index("--root") + 1]
DRY = "--dry" in sys.argv; VERIFY = "--no-verify" not in sys.argv; STRICT_DISC = "--strict-disclosure" in sys.argv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True   # no scripts/__pycache__ in the repo
import holdings_lib as HL
import site_brand as SB, plain as PL
import llms_sections as LS
HOLD = HL.load()
SRC = ROOT
if DRY:
    W = tempfile.mkdtemp(prefix="answers-")
    for f in ["timeline.html", "robots.txt", "llms.txt"]:
        if os.path.exists(os.path.join(ROOT, f)): shutil.copy(os.path.join(ROOT, f), W)
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(W, "data"))
    ROOT = W
def rd(f): return open(os.path.join(ROOT, f), encoding="utf-8").read()
def wr(f, s):
    p = os.path.join(ROOT, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(s)
def strip(s): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()
def esc(s): return html.escape(s or "", quote=True)
TAG = re.compile(r"</?[A-Za-z][^>]*>")          # real tags only: card text has a literal "<8%"
def plain(s): return re.sub(r"\s+", " ", html.unescape(TAG.sub("", s or ""))).strip()
def norm(s): return re.sub(r"\s+", " ", html.unescape(s or "").replace(",", "").replace("，", "")).strip()   # = etext normalisation
WARN = []

Q = json.load(open(os.path.join(ROOT, "data/answers.json"), encoding="utf-8"))
TOPICS = {t["slug"]: t for t in json.load(open(os.path.join(ROOT, "data/topics.json"), encoding="utf-8"))}
idx = rd("timeline.html")
def block_at(s, start):
    i = start; depth = 0; tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
    while True:
        m = tag.search(s, i); depth += -1 if m.group(1) else 1; i = m.end()
        if depth == 0: return i
etext = {}; etitle = {}; edate = {}; eblk = {}
for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>', idx):
    n = int(m.group(1)); blk = idx[m.start():block_at(idx, m.start())]; eblk[n] = blk
    etext[n] = strip(blk).replace(",", "").replace("，", ""); etitle[n] = strip((re.search(r'<h3 class="entry-title">(.*?)</h3>', blk, re.S) or [None, ""])[1])
    dm = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", blk); edate[n] = f"{dm.group(1)}-{int(dm.group(2)):02d}-{int(dm.group(3)):02d}" if dm else ""

# ---------- slugs: frozen on first build ----------
STOP = set("a an the is are was were be been do does did has have had can could should would will may might of to in on for from by with as at and or vs vs. how what when why who which where whether if it its my our their this that these those i we you they them there here than then into over under about after before between still yet does".split())
def slugify(q):
    words = [w for w in re.sub(r"[^a-z0-9\s\-]", " ", q.lower()).split() if w not in STOP and len(w) > 1]
    return "-".join(words[:6]) or "q"
seen = set(); changed = False
for q in Q:
    if not q.get("slug"):
        s = slugify(q["q_en"]); base = s; k = 2
        while s in seen: s = f"{base}-{k}"; k += 1
        q["slug"] = s; changed = True
    seen.add(q["slug"])
if changed and not DRY:
    json.dump(Q, open(os.path.join(SRC, "data/answers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
assert len(seen) == len(Q), "duplicate slugs"

# ---------- ledger status, English titles, dated reconciliation notes ----------
LEDGER = {}; LEDGER_UPD = ""
try:
    _lj = json.load(open(os.path.join(ROOT, "data/ledger.json"), encoding="utf-8")); LEDGER_UPD = _lj.get("updated", "")
    for c in _lj["calls"]: LEDGER[int(c["entry"])] = c
except FileNotFoundError:
    WARN.append("data/ledger.json missing — English status bars only point to the ledger (run scripts/gen-ledger.py)")
EN_TITLE = {}
try:
    for k, rel in json.load(open(os.path.join(SRC, "data/entries-en-map.json"), encoding="utf-8")).items():
        fp = os.path.join(SRC, rel)
        h1 = re.search(r'<h1 class="ee-h1"[^>]*>(.*?)</h1>', open(fp, encoding="utf-8").read(), re.S) if os.path.exists(fp) else None
        if h1: EN_TITLE[int(k)] = plain(h1.group(1))
except FileNotFoundError: pass
HAS_EN_LEDGER = os.path.exists(os.path.join(SRC, "theses-en.html"))
th_raw = open(os.path.join(SRC, "theses.html"), encoding="utf-8").read() if os.path.exists(os.path.join(SRC, "theses.html")) else ""
def paren_at(s, i):
    d = 0
    for j in range(i, len(s)):
        if s[j] == "（": d += 1
        elif s[j] == "）":
            d -= 1
            if d == 0: return s[i + 1:j]
    return s[i + 1:]
LABELS = r"(补?对账|读数|更正)"          # quotable dated notes (the author's ledger wording); 更新 footnotes are holdings updates
NOTE_CARD = re.compile(r"（(\d{4}-\d{2}-\d{2}) ?" + LABELS)
NOTE_FOOT = re.compile(r"^\s*(\d{4}-\d{2}-\d{2}) ?" + LABELS)
NOTE_ANY = re.compile(r"（(\d{4}-\d{2}-\d{2}) ?([^：（）\s]{1,10})：")   # any dated card note (分母修正, 补记 …): staleness only
_notes = {}; _cardseg = {}
def card_seg(n):
    if n not in _cardseg:
        i = th_raw.find(f'<div class="call" id="call-{n}"'); j = th_raw.find('<div class="call"', i + 10) if i != -1 else -1
        _cardseg[n] = plain(th_raw[i:j if j != -1 else len(th_raw)]) if i != -1 else ""
    return _cardseg[n]
def notes_for(n):
    """dated notes on ENTRY n → [(date, label, text, where)]: the theses.html card 「（D 对账：…）」 and the timeline.html
    footnote 「｜D 对账：…」, labels 对账 / 补对账 / 读数 / 更正 (the author's published wording; a verdict quotes one verbatim)"""
    if n in _notes: return _notes[n]
    out = []; seg = card_seg(n)
    for m in NOTE_CARD.finditer(seg):
        body = paren_at(seg, m.start()); k = body.find("：")
        out.append((m.group(1), m.group(2), body[k + 1:] if k != -1 else body, "card"))
    for part in plain(eblk.get(n, "")).split("｜"):
        m = NOTE_FOOT.match(part)
        if m: out.append((m.group(1), m.group(2), part[m.end():].lstrip("：，, "), "footnote"))
    _notes[n] = out; return out
def newest_note(n):
    """(date, label) of the newest dated note on ENTRY n: any label on the card, the quotable labels in the footnote"""
    xs = [(m.group(1), m.group(2)) for m in NOTE_ANY.finditer(card_seg(n))] + [(d, lab) for d, lab, _, w in notes_for(n) if w == "footnote"]
    return max(xs) if xs else None
BOUND = "：，；。"                        # clause boundaries; a quote may also start after an em dash 「——」
def quoted_in(v, body):
    """v is a verbatim quote of body: ≥12 characters, starting and ending at a clause boundary (or the note's start / end)"""
    v = plain(v).rstrip("。"); b = plain(body)
    if len(v) < 12: return False
    i = b.find(v)
    while i != -1:
        z = i + len(v)
        if (i == 0 or b[i - 1] in BOUND + "（—") and (z == len(b) or b[z] in BOUND + "）"): return True
        i = b.find(v, i + 1)
    return False
MARK = {"corrected": ("记 ✗", "✗ 认错"), "partly": ("◐", "部分成立"), "verified": ("✓", "已验证"), "unresolvable": ("「无法裁定」", "「⊘ 无法裁定」", "记 ⊘"), "open": ("记 ✗",)}   # a bare ✗ also
# appears in falsifier wording (「✗ 线」「✗ 条件成立中」), so an open card is matched only on 「记 ✗」 or the judged-wrong wording itself
def decision_date(n, c):
    """the date a call's status changed to ✗ / ◐ / ✓, or a sub-claim was judged wrong / wording retracted; None while plainly
    open. The change date is the first dated note that carries the verdict (a later reconciliation that keeps the status does
    not move it); ledger.json's reconciled (the last reconciliation) is only the fallback."""
    st = c["status"]
    if st == "corrected" and c.get("correction_entry") and c.get("corrected_on"): return c["corrected_on"]
    if st == "open" and not (c.get("subclaim_judged_wrong") or c.get("retracted")): return None
    marks = MARK.get(st, ()) + tuple(x for x in (c.get("subclaim_judged_wrong"), c.get("retracted")) if x)
    ds = sorted(d for d, lab, body, w in notes_for(n) if w == "card" and any(k in body for k in marks))
    return ds[0] if ds else (c.get("corrected_on") if st == "corrected" else None) or c.get("reconciled")
def written_of(n): return (LEDGER.get(n) or {}).get("written_date") or edate.get(n, "")

LE = {"verified": "✓ Right", "corrected": "✗ Marked wrong", "partly": "◐ Partly right", "open": "Not settled", "unresolvable": "– Can’t be settled"}   # = gen-entries-en.py
NOTE_EN = {"对账": "reconciliation note", "补对账": "reconciliation note", "读数": "reading note", "更正": "correction note"}
def status_en_phrase(c, lead=False, quote=None, label="对账"):
    """English status from data/ledger.json fields only; the author's Chinese wording is quoted, never translated"""
    st = c["status"]; k = c.get("correction_entry"); rc = c.get("reconciled"); lr = c.get("last_reading")
    if st == "corrected": s = f'{LE[st]} on {c.get("corrected_on") or rc}' + (f" in ENTRY {k}" if k else " at the dated ledger reconciliation")
    elif st == "partly": s = f'{LE[st]} (reconciled {rc})'
    else: s = LE[st] + (" · resolution source missing" if c.get("source_missing") and st == "open" else "") + (f' (reconciled {rc})' if rc else "")
    if lr and (not rc or lr > rc): s += f"; last reading {lr}"
    if st == "unresolvable": s += "; neither right nor wrong, not counted as resolved"
    if lead:
        if c.get("retracted"): s += f'; retracted wording (Chinese original): 「{c["retracted"]}」'
        if c.get("subclaim_judged_wrong"): s += f'; sub-claim judged wrong at reconciliation (Chinese original): 「{c["subclaim_judged_wrong"]}」'
        if st == "open" and not (c.get("retracted") or c.get("subclaim_judged_wrong")) and quote: s += f"; {NOTE_EN.get(label, 'dated note')} (Chinese only): 「{quote}」"
    else:
        if c.get("retracted"): s += "; the retracted wording is quoted in Chinese on the ledger card"
        if c.get("subclaim_judged_wrong"): s += "; a sub-claim was judged wrong at reconciliation (wording in Chinese on the ledger card)"
        if st == "open" and c.get("resolve_dates"):
            r = c["resolve_dates"]; s += f'; final / review-until date{"s" if len(r) > 1 else ""} read from the card: {", ".join(r)}' + ("; overdue" if c.get("overdue") else "")
        if c.get("backfill"): s += f'; retrospective, written {c["written_date"]}, not scored as a forward call'
    return s
ZH_ST = {"verified": "✓ 已验证", "corrected": "✗ 已公开修正", "partly": "◐ 部分成立", "unresolvable": "⊘ 无法裁定"}
def verdict_template_zh(n, c, d):
    """the lead line when no dated note has been quoted yet: ledger status words only"""
    k = c.get("correction_entry")
    if c["status"] == "corrected" and k: return f"{d} 更正（ENTRY {n}）：在 ENTRY {k} 记 ✗ 已公开修正，原判断照原文保留，见判断台账"
    if c["status"] == "corrected": return f"{d} 对账（ENTRY {n}）：记 ✗ 已公开修正，原判断照原文保留，见判断台账"
    if c["status"] in ZH_ST: return f"{d} 对账（ENTRY {n}）：记 {ZH_ST[c['status']]}，见判断台账"
    if c.get("subclaim_judged_wrong"): return f"{d} 对账（ENTRY {n}）：一条子判断记 ✗，卡片维持 ⏳ 进行中，见判断台账"
    return f"{d} 对账（ENTRY {n}）：撤回措辞「{c['retracted']}」，卡片维持 ⏳ 进行中，见判断台账"

# ---------- verdicts (verbatim dated notes) ----------
problems = []
VERD = {}; REVIEWED = []
for q in Q:
    q["entries"] = [int(n) for n in q["entries"]]
    vs = q.get("verdict_zh") or []
    vs = [vs] if isinstance(vs, str) else list(vs)
    got = []
    for k, v in enumerate(vs):
        hits = [(d, lab, n, w) for n in q["entries"] for d, lab, body, w in notes_for(n) if d > q["date"] and quoted_in(v, body)]
        if not hits:
            problems.append(f"{q['id']} verdict_zh: not a verbatim quote (≥12 characters, clause to clause) of a 对账/读数/更正 note dated after {q['date']} on a cited entry — {v[:40]}"); continue
        d, lab, n, w = max(hits, key=lambda h: (h[0], h[3] == "card"))
        c = LEDGER.get(n); v = v.rstrip("。")
        same = any(g["entry"] == n and g["date"] == d for g in got)   # a second quote from the same note: no repeated status
        got.append(dict(entry=n, date=d, rank=(0, k), zh=f"{d} {lab}（ENTRY {n}）：{v}",
                        en=(f"Same {d} {NOTE_EN.get(lab, 'dated note')} (ENTRY {n}, Chinese only): 「{v}」" if same else
                            f"Ledger update {d} (ENTRY {n}): " + (status_en_phrase(c, True, v, lab) if c and (c["status"] == "open" or d >= (decision_date(n, c) or "")) else f"{NOTE_EN.get(lab, 'dated note')} (Chinese only): 「{v}」"))))
    for n in q["entries"]:       # required: a cited call whose status changed after the question was written
        c = LEDGER.get(n); d = decision_date(n, c) if c else None
        if not d or d <= q["date"] or any(g["entry"] == n and g["date"] >= d for g in got): continue
        WARN.append(f"VERDICT missing {q['id']}: ENTRY {n} is {c['status']} since {d} — lead shows the ledger template; quote the dated note into verdict_zh")
        got.append(dict(entry=n, date=d, rank=(1, q["entries"].index(n)), zh=verdict_template_zh(n, c, d), en=f"Ledger update {d} (ENTRY {n}): " + status_en_phrase(c, True)))
    seen_ok = {int(k): v for k, v in (q.get("notes_reviewed") or {}).items()}
    for n in q["entries"]:       # staleness: a dated note on a cited card that is newer than the question and every quoted verdict
        nn = newest_note(n)
        if not nn or nn[0] <= q["date"] or any(g["entry"] == n and g["date"] >= nn[0] for g in got): continue
        if seen_ok.get(n, "") >= nn[0]: REVIEWED.append(f"{q['id']}/ENTRY {n} ({nn[0]})"); continue
        WARN.append(f"STALE {q['id']}: ENTRY {n} has a {nn[1]} note dated {nn[0]} after the question and no verdict quotes it — quote it into verdict_zh")
    for n in q["entries"]:       # a cited entry written after the question: its own title / English h1, nothing else
        wd = written_of(n)
        if wd and wd > q["date"]:
            en = f"Later entry (English): ENTRY {n} · {EN_TITLE[n]} (written {wd})" if n in EN_TITLE else f"Later entry: ENTRY {n} (written {wd}; Chinese only)"
            got.append(dict(entry=n, date=wd, rank=(2, q["entries"].index(n)), zh=f"后续日记（ENTRY {n}，写于 {wd}）：{etitle.get(n, '')}", en=en, later=True))
            if f"ENTRY {n}" not in (q.get("status_zh") or ""): WARN.append(f"{q['id']} status_zh: says nothing about ENTRY {n}, written {wd} after the question")
    VERD[q["id"]] = sorted(got, key=lambda g: (g["date"], (-g["rank"][0], -g["rank"][1])), reverse=True)   # newest first

# ---------- number-fidelity gate (+ verbatim falsifier, + CJK-free status_en) ----------
FIELDS_ZH = ["lead_zh", "judgment_zh", "facts_zh", "landing_zh", "falsify_zh", "status_zh", "verdict_zh"]
FIELDS_EN = ["lead_en", "judgment_en", "facts_en", "landing_en", "falsify_en", "status_en"]
NUM = re.compile(r"\d+(?:\.\d+)?")
SMALL = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "12", "24", "30", "60", "90", "100"}
def enorm(s): return strip(s or "").replace(",", "").replace("，", "")   # exactly how etext is normalised
for q in Q:
    cited = " ".join(etext.get(n, "") for n in q["entries"])
    for n in q["entries"]:
        if n not in etext: problems.append(f"{q['id']}: cites ENTRY {n} which does not exist")
    for t in q.get("topics", []):
        if t not in TOPICS: problems.append(f"{q['id']}: unknown topic slug {t}")
    for f in FIELDS_ZH + FIELDS_EN:
        v = q.get(f) or ""; v = "　".join(v) if isinstance(v, list) else v
        txt = v.replace(",", "")
        txt = re.sub(r"ENTRY\s*\d+(?:\s*[/、和与&]\s*\d+)*", " ", txt)   # entry ids are references, not data
        for tok in set(NUM.findall(txt)):
            if tok in SMALL or re.fullmatch(r"20\d\d", tok): continue
            # unit conversions the English side makes: 亿↔B/M (×/÷10, 100, 1000) and 万↔absolute (×/÷10000)
            v = float(tok); alts = {tok} | {f"{v*10:g}", f"{v/10:g}", f"{v*100:g}", f"{v/100:g}", f"{v*1000:g}", f"{v/1000:g}", f"{v*10000:g}", f"{v/10000:g}"}
            if not any(a in cited for a in alts): problems.append(f"{q['id']} {f}: number {tok} not found in cited entries {q['entries']}")
    # falsify_zh is labelled 逐字取自日记尾注: every clause must be verbatim in a cited entry, after the etext normalisation
    for seg in re.split(r"[。；｜]|ENTRY \d+：", enorm(q.get("falsify_zh"))):
        if len(seg.strip()) >= 8 and seg.strip() not in cited: problems.append(f"{q['id']} falsify_zh: clause not verbatim in cited entries — {seg.strip()[:40]}")
    if q.get("status_en") and HL.CJK.search(q["status_en"]): problems.append(f"{q['id']} status_en: contains CJK characters")
    if q.get("status_en"):          # a hand-written English status that no longer shows a cited call's ✗ / ◐ / ✓ is stale: template instead
        miss = [n for n in q["entries"] if n in LEDGER and {"corrected": "✗", "partly": "◐", "verified": "✓", "unresolvable": "⊘"}.get(LEDGER[n]["status"], "") not in q["status_en"]]
        if miss: WARN.append(f"{q['id']} status_en disagrees with the ledger for ENTRY {', '.join(map(str, miss))} — ledger template used"); q.pop("status_en")
    for f in ("lead_zh", "lead_en", "judgment_zh", "judgment_en", "facts_zh", "facts_en", "landing_zh", "landing_en", "status_zh", "status_en", "verdict_zh"):
        v = q.get(f) or ""; v = " ".join(v) if isinstance(v, list) else v
        if HL.banned_hits(v): problems.append(f"{q['id']} {f}: banned disclosure phrase {HL.banned_hits(v)}")
# the reader's answer (plain_zh / now_zh / plain_en / now_en): every number must be in the cited entries, the question's own checked fields or the ledger rows
PLAIN_F = ["plain_zh", "now_zh", "plain_en", "now_en"]
EN_MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
for q in Q:
    pool = " ".join(etext.get(n, "") for n in q["entries"]) + " " + " ".join(enorm(" ".join(v) if isinstance(v, list) else v) for v in (q.get(f) or "" for f in FIELDS_ZH + FIELDS_EN)) + " " + json.dumps([LEDGER.get(n) for n in q["entries"]], ensure_ascii=False)
    for f in PLAIN_F:
        v = q.get(f) or ""; v = " ".join(v) if isinstance(v, list) else v
        for tok in set(NUM.findall(v.replace(",", "").replace("，", ""))):
            if tok in SMALL or re.fullmatch(r"20\d\d", tok): continue
            x = float(tok); alts = {tok} | {f"{x * k:g}" for k in (.0001, .001, .01, .1, 10, 100, 1000, 10000)}
            if not any(a in pool for a in alts): problems.append(f"{q['id']} {f}: number {tok} not found in the cited entries or the checked answer")
        if HL.banned_hits(v): problems.append(f"{q['id']} {f}: banned disclosure phrase {HL.banned_hits(v)}")
        if re.search(r"台账|证伪口|记 ?[✓✗◐⏳]|ENTRY ?\d", v): problems.append(f"{q['id']} {f}: internal wording — {re.search(r'台账|证伪口|记 ?[✓✗◐⏳]|ENTRY ?[0-9]+', v)[0]}")
if VERIFY and problems:
    print("NUMBER-FIDELITY GATE FAILED:"); [print("  ✗", p) for p in problems]; sys.exit(1)
no_en = [q["id"] for q in Q if not q.get("status_en")]
if no_en: WARN.append(f"status_en: no faithful English status for {len(no_en)} questions — English status bars generated from data/ledger.json: {', '.join(no_en)}")

# ---------- disclosure: Claude sentence + holdings_lib (holdings.json, fixed sentences) + non-holdings topic sentences ----------
CLAUDE_ZH = "本日记由 Claude 系工具写作与核实，涉及 Anthropic 的判断（有利或不利）都请打折读"
CLAUDE_EN = "This diary is written and verified with Claude; discount any judgment about Anthropic, favourable or not"
PENDING = []
def entity_names(q):
    names = list(q.get("entities", []))
    for t in q.get("topics", []): names += HL.TOPIC_ENTITIES.get(t, []) + TOPICS.get(t, {}).get("entities", [])
    return names
def disclosure(q, zh):
    parts = [CLAUDE_ZH if zh else CLAUDE_EN]
    hs, pend = HL.statement(HOLD, entity_names(q), zh)
    if zh: PENDING.extend((q["id"], p) for p in pend if (q["id"], p) not in PENDING)
    parts += hs
    for t in q.get("topics", []):
        d = TOPICS.get(t, {}).get("disclosure" if zh else "disclosure_en")
        if not d or t == "anthropic": continue          # the Claude sentence above already covers Anthropic
        if re.search(r"天际|FutureX", d) or HL.banned_hits(d):   # holdings wording comes only from holdings.json
            w = f"topics.json {t}: disclosure carries holdings wording — ignored (holdings come from holdings.json)"
            if zh and w not in WARN: WARN.append(w)
            continue
        d = re.sub(r"^本日记由 Claude 系工具写作(与核实)?，", "", d); d = re.sub(r"^This diary is written with Claude, which", "Claude", d)
        if d and d not in parts: parts.append(d)
    return ("利益披露：" if zh else "Disclosure: ") + ("；".join(parts) if zh else ". ".join(parts)) + ("。" if zh else ".")
def uses_portfolio(q): return any("{holdings}" in (q.get(f) or "") for f in ("lead_zh", "lead_en"))
def fill(s, zh): return (s or "").replace("{holdings}", ("；".join(HL.portfolio(HOLD, True)) if zh else ". ".join(HL.portfolio(HOLD, False))))
TEXT_F = ["q_zh", "q_en", "lead_zh", "lead_en", "judgment_zh", "judgment_en", "facts_zh", "facts_en", "landing_zh", "landing_en",
          "falsify_zh", "falsify_en", "status_zh", "status_en", "verdict_zh"]
def named_not_disclosed(q):
    """record names / aliases the question's own text names (Latin: whole word, case-sensitive; CJK: substring) that its
    disclosure does not cover — a WARN for the author's checklist only; nothing is ever printed from this scan"""
    t = " ".join(" ".join(v) if isinstance(v, list) else (v or "") for v in (q.get(f) for f in TEXT_F))
    have = {(HL.lookup(HOLD, x) or {}).get("name") for x in entity_names(q)}; out = []
    if uses_portfolio(q): have |= {r["name"] for r in HOLD["rows"].values() if r["kind"] in ("held", "exited")}
    for r in HOLD["rows"].values():
        if r["name"] in have or r["kind"] == "fund": continue
        for a in [r["name"]] + r["aliases"] + SCAN_ONLY.get(r["name"], []):
            hit = (a in t) if HL.CJK.search(a) else re.search(r"(?<![A-Za-z0-9])" + re.escape(a) + r"(?![A-Za-z0-9])", t)
            if hit: out.append(f"{r['name']} (as {a})"); break
    return out
SCAN_ONLY = {"字节跳动": ["字节", "火山引擎"]}   # short forms the site writes; used by the WARN scan only, never printed
HOLD_UPD = HOLD.get("updated", "")

PERSON, BLOG = SB.PERSON, SB.BLOG
PLAIN = PL.load(SRC)
BYID = {q["id"]: q for q in Q}

MONS = "January February March April May June July August September October November December".split()
def en_day(d): return f"{MONS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}" if d and len(d) == 10 else (d or "")
ZHQ = re.compile(r"「[^「」]*(?:「[^「」]*」[^「」]*)*」")
def zh_spans(h): return ZHQ.sub(lambda m: f'<span lang="zh-CN">{m.group(0)}</span>', h)   # Chinese quotes on English pages
def cut300(s, n=300):
    """meta descriptions only: cut at a sentence end (。；！？ or '. ' / '; '), else a clause comma, else a space that does not
    split a number from its unit — never inside a number or a quote's unit"""
    if len(s) <= n: return s
    w = s[:n - 2]; cut = w.rstrip()
    for pat in (r"[。；！？]|[.;](?= )", r"[，,](?= ?\S)", r"(?<=[^\d.,$%–-]) (?=[^\d$%])"):
        ends = [m.end() for m in re.finditer(pat, w) if m.end() >= n // 2]
        if ends: cut = w[:ends[-1]].rstrip(" ，,；;"); break
    return cut + "…" + "」" * max(0, cut.count("「") - cut.count("」"))   # a cut inside a quote closes it
def lead_parts(q, zh):
    """→ (verdict line, lead line, description, last verdict date): the verdict-first lead"""
    lead = fill(q.get("lead_zh" if zh else "lead_en"), zh)
    vs = VERD.get(q["id"], [])
    if not vs: return "", lead, cut300(lead), ""
    end = lambda x, z: x if x[-1:] in ("。", "！", "？", ".") else x + ("。" if z else ".")
    vline = ("" if zh else " ").join(end(v["zh" if zh else "en"], zh) for v in vs)
    if not zh and any(not v.get("later") and (LEDGER.get(v["entry"]) or {}).get("status") in ("corrected", "partly", "unresolvable") or
                      (LEDGER.get(v["entry"]) or {}).get("subclaim_judged_wrong") for v in vs):
        vline += " The original call below is kept as written."
    orig = f"原判断（{q['date']}）：{lead}" if zh else f"Original call ({q['date']}): {lead}"
    return vline, orig, cut300(vline + " " + orig), max(v["date"] for v in vs)
def page_updated(q):
    """→ (date, label kind): the newest of the question's own update, its verdicts, and the holdings record for {holdings}"""
    vdate = lead_parts(q, True)[3]
    u = max(q.get("updated", ""), q.get("date", ""), vdate, HOLD_UPD if uses_portfolio(q) else "")
    k = "ledger" if u == vdate else "page"
    pd = q.get("plain_date", "")                   # the day the visible answer was reworded
    return (pd, "plain") if pd > u else (u, k)
def status_en_html(q, up):
    """→ (html, plain): hand-written status_en, else one template line per cited entry from data/ledger.json"""
    if q.get("status_en"): return esc(q["status_en"]), q["status_en"]
    ledger = f"{up}theses-en.html" if HAS_EN_LEDGER else f"{up}theses.html"
    if not LEDGER: return f'see the <a href="{ledger}">judgment ledger</a>', "see the judgment ledger"
    hs, ps = [], []
    for n in q["entries"]:
        c = LEDGER.get(n)
        if not c: hs.append(f"ENTRY {n}: not on the judgment ledger"); ps.append(hs[-1]); continue
        t = status_en_phrase(c); ps.append(f"ENTRY {n}: {t}")
        hs.append(f'<a href="{ledger}#call-{n}">ENTRY {n}</a>: {esc(t)}')
    tail = "Generated from the judgment ledger; the dated reconciliation notes are in Chinese on the ledger cards."
    return " · ".join(hs) + ". " + tail, " · ".join(ps) + ". " + tail

def page(q, zh):
    depth = 1 if zh else 2; up = "../" * depth
    url = BASE + (f"answers/{q['slug']}.html" if zh else f"answers/en/{q['slug']}.html")
    alt = BASE + (f"answers/en/{q['slug']}.html" if zh else f"answers/{q['slug']}.html")
    alt_rel = f"en/{q['slug']}.html" if zh else f"../{q['slug']}.html"
    g = lambda k: q.get(k + ("_zh" if zh else "_en")) or ""
    title = g("q"); judg, facts, land, fals = g("judgment"), g("facts"), g("landing"), g("falsify")
    vline, orig, desc, vdate = lead_parts(q, zh)
    if zh: status_h = esc(q.get("status_zh", "")); status = q.get("status_zh", "")
    else: status_h, status = status_en_html(q, up)
    C = "：" if zh else ": "
    pl0 = q.get("plain_zh" if zh else "plain_en")
    if pl0: desc = cut300(" ".join(pl0) if not zh else "".join(pl0))
    answer_txt = (("" if zh else " ").join(pl0) + (("现在：" if zh else " Now: ") + (q.get("now_zh" if zh else "now_en") or "") if q.get("now_zh" if zh else "now_en") else "") + ("" if zh else " ") + disclosure(q, zh)) if pl0 else " ".join(x for x in [vline, orig, judg, facts, land, (("证伪口：" if zh else "Falsifier: ") + fals) if fals else "",
                                      (("台账状态：" if zh else "Ledger status: ") + status) if status else ""] if x)
    date = q.get("date") or max((edate.get(n, "") for n in q["entries"]), default="")
    updated, ukind = page_updated(q)
    def src1(n):
        if zh: return f'<a href="{up}entries/{n}.html">{esc(PLAIN[n]["title"] if n in PLAIN else etitle.get(n, ""))}</a>（{edate.get(n, "")}）'
        if n in EN_TITLE: return f'<a href="{up}entries/en/{n}.html">{esc(EN_TITLE[n])}</a> ({edate.get(n, "")})'
        return f'<a href="{up}entries/{n}.html" hreflang="zh-CN">ENTRY {n} · <span lang="zh-CN">{esc(etitle.get(n, ""))}</span></a> (Chinese)'
    src = "".join(f"<li>{src1(n)}</li>" for n in q["entries"])
    cites = [f"{BASE}entries/{n}.html" if zh or n not in EN_TITLE else f"{BASE}entries/en/{n}.html" for n in q["entries"]]
    rel = [BYID[r] for r in q.get("related", []) if r in BYID and r != q["id"]]
    rel_html = "".join(f'<li><a href="{r["slug"]}.html">{esc(r["q_zh"] if zh else r["q_en"])}</a></li>' for r in rel)
    tops = [TOPICS[t] for t in q.get("topics", []) if t in TOPICS]
    tops_html = " · ".join(f'<a href="{up}topics/{t["slug"]}.html">{esc(t["name"] if zh else t["name_en"])}</a>' for t in tops if os.path.exists(os.path.join(SRC, "topics", t["slug"] + ".html")))
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": ["WebPage", "FAQPage"], "@id": url, "url": url, "name": title, "headline": title, "description": desc, "inLanguage": "zh-CN" if zh else "en",
         "datePublished": date, "dateModified": updated, "isPartOf": {"@id": f"{BASE}#blog"}, "author": {"@id": f"{BASE}#cynthia"},
         "about": [{"@type": "Organization", "name": t["name_en"] if not zh else t["name"], "url": t.get("url", "")} if t.get("url") else {"@type": "Thing", "name": t["name_en"] if not zh else t["name"]} for t in tops],
         "citation": cites,
         "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".aw-lead"]},
         "mainEntity": [{"@type": "Question", "@id": f"{url}#q", "name": title, "dateCreated": date, "author": {"@id": f"{BASE}#cynthia"},
                         "acceptedAnswer": {"@type": "Answer", "text": answer_txt, "dateCreated": date, **({"dateModified": updated} if updated != date else {}),
                                            "url": url, "author": {"@id": f"{BASE}#cynthia"}, "citation": cites}}]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SB.NAME["zh" if zh else "en"], "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "问答" if zh else "Q&A", "item": BASE + ("answers/" if zh else "answers/en/")},
            {"@type": "ListItem", "position": 3, "name": title, "item": url}]},
        PERSON, BLOG]}
    L = ({"judg": "我的判断", "facts": "依据", "land": "怎么用", "fold": "怎么算我错、利益披露", "src": "出自这几篇", "rel": "相关问题", "topics": "按公司看", "judged": "最早写于", "now": "现在：", "full": "当初的完整回答", "fold0": "怎么算我错、利益披露", "fold1": "当初的完整回答、怎么算我错、利益披露"} if zh else
         {"judg": "My call", "facts": "What it rests on", "land": "What to do with it", "fold": "What would prove me wrong, disclosures", "src": "From these entries", "rel": "Related questions", "topics": "By company (Chinese)", "judged": "First written", "now": "Now: ", "full": "The full answer as first written", "fold0": "What would prove me wrong, disclosures", "fold1": "The full original answer, what would prove me wrong, disclosures"})
    T = (lambda h: h) if zh else zh_spans
    if not zh and vline:                           # the dated notes are Chinese: say the verdict in English and link the card
        bits = []
        for n in q["entries"]:
            c = LEDGER.get(n)
            if c and c["status"] == "corrected": bits.append(f'Entry {n} was marked wrong on {en_day(c.get("corrected_on") or c.get("reconciled"))}.')
            elif c and c["status"] == "partly": bits.append(f"Entry {n} was marked partly right.")
        n1 = next((v["entry"] for v in VERD.get(q["id"], []) if v["entry"] in LEDGER), None)
        see = f'Later readings are on the <a href="{up}theses.html{f"#call-{n1}" if n1 else ""}" hreflang="zh-CN">scorecard</a> (in Chinese).'
        lead_html = f'<span class="aw-verdict">{esc(" ".join(bits))}{" " if bits else ""}{see}</span><br /> <span class="aw-orig">{T(esc(orig))}</span>'
    else: lead_html = (f'<span class="aw-verdict">{T(esc(vline))}</span><br /> <span class="aw-orig">{T(esc(orig))}</span>' if vline else T(esc(orig)))
    sections = [f'<h2>{L[k]}</h2>\n<p>{esc(v)}</p>' for k, v in (("judg", judg), ("facts", facts), ("land", land)) if v]
    pl, now = q.get("plain_zh" if zh else "plain_en"), q.get("now_zh" if zh else "now_en")
    fold = (f'<p><b>{"证伪口" if zh else "Falsifier"}{C}</b>{esc(fals)}</p>' if fals else "") + (f'<p><b>{"对账状态" if zh else "Status"}{C}</b>{status_h}</p>' if status else "") + f"<p>{esc(disclosure(q, zh))}</p>"
    if pl:      # the reader sees the plain answer; the original, checked answer sits in the fold
        disp = [x if zh else PL.curly(x) for x in pl]; now = now if zh or not now else PL.curly(now)
        body = "\n".join(f'<p class="{"aw-lead aw-p" if i == 0 else "aw-p"}">{T(esc(x))}</p>' for i, x in enumerate(disp)) + (f'\n<p class="later aw-now"><b>{L["now"]}</b>{T(esc(now))}</p>' if now else "")
        fold = f'<h3>{L["full"]}</h3><p>{lead_html}</p>' + "".join(f"<h3>{L[k]}</h3><p>{esc(v)}</p>" for k, v in (("judg", judg), ("facts", facts), ("land", land)) if v) + f'<h3>{L["fold0"]}</h3>' + fold
        L["fold"] = L["fold1"]
    else: body = f'<p class="aw-lead">{lead_html}</p>\n' + chr(10).join(sections)
    mod = f'<meta property="article:modified_time" content="{updated}" />' if updated != date else ""
    rel_div = f'<h2>{L["rel"]}</h2><ul>{rel_html}</ul>' if rel_html else ""
    top_div = f'<p style="margin-top:12px">{L["topics"]}{C}{tops_html}</p>' if tops_html else ""
    ulab = {"ledger": "台账更新" if zh else "Ledger updated", "plain": "改写" if zh else "Reworded"}.get(ukind, "更新" if zh else "Updated")
    upd_meta = (f' · {ulab} <time datetime="{updated}">{updated}</time>') if updated != date else ''
    lg = "zh" if zh else "en"
    return f"""<!DOCTYPE html>
<html lang="{'zh-CN' if zh else 'en'}">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)} · {SB.NAME[lg]}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{url}" />
  <link rel="alternate" hreflang="{'zh-CN' if zh else 'en'}" href="{url}" /><link rel="alternate" hreflang="{'en' if zh else 'zh-CN'}" href="{alt}" /><link rel="alternate" hreflang="x-default" href="{BASE}answers/{q['slug']}.html" />
  <meta name="robots" content="index,follow,max-snippet:-1" />
  <meta property="og:type" content="article" /><meta property="og:title" content="{esc(title)}" /><meta property="og:description" content="{esc(desc)}" /><meta property="og:url" content="{url}" /><meta property="og:image" content="{SB.og()}" />
  <meta property="article:published_time" content="{date}" />{mod}
{SB.head(depth, lg)}
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
  </script>
</head>
<body>
{SB.masthead(depth, lg, "answers", [("EN" if zh else "中文", alt_rel, "en" if zh else "zh-CN")])}
<main class="ar">
<article>
<p class="ar-m">{L["judged"]} <time datetime="{date}">{date}</time>{upd_meta}</p>
<h1>{SB.tt(title)}</h1>
<div class="ar-b">
{body}
</div>
<div class="folds"><details class="fold" id="notes"><summary>{L["fold"]}</summary><div class="fold-in">{fold}</div></details></div>
<section class="rel"><h2>{L["src"]}</h2><ul class="aw-src">{src}</ul>{rel_div}{top_div}</section>
</article>
{SB.author_box(depth, lg)}
</main>
{SB.footer(depth, lg)}
{SB.tracker(depth)}
</body>
</html>
"""

def index_page(zh):
    depth = 1 if zh else 2; up = "../" * depth
    url = BASE + ("answers/" if zh else "answers/en/"); alt = BASE + ("answers/en/" if zh else "answers/")
    items = [q for q in Q if q.get("lead_zh" if zh else "lead_en")]
    groups = [("创业者", "做公司的人会问" if zh else "If you’re building"), ("投资人", "投公司的人会问" if zh else "If you invest")]   # founders first: they are who this page is for
    upd = {q["id"]: page_updated(q) for q in items}
    T = (lambda h: h) if zh else zh_spans
    def li(q):
        u, uk = upd[q["id"]]
        ul = (" · " + (("台账更新 " if zh else "ledger updated ") if uk == "ledger" else ("改写 " if zh else "reworded ") if uk == "plain" else ("更新 " if zh else "updated ")) + u) if u != q.get("date", "") else ""
        vline, orig = lead_parts(q, zh)[:2]      # the full lead, never the cut meta description
        pl = q.get("plain_zh" if zh else "plain_en")
        if pl: return f'<li class="nd"><div><a href="{q["slug"]}.html">{esc(q["q_zh"] if zh else q["q_en"])}</a><p>{T(esc(pl[0] if zh else PL.curly(pl[0])))}</p></div></li>'
        return (f'<li><span class="ls-d">{u}</span><div><a href="{q["slug"]}.html">{esc(q["q_zh"] if zh else q["q_en"])}</a>'
                f'<p>{T(esc((vline + " " + orig) if vline else orig))}</p></div></li>')
    secs = []
    for key, label in groups:
        qs = [q for q in items if q.get("persona_group") == key]
        if not qs: continue
        qs.sort(key=lambda q: q["slug"] != "arr-and-token-volume-in-pitch-deck")   # stable: the ARR question opens its group
        hid = ' id="founders"' if key == "创业者" else ""
        secs.append(f'<h2{hid}>{esc(label)}</h2>\n<ul class="ls ls-a">\n' + "\n".join(li(q) for q in qs) + "\n</ul>")
    title = f"{len(items)} 个问题，我直接答" if zh else f"{len(items)} questions, answered straight"
    desc = ("估值倍数、上市时间、算力合同、模型定价、出海合规。张倩用写过的日记回答，每条都有日期、出处和对错。" if zh else
            "Valuation multiples, IPO timing, compute contracts, model pricing, compliance. Cynthia Zhang answers from her diary; every answer is dated and sourced, and I say so where I got it wrong.")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url, "url": url, "name": title, "description": desc, "inLanguage": "zh-CN" if zh else "en", "isPartOf": {"@id": f"{BASE}#blog"}, "author": {"@id": f"{BASE}#cynthia"},
         "dateModified": max([u for u, _ in upd.values()] + [HOLD_UPD]),
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "name": q["q_zh"] if zh else q["q_en"], "url": BASE + (f"answers/{q['slug']}.html" if zh else f"answers/en/{q['slug']}.html")} for i, q in enumerate(items)]}},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": SB.NAME["zh" if zh else "en"], "item": BASE}, {"@type": "ListItem", "position": 2, "name": "问答" if zh else "Q&A", "item": url}]},
        PERSON, BLOG]}
    intro = ("答案都出自我写过的日记，按今天的看法回答。以前说错的会直说，当初的完整回答折叠在每页下面。" if zh else
             "Every answer comes from entries I wrote, brought up to date. Where I got it wrong I say so; the original answer is folded at the bottom of each page.")
    fold = (("本日记由 Claude 系工具写作与核实，涉及 Anthropic 的答案请打折读。利益披露：" + "；".join(HL.portfolio(HOLD, True)) + "。") if zh else
            ("This diary is written and verified with Claude; discount answers touching Anthropic. Disclosure: " + ". ".join(HL.portfolio(HOLD, False)) + "."))
    lg = "zh" if zh else "en"
    return f"""<!DOCTYPE html>
<html lang="{'zh-CN' if zh else 'en'}">
<head>
  <meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)} · {SB.NAME[lg]}</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{url}" />
  <link rel="alternate" hreflang="{'zh-CN' if zh else 'en'}" href="{url}" /><link rel="alternate" hreflang="{'en' if zh else 'zh-CN'}" href="{alt}" /><link rel="alternate" hreflang="x-default" href="{BASE}answers/" />
  <meta name="robots" content="index,follow,max-snippet:-1" />
  <meta property="og:type" content="website" /><meta property="og:title" content="{esc(title)}" /><meta property="og:description" content="{esc(desc)}" /><meta property="og:url" content="{url}" /><meta property="og:image" content="{SB.og()}" />
{SB.head(depth, lg)}
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
  </script>
</head>
<body>
{SB.masthead(depth, lg, "answers", [("EN", "en/", "en")] if zh else [("中文", "../", "zh-CN")])}
<main class="pg">
<h1>{esc(title)}</h1>
<p class="sub">{esc(intro)}</p>
{chr(10).join(secs)}
<div class="folds"><details class="fold"><summary>{"利益披露" if zh else "Disclosures"}</summary><div class="fold-in"><p>{esc(fold)}</p></div></details></div>
{SB.author_box(depth, lg)}
</main>
{SB.footer(depth, lg)}
{SB.tracker(depth)}
</body>
</html>
"""

for q in Q:
    disclosure(q, True)               # collects PENDING before anything is written
    miss = named_not_disclosed(q)
    if miss: WARN.append(f"DISCLOSURE {q['id']}: the text names {', '.join(miss)} but its disclosure does not — add to entities if it is the company")
if PENDING:
    for qid, nme in PENDING: print(f"PENDING disclosure {qid}: {nme}")
    if STRICT_DISC: print("--strict-disclosure: the companies above are not in holdings.json"); sys.exit(1)
OUT = {}
for q in Q:
    OUT[f"answers/{q['slug']}.html"] = page(q, True); OUT[f"answers/en/{q['slug']}.html"] = page(q, False)
OUT["answers/index.html"] = index_page(True); OUT["answers/en/index.html"] = index_page(False)
# llms.txt Q&A index: its own <!-- gen:answers --> block (scripts/llms_sections.py), one line per question with both URLs, the
# question as the page title, the same dates as the index page and each cited entry's status from data/ledger.json
SYM = {"verified": "✓", "corrected": "✗", "partly": "◐", "open": "⏳", "unresolvable": "⊘"}
# the badge on each theses.html card (the ledger's source of truth): a card data/ledger.json does not have yet (buildN.py added
# it, gen-ledger.py has not run) or whose badge changed since (a reconciliation without gen-ledger.py) is marked 台账待同步,
# never printed with a stale status or as a bare number (which the legend reserves for entries without a card)
TH_ST = {}
for _c in re.split(r'(?=<div class="call"[^>]*>)', th_raw)[1:]:
    _n = re.search(r'<div class="claim"><a href="(?:(?:index|timeline)\.html#entry-|entries/)(\d+)', _c); _b = re.search(r'<span class="badge (b-ok|b-bad|b-part|b-open|b-void)">', _c)
    if _n and _b: TH_ST[int(_n.group(1))] = {"b-ok": "verified", "b-bad": "corrected", "b-part": "partly", "b-open": "open", "b-void": "unresolvable"}[_b.group(1)]
_unsynced = set()
def llms_line(q):
    u, uk = page_updated(q)
    when = q.get("date", "") + ((" · " + ("台账更新 " if uk == "ledger" else "改写 " if uk == "plain" else "更新 ") + u) if u != q.get("date", "") else "")
    st = []
    for n in q["entries"]:
        c = LEDGER.get(n)
        if c and (n not in TH_ST or TH_ST[n] == c["status"]):
            st.append(f"ENTRY {n} {SYM[c['status']]}" + ("（子判断 ✗）" if c.get("subclaim_judged_wrong") else "") + ("（补记）" if c.get("backfill") else ""))
        elif n in TH_ST:
            st.append(f"ENTRY {n}（台账待同步）"); _unsynced.add(n)
        else: st.append(f"ENTRY {n}")
    return (f"- [{q['q_zh']}]({BASE}answers/{q['slug']}.html) · [{q['q_en']}]({BASE}answers/en/{q['slug']}.html)"
            f" — {when} · {' · '.join(st)}")
LLMS = None
if os.path.exists(os.path.join(ROOT, "llms.txt")):
    _llq = [q for q in Q if q.get("lead_zh")]
    _llb = [f"## 问答索引 Q&A index\n\n{len(_llq)} 个投资人与 AI 创业者会问的问题，一题一页，中文与英文各一个 URL，链接文字照抄页面上的问题。"
            "每行之后：判断日（「台账更新 / 更新」日期与问答总索引页一致）· 所引日记及其在判断台账里的当前状态（✓ 已验证 / ✗ 已公开修正 / "
            f"◐ 部分成立 / ⏳ 进行中 / ⊘ 无法裁定，取自 data/ledger.json{'（' + LEDGER_UPD + ' 更新）' if LEDGER_UPD else ''}；「子判断 ✗」为对账时判错的子判断、卡片状态不变；"
            "「补记」为事后补记、单独计数；「台账待同步」为台账页已有卡片、data/ledger.json 尚未更新，以台账页为准；不在台账的只列编号）。"
            f"总索引 [answers/]({BASE}answers/) · [answers/en/]({BASE}answers/en/)，站点地图 [sitemap-answers.xml]({BASE}sitemap-answers.xml)。"]
    _groups = [("投资人", "### 投资人 Investors"), ("创业者", "### 创业者 Founders")]
    _groups += [(g, f"### {g}") for g in dict.fromkeys(q.get("persona_group") or "其他" for q in _llq) if g not in ("投资人", "创业者")]
    _nl = 0
    for key, label in _groups:
        qs = [q for q in _llq if (q.get("persona_group") or "其他") == key]
        if qs: _llb.append(label + "\n" + "\n".join(llms_line(q) for q in qs)); _nl += len(qs)
    assert _nl == len(_llq), "llms.txt Q&A index: a question fell out of every group"
    if _unsynced: WARN.append(f"llms.txt Q&A index: ENTRY {', '.join(map(str, sorted(_unsynced)))} marked 台账待同步 — data/ledger.json disagrees with theses.html (run scripts/gen-ledger.py, then this script)")
    LLMS = "\n\n".join(_llb)
else: WARN.append("llms.txt not found — Q&A index not written")
# output guard, before anything is written: no banned disclosure phrase in any rendered page (a clause quoted verbatim from
# ENTRY 131–139 is exempt)
ORIG = " ".join(plain(eblk.get(n, "")) for n in range(131, 140))
bad = [(f, h) for f, s in list(OUT.items()) + [("llms.txt <!-- gen:answers -->", LLMS or "")] for h in HL.banned_hits(plain(s), ORIG)]
for f, h in bad: print(f"  ✗ banned phrase in {f}: {h}")
if bad:
    for w in WARN: print("WARN " + w)
    print("gen-answers FAILED: banned disclosure phrase in output — nothing written"); sys.exit(1)
_ll = _ll2 = None
if LLMS is not None:      # before anything is written: LS.put refuses a block carrying a buildN.py anchor (ValueError)
    _ll = rd("llms.txt"); _ll2 = LS.put(_ll, "answers", LLMS, before=("<!-- gen:topics -->", "\n## 引用规范"))
for f, s in OUT.items(): wr(f, s)
if _ll2 is not None and _ll2 != _ll: wr("llms.txt", _ll2)
LM = {q["id"]: page_updated(q)[0] for q in Q}
last = max(list(LM.values()) + [HOLD_UPD])
urls = [(f"{BASE}answers/", last, "0.9"), (f"{BASE}answers/en/", last, "0.8")]
for q in Q:
    lm = LM[q["id"]] or last
    urls += [(f"{BASE}answers/{q['slug']}.html", lm, "0.8"), (f"{BASE}answers/en/{q['slug']}.html", lm, "0.7")]
wr("sitemap-answers.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
   "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod><changefreq>weekly</changefreq><priority>{p}</priority></url>\n" for u, d, p in urls) + "</urlset>\n")
rb = rd("robots.txt")
if "sitemap-answers.xml" not in rb and "sitemap-index.xml" not in rb: wr("robots.txt", rb.rstrip("\n") + f"\nSitemap: {BASE}sitemap-answers.xml\n")
for w in WARN: print("WARN " + w)
if REVIEWED: print(f"reviewed newer notes kept out of the lead (notes_reviewed): {', '.join(REVIEWED)}")
print(f"{'DRY RUN in ' + ROOT if DRY else 'OK'} · questions {len(Q)} · pages {2*len(Q)+2} · fidelity problems {len(problems)}{' (bypassed)' if problems and not VERIFY else ''}")
