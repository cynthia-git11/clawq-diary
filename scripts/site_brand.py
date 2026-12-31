# -*- coding: utf-8 -*-
"""Names, person / blog JSON-LD, page head, masthead, author box and footer shared by every page generator (2026-12-31 relaunch).
Change the name, a link or the disclaimer here, then run the generators. No I/O except reading the stylesheet for its version."""
import re, html
import hashlib, html, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://cynthia-git11.github.io/clawq-diary/"
NAME = {"zh": "张倩的 Agent 日记", "en": "Cynthia’s Agent Diary", "ja": "張倩の Agent 日記"}
OLD_NAMES = ["倩小虾日记", "The ClawQ Chronicles", "ClawQ Diary"]
FOUNDER_FORM = {"zh": "https://futurex.capital/contact?type=founder&source=clawq-diary", "en": "https://futurex.capital/contact?type=founder&source=clawq-diary-en"}
MEDIA = {"zh": "https://futurex.capital/contact?type=media&source=clawq-diary", "en": "https://futurex.capital/contact?type=media&source=clawq-diary-en"}
FOLLOW = "https://futurex.capital/follow"
ABOUT = "https://futurex.capital/cynthia-zhang"
DISCLAIMER = {
    "zh": "这本日记写的是个人对行业的看法，不是投资建议，也不介绍或推介任何基金。天际及其基金可能持有文中公司，见{h}持仓披露</a>。",
    "en": "Personal views on the industry, not investment advice. This diary does not describe or promote any fund. FutureX or its funds may hold companies mentioned; see the {h}holdings disclosure</a>.",
    "ja": "業界についての個人の見解です。投資助言ではなく、いかなるファンドの紹介・勧誘も行いません。FutureXおよびその運用ファンドが文中の企業を保有している場合があります（{h}保有状況の開示</a>）。"}
HOLD_PAGE = {"zh": "answers/futurex-capital-holdings-disclosure.html", "en": "answers/en/futurex-capital-holdings-disclosure.html", "ja": "answers/futurex-capital-holdings-disclosure.html"}
ONE_LINE = {"zh": "天际资本创始人，投 AI。字节跳动连投五轮。", "en": "Founder of FutureX Capital. Invests in AI. Backed ByteDance in five straight rounds.", "ja": "FutureX Capital（天際資本）創業者。AIに投資。バイトダンスに5ラウンド連続で投資。"}
AGENT_LINE = {"zh": "倩小虾是我的 AI 智能体，查资料、起草、核数字。判断是我下的，对错算我的。",
              "en": "Qian Xiaoxia (倩小虾) is my AI agent: it looks things up, drafts and checks numbers. The calls are mine, right or wrong.",
              "ja": "倩小虾は私のAIエージェントです。調べもの、下書き、数字の確認を任せています。判断と間違いの責任は私にあります。"}
PERSON = {"@type": "Person", "@id": f"{BASE}#cynthia", "name": "张倩 Cynthia Zhang", "alternateName": ["张倩", "Cynthia Zhang", "Zhang Qian"], "jobTitle": "Founder & Managing Partner",
          "url": ABOUT, "image": f"{BASE}assets/portrait-cafe.jpg",
          "worksFor": {"@type": "Organization", "@id": "https://futurex.capital/#org", "name": "天际资本 FutureX Capital", "url": "https://futurex.capital"},
          "sameAs": ["https://www.linkedin.com/in/cynthiazq/", "https://x.com/cynthiazhang17", "https://futurex.capital/cynthia-zhang"],
          "description": "天际资本 FutureX Capital 创始人，AI 投资人；2018 年创办天际，字节跳动连续五轮投资。"}
BLOG = {"@type": "Blog", "@id": f"{BASE}#blog", "name": NAME["zh"], "alternateName": [NAME["en"]] + OLD_NAMES, "url": BASE, "author": {"@id": f"{BASE}#cynthia"}, "publisher": {"@id": f"{BASE}#cynthia"}}
esc = lambda s: html.escape(s or "", quote=True)
STATUS = {"zh": {"verified": ("✓", "说对了"), "corrected": ("✗", "说错了"), "partly": ("◐", "部分对"), "open": ("", "还没定论"), "unresolvable": ("–", "没法裁定")},
          "en": {"verified": ("✓", "Right"), "corrected": ("✗", "Wrong"), "partly": ("◐", "Partly right"), "open": ("", "Not settled"), "unresolvable": ("–", "Can’t be settled")},
          "ja": {"verified": ("✓", "当たり"), "corrected": ("✗", "外れ"), "partly": ("◐", "一部当たり"), "open": ("", "未決着"), "unresolvable": ("–", "判定不能")}}

def css_v(name="diary.css"):
    p = os.path.join(ROOT, "assets", "css", name)
    return hashlib.md5(open(p, "rb").read()).hexdigest()[:8] if os.path.exists(p) else "0"
def og(n=None):
    """share image: the entry's own card when it exists, else the site card"""
    return f"{BASE}assets/og/{n}.jpg" if n and os.path.exists(os.path.join(ROOT, "assets", "og", f"{n}.jpg")) else f"{BASE}assets/og/site.jpg"
def head(depth, lang="zh"):
    up = "../" * depth
    return (f'  <link rel="stylesheet" href="{up}assets/css/diary.css?v={css_v()}" />\n'
            f'  <link rel="icon" type="image/svg+xml" href="{up}assets/icon.svg" /><link rel="apple-touch-icon" href="{up}assets/icon-180.png" /><meta name="theme-color" content="#FFFFFF" />\n'
            f'  <link rel="alternate" type="application/atom+xml" title="{NAME["en" if lang == "en" else "zh"]}" href="{up}atom.xml" />')
MARK = '<svg class="mh-mark" viewBox="0 0 22 22" width="22" height="22" aria-hidden="true"><rect width="10" height="10" fill="#16181D"/><rect x="12" width="10" height="10" fill="#C2142B"/><rect y="12" width="10" height="10" fill="#1E7A5A"/><rect x="12" y="12" width="10" height="10" fill="#D9B45B"/></svg>'
NAV = {"zh": [("entries/", "全部日记", "entries"), ("theses.html", "对账", "ledger"), ("answers/", "问答", "answers"), ("founders.html", "写给创始人", "founders")],
       "en": [("entries/en/", "All entries", "entries"), ("theses-en.html", "Scorecard", "ledger"), ("answers/en/", "Q&A", "answers"), ("founders-en.html", "For founders", "founders")],
       "ja": [("entries/", "全記事", "entries"), ("theses.html", "答え合わせ", "ledger"), ("answers/", "Q&A", "answers"), ("founders-en.html", "起業家の方へ", "founders")]}
HOME = {"zh": "", "en": "en.html", "ja": "ja.html"}
def masthead(depth, lang="zh", cur="", alts=None):
    """alts: [(label, href, hreflang)] — other language versions of this page (hrefs relative to it); default = the other homepages"""
    up = "../" * depth
    if alts is None: alts = [(l, up + (HOME[k] or "./" if up == "" and not HOME[k] else HOME[k]), h) for k, l, h in (("zh", "中文", "zh-CN"), ("en", "EN", "en"), ("ja", "日本語", "ja")) if k != lang]
    lab = {"en": "Site", "ja": "サイトナビゲーション"}.get(lang, "站点导航")
    nav = "".join(f'<a href="{up}{u}"{" aria-current=page" if cur == k else ""}{" class=mh-f" if k == "founders" else ""}>{esc(t)}</a>' for u, t, k in NAV[lang])
    alt = "".join(f'<a class="mh-l" href="{esc(u)}" hreflang="{h}" lang="{h}">{l}</a>' for l, u, h in alts)
    return f'<header class="mh"><div class="mh-in"><a class="mh-b" href="{(up + HOME[lang]) or "./"}">{MARK}<span>{NAME[lang]}</span></a><div class="mh-nav" role="navigation" aria-label="{lab}">{nav}</div><div class="mh-ls">{alt}</div></div></header>'
def author_box(depth, lang="zh"):
    up = "../" * depth; L = "en" if lang == "en" else "zh"
    ask = {"zh": "在做 AI 公司？五句话就够", "en": "Building an AI company? Five lines will do", "ja": "AI企業を立ち上げている方は、5行で書いて送ってください"}[lang]
    who = {"zh": "张倩", "en": "Cynthia Zhang", "ja": "張倩（Cynthia Zhang）"}[lang]
    return (f'<aside class="ab"><img src="{up}assets/portrait-160.jpg" width="80" height="80" alt="{who}" loading="lazy" /><div><p class="ab-n"><a href="{ABOUT}">{who}</a></p><p>{ONE_LINE[lang]}</p>'
            f'<p class="ab-a">{AGENT_LINE[lang]}</p><p class="ab-c"><a class="btn" href="{up}{"founders.html" if lang == "zh" else "founders-en.html"}">{ask}</a></p></div></aside>')
def footer(depth, lang="zh"):
    up = "../" * depth; L = "en" if lang != "zh" else "zh"
    links = {"zh": [("timeline.html", "完整时间线"), ("topics/", "按公司和议题"), ("press.html", "媒体资料"), (MEDIA["zh"], "媒体与研究联系"), (FOLLOW, "关注张倩"), ("atom.xml", "RSS"), ("https://futurex.capital", "天际资本")],
             "en": [("timeline-en.html", "Full timeline"), ("topics/", "By company (Chinese)"), ("press-en.html", "Press kit"), (MEDIA["en"], "Media and research"), (FOLLOW, "Follow Cynthia"), ("atom.xml", "RSS"), ("https://futurex.capital", "FutureX Capital")],
             "ja": [("timeline-ja.html", "タイムライン"), ("press-en.html", "プレス資料"), (MEDIA["en"], "取材・調査のご連絡"), (FOLLOW, "フォロー"), ("atom.xml", "RSS"), ("https://futurex.capital", "FutureX Capital")]}[lang]
    former = {"zh": "原名《倩小虾日记》（The ClawQ Chronicles），2026-12-31 改名，旧链接照常能用。", "en": "Formerly The ClawQ Chronicles (倩小虾日记); renamed 2026-12-31. Old links still work.", "ja": "旧称『倩小虾日記』（The ClawQ Chronicles）。2026-12-31に改称、旧リンクはそのまま使えます。"}[lang]
    li = " ".join(f'<a href="{u if u.startswith("http") else up + u}">{t}</a>' for u, t in links)
    disc = DISCLAIMER[lang].replace("{h}", f'<a href="{up}{HOLD_PAGE[lang]}">')
    return f'<footer class="ft"><div class="ft-in"><p class="ft-l">{li}</p><p>{disc}</p><p>{former}</p></div></footer>'
def tt(title, em=9):
    """a headline as HTML: hyphenated names (GPT-6.2, multi-cloud) never break at the hyphen, and a short Chinese clause (up to em full-width characters) stays on one line"""
    t = re.sub(r"[A-Za-z0-9.]+(?:-[A-Za-z0-9.’']+)+", lambda m: f'<span class="nb">{m[0]}</span>', html.escape(title, quote=False))
    if not re.search(r"[\u4e00-\u9fff]", title) or not re.search("[，。：；！？]", title): return t
    wide = lambda x: sum(1 if ord(c) > 0x2E7F else .55 for c in html.unescape(re.sub(r"<[^>]+>", "", x)))
    return "".join(f'<span class="nb">{x}</span>' if x and wide(x) <= em and "<span" not in x else x for x in re.split("(?<=[，。：；！？])", t))
def tracker(depth): return f'<script src="{"../" * depth}assets/js/tracker.js?v=5" defer></script>'
# plain claims for the wall and the English scorecard, where an entry has no reworded version (the exact original claim stays on theses.html)
EN_WALL = {"63": "2026 is the year of the application layer", "54": "The technology gap is closing and the execution gap is widening", "57": "The hotter agents get, the more CPUs are worth", "58": "The token buffet is over. Real businesses survive without the subsidy", "65": "Humanoid robots: the mechanical supply chain is the bottleneck nobody has priced", "73": "AI glasses are held back by optics, not chips", "81": "Find the work AI multiplies most, then go all in"}
EN_WALL = {int(k): v for k, v in EN_WALL.items()}
ZH_WALL = {"163": "英伟达选新 CEO，得先过许可证和调查这关，股东写信、请愿都改变不了（补记）", "43": "智力成本一年暴跌 128 倍", "68": "苹果把推理搬回用户手里的芯片上，是在跟云厂商对着干", "75": "SpaceX 首日涨 19%，AI 公司的退出通道被当众验证了", "102": "阿里禁了 Claude Code，脱钩从一家大厂的采购名单开始了", "103": "DeepSeek 高峰时段翻倍收费，推理算力开始按电网定价了", "110": "白宫在酝酿限制美国境内用中国开放权重模型，监管窗口只剩几个月", "118": "OpenAI 最贵的那档 Sol 一分没降，最贵那层还守得住价", "131": "版权官司会搅乱 Anthropic 的上市日子和定价", "133": "Cognition 要的价是年化收入的 52 倍，AI 编程里就它一个", "141": "出了事多久必须停，实验室里没人掐表"}
ZH_WALL = {int(k): v for k, v in ZH_WALL.items()}
# the wall shows the call itself; for calls marked wrong the reworded titles already give the ending, so the call is stated here
EN_WRONG = {"43": "Intelligence got 128x cheaper in one year.", "68": "By moving inference onto the chip in your hand, Apple is taking on the cloud giants.", "75": "SpaceX rose 19% on its first day, so the exit window for AI companies is open.", "102": "Alibaba banned Claude Code. Decoupling starts with one big company’s purchasing list.", "103": "DeepSeek doubled its peak-hour price. Compute is starting to be priced like electricity.", "110": "The White House is weighing limits on Chinese open-weight models in the US. The window is only months.", "118": "OpenAI didn’t cut the price of Sol, its most expensive tier. The top tier can still hold its price.", "131": "Copyright suits will upset the timing and pricing of Anthropic’s IPO.", "133": "Cognition wants 52 times annualized revenue. Nobody else in AI coding does.", "141": "When something goes wrong, nobody at the labs is timing how long it takes to stop.", "163": "Nvidia’s next CEO has to get past licenses and investigations first. Shareholder letters and petitions won’t change that. (Written later)"}
JA_WRONG = {"43": "知能のコストは1年で128分の1になった。", "68": "推論を手元のチップに戻すAppleは、クラウド大手に逆らっている。", "75": "SpaceXが初日に19%上がった。AI企業の出口は開いた。", "102": "アリババがClaude Codeを禁止した。切り離しは大手1社の購買リストから始まった。", "103": "DeepSeekがピーク時の料金を2倍にした。計算資源は電気のように値付けされ始めた。", "110": "ホワイトハウスは米国内での中国製オープンウェイトの利用制限を検討中。残された時間は数か月。", "118": "OpenAIは最上位のSolだけ値下げしなかった。いちばん高い層はまだ値段を守れる。", "131": "著作権訴訟は、Anthropicの上場の時期と価格を狂わせる。", "133": "年換算売上の52倍を求めるのは、AIコーディングではCognitionだけ。", "141": "事故が起きたら何分で止めるのか、研究所では誰も時計を見ていない。", "163": "エヌビディアの次のCEOは、まず輸出許可と調査を越えなければならない。株主の手紙や署名では変わらない。（後日執筆）"}
EN_WRONG, JA_WRONG = ({int(k): v for k, v in d.items()} for d in (EN_WRONG, JA_WRONG))
