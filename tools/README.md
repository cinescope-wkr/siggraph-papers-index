# Tools

Python 3 with BeautifulSoup (`bs4`). Each step reads and writes files under the repository; working files go to `.local/`, which git ignores because it holds the official pages and descriptions.

## Adding a conference

1. Add an entry to `conferences.json`: a slug (the folder name), the display name, the Linklings schedule host, the city, and the time zone as an offset in hours and as a label. Leave `paper_prefixes` as `null` at first.
2. `python3 -I tools/fetch_program.py SLUG` saves the program, one file per day, to `.local/SLUG/raw/`.
3. `python3 -I tools/extract.py SLUG` writes `.local/SLUG/program.json`. Check the paper and session counts it prints against the official program, and set `paper_prefixes` to the ID prefixes of talks that are papers (the program also lists discussion slots and art papers).
4. `python3 -I tools/fetch_details.py SLUG` saves each paper's official page (affiliations) at one request per second, then run `extract.py` again.
5. `python3 -I tools/find_links.py SLUG` looks up arXiv entries at one request every 3.5 seconds and writes `links/SLUG.arxiv.json`.
6. `python3 -I tools/verify_arxiv.py SLUG` compares each matched arXiv entry's authors with the program's and records the share found; `build.py` drops a match below one half.
7. `python3 -I tools/check_links.py SLUG` opens every project, code and video link, writes `links/SLUG.check.json`, and prints the links worth a look.
8. `python3 -I tools/build.py` writes every conference folder and the front page.

Project pages keep appearing for weeks after a conference. Rerunning step 5 checks only papers not yet looked up; to look again for papers that had no link, delete their entries from `links/SLUG.arxiv.json` first.

## Files

| File | Written by | In git |
|---|---|---|
| `.local/SLUG/raw/` | `fetch_program.py`, `fetch_details.py` | no |
| `.local/SLUG/program.json` | `extract.py` | no (holds descriptions) |
| `links/SLUG.arxiv.json` | `find_links.py` | yes |
| `links/SLUG.check.json` | `check_links.py` | yes |
| `links/SLUG.csv` | by hand | yes |
| `SLUG/papers.json`, `SLUG/papers.csv`, `SLUG/index.html`, `index.html` | `build.py` | yes |
| `assets/app.js`, `assets/style.css` | by hand | yes |
