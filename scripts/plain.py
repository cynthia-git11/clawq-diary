# -*- coding: utf-8 -*-
"""data/plain.json: the reader's version of an entry (2026-12-31). {N: {kind, date, shape, title, hook, body[], quote, en{title,hook,body[],notes}, ja{title,hook}}}
kind = "native"  the entry was written this way: the card in timeline.html carries the same title and paragraphs
       "rewrite" new wording of an older entry (judgment and numbers unchanged); the entry page folds the original underneath
       "original" the author's own earlier wording, restored; the current card text is folded underneath"""
import json, os, re, html
def load(root):
    p = os.path.join(root, "data", "plain.json")
    pl = {int(k): v for k, v in json.load(open(p, encoding="utf-8"))["entries"].items()} if os.path.exists(p) else {}
    for v in pl.values():
        if v.get("en"): v["en"] = {k: ([curly(x) for x in y] if isinstance(y, list) else curly(y) if isinstance(y, str) else y) for k, y in v["en"].items()}
    return pl
def curly(t):
    """straight → typographic quotes for English display text"""
    t = re.sub(r'(^|[\s(\[—])"', r"\1“", t); t = t.replace('"', "”")
    t = re.sub(r"(^|[\s(\[—“])'(?=\w)", r"\1‘", t); return t.replace("'", "’")
def cards(tl):
    """[{n, date (YYYY-MM-DD or text), day, title, paras[], quote, badge}] from timeline.html, newest first"""
    out = []
    strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
    for m in re.finditer(r'<div id="entry-(\d+)"[^>]*>', tl):
        j = tl.find('<div id="entry-', m.end()); b = tl[m.start(): j if j > 0 else len(tl)]
        d = strip((re.search(r'<div class="entry-date">(.*?)<span class="entry-date-badge"', b, re.S) or [None, ""])[1]).replace("¶", "")
        dm = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", d); dy = re.search(r"Day (\d+)", d)
        body = b[b.find('<div class="entry-body">'): (b.find('<details') if '<details' in b else b.find('<div class="entry-foot"') if '<div class="entry-foot"' in b else len(b))]
        q = re.search(r'<div class="entry-quote">(.*?)</div>', body, re.S)
        out.append(dict(n=int(m.group(1)), date=f"{dm[1]}-{int(dm[2]):02d}-{int(dm[3]):02d}" if dm else d, day=int(dy[1]) if dy else None,
                        title=strip((re.search(r'<h3 class="entry-title">(.*?)</h3>', b, re.S) or [None, ""])[1]),
                        paras=[strip(x) for x in re.findall(r"<p>(.*?)</p>", body, re.S)], quote=strip(q[1]) if q else "",
                        badge=strip((re.search(r'<span class="entry-date-badge">(.*?)</span>', b, re.S) or [None, ""])[1])))
    return out
def view(card, pl):
    """→ (title, hook, paras, quote) the reader should see"""
    p = pl.get(card["n"])
    if not p: return card["title"], "", card["paras"], card["quote"]
    return p["title"], p.get("hook", ""), p["body"], p.get("quote", "")
FULL_T = {55, 128}   # cutting these at the dash would drop the qualifier
def short_title(n, t):
    """an old entry's title for lists: the clause before the first ——; the entry page keeps the whole title"""
    return "生产网关上，29% 的 token 只换到不到 4% 的钱" if n == 121 else t if n in FULL_T else t.split("——")[0].strip()
