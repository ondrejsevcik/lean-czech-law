#!/usr/bin/env python3
"""Compare corpus texts with the public e-Sbirka website (network; one request per second).

    python3 tools/spot_check.py "89/2012 Sb." 0 7      act and page numbers (about 1000 fragments a page)
"""
import json
import os
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402

API = "https://e-sbirka.gov.cz/sbr-cache/dokumenty-sbirky/"


def fetch(url):
    time.sleep(1)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as r:
        return json.load(r)


def main():
    citation, pages = sys.argv[1], sys.argv[2:] or ["0"]
    db = sqlite3.connect(f"file:{os.path.join(esb.WORK, 'corpus.sqlite')}?mode=ro", uri=True)
    act, version, eli, status = db.execute("SELECT id, version_eli, eli, status FROM act WHERE citation=?", (citation,)).fetchone()
    base = API + urllib.parse.quote(eli.removeprefix("eli/cz"), safe="")
    site = fetch(base)
    print(f"{citation}: corpus {status} {version}; site {site['typZneni']} {site['staleUrl']}")
    ours = dict(db.execute("SELECT path, text FROM prov WHERE act_id=?", (act,)))
    for page in pages if ours else []:
        same, other = 0, []
        for f in fetch(f"{base}/fragmenty?cisloStranky={page}")["seznam"]:
            path = f["eli"].partition("/dokument")[2].strip("/")
            # The site adds glossary links that the dump does not have.
            theirs = re.sub(r"</?czechvoc-termin\b[^>]*>", "", f.get("xhtml") or "")
            if not path:
                continue
            if path in ours and (ours[path] or "") == theirs:
                same += 1
            else:
                other.append((path, ours.get(path), theirs))
        print(f"  page {page}: {same} equal, {len(other)} different")
        for row in other[:3]:
            print("   ", *(str(x)[:300] for x in row), sep="\n      ")


if __name__ == "__main__":
    main()
