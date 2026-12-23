#!/usr/bin/env python3
"""Generate SAMPLE data for developing the site: made-up acts, faults and figures, in the shapes
described in web/README.md. Everything carries a sample marker, which a real build refuses.

    python3 web/fixtures/generate.py [--faults 50000] [--acts 12000]
"""
import argparse, collections, json, random, sqlite3
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
SUBJ = ["poskytování vzorových služeb", "ochraně cvičných údajů", "správě zkušebních rejstříků", "pokusném řízení",
        "úředních hodinách na nečisto", "evidenci smyšlených vozidel", "dani z příkladů", "vzorovém spolku",
        "modelovém pojištění", "zkušební dopravě a o změně některých ukázkových zákonů (zkušební zákon)"]
KINDS = {  # kind: (family, cs, en, quote with {r}/{o}/{l}, explain cs, explain en)
    "missing_target": ("reference", "Odkaz na neexistující ustanovení", "Reference to a provision that does not exist",
        "Na postup podle {t} se použije {o} obdobně; lhůta podle věty první začíná běžet dnem, kdy byl žadatel vyrozuměn, a neskončí dříve než uplynutím 15 dnů.",
        "Předpis žádný {t} nemá.", "The act has no {t}."),
    "repealed_act": ("outdated", "Odkaz na zrušený předpis", "Reference to a repealed act",
        "Žadatel doloží doklad podle zvláštního právního předpisu (zákon č. {a}, o cvičných dokladech, ve znění pozdějších předpisů).",
        "Zákon č. {a} byl zrušen a nic ho v tomto odkazu nenahradilo.", "Act No. {a} was repealed and nothing has replaced it in this reference."),
    "duplicate_label": ("numbering", "Opakované označení", "Repeated label",
        "{l}) žádost o vydání vzorového povolení, včetně příloh stanovených vyhláškou,",
        "V jednom odstavci jsou dvě ustanovení se stejným písmenem {l}). Odkaz na ně je nejednoznačný.",
        "One paragraph has two provisions with the same letter {l}). A reference to them is ambiguous."),
    "doubled_word": ("wording", "Zdvojené slovo", "Doubled word",
        "Úřad rozhodne do 30 dnů ode dne, kdy kdy mu byla doručena úplná žádost.",
        "Slovo „kdy“ je v textu dvakrát za sebou.", "The word “kdy” (when) appears twice in a row."),
    "contradiction": ("logic", "Rozpor mezi ustanoveními", "Contradiction between provisions",
        "Vzorové povolení se vydává na dobu neurčitou. Platnost povolení zaniká uplynutím doby, na kterou bylo vydáno, nejpozději však po 5 letech.",
        "Povolení na dobu neurčitou nemůže zaniknout uplynutím doby, na kterou bylo vydáno.",
        "A permit issued for an indefinite period cannot lapse when its period runs out."),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--faults", type=int, default=50000)
    ap.add_argument("--acts", type=int, default=12000)
    a = ap.parse_args()
    rnd = random.Random(20261201)
    OUT.mkdir(parents=True, exist_ok=True)
    db_path = OUT / "corpus.sqlite"
    db_path.unlink(missing_ok=True)
    db = sqlite3.connect(db_path)
    db.executescript("""
      CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
      CREATE TABLE act(id INTEGER PRIMARY KEY, eli TEXT, citation TEXT, year INT, number TEXT, title TEXT, kind TEXT, subtype TEXT,
        territory TEXT, valid_from TEXT, valid_to TEXT, status TEXT, role TEXT, version_eli TEXT, doc_id INT);
      CREATE TABLE prov(id INTEGER PRIMARY KEY, act_id INT, parent_id INT, ord INT, path TEXT, anchor TEXT, kind TEXT, label TEXT,
        text TEXT, frag_id INT, ftype TEXT, section TEXT);
      CREATE TABLE ref(id INTEGER PRIMARY KEY, src_prov INT, src_act INT, tgt_act INT, tgt_path TEXT, tgt_prov INT, rtype TEXT,
        citation TEXT, is_external INT, is_static INT, origin TEXT);""")
    db.executemany("INSERT INTO meta VALUES (?,?)", [("sample", "1"), ("snapshot_date", "2026-12-01")])
    acts, provs, refs = [], [], []
    for i in range(a.acts):
        year, no = 2900 + i // 400, i % 400 + 1   # years far in the future, so that nobody takes them for real acts
        amending = i % 9 == 0
        kind, pre = rnd.choice([("zákon", "Zákon o "), ("vyhláška", "Vyhláška o "), ("nařízení vlády", "Nařízení vlády o ")])
        title = ("Zákon, kterým se mění zákon o " if amending else pre) + rnd.choice(SUBJ)
        date = f"{year}-0{rnd.randint(1, 9)}-01"
        acts.append((i + 1, f"eli/cz/sb/{year}/{no}", f"{no}/{year} Sb.", year, str(no), title, kind, "", "CR", date, None,
                     "in_force", "amending" if amending else "normative", f"eli/cz/sb/{year}/{no}/{date}", i + 1))
        k = min(4000, int(rnd.paretovariate(1.1) * 8))
        provs += [(i + 1, "par", f"par_{j + 1}") for j in range(k)]
        refs += [(i + 1, rnd.randint(1, a.acts)) for _ in range(rnd.randint(0, k))]
    db.executemany("INSERT INTO act VALUES (%s)" % ",".join("?" * 15), acts)
    db.executemany("INSERT INTO prov(act_id, kind, path) VALUES (?,?,?)", provs)
    db.executemany("INSERT INTO ref(src_act, tgt_act) VALUES (?,?)", refs)
    db.commit(); db.close()

    names, weights = list(KINDS), [55, 22, 12, 10, 1]
    faults, counts = [], {k: collections.Counter() for k in ("family", "basis", "severity", "context", "kind")}
    for i in range(a.faults):
        kind = rnd.choices(names, weights)[0]
        fam, _, _, q, ecs, een = KINDS[kind]
        act = acts[int(rnd.random() ** 3 * len(acts))]
        par, odst, letter = rnd.randint(1, 400), rnd.randint(1, 9), rnd.choice("abcdefgh")
        tgt = (rnd.randint(1, 400), rnd.randint(1, 9), rnd.choice("abcdefgh"))
        t = f"§ {tgt[0]} odst. {tgt[1]} písm. {tgt[2]})"
        other = f"{rnd.randint(1, 399)}/{rnd.randint(2800, 2899)}"
        v = dict(t=t, o=f"§ {rnd.randint(1, 99)}", l=letter, a=other + " Sb.")
        basis = "reading" if fam == "logic" else "proved" if fam in ("reference", "numbering") and rnd.random() < .7 else "mechanical"
        by = rnd.choice(acts) if fam in ("reference", "outdated") and rnd.random() < .7 else None
        f = dict(id=f"SAMPLE-{i:06d}", family=fam, kind=kind, basis=basis, status="open", act=act[2], act_title=act[5],
                 path=f"par_{par}/odst_{odst}", label=f"§ {par} odst. {odst}", quote=q.format(**v),
                 target_act=act[2] if fam == "reference" else other + " Sb." if fam == "outdated" else None,
                 target_path=f"par_{tgt[0]}/odst_{tgt[1]}/pism_{tgt[2]}" if fam == "reference" else None,
                 broken_by=by and by[2], broken_on=by and by[9],
                 context=rnd.choices(["operative", "annex", "footnote", "transitional", "amending", "historical"], [60, 8, 20, 6, 4, 2])[0],
                 severity=rnd.choices(["high", "medium", "low"], [6, 40, 54])[0],
                 explain_cs=ecs.format(**v), explain_en=een.format(**v),
                 lean=f"CzLaw.Faults.Sample.sb_{act[3]}_{act[4]}.par_{par}_odst_{odst}_{kind}" if basis == "proved" else None,
                 url=f"https://www.e-sbirka.cz/sb/{act[3]}/{act[4]}")
        if fam == "logic":
            f["highlight"] = "na dobu neurčitou"
        for k in counts:
            counts[k][f[k]] += 1
        faults.append(f)
    (OUT / "faults.jsonl").write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in faults), encoding="utf-8")

    def write(name, obj):
        (OUT / name).write_text(json.dumps({"sample": True, **obj}, ensure_ascii=False, indent=1), encoding="utf-8")
    write("summary.json", {
        "snapshot_date": "2026-12-01", "acts": {"in_force": a.acts, "total": a.acts * 3}, "provisions": len(provs),
        "references": {"total": len(refs), "checked": len(refs), "deliberate": {"transitional": 1234, "amending": 5678, "as_of": 321, "historical": 87}},
        "faults": {"total": a.faults, **{f"by_{k}": dict(c) for k, c in counts.items()}},
        "kinds": {k: {"cs": v[1], "en": v[2]} for k, v in KINDS.items()}})
    write("precision.json", {"seed": 1, "strata": [
        {"family": "reference", "basis": "proved", "population": 100, "sampled": 200, "correct": 191, "unclear": 4},
        {"family": "numbering", "basis": "proved", "population": 100, "sampled": 100, "correct": 97, "unclear": 1},
        {"family": "wording", "basis": "mechanical", "population": 100, "sampled": 100, "correct": 88, "unclear": 5},
        {"family": "outdated", "basis": "mechanical", "population": 100, "sampled": 100, "correct": 93, "unclear": 0}]})
    write("build.json", {"ok": True, "toolchain": "leanprover/lean4:v4.35.0", "theorems": counts["basis"]["proved"], "sorry": 0,
                         "custom_axioms": 0, "native_decide": 0, "built_at": "2026-12-01T10:00:00Z"})
    logic = [f["id"] for f in faults if f["family"] == "logic"][:2]
    write("rules.json", {"modules": [{
        "id": f"vzor-{i}", "act": acts[i][2], "title_cs": cs, "title_en": en, "sections": ["§ 51", "§ 52", "§ 53"],
        "summary_cs": "Smyšlené pravidlo: ze dne doručení výpovědi vypočte poslední den vzorového poměru.",
        "summary_en": "A made-up rule: from the day notice is served it computes the last day of the sample contract.",
        "theorems": [
            {"name": f"CzLaw.Rules.Sample{i}.konec_po_doruceni", "statement_cs": "Vzorový poměr nikdy neskončí dříve než dva měsíce po doručení výpovědi.",
             "statement_en": "The sample contract never ends earlier than two months after notice is served.",
             "quote": "Výpovědní doba činí nejméně 2 měsíce a počíná dnem doručení výpovědi podle § 50 odst. 1.", "path": "par_51/odst_1"},
            {"name": f"CzLaw.Rules.Sample{i}.jednoznacny", "statement_cs": "Pro každý den doručení existuje právě jeden poslední den.",
             "statement_en": "For every day of service there is exactly one last day.",
             "quote": "Pracovní poměr končí uplynutím výpovědní doby.", "path": "par_51/odst_2"}],
        "findings": logic if i == 1 else []} for i, (cs, en) in enumerate([("Vzorová výpovědní doba", "Sample notice period"), ("Vzorová promlčecí lhůta", "Sample limitation period")], 1)]})
    print(f"{OUT}: {a.faults} faults, {a.acts} acts, {len(provs)} provisions")


if __name__ == "__main__":
    main()
