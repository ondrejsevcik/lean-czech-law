#!/usr/bin/env python3
"""Fail if any Lean proof uses sorry, native_decide or a custom axiom, or if a source switches checks off.

    python3 tools/audit_axioms.py [--root DIR] [--recheck]

1. Text scan of CzLaw/ for escape hatches that leave no axiom behind (debug.skipKernelTC, unsafe, ...).
2. Lean loads all built modules and walks the dependencies of every declaration (audit_axioms.lean).
3. --recheck (slow, about 15 minutes): `leanchecker` replays all compiled modules through the kernel once more, independently of
   the elaborator and of our own commands.
Needs a finished build (tools/build_lean.py).
"""
import argparse
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORBIDDEN = re.compile(
    r"\b(sorry|admit|native_decide|axiom|unsafe|skipKernelTC|ofReduceBool|ofReduceNat|trustCompiler|"
    r"reduceBool|reduceNat|implemented_by|extern|csimp)\b|\+native\b")
# Outlines and doc comments are data; words in them are harmless.
DATA = re.compile(r'r#".*?"#|/-.*?-/|--[^\n]*|"(?:\\.|[^"\\])*"', re.S)


def modules(root):
    files = sorted(glob.glob(os.path.join(root, "CzLaw", "**", "*.lean"), recursive=True))
    return [os.path.join(root, "CzLaw.lean")] + files


def scan(path):
    with open(path, encoding="utf-8") as f:
        text = DATA.sub(lambda m: "\n" * m[0].count("\n") + " ", f.read())
    return [f"{path}:{text.count(chr(10), 0, m.start()) + 1}: forbidden word '{m[0]}'"
            for m in FORBIDDEN.finditer(text)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--recheck", action="store_true")
    args = ap.parse_args()
    files = modules(args.root)
    problems = [p for f in files for p in scan(f)]
    for p in problems:
        print(p, file=sys.stderr)
    names = [os.path.relpath(f, args.root)[:-5].replace(os.sep, ".") for f in files]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit_axioms.lean")) as f:
        body = f.read()
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "Audit.lean")
        with open(src, "w") as f:
            f.write("import Lean\n" + "".join(f"import {n}\n" for n in names) + body)
        run = subprocess.run(["lake", "env", "lean", src], cwd=args.root, capture_output=True, text=True)
    m = re.search(r"^AUDIT (\{.*\})$", run.stdout, re.M)
    if run.returncode or not m:
        print(run.stdout + run.stderr, file=sys.stderr)
        sys.exit("audit failed: see above")
    counts = json.loads(m[1])
    if not counts.get("theorems"):
        sys.exit("audit failed: no theorems found")
    if problems:
        sys.exit("audit failed: forbidden words in the sources")
    counts["modules"] = len(names)
    if args.recheck:
        def one(chunk):
            return subprocess.run(["lake", "env", "leanchecker", *chunk], cwd=args.root,
                                  capture_output=True, text=True)
        # leanchecker takes a name as a prefix; CzLaw, CzLaw.Core and CzLaw.Faults only import others.
        leaves = [n for n in names if not any(m.startswith(n + ".") for m in names)]
        chunks = [leaves[i::60] for i in range(60) if leaves[i::60]]
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for r in pool.map(one, chunks):
                if r.returncode:
                    sys.exit("leanchecker failed:\n" + r.stdout + r.stderr)
        counts["rechecked"] = True
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
