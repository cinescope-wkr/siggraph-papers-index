#!/usr/bin/env python3
"""Write the public site from the local extractions.

Usage:
  python3 -I tools/build.py

For every conference in conferences.json that has .local/SLUG/program.json,
writes SLUG/papers.json, SLUG/papers.csv and SLUG/index.html, then the front
page index.html. Abstracts are never written. Links come from
links/SLUG.arxiv.json (tools/find_links.py) minus those links/SLUG.check.json
found dead (tools/check_links.py), overridden by links/SLUG.csv (columns
paper_id, arxiv, project, code, video; an empty cell removes that link).
"""

import csv
import glob
import html
import json
import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT

REPO = "https://github.com/cinescope-wkr/siggraph-papers-index"
KEENAN = "https://keenancrane.github.io/siggraph-papers-schedule/"
e = html.escape


KINDS = ("arxiv", "project", "code", "video")


def load_links(slug):
    """arXiv lookups whose authors agree (tools/verify_arxiv.py), minus links found dead
    (404/410), then hand corrections on top."""
    links = {}
    auto = os.path.join(ROOT, "links", f"{slug}.arxiv.json")
    check = os.path.join(ROOT, "links", f"{slug}.check.json")
    dead = set()
    if os.path.exists(check):
        dead = {k for k, v in json.load(open(check, encoding="utf-8")).items() if v.get("status") in (404, 410)}
    if os.path.exists(auto):
        for pid, r in json.load(open(auto, encoding="utf-8")).items():
            if r.get("arxiv") and (r.get("author_match") is None or r["author_match"] >= 0.5):
                links[pid] = {k: (None if f"{pid}:{k}" in dead else r.get(k)) for k in KINDS}
    manual = os.path.join(ROOT, "links", f"{slug}.csv")
    if os.path.exists(manual):
        for row in csv.DictReader(open(manual, encoding="utf-8")):
            rec = links.setdefault(row["paper_id"], {})
            for k in KINDS:
                if row.get(k) is not None:
                    rec[k] = row[k].strip() or None
    return links


def date_range(dates):
    a, b = (datetime.strptime(d, "%Y-%m-%d") for d in (min(dates), max(dates)))
    if a.month == b.month:
        return f"{a:%B} {a.day}–{b.day}, {b.year}"
    return f"{a:%B} {a.day}–{b:%B} {b.day}, {b.year}"


def records(papers, links):
    out = []
    for p in papers:
        kw = p["session_keywords"] or p["keywords"]
        rec = {"id": p["paper_id"], "date": p["date"], "day": p["day"], "time": p["time"], "start": p["start_utc"],
               "sid": p["session_id"], "session": p["session_title"], "stime": p["session_time"],
               "sstart": p["session_start_utc"], "room": p["session_room"], "chairs": p["session_chairs"], "kw": kw,
               "title": p["title"], "url": p["url"],
               "authors": [[a["name"], 1 if a.get("presenting") else 0, "; ".join(a.get("affiliations", []))] for a in p["authors"]],
               "also": [{"sid": a["session_id"], "session": a["session_title"], "time": a["time"], "start": a["start_utc"]}
                        for a in p.get("also_in", [])]}
        if p.get("image"):
            rec["image"] = p["image"]
        for k, v in links.get(p["paper_id"], {}).items():
            if v:
                rec[k] = v
        out.append(rec)
    return out


def write_data(slug, recs):
    d = os.path.join(ROOT, slug)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "papers.json"), "w", encoding="utf-8") as fh:
        fh.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n]\n")
    with open(os.path.join(d, "papers.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "time", "session", "room", "title", "authors", "affiliations", "url", *KINDS])
        for r in recs:
            w.writerow([r["date"], r["time"], r["session"], r["room"], r["title"], "; ".join(a[0] for a in r["authors"]),
                        "; ".join(a[2] for a in r["authors"]), r["url"], *(r.get(k, "") for k in KINDS)])


def page(c, info, confs):
    conf_js = json.dumps({"slug": c["slug"], "name": c["name"], "legacy_key": c.get("legacy_key")}, ensure_ascii=False).replace("</", "<\\/")
    nav = "".join(f'<li><a href="../{e(x["slug"])}/"{" aria-current=\"page\"" if x["slug"] == c["slug"] else ""}>{e(x["name"])}</a></li>' for x in confs)
    kesen = f' <a href="{e(c["kesen"])}">Ke-Sen Huang’s page for {e(c["name"])}</a> collects links by hand.' if c.get("kesen") else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(c["name"])} Technical Papers · unofficial index</title>
<meta name="description" content="Unofficial index of the {e(c["name"])} Technical Papers program: {info["n"]} papers by day and session, with search and a reading list.">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<div class="frame">
<aside class="side" id="side" aria-label="Conferences and sessions">
<a class="home" href="../">SIGGRAPH papers index</a>
<ul class="confs">{nav}</ul>
<div id="kwbox" class="hide"><div class="sh2">Keywords<span><button class="lnk" id="all">All</button><button class="lnk" id="none">None</button></span></div><div class="kws" id="kws"></div></div>
<div class="sh2">Sessions</div>
<nav class="toc" id="toc"></nav>
</aside>
<div class="main">
<header>
<p class="eyebrow">Unofficial index</p>
<h1>{e(c["name"])} <span>Technical Papers</span></h1>
<p class="meta"><span>{e(c["city"])}</span><span>{e(info["dates"])}</span><span>{info["n"]} papers in {info["s"]} sessions</span><span>Times in {e(c["tz"])}</span></p>
<p class="lede">Every Technical Papers talk in the official program, in schedule order. Tick papers to build a reading list; it stays in this browser.</p>
</header>
<div class="bar"><button id="menu" aria-controls="side" aria-expanded="false">Sessions</button><input id="q" type="search" placeholder="Search titles, authors, affiliations, sessions" aria-label="Search"><button id="only" aria-pressed="false">Ticked only</button><button id="compact" aria-pressed="false">Compact</button><span id="count" aria-live="polite"></span></div>
<main id="list"></main>
<div id="empty" class="hide">No papers match. Clear the search or turn keywords back on.</div>
<footer>
<h2>About this page</h2>
<p>Unofficial and not affiliated with ACM SIGGRAPH. Titles, authors, affiliations, sessions, rooms and times are from the <a href="https://{e(c["host"])}/">official program</a>, extracted {e(info["extracted"])}; thumbnails load from it. Abstracts are not included.</p>
<p>Project, code, video and arXiv links come from the arXiv entry with exactly the same title and the same authors, where one exists; other papers get a Google Scholar search.{kesen}</p>
<p>Data: <a href="papers.csv">CSV</a> · <a href="papers.json">JSON</a>. Format after Keenan Crane’s <a href="{KEENAN}">SIGGRAPH 2026 schedule</a>. Report a wrong or missing link as a <a href="{REPO}/issues">GitHub issue</a>.</p>
</footer>
</div>
</div>
<div id="tray" class="hide"><div class="in"><span id="nsel"></span><button id="showsel">Show ticked</button><button id="copy">Copy as Markdown</button><button id="clearsel">Untick all</button><span id="note" aria-live="polite"></span></div></div>
<script>window.CONF={conf_js};</script>
<script src="../assets/app.js"></script>
</body>
</html>
"""


def front(built):
    items = "".join(f'<li><a href="{e(c["slug"])}/">{e(c["name"])}</a><span>{e(c["city"])} · {e(i["dates"])} · {i["n"]} papers in {i["s"]} sessions</span></li>'
                    for c, i in built)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SIGGRAPH papers index</title>
<meta name="description" content="Unofficial indexes of the SIGGRAPH and SIGGRAPH Asia Technical Papers programs, one page per conference.">
<link rel="stylesheet" href="assets/style.css">
<style>
.front{{max-width:720px;margin:0 auto;padding:48px 20px 80px}}
.front ul{{list-style:none;padding:0;margin:24px 0;border-top:1px solid var(--line)}}
.front li{{padding:12px 0;border-bottom:1px solid var(--line)}}
.front li a{{font-weight:600}}
.front li span{{display:block;font-size:14px;color:var(--mute);font-variant-numeric:tabular-nums}}
</style>
</head>
<body>
<div class="front">
<p class="eyebrow">Unofficial index</p>
<h1>SIGGRAPH papers index</h1>
<p class="lede">The Technical Papers program of each conference on one page, by day and session: search, keyword filters where the program has them, project and code links where the authors posted them, and a reading list you can copy as Markdown.</p>
<ul>{items}</ul>
<footer>
<p>Not affiliated with ACM SIGGRAPH. Program data come from each conference’s official program; abstracts are not included. Format after Keenan Crane’s <a href="{KEENAN}">SIGGRAPH 2026 schedule</a>. Source and data: <a href="{REPO}">GitHub</a>.</p>
</footer>
</div>
</body>
</html>
"""


def main():
    confs = json.load(open(os.path.join(ROOT, "conferences.json"), encoding="utf-8"))
    built = []
    for c in confs:
        prog = os.path.join(ROOT, ".local", c["slug"], "program.json")
        if not os.path.exists(prog):
            continue
        papers = json.load(open(prog, encoding="utf-8"))["papers"]
        days = glob.glob(os.path.join(ROOT, ".local", c["slug"], "raw", "day_*.txt"))
        got = date.fromtimestamp(min(os.path.getmtime(f) for f in days))
        info = {"n": len(papers), "s": len({p["session_id"] for p in papers}),
                "dates": date_range([p["date"] for p in papers]), "extracted": f"{got:%B} {got.day}, {got.year}",
                "first": min(p["date"] for p in papers)}
        recs = records(papers, load_links(c["slug"]))
        write_data(c["slug"], recs)
        built.append((c, info))
        print(f"{c['slug']}: {info['n']} papers, {info['s']} sessions, {sum(1 for r in recs if 'arxiv' in r)} with arXiv, "
              f"{sum(1 for r in recs if 'project' in r)} with a project page")
    built.sort(key=lambda b: b[1]["first"], reverse=True)
    listed = [c for c, _ in built]
    for c, info in built:
        with open(os.path.join(ROOT, c["slug"], "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page(c, info, listed))
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(front(built))


if __name__ == "__main__":
    main()
