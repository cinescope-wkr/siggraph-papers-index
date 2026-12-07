#!/usr/bin/env python3
"""Check that each matched arXiv entry is the same paper, not only the same title.

Usage:
  python3 -I tools/verify_arxiv.py SLUG

Fetches the matched entries in batches of 100 through the arXiv API, compares
their authors with the program's authors (family names, accents ignored), and
stores the share of program authors found ("author_match") and the first
version's date ("published") in links/SLUG.arxiv.json. tools/build.py drops a
match, with its links, when author_match is below 0.5.
"""

import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, local_dir

NS = {"a": "http://www.w3.org/2005/Atom"}


def family(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    parts = re.findall(r"[a-z]+", s)
    return parts[-1] if parts else ""


def tokens(names):
    """All name parts, so that given-name/family-name order does not matter."""
    out = set()
    for n in names:
        s = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
        out.update(p for p in re.findall(r"[a-z]+", s) if len(p) >= 2)
    return out


def main(slug):
    papers = {p["paper_id"]: p for p in json.load(open(local_dir(slug, "program.json"), encoding="utf-8"))["papers"]}
    dst = os.path.join(ROOT, "links", f"{slug}.arxiv.json")
    links = json.load(open(dst, encoding="utf-8"))
    todo = [(pid, r["arxiv"]) for pid, r in links.items() if r.get("arxiv")]
    entries = {}
    for i in range(0, len(todo), 100):
        ids = ",".join(a for _, a in todo[i:i + 100])
        url = "https://export.arxiv.org/api/query?id_list=" + urllib.parse.quote(ids, safe=",") + "&max_results=100"
        req = urllib.request.Request(url, headers={"User-Agent": "schedule-index/0.1"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=120).read())
        for e in root.findall("a:entry", NS):
            aid = re.sub(r"v\d+$", "", (e.find("a:id", NS).text or "").rsplit("/abs/", 1)[-1])
            entries[aid] = {"authors": [a.find("a:name", NS).text or "" for a in e.findall("a:author", NS)],
                            "published": (e.find("a:published", NS).text or "")[:10]}
        time.sleep(3.5)
    low = []
    for pid, aid in todo:
        r, e = links[pid], entries.get(aid)
        if not e:
            r["author_match"], r["published"] = None, None
            continue
        prog = [a["name"] for a in papers[pid]["authors"]] if pid in papers else []
        have = tokens(e["authors"])
        hit = sum(1 for n in prog if family(n) in have)
        r["author_match"] = round(hit / max(1, len(prog)), 2)
        r["published"] = e["published"]
        if r["author_match"] < 0.5:
            low.append((pid, r, e))
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(links, fh, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{slug}: {len(todo)} matches, {len(entries)} fetched, {len(low)} with author_match < 0.5")
    for pid, r, e in low:
        prog = ", ".join(a["name"] for a in papers[pid]["authors"][:4])
        print(f"- {pid} {r['arxiv']} ({r['published']}) match={r['author_match']} | {r['title'][:55]} | program: {prog} | arXiv: {', '.join(e['authors'][:4])}")


if __name__ == "__main__":
    main(sys.argv[1])
