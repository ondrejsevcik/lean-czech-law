#!/usr/bin/env python3
"""Check the executable rules against the corpus: every quote must stand verbatim in the cited provision.

    python3 tools/check_rule_quotes.py            all modules in CzLaw/Rules that use the markers, and their JSON
    python3 tools/check_rule_quotes.py FILE ...   given .lean or .json files

Markers in Lean comments (Czech quotation marks; line breaks inside a quote do not matter):

    Zdroj: 262/2006 § 51 odst. 2
    Text: „Výpovědní doba činí nejméně 2 měsíce“

1. Each quote is a substring of the clean text of one provision at or below the cited one.
2. Each definition has such a marker, or says "Pomocná definice" (an auxiliary definition without legal content).
3. In results/rules/*.json: `quote` stands in the provision `path`, `name` is a theorem of a module in CzLaw/Rules,
   sections exist, texts are filled in, and no theorem is listed twice.
"""
import glob
import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402
import show_act  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKER = re.compile(r"Zdroj:[ ]*(\d+/\d+)\s+([^\n]+?)[ ]*\n\s*Text:\s*„(.*?)“", re.S)
DEFINITION = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:private |protected |noncomputable |partial )*"
                        r"(?:def|abbrev|structure|inductive|class)\s+([\w.']+)", re.M)
DOC = re.compile(r"/--((?:(?!-/).)*)-/\s*\Z", re.S)
THEOREM = re.compile(r"^(?:private |protected )*theorem\s+([\w.']+)", re.M)
NEEDED = ("id", "act", "title_cs", "title_en", "summary_cs", "summary_en", "sections", "theorems", "findings",
          "assumptions_cs", "assumptions_en")


def norm(text):
    return " ".join((text or "").split())


class Corpus:
    def __init__(self, path=show_act.DB):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row
        self.cache = {}

    def texts(self, act, provision):
        """Clean texts of the provision (a label, an anchor, or a path of the database) and of all below it."""
        key = act, provision
        if key not in self.cache:
            row = show_act.find_act(self.db, act)
            if "/" in provision:
                rows = self.db.execute("SELECT * FROM prov WHERE act_id=? AND (path=? OR path LIKE ?)",
                                       (row["id"], provision, provision + "/%")).fetchall()
            else:
                rows = show_act.select(self.db, row["id"], provision)
            self.cache[key] = [norm(esb.clean(r["text"])) for r in rows]
        return self.cache[key]

    def problem(self, act, provision, quote):
        try:
            texts = self.texts(act, provision)
        except SystemExit as e:
            return str(e)
        if not texts:
            return f"{act} has no provision {provision}"
        if not norm(quote):
            return "empty quote"
        if not any(norm(quote) in t for t in texts):
            return f"not in {act} {provision}: „{norm(quote)}“"
        return None


def check_lean(corpus, path, text):
    """-> (problems, number of quotes)"""
    problems, count = [], 0

    def line(pos):
        return text.count("\n", 0, pos) + 1
    for m in MARKER.finditer(text):
        count += 1
        why = corpus.problem(m[1], m[2], m[3])
        if why:
            problems.append(f"{path}:{line(m.start())}: {why}")
    if text.count("Zdroj: ") - text.count("`Zdroj:`") != count or len(re.findall(r"Text:\s*„", text)) != count:
        problems.append(f"{path}: a marker is incomplete ({count} complete ones)")
    for m in DEFINITION.finditer(text):
        doc = DOC.search(text, 0, m.start())
        if not doc or not (MARKER.search(doc[1]) or "Pomocná definice" in doc[1]):
            problems.append(f"{path}:{line(m.start())}: definition {m[1]} has no source marker")
    return problems, count


def theorems(root):
    """Full names of the theorems in CzLaw/Rules (namespaces are read from the source)."""
    names = set()
    for path in glob.glob(os.path.join(root, "CzLaw", "Rules", "*.lean")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        stack = []
        for m in re.finditer(r"^(namespace|section|end)\b[ ]*([\w.']*)|" + THEOREM.pattern, text, re.M):
            if m[3]:
                names.add(".".join([s for s in stack if s] + [m[3]]))
            elif m[1] == "end":
                if stack:
                    stack.pop()
            else:
                stack.append(m[2] if m[1] == "namespace" else "")
    return names


def check_json(corpus, path, data, known):
    problems = [f"{path}: missing {k}" for k in NEEDED if not data.get(k)]
    if problems:
        return problems, 0
    act = re.search(r"\d+/\d+", data["act"])[0]
    for s in data["sections"]:
        try:
            corpus.texts(act, s)
        except SystemExit as e:
            problems.append(f"{path}: {e}")
    seen = set()
    for t in data["theorems"]:
        name = t.get("name", "?")
        for k in ("statement_cs", "statement_en", "quote", "path"):
            if not t.get(k):
                problems.append(f"{path}: {name}: missing {k}")
        if name not in known:
            problems.append(f"{path}: {name}: no such theorem in CzLaw/Rules")
        if name in seen:
            problems.append(f"{path}: {name}: listed twice")
        seen.add(name)
        why = corpus.problem(t.get("act") or act, t.get("path", ""), t.get("quote", ""))
        if why:
            problems.append(f"{path}: {name}: {why}")
    for f in data["findings"]:
        if not f.get("text_cs") or not f.get("text_en"):
            problems.append(f"{path}: a finding lacks a text")
    return problems, len(data["theorems"])


def main():
    files = sys.argv[1:]
    if not files:
        files = sorted(glob.glob(os.path.join(ROOT, "CzLaw", "Rules", "*.lean")))
    corpus, known, bad, results = Corpus(), theorems(ROOT), 0, []
    for path in files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        name = os.path.relpath(path, ROOT)
        if path.endswith(".json"):
            results.append((name, "theorems", *check_json(corpus, name, json.loads(text), known)))
        elif not MARKER.search(text) and not sys.argv[1:]:
            print(f"{name}: no markers, skipped")
        else:
            results.append((name, "quotes", *check_lean(corpus, name, text)))
            if not sys.argv[1:]:
                stem = re.sub(r"(?<!^)(?=[A-Z])", "-", os.path.basename(path)[:-5]).lower()
                other = os.path.join(ROOT, "results", "rules", stem + ".json")
                if os.path.exists(other):
                    with open(other, encoding="utf-8") as f:
                        results.append((os.path.relpath(other, ROOT), "theorems",
                                        *check_json(corpus, os.path.relpath(other, ROOT), json.load(f), known)))
    for name, what, problems, count in results:
        print(f"{name}: {count} {what}, {len(problems)} problems")
        for p in problems:
            print("  " + p, file=sys.stderr)
        bad += len(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
