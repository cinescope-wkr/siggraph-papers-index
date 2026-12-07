#!/usr/bin/env python3
"""Extract Technical Papers presentations from a Linklings program.

Usage:
  python3 -I tools/extract.py SLUG

Reads .local/SLUG/raw/day_*.txt (tools/fetch_program.py) and, when present,
.local/SLUG/raw/details/<paper-id>.html (tools/fetch_details.py), and writes
.local/SLUG/program.json. That file holds the official descriptions too, so it
stays out of git; tools/build.py writes the public files from it.
"""

import glob
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import conference, local_dir

EVENT_TYPES = {"Technical Papers", "Technical Paper"}
DEFAULT_PREFIXES = ("papers_", "tog_", "paperstog_", "papersdef_")
SKIP_SESSIONS = re.compile(r"Interactive Discussion|Fast Forward", re.I)


def text(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def classes(tag):
    return tag.get("class") or []


def parse_day(html, base, prefixes, sessions, papers, cross):
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all("tr", class_="presentation-row"):
        if row.get("ssid") != "none" or text(row.find("div", class_="event-type-name")) not in EVENT_TYPES:
            continue
        sid = row.get("psid")
        title = text(row.select_one("span.presentation-title a"))
        if sid in sessions or SKIP_SESSIONS.search(title):
            continue
        kw_group = row.find("div", class_="keywords")
        skw = [text(k) for k in kw_group.find_all("div", class_="program-track")] if kw_group else []
        slide = soup.find("tr", class_=lambda c: c and sid in c.split() and "slots-slidedown" in c.split())
        chairs = [text(p.find("div", class_="presenter-name")) for p in slide.find_all("span", class_="session-chair")] if slide else []
        sessions[sid] = {"session_id": sid, "title": title, "room": text(row.find("span", class_="presentation-location")),
                         "start_utc": row.get("s_utc"), "end_utc": row.get("e_utc"), "chairs": chairs,
                         "keywords": [k for k in skw if k != "Key Event"]}
        if not slide:
            continue
        for item in slide.find_all("tr", class_="agenda-item"):
            pid = item.get("ssid", "")
            if not pid.startswith(prefixes):
                continue
            if item.get("psid") != sid or pid in papers:
                # listed again here (e.g., a Best Paper also shown in its topical session)
                cross.append({"paper_id": pid, "session_id": sid, "start_utc": item.get("s_utc"), "end_utc": item.get("e_utc")})
                continue
            a = item.find("a", attrs={"data-link-type": re.compile(r"presentation$")})
            people = [{"name": text(p.find("div", class_="presenter-name")),
                       "presenting": "presenting" in classes(p) and "not-presenting" not in classes(p)}
                      for p in item.find_all("div", class_="presenter-details")]
            kw = item.find("div", class_="keywords")
            img = item.find("img", class_="representative-img")
            href = a.get("href", "") if a else ""
            papers[pid] = {
                "paper_id": pid, "session_id": sid, "number": text(item.find("span", class_="presentation-number")),
                "title": text(a), "url": base + href if href.startswith("/") else href,
                "start_utc": item.get("s_utc"), "end_utc": item.get("e_utc"), "authors": people,
                "keywords": [text(k) for k in kw.find_all("div", class_="program-track")] if kw else [],
                "image": base + img["src"] if img and img.get("src", "").startswith("/") else "",
            }


def parse_detail(path):
    soup = BeautifulSoup(open(path, encoding="utf-8", errors="ignore").read(), "html.parser")
    aff = {}
    for p in soup.select("div.presenter-details-list div.presenter-details"):
        name = text(p.find("div", class_="presenter-name"))
        if name:
            aff[name] = [text(i) for i in p.find_all("div", class_="presenter-institution")]
    return text(soup.find("span", class_="abstract")), aff


def main(slug):
    c = conference(slug)
    base = f"https://{c['host']}"
    tz = timezone(timedelta(hours=c["tz_hours"]))
    local = lambda utc: datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(tz)
    prefixes = tuple(c.get("paper_prefixes") or DEFAULT_PREFIXES)
    raw = local_dir(slug, "raw")

    sessions, papers, cross = {}, {}, []
    for f in sorted(glob.glob(os.path.join(raw, "day_*.txt"))):
        parse_day(open(f, encoding="utf-8").read(), base, prefixes, sessions, papers, cross)
    seen = set()
    for x in cross:
        p = papers.get(x["paper_id"])
        if not p or x["session_id"] == p["session_id"] or (x["paper_id"], x["session_id"]) in seen:
            continue
        seen.add((x["paper_id"], x["session_id"]))
        t0, t1 = local(x["start_utc"]), local(x["end_utc"])
        p.setdefault("also_in", []).append({"session_id": x["session_id"], "session_title": sessions[x["session_id"]]["title"],
                                            "start_utc": x["start_utc"], "time": f"{t0:%H:%M}–{t1:%H:%M}"})

    n_detail = 0
    for p in papers.values():
        path = os.path.join(raw, "details", p["paper_id"] + ".html")
        p["description"] = ""
        if os.path.exists(path):
            p["description"], aff = parse_detail(path)
            for a in p["authors"]:
                a["affiliations"] = aff.get(a["name"], [])
            n_detail += 1

    rows = []
    for p in papers.values():
        s = sessions[p["session_id"]]
        t0, t1 = local(p["start_utc"]), local(p["end_utc"])
        rows.append({**p, "date": t0.strftime("%Y-%m-%d"), "day": t0.strftime("%A, %B %-d"), "time": f"{t0:%H:%M}–{t1:%H:%M}",
                     "session_title": s["title"], "session_room": s["room"], "session_start_utc": s["start_utc"],
                     "session_time": f"{local(s['start_utc']):%H:%M}–{local(s['end_utc']):%H:%M}",
                     "session_chairs": s["chairs"], "session_keywords": s["keywords"], "also_in": p.get("also_in", [])})
    rows.sort(key=lambda r: (r["session_start_utc"], r["session_title"], r["start_utc"], r["number"]))
    meta = {"slug": slug, "source": base + "/", "timezone": c["tz"],
            "extracted_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "n_papers": len(rows), "n_sessions": len({r["session_id"] for r in rows}), "n_with_details": n_detail}
    with open(local_dir(slug, "program.json"), "w", encoding="utf-8") as fh:
        json.dump({**meta, "papers": rows}, fh, ensure_ascii=False, indent=1)
    print(json.dumps(meta))


if __name__ == "__main__":
    main(sys.argv[1])
