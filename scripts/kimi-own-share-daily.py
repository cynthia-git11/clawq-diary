# -*- coding: utf-8 -*-
"""ENTRY 152 daily reading: share of OpenRouter requests for Kimi K3.1 Pro served by Moonshot AI's own two endpoints.
Rules (ENTRY 152): one pull a day between 06:00 and 07:00 Beijing time; own share = standard + Highspeed requests / all endpoints,
last 30 minutes, variant standard; final review = mean of the daily readings 2026-12-25 .. 2027-01-23; more than 5 missed days void it.
The day's reading is the FIRST valid pull from 06:30 on (never the best one). 2026-12-29 used 06:02; pulls every five minutes that morning
showed the share climbing through the hour, and the baseline of 2026-11-13 was taken 06:25-06:40, so from 2026-12-30 on the pull starts at 06:30. Raw JSON goes to archive/meter-snapshots/, one row to
data/kimi-own-share.csv. A day without a pull in the window gets a 缺读 row, never an off-hours number.
Usage: python3 scripts/kimi-own-share-daily.py      exit 0 = row written or nothing to do, 3 = missed / needs a human
"""
import csv, datetime as dt, email.utils, gzip, json, os, sys, time, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CSV = os.path.join(ROOT, "data", "kimi-own-share.csv"); ARC = os.path.join(ROOT, "archive", "meter-snapshots")
URL = "https://openrouter.ai/api/frontend/v1/stats/endpoint?permaslug=moonshotai/kimi-k3.1-pro-20261023&variant=standard"
BJ = dt.timezone(dt.timedelta(hours=8)); START, END = "2026-12-25", "2027-01-23"
COLS = ["date", "time_bj", "own_share_pct", "standard_pct", "highspeed_pct", "own_requests", "total_requests", "endpoints", "raw_file", "note"]
now = lambda: dt.datetime.now(BJ)

def rows(): return list(csv.DictReader(open(CSV, encoding="utf-8", newline="")))
def add(**k):
    with open(CSV, "a", encoding="utf-8", newline="") as f: csv.DictWriter(f, COLS, lineterminator="\n").writerow({c: k.get(c, "") for c in COLS})
def out(k, v):
    print(f"{k}={v}")
    if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write(f"{k}={v}\n")
def summary():
    w = [r for r in rows() if START <= r["date"] <= END]; ok = [float(r["own_share_pct"]) for r in w if r["own_share_pct"]]; miss = [r["date"] for r in w if not r["own_share_pct"]]
    out("summary", f"window {START}..{END}: {len(ok)} readings, mean {sum(ok) / len(ok):.2f}%, {len(miss)} missed (limit 5)" if ok else "no readings"); return len(miss)

def pull():
    req = urllib.request.Request(URL, headers={"User-Agent": "meter-snapshot/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=60) as r: raw, h = r.read(), r.headers
    at = email.utils.parsedate_to_datetime(h["Date"]) - dt.timedelta(seconds=int(h.get("Age") or 0))   # when the data was generated, not when a cache served it
    return raw, at.astimezone(BJ)

def main():
    day = now().date().isoformat()
    if day > END: out("state", "ended"); return 0
    if any(r["date"] == day for r in rows()): out("state", "have"); summary(); return 0
    at = lambda h, m: dt.datetime.combine(now().date(), dt.time(h, m), BJ)
    if now() < at(6, 30): print("waiting for 06:30 Beijing, now", now().strftime("%H:%M"))
    while now() < at(6, 30): time.sleep(min(60, max(1, (at(6, 30) - now()).total_seconds())))
    while now() < at(6, 59):
        try:
            raw, t = pull(); d = json.loads(raw)["data"]; n = lambda e: (e.get("stats") or {}).get("request_count") or 0
            total = sum(map(n, d)); own = [e for e in d if e["provider_display_name"] == "Moonshot AI"]
            if len(d) < 5 or total < 1000: raise ValueError(f"implausible answer: {len(d)} endpoints, {total} requests")
            if not at(6, 25) <= t < at(7, 0): raise ValueError(f"cached data from {t:%H:%M}, outside 06:25-07:00")
        except Exception as e:
            print(now().strftime("%H:%M:%S"), "retry:", repr(e)[:300]); time.sleep(150); continue
        name = f"{day}-openrouter-kimi-k31pro-endpoints-{t:%H%M}.json.gz"
        with open(os.path.join(ARC, name), "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as z: z.write(raw)
        if not own:   # taken off OpenRouter: ENTRY 152 treats a withdrawal (0) and a routine model change (missing) differently, a human decides
            add(date=day, time_bj=f"{t:%H:%M}", total_requests=total, endpoints=len(d), raw_file=name, note="接口里没有月之暗面自营 endpoint，待人工判断"); out("state", "human"); summary(); return 3
        hs = sum(n(e) for e in own if e["provider_model_id"].endswith("highspeed")); o = sum(map(n, own)); p = lambda x: f"{100 * x / total:.2f}"
        add(date=day, time_bj=f"{t:%H:%M}", own_share_pct=p(o), standard_pct=p(o - hs), highspeed_pct=p(hs), own_requests=o, total_requests=total, endpoints=len(d), raw_file=name)
        out("state", "ok"); out("reading", p(o)); summary(); return 0
    add(date=day, note="缺读：约定时段内没有拿到数据"); out("state", "missed"); summary(); return 3

rc = main()
if rows()[-1]["date"] == now().date().isoformat() and now().date().isoformat() < END and now().hour < 11 and os.environ.get("GITHUB_OUTPUT") and "state=have" not in open(os.environ["GITHUB_OUTPUT"]).read():
    out("book", "kimi-wait-23h" if now().hour < 7 else "kimi-wait-18h")   # this run wrote today's row, so it (and only it) books tomorrow
sys.exit(rc)
