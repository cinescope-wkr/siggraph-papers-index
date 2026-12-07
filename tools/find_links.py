#!/usr/bin/env python3
"""Find each paper's arXiv entry and the links its authors wrote there.

Usage:
  python3 -I tools/find_links.py SLUG                 look up papers not yet checked
  python3 -I tools/find_links.py SLUG --reclassify    re-sort stored URLs, no network

Matches the exact title (case and punctuation ignored) through the arXiv API,
one request every 3.5 s, and keeps the arXiv id and the URLs written in the
entry's abstract or comment field, sorted into a project page, a code
repository and a video. No abstract text is stored. Writes links/SLUG.arxiv.json and
resumes from it, so a rerun checks only papers not yet looked up; delete an
entry (or the file) to look it up again.
"""

import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, local_dir

NS = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
SKIP_HOSTS = ("arxiv.org", "doi.org", "creativecommons.org", "dl.acm.org", "ieeexplore", "openreview.net", "huggingface.co")


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


VIDEO_HOSTS = ("youtube.com", "youtu.be", "vimeo.com", "bilibili.com")


def clean(u):
    """Cut LaTeX and markup debris that arXiv text sometimes leaves in a URL."""
    return re.split(r"[{}\\<>]", u)[0].rstrip(".,;:)]'\"")


def classify(urls):
    """Sort an entry's URLs into the first project page, code repository and video."""
    out = {"project": None, "code": None, "video": None}
    for u in urls:
        parts = urllib.parse.urlparse(u)
        host, path = parts.netloc.lower(), [p for p in parts.path.split("/") if p]
        if not host or any(h in host for h in SKIP_HOSTS):
            continue
        if host in ("github.com", "gitlab.com"):
            kind = "code" if len(path) >= 2 else None
        elif any(host == h or host.endswith("." + h) for h in VIDEO_HOSTS):
            kind = "video"
        else:
            kind = "project"
        if kind and not out[kind]:
            out[kind] = u
    return out


def query(title):
    t = " ".join(re.sub(r'["():]', " ", title).split())
    url = "https://export.arxiv.org/api/query?search_query=" + urllib.parse.quote(f'ti:"{t}"') + "&max_results=5"
    req = urllib.request.Request(url, headers={"User-Agent": "schedule-index/0.1"})
    return ET.fromstring(urllib.request.urlopen(req, timeout=60).read())


def lookup(title):
    for e in query(title).findall("a:entry", NS):
        if norm(e.find("a:title", NS).text or "") != norm(title):
            continue
        aid = re.sub(r"v\d+$", "", (e.find("a:id", NS).text or "").rsplit("/abs/", 1)[-1])
        c = e.find("x:comment", NS)
        text = (e.find("a:summary", NS).text or "") + " " + ((c.text if c is not None else "") or "")
        urls = []
        for u in re.findall(r"https?://\S+", text):
            u = clean(u)
            if u not in urls:
                urls.append(u)
        return {"arxiv": aid, "urls": urls, **classify(urls)}
    return {"arxiv": None, "urls": [], "project": None, "code": None, "video": None}


def reclassify(slug):
    """Apply the current cleaning and sorting rules to stored results, without network."""
    dst = os.path.join(ROOT, "links", f"{slug}.arxiv.json")
    out = json.load(open(dst, encoding="utf-8"))
    for r in out.values():
        r["urls"] = list(dict.fromkeys(clean(u) for u in r["urls"]))
        r.update(classify(r["urls"]) if r["arxiv"] else {"project": None, "code": None, "video": None})
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{slug}: reclassified {len(out)}")


def main(slug):
    papers = json.load(open(local_dir(slug, "program.json"), encoding="utf-8"))["papers"]
    dst = os.path.join(ROOT, "links", f"{slug}.arxiv.json")
    out = json.load(open(dst, encoding="utf-8")) if os.path.exists(dst) else {}
    today = datetime.date.today().isoformat()
    for i, p in enumerate(papers):
        if p["paper_id"] in out:
            continue
        rec = None
        for attempt in range(4):
            try:
                rec = lookup(p["title"])
                break
            except Exception as e:
                print(f"[{i}] retry {attempt + 1}: {e}", flush=True)
                time.sleep(30 * (attempt + 1))
        time.sleep(3.5)
        if rec is None:
            print(f"[{i}] gave up: {p['title'][:60]}", flush=True)
            continue
        out[p["paper_id"]] = {"title": p["title"], **rec, "checked": today}
        with open(dst, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
        print(f"[{i}] {'arXiv ' + rec['arxiv'] if rec['arxiv'] else 'none'} | {p['title'][:60]}", flush=True)
    found = [r for r in out.values() if r["arxiv"]]
    print(f"{slug}: {len(out)} checked, {len(found)} on arXiv, {sum(1 for r in found if r['project'])} project, "
          f"{sum(1 for r in found if r['code'])} code", flush=True)


if __name__ == "__main__":
    if "--reclassify" in sys.argv[2:]:
        reclassify(sys.argv[1])
    else:
        main(sys.argv[1])
