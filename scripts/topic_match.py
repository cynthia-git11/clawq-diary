# -*- coding: utf-8 -*-
"""Topic alias matching shared by gen-topics.py and gen-entry-pages.py (one rule, so hubs and entry pages agree).
2026-11-25: plain substring matching tagged entries by accident — the OpenAI alias 'Sol' hit 'Apex Enterprise Solutions' and
'sold', the ByteDance alias 字节 hit 每字节比特 (bits per byte). Rule now:
  - an ASCII-only alias matches on word boundaries (no letter or digit right before or after it), case-insensitive;
  - 字节 does not match the byte unit (每字节 / 逐字节 / 千字节 / 字节比特 / a number followed by 字节);
  - 上市 does not match 上市公司 / 美国上市…, 退出 does not match 已退出 / 退出码 (2026-12-27: signed-out accounts tagged as exits);
  - any other alias (CJK) matches as a substring, as before."""
import re

_ASCII = re.compile(r"[A-Za-z0-9 .\-+&']+")
_CACHE = {}

def _rx(alias):
    r = _CACHE.get(alias)
    if r is None:
        if alias == "Meta":   # case-sensitive: meta.js / META last_checked in source notes are not the company (2026-12-27)
            r = re.compile(r"(?<![A-Za-z0-9])Meta(?![A-Za-z0-9])")
        elif _ASCII.fullmatch(alias):
            r = re.compile(r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])", re.I)
        elif alias == "字节":
            r = re.compile(r"(?<![每逐千兆0-9])(?<![0-9] )字节(?!比特|数|码)")   # 每字节 / 逐字节 / 千字节 are byte units
        elif alias == "上市":   # 2026-12-27: a listed company or a product launch is not an IPO story
            r = re.compile(r"(?<!美国)上市(?!公司|网络|的集中出货)")
        elif alias == "退出":   # signed-out accounts, exit codes
            r = re.compile(r"(?<!已)退出(?!码|账号|登录)")
        else:
            r = None
        _CACHE[alias] = r
    return r

def hit(alias, text):
    """True when alias is mentioned in text under the rule above."""
    r = _rx(alias)
    return bool(r.search(text)) if r is not None else alias.lower() in text.lower()

def matches(topic, text):
    return any(hit(a, text) for a in [topic["name"]] + topic.get("aliases", []))
