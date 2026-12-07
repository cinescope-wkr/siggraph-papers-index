# SIGGRAPH papers index

Unofficial indexes of the SIGGRAPH and SIGGRAPH Asia Technical Papers programs, one page per conference: <https://cinescope-wkr.github.io/siggraph-papers-index/>

Each page lists every Technical Papers talk by day and session, with a contents column for jumping between sessions. You can search titles, authors, affiliations and sessions, filter by keyword where the program has keywords, switch to a compact list without thumbnails, tick papers into a reading list kept in your browser, and copy that list as Markdown.

## Data

Titles, authors, affiliations, sessions, rooms and times come from each conference's official program, and each title links to its official program page. Thumbnails load from the official site; no image is stored here. Abstracts are not included.

Project, code, video and arXiv links come from the arXiv entry whose title matches the program title exactly and whose authors agree with the program, taken from the links the authors wrote in that entry. Links that no longer open are left out. Papers without such an entry get a Google Scholar search instead. Ke-Sen Huang's pages, linked from each conference page, collect links by hand and cover papers this lookup misses.

Each conference folder holds `papers.json` and `papers.csv` with the same records. Times are local to the conference.

A wrong or missing link can be reported as an issue, with the paper title and the correct URL. Corrections go in `links/<conference>.csv` and take precedence over the automatic lookup.

## Building

`tools/README.md` describes how a conference is added and rebuilt.

## Credit and license

The format follows Keenan Crane's [SIGGRAPH 2026 papers schedule](https://keenancrane.github.io/siggraph-papers-schedule/). The code here was written separately and is released under the MIT license. Program data belong to their sources. This index is not affiliated with ACM SIGGRAPH.
