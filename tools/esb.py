"""Fast record access to the pretty-printed e-Sbirka dumps (stdlib only).

Every dump is one JSON object {"položky":[ {...}, ... ]} printed one key per line; a record starts with a
line "{" and ends with a line "}," (or "}"), both at column 0. Splitting on that separator and reading
single lines is much faster than a JSON parser.
"""
import html
import json
import mmap
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
WORK = os.path.join(ROOT, "data", "work")
SEP = b"\n},\n{\n"


def raw_path(number):
    """Path of a dump by its three-digit number, e.g. '003'."""
    for name in sorted(os.listdir(RAW)):
        if name.startswith(number) and name.endswith(".json.gz"):
            return os.path.join(RAW, name)
    raise FileNotFoundError(f"dump {number} is missing in {RAW}; run tools/fetch.py")


def unpacked(number):
    """Decompress a dump into data/work/json once; reuse it while it is newer than the source."""
    src = raw_path(number)
    out_dir = os.path.join(WORK, "json")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, os.path.basename(src)[:-3])
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return dst
    tmp = f"{dst}.{os.getpid()}.part"
    try:
        with open(tmp, "wb") as f:
            subprocess.run(["gzip", "-dc", src], stdout=f, check=True)
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return dst


def load(number):
    """Parse a whole dump with json; only for the small files."""
    with open(unpacked(number), "rb") as f:
        return json.load(f)["položky"]


def split_ranges(path, size=64 << 20):
    """Byte ranges that cut the file at record boundaries only."""
    end = os.path.getsize(path)
    cuts = [0]
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        while cuts[-1] + size < end:
            i = m.find(SEP, cuts[-1] + size)
            if i < 0:
                break
            cuts.append(i + len(SEP))
    return list(zip(cuts, cuts[1:] + [end]))


def records(path, start, stop):
    """Raw bytes of each record in a range produced by split_ranges (outer braces removed)."""
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(stop - start)
    if start == 0:
        i = data.find(b"[\n{\n")
        if i < 0:
            return []
        data = data[i + 4:]
    parts = data.split(SEP)
    # The last part still carries its terminator: "\n},\n{\n" (inner range) or "\n}\n]\n}" (end of file).
    i = parts[-1].rfind(b"\n}")
    tail = parts[-1]
    m = re.search(rb"\n\},?\s*(\{\s*|\]\s*\}\s*)?$", tail)
    if m:
        parts[-1] = tail[:m.start()]
    return [p for p in parts if p.strip()]


def raw_value(rec, key):
    """Raw bytes after `key` (already encoded as b'"key" : ') up to the end of its line."""
    i = rec.find(key)
    if i < 0:
        return None
    i += len(key)
    j = rec.find(b"\n", i)
    v = rec[i:] if j < 0 else rec[i:j]
    return v[:-1] if v.endswith(b",") else v


def decode(raw):
    if raw is None or raw == b"null":
        return None
    if raw[:1] == b'"' and b"\\" not in raw:
        return raw[1:-1].decode()
    return json.loads(raw)


def field(name):
    """Encode a field name for raw_value/get."""
    return f'"{name}" : '.encode()


def get(rec, key):
    return decode(raw_value(rec, key))


# ---------------------------------------------------------------- text

_FOOTNOTE = re.compile(r"(?:<a\b[^>]*>)?\s*<sup>\s*(\d+[a-z]*|\*+)\s*(?:</sup>\s*\)|\)\s*</sup>)\s*(?:</a>)?")
_STEPS = [
    (re.compile(r"<!--.*?-->", re.S), ""),
    (re.compile(r"<img\b[^>]*?\balt=\"([^\"]*)\"[^>]*>"), r"[obrázek \1]"),
    (re.compile(r"<img\b[^>]*>"), "[obrázek]"),
    (re.compile(r"<sup>\s*(.*?)\s*</sup>", re.S), r"^\1"),
    (re.compile(r"<sub>\s*(.*?)\s*</sub>", re.S), r"_\1"),
    (re.compile(r"<br\s*/?>|</(?:p|div|tr|table)>"), "\n"),
    (re.compile(r"</t[dh]>\s*(?=<t[dh]\b)"), " | "),
    (re.compile(r"</?[A-Za-z][^>]*>"), ""),
]


def clean(text, footnotes=True):
    """Readable text without markup. Footnote markers become '[pozn. 5]', or vanish with footnotes=False.

    Table cells are joined with ' | ', rows and line breaks become newlines, x<sup>2</sup> becomes x^2.
    """
    if not text:
        return ""
    if text.startswith("<var><sup>"):       # the footnote itself: '<var><sup>26</sup>)</var> text'
        head, _, rest = text.partition("</var>")
        return f"{re.sub('<[^>]*>', '', head)} {clean(rest, footnotes)}".strip()
    if "<sup>" in text:
        text = _FOOTNOTE.sub(r" [pozn. \1]" if footnotes else "", text)
    if "<" in text:
        for pattern, new in _STEPS:
            text = pattern.sub(new, text)
    if "&" in text:
        text = html.unescape(text)
    text = text.replace("\xa0", " ").replace("\xad", "").replace("\u200b", "")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r" ?\n\s*", "\n", text).strip()
