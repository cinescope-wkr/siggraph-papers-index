#!/usr/bin/env python3
"""Download the official program, one file per day, from a Linklings schedule site.

Usage:
  python3 -I tools/fetch_program.py SLUG

Reads the site's front page for the program days and saves each day's program
(wp-content/linklings_snippets/wp_program_view_all_YYYY-MM-DD.txt) to
.local/SLUG/raw/day_YYYY-MM-DD.txt. One request per second.
"""

import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import UA, conference, local_dir


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main(slug):
    c = conference(slug)
    base = f"https://{c['host']}"
    raw = local_dir(slug, "raw")
    days = sorted(set(re.findall(r"wp_program_view_all_(\d{4}-\d{2}-\d{2})", get(base + "/").decode("utf-8", "ignore"))))
    print(f"{slug}: {len(days)} days {days[0]} to {days[-1]}", flush=True)
    for d in days:
        time.sleep(1.0)
        data = get(f"{base}/wp-content/linklings_snippets/wp_program_view_all_{d}.txt")
        with open(os.path.join(raw, f"day_{d}.txt"), "wb") as fh:
            fh.write(data)
        print(f"  {d}: {len(data) // 1024} KB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
