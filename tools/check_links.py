#!/usr/bin/env python3
"""Check that project and code links open and belong to the right paper.

Usage:
  python3 -I tools/check_links.py SLUG

For every project or code link in links/SLUG.arxiv.json (and links/SLUG.csv),
fetches the page once (one request per second) and scores how many of the
paper title's words appear in the page's title and opening text. Writes
links/SLUG.check.json and prints the links that fail to open or score low,
for a person to look at. tools/build.py leaves out links that answered 404 or 410.
"""

import csv
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, UA

STOP = {"with", "from", "for", "and", "the", "via", "using", "into", "through", "towards", "toward", "under", "over", "based"}


def words(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) >= 4 and w not in STOP}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read(200_000).decode("utf-8", "ignore")


def main(slug):
    links = json.load(open(os.path.join(ROOT, "links", f"{slug}.arxiv.json"), encoding="utf-8"))
    manual = os.path.join(ROOT, "links", f"{slug}.csv")
    if os.path.exists(manual):
        for row in csv.DictReader(open(manual, encoding="utf-8")):
            links.setdefault(row["paper_id"], {"title": row.get("title", "")}).update({k: row[k] or None for k in ("project", "code", "video") if k in row})
    report = {}
    for pid, r in sorted(links.items()):
        for kind in ("project", "code", "video"):
            url = r.get(kind)
            if not url:
                continue
            try:
                status, body = fetch(url)
                title = html.unescape(re.sub(r"\s+", " ", (re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I) or [None, ""])[1])).strip()
                text = html.unescape(re.sub(r"<[^>]+>", " ", body))[:20_000]
                want = words(r["title"])
                score = len(want & words(title + " " + text)) / max(1, len(want))
                report[f"{pid}:{kind}"] = {"url": url, "status": status, "page_title": title[:120], "score": round(score, 2)}
            except urllib.error.HTTPError as e:
                report[f"{pid}:{kind}"] = {"url": url, "status": e.code, "error": str(e)[:120], "score": 0}
            except Exception as e:
                report[f"{pid}:{kind}"] = {"url": url, "status": None, "error": str(e)[:120], "score": 0}
            time.sleep(1.0)
    with open(os.path.join(ROOT, "links", f"{slug}.check.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1, sort_keys=True)
    bad = {k: v for k, v in report.items() if v["status"] != 200 or v["score"] < 0.5}
    print(f"{slug}: {len(report)} links checked, {len(bad)} to look at")
    for k, v in bad.items():
        pid = k.split(":")[0]
        print(f"- {k} score={v['score']} status={v['status']} | {links[pid]['title'][:60]} | {v['url']} | {v.get('page_title') or v.get('error', '')}")


if __name__ == "__main__":
    main(sys.argv[1])
