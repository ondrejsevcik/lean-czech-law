"""How much of the statutes has been read, computed from review/. Used by the website and by README.

A batch part counts as read when its coverage line says read_fully, or unread_images_only (forms and specimens that the
data hold only as pictures). The second reader does not read the whole text;
an act counts as judged when every candidate of the first reader has a verdict.
"""
import collections
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import esb  # noqa: E402

_FILE = re.compile(r"(\d+)-(\d{4})(?:\.b\d+)?\.jsonl$")


def _lines(path):
    if path.exists():
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    try:
                        yield json.loads(line)
                    except ValueError:
                        print(f"warning: {path} has a line that is not JSON (being written?)", file=sys.stderr)


def _cit(name):
    return name.replace("\u00a0", " ").replace(" Sb.", "").strip()


def part_sizes(db, cit, starts):
    """Characters of clean text per part of an act; parts begin at the given sections."""
    rows = db.execute("SELECT p.kind, p.num, p.section, p.text FROM prov p JOIN act a ON a.id = p.act_id "
                      "WHERE a.citation = ? ORDER BY p.ord", (cit + " Sb.",))
    size, cur, left = collections.Counter(), None, set(starts)
    for kind, num, section, text in rows:
        if kind == "par" and section == "norma" and num in left:
            left.discard(num)
            cur = num
        size[cur] += len(esb.clean(text))
    if len(size) > 1 and None in size:                   # title and preamble belong to the first part
        head = size.pop(None)
        size[next(iter(size))] += head
    return size


def unread_text(acts, lang):
    """One sentence on the statutes nobody could read, because e-Sbírka has no text of them yet."""
    if not acts:
        return ""
    joined = ", ".join(acts[:-1]) + (" a " if lang == "cs" else " and ") + acts[-1] if len(acts) > 1 else acts[0]
    if lang == "cs":
        return f"Nepřečtený zákon č. {joined} Sb. nemá v e-Sbírce text." if len(acts) == 1 else f"Nepřečtené zákony č. {joined} Sb. zatím nemají v e-Sbírce text."
    return f"The statute not read, No. {joined}, has no text in e-Sbírka." if len(acts) == 1 else f"The statutes not read, Nos. {joined}, have no text in e-Sbírka yet."


def coverage(review=ROOT / "review", corpus=ROOT / "data/work/corpus.sqlite"):
    batches = json.loads((review / "batches.json").read_text(encoding="utf-8"))
    acts = {}

    def act(cit, title=""):
        return acts.setdefault(cit, dict(title=title, parts=[], candidates=0, waiting=0))
    unread = collections.Counter()                          # characters of changed provisions nobody has read yet
    for b in batches:
        done = {_cit(x["act"]) for x in _lines(review / f"first/coverage.b{b['batch']}.jsonl") if x.get("read_fully") is True or x.get("unread_images_only") is True}
        for u in b["acts"]:
            m = re.match(r"§ (\w+)", u["range"])
            act(_cit(u["act"]), u.get("title", ""))["parts"].append([m[1] if m else None, _cit(u["act"]) in done])
        for u in b.get("changed", ()):                      # acts read before whose wording changed with a later snapshot
            if _cit(u["act"]) not in done:
                unread[_cit(u["act"])] += u["chars"]
    planned = set(acts)
    for x in _lines(review / "first/coverage.jsonl"):       # the pilot acts are not in batches.json
        if _cit(x["act"]) not in planned:
            act(_cit(x["act"]))["parts"] = [[None, x.get("read_fully") is True]]
    for path in sorted((review / "first").glob("*.jsonl")):
        m = _FILE.match(path.name)
        if not m or f"{m[1]}/{m[2]}" not in acts:
            continue
        key = lambda c: (c.get("path"), c.get("kind"))  # noqa: E731
        first = collections.Counter(map(key, _lines(path)))
        second = collections.Counter(map(key, _lines(review / "second" / path.name)))
        a = acts[f"{m[1]}/{m[2]}"]
        a["candidates"] += sum(first.values())
        a["waiting"] += sum((first - second).values())
    db = sqlite3.connect(f"file:{corpus}?mode=ro", uri=True)
    total = collections.Counter()
    in_force = {_cit(c) for c, in db.execute("SELECT citation FROM act WHERE status = 'in_force'")}
    acts = {c: a for c, a in acts.items() if c in in_force}
    for cit, a in acts.items():
        parts = a.pop("parts")
        size = part_sizes(db, cit, [s for s, _ in parts if s])
        a["chars"] = sum(size.values())
        a["read_chars"] = a["chars"] if all(d for _, d in parts) else sum(size[s] for s, d in parts if d)
        if unread[cit]:
            a["read_chars"] = max(0, a["read_chars"] - unread[cit])
            parts.append(["changed", False])
        a["state"] = "all" if all(d for _, d in parts) else "part" if any(d for _, d in parts) else "none"
        judged = a["state"] == "all" and not a["waiting"]
        a["judged"] = judged
        total.update(acts=1, chars=a["chars"], read_chars=a["read_chars"], candidates=a["candidates"], waiting=a["waiting"],
                     read=a["state"] == "all", part=a["state"] == "part", judged=judged, judged_chars=a["chars"] if judged else 0)
    db.close()
    total["images"] = sum(x.get("unread_images_only") is True and _cit(x["act"]) in acts for p in (review / "first").glob("coverage*.jsonl") for x in _lines(p))
    return dict(total=dict(total, unread=sorted(c for c, a in acts.items() if a["state"] != "all")), acts=acts)


if __name__ == "__main__":
    print(json.dumps(coverage()["total"], indent=1))
