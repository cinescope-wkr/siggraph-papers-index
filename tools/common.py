"""Shared helpers: repository paths and conference settings."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (compatible; schedule-index)"


def conference(slug):
    for c in json.load(open(os.path.join(ROOT, "conferences.json"), encoding="utf-8")):
        if c["slug"] == slug:
            return c
    raise SystemExit(f"unknown conference: {slug} (see conferences.json)")


def local_dir(slug, *parts):
    """Working files that stay out of git: raw pages and the full extraction (with abstracts)."""
    path = os.path.join(ROOT, ".local", slug, *parts)
    os.makedirs(path if not os.path.splitext(path)[1] else os.path.dirname(path), exist_ok=True)
    return path
