#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sitemap.xml, sitemap-index.xml and Blog.dateModified on the three timeline pages. Run after every other generator.
A page whose content depends on the newest entry gets that entry's date; press and founders pages keep their last commit date.
Usage: python3 scripts/gen-site-files.py [--root DIR]"""
import os, re, sys, subprocess
sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else os.path.join(os.path.dirname(__file__), ".."))
BASE = "https://cynthia-git11.github.io/clawq-diary/"
rd = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read()
def wr(f, s):
    if not os.path.exists(os.path.join(ROOT, f)) or rd(f) != s: open(os.path.join(ROOT, f), "w", encoding="utf-8").write(s); return 1
    return 0
idx = rd("timeline.html"); m = re.search(r'#entry-\d+",\s*"datePublished": "([^"]+)"', idx)
if not m: raise SystemExit("timeline.html: no BlogPosting datePublished")
iso, day = m.group(1), m.group(1)[:10]; n = 0
for f in ("timeline.html", "timeline-en.html", "timeline-ja.html"):
    t = rd(f); b = t.index('"@type": "Blog"'); j = t.index('"dateModified": "', b) + len('"dateModified": "'); k = t.index('"', j)
    if t[j:k] < iso: n += wr(f, t[:j] + iso + t[k:])
def committed(f):
    try: d = subprocess.run(["git", "log", "-1", "--format=%cs", "--", f], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError: d = ""
    try: dirty = subprocess.run(["git", "status", "--porcelain", "--", f], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError: dirty = ""
    return day if dirty or not d else d
GROUPS = [  # (pages in one language set, lastmod of a page)
    ([("zh-CN", ""), ("en", "en.html"), ("ja", "ja.html")], lambda f: day),
    ([("zh-CN", "timeline.html"), ("en", "timeline-en.html"), ("ja", "timeline-ja.html")], lambda f: day),
    ([("zh-CN", "theses.html"), ("en", "theses-en.html")], lambda f: day),
    ([("zh-CN", "founders.html"), ("en", "founders-en.html")], committed),
    ([("zh-CN", "press.html"), ("en", "press-en.html")], committed)]
out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for pages, when in GROUPS:
    alts = "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{BASE}{u}"/>' for h, u in pages + [("x-default", pages[0][1])])
    for h, u in pages:
        if not os.path.exists(os.path.join(ROOT, u or "index.html")): raise SystemExit(f"missing page {u or 'index.html'}")
        out.append(f"  <url><loc>{BASE}{u}</loc><lastmod>{when(u)}</lastmod>{alts}</url>")
n += wr("sitemap.xml", "\n".join(out + ["</urlset>", ""]))
rows = [f"  <sitemap><loc>{BASE}{f}</loc><lastmod>{max(re.findall(r'<lastmod>(' + chr(92) + 'd{4}-' + chr(92) + 'd{2}-' + chr(92) + 'd{2})', rd(f)) or [day])}</lastmod></sitemap>"
        for f in ("sitemap.xml", "sitemap-entries.xml", "sitemap-entries-en.xml", "sitemap-topics.xml", "sitemap-answers.xml") if os.path.exists(os.path.join(ROOT, f))]
n += wr("sitemap-index.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</sitemapindex>\n")
print(f"OK · site files changed {n} · newest {day}")
