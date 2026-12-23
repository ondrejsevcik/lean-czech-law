#!/usr/bin/env python3
"""Split all statutes in force into reading batches: review/batches.json. Existing batches are never renumbered."""
import json, os, sqlite3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONE = {"1/1993", "2/1993", "262/2006", "40/2009", "99/1963"}   # pilot
SKIP = {"276/2023": "list of repealed acts only"}
MAX = 430_000
db = sqlite3.connect(os.path.join(ROOT, "data/work/corpus.sqlite"))
acts = db.execute("""select a.id, replace(a.citation,' Sb.',''), a.title, sum(length(p.text)) from act a join prov p on p.act_id=a.id
  where a.coll='sb' and a.status='in_force' and a.role='normative' and a.kind in ('ZAKON','ZAKONUST')
  and a.title not like '%státním rozpočtu%' group by a.id order by 4 desc, 2""").fetchall()
units = []
for aid, cit, title, n in acts:
    if cit in DONE or cit in SKIP: continue
    if n <= MAX * 1.25:
        units.append((n, [{"act": cit, "title": title, "range": "all"}])); continue
    k = -(-n // MAX); size = n / k; rows = db.execute("select path, kind, length(coalesce(text,'')), num, section from prov where act_id=? order by ord", (aid,))
    cur, start, last, parts = 0, None, None, []
    for path, kind, ln, num, sec in rows:
        if kind == "par" and sec == "norma":
            if start is None: start = num
            elif cur >= size and len(parts) < k - 1:
                parts.append((cur, f"§ {start} – § {last}")); cur, start = 0, num
            last = num
        cur += ln
    parts.append((cur, f"§ {start} – end, with annexes and footnotes"))
    units += [(c, [{"act": cit, "title": title, "range": r}]) for c, r in parts]
units.sort(key=lambda u: -u[0]); bins = []
for n, u in units:
    for b in bins:
        if b[0] + n <= MAX: b[0] += n; b[1] += u; break
    else: bins.append([n, list(u)])
json.dump([{"batch": i + 1, "chars": b[0], "acts": b[1]} for i, b in enumerate(bins)],
          open(os.path.join(ROOT, "review/batches.json"), "w"), ensure_ascii=False, indent=1)
print(len(bins), "batches", sum(b[0] for b in bins), "chars", sum(len(b[1]) for b in bins), "units; biggest", bins[0][0], "most acts", max(len(b[1]) for b in bins))
