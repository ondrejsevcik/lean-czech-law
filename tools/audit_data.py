#!/usr/bin/env python3
"""Compare the compiled Lean data with the database: every provision, reference and catalogue entry.

    python3 tools/audit_data.py [--root DIR] [--db data/work/corpus.sqlite]

The kernel proves theorems about the Lean acts; this check shows that these acts are the ones in the
database. Lean sums a hash over the terms it really stored (audit_data.lean). Python computes the same from
the paths in the database with a coding written here a second time, without the notation of the
generated files. A fault in the notation, the generator's output or the elaborator shows up as a
difference. Needs a finished build of a full generation (not --years).
"""
import argparse
import collections
import os
import re
import subprocess
import sys

import gen_lean

MASK = 2 ** 64 - 1
KIND = {k: i for i, k in enumerate(
    "norma novela prilohy prefix postfix zaver poznamkypodcarou cast hlava dil oddil pododdil".split())}
KIND.update({k: 16 + i for i, k in enumerate("par cl odst pism bod priloha pol ppc other frag".split())})
STATUS = {"in_force": 0, "repealed": 1, "not_yet": 2}


def number(text):
    return int.from_bytes(text.encode(), "big")


def mix(h, n):
    return ((h + n) * 1000003 + 7) & MASK


_codes = {}


def code(seg):
    r = _codes.get(seg)
    if r is None:
        m = re.fullmatch(r"(.*):(\d+)", seg)
        body, occurrence = (m[1], int(m[2])) if m else (seg, 0)
        kind, _, label = body.partition("_")
        if kind not in KIND:
            kind, label = "other", body
        r = _codes[seg] = (number(label) * 64 + KIND[kind]) * 4096 + occurrence
    return r


def path_hash(path, h):
    for seg in path.split("/") if path else ():
        h = mix(h, code(seg))
    return h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=gen_lean.ROOT)
    ap.add_argument("--db", default=os.path.join(gen_lean.ROOT, "data/work/corpus.sqlite"))
    args = ap.parse_args()
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit_data.lean")
    run = subprocess.run(["lake", "env", "lean", script], cwd=args.root, capture_output=True, text=True)
    if run.returncode:
        sys.exit(run.stdout + run.stderr)
    acts, refs, catalogue = {}, {}, None
    for line in run.stdout.splitlines():
        what, *f = line.split(" ", 5)
        if what == "ACT":
            acts[f[1]] = (f[0], int(f[2]), int(f[3]), f[4])
        elif what == "REFS":
            refs[f[0]] = (int(f[1]), int(f[2]))
        elif what == "CATALOGUE":
            catalogue = (int(f[0]), int(f[1]))

    db = gen_lean.open_db(args.db)
    problems = []
    total = [0, 0]
    for eli, status, frm, until in db.execute("select eli, status, valid_from, repealed_on from act"):
        date = {"repealed": until, "not_yet": frm}.get(status)
        h = mix(mix(mix(1, number(eli[7:])), STATUS[status]), int(date.replace("-", "")) if date else 0)
        total = [(total[0] + h) & MASK, total[1] + 1]
    if tuple(total) != catalogue:
        problems.append(f"catalogue: Lean {catalogue}, database {tuple(total)}")

    in_force = db.execute("select id, eli, citation from act where status = 'in_force'").fetchall()
    name = {}
    for aid, eli, citation in in_force:
        if eli[7:] not in acts:
            problems.append(f"{eli}: missing in Lean")
        else:
            name[aid] = acts[eli[7:]][0]
    if len(acts) != len(in_force):
        problems.append(f"{len(acts)} acts in Lean, {len(in_force)} in the database")
    targets = collections.defaultdict(set)
    for t, p in db.execute("select distinct tgt_act, tgt_prov from ref where tgt_prov is not null"):
        targets[t].add(p)
    provisions = 0
    where = {}
    trees = {}
    for aid, eli, citation in in_force:
        if aid not in name:
            continue
        t = gen_lean.load_tree(db, aid, targets.get(aid, frozenset()))
        s = 0
        for path, (frag, dead) in t.info.items():
            s += mix(path_hash(path, 1), 2 * frag + dead)
        provisions += len(t.info)
        _, h, n, cit = acts[eli[7:]]
        if (s & MASK, len(t.info)) != (h, n) or cit != gen_lean.one_line(citation):
            problems.append(f"{eli}: Lean has {n} provisions, database {len(t.info)}, or their designations differ")
        for pid in targets.get(aid, ()):
            if pid in t.ids:
                where[pid] = (t.ids[pid], t.info[t.ids[pid]][1])
        found = set()
        trees[aid] = found
        src = {}
        for pid, path in db.execute("select id, path from prov where act_id = ? and id in "
                                    "(select src_prov from ref where src_act = ?)", (aid, aid)):
            p = t.nearest(path)
            src[pid] = (p, t.info[p][1] if p else 0)
        for sp, tgt, tp, tpath in db.execute(
                "select src_prov, tgt_act, tgt_prov, tgt_path from ref where src_act = ?", (aid,)):
            p, dead = src.get(sp, ("", 0))
            if tgt in name and not dead and (tp is not None or not tpath):
                found.add((p, tgt, tp))
    count = 0
    for aid, found in trees.items():
        s = n = 0
        seen = set()
        for p, tgt, tp in found:
            q, dead = where[tp] if tp is not None else ("", 0)
            if dead or (p, tgt, q) in seen:
                continue
            seen.add((p, tgt, q))
            s += path_hash(q, mix(path_hash(p, 1), number("CzLaw." + name[tgt])))
            n += 1
        count += n
        if refs.get(name[aid], (0, 0)) != (s & MASK, n):
            problems.append(f"{name[aid]}: Lean has {refs.get(name[aid], (0, 0))[1]} references, database {n}, "
                            "or they differ")
    for p in problems[:40]:
        print(p, file=sys.stderr)
    if problems:
        sys.exit(f"{len(problems)} differences")
    print(f"identical: {total[1]} catalogue entries, {len(acts)} acts, {provisions} provisions, "
          f"{count} distinct references")


if __name__ == "__main__":
    main()
