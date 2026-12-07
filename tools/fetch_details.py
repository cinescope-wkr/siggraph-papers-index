#!/usr/bin/env python3
"""Download each paper's official program page (affiliations, description).

Usage:
  python3 -I tools/fetch_details.py SLUG [SLUG ...]

Reads .local/SLUG/program.json (tools/extract.py) and saves pages to
.local/SLUG/raw/details/. One request per second; pages already saved are skipped,
so a rerun fetches only what is missing.
"""

import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import UA, local_dir


def main(slug):
    out = local_dir(slug, "raw", "details")
    papers = json.load(open(local_dir(slug, "program.json"), encoding="utf-8"))["papers"]
    done = failed = 0
    for p in papers:
        path = os.path.join(out, p["paper_id"] + ".html")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        try:
            req = urllib.request.Request(p["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            with open(path, "wb") as fh:
                fh.write(data)
            done += 1
        except Exception as e:  # a rerun retries the missing ones
            failed += 1
            print("fail", p["paper_id"], e, flush=True)
        time.sleep(1.0)
    print(f"{slug}: fetched {done}, failed {failed}", flush=True)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        main(s)
