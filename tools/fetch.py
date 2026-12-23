#!/usr/bin/env python3
"""Download the e-Sbirka open data dumps into data/raw (resumable, gzip-verified).

    python3 tools/fetch.py              download the missing files
    python3 tools/fetch.py --refresh    also replace files that changed on the server
    python3 tools/fetch.py --verify     only test the local files
    python3 tools/fetch.py 003 008      limit any of the above to some dumps

data/raw/manifest.json records ETag, Last-Modified and size of every file. Changing the dumps changes the
corpus: pass the matching --snapshot date to tools/ingest.py afterwards.
"""
import argparse
import concurrent.futures
import email.utils
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402

BASE = "https://opendata.eselpoint.gov.cz/datove-sady-esbirka/"
MANIFEST = "manifest.json"
BLOCK = 1 << 20


def request(name, method="GET", headers=None):
    return urllib.request.urlopen(urllib.request.Request(BASE + name, method=method, headers=headers or {}),
                                  timeout=60)


def list_remote():
    with request("") as r:
        return sorted(set(re.findall(r'href="(\d{3}\w+\.json\.gz)"', r.read().decode())))


def head(name):
    with request(name, "HEAD") as r:
        return {"etag": r.headers["ETag"], "last_modified": r.headers["Last-Modified"],
                "bytes": int(r.headers["Content-Length"])}


def gzip_ok(path):
    """Decompress the whole file without keeping it: checks CRC, length and truncation."""
    decoder = zlib.decompressobj(31)
    try:
        with open(path, "rb") as f:
            while block := f.read(BLOCK):
                while block:
                    decoder.decompress(block)
                    block = b""
                    if decoder.eof and decoder.unused_data:     # next gzip member
                        block, decoder = decoder.unused_data, zlib.decompressobj(31)
    except zlib.error:
        return False
    return decoder.eof


def download(name, info, folder, tries=5):
    """Fetch into NAME.part, resuming a part of the same ETag, then verify and move into place."""
    final, part = os.path.join(folder, name), os.path.join(folder, name + ".part")
    tag = part + ".etag"
    if not (os.path.exists(tag) and open(tag).read() == info["etag"]):
        for stale in (part, tag):
            if os.path.exists(stale):
                os.unlink(stale)
    with open(tag, "w") as f:
        f.write(info["etag"])
    for attempt in range(tries):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        if have >= info["bytes"]:
            break
        try:
            headers = {"Range": f"bytes={have}-", "If-Range": info["etag"]} if have else {}
            with request(name, headers=headers) as r, open(part, "ab" if r.status == 206 else "wb") as f:
                while block := r.read(BLOCK):
                    f.write(block)
        except (OSError, urllib.error.URLError) as error:
            print(f"{name}: {error}; retry {attempt + 1}", file=sys.stderr)
            time.sleep(2 ** attempt)
    size = os.path.getsize(part) if os.path.exists(part) else 0
    if size != info["bytes"]:
        raise RuntimeError(f"{name}: incomplete, {size} of {info['bytes']} bytes; run again to resume")
    if not gzip_ok(part):
        os.unlink(part)
        raise RuntimeError(f"{name}: damaged gzip data, the part was deleted")
    os.replace(part, final)
    os.unlink(tag)


def is_current(path, info, known):
    """True when the local file is the one on the server."""
    if not os.path.exists(path) or os.path.getsize(path) != info["bytes"]:
        return False
    if known:
        return known.get("etag") == info["etag"]
    # Downloaded by other means: same size and written after the server's last change.
    return os.path.getmtime(path) >= email.utils.parsedate_to_datetime(info["last_modified"]).timestamp()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dumps", nargs="*", help="three-digit numbers; default all")
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    os.makedirs(esb.RAW, exist_ok=True)
    selected = lambda name: not args.dumps or name[:3] in args.dumps

    if args.verify:
        names = [n for n in sorted(os.listdir(esb.RAW)) if n.endswith(".json.gz") and selected(n)]
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            bad = [n for n, ok in zip(names, pool.map(lambda n: gzip_ok(os.path.join(esb.RAW, n)), names)) if not ok]
        print(f"{len(names) - len(bad)} files good" + "".join(f"\nDAMAGED {n}" for n in bad))
        return 1 if bad else 0

    manifest_path = os.path.join(esb.RAW, MANIFEST)
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
    failed = 0
    for name in filter(selected, list_remote()):
        path, info = os.path.join(esb.RAW, name), head(name)
        try:
            if is_current(path, info, manifest.get(name)):
                state = "up to date"
            elif os.path.exists(path) and not args.refresh:
                print(f"{name}: server has another version ({info['last_modified']}); --refresh replaces it")
                continue
            else:
                download(name, info, esb.RAW)
                state = "downloaded"
        except RuntimeError as error:
            print(error, file=sys.stderr)
            failed += 1
            continue
        manifest[name] = info
        with open(manifest_path + ".part", "w") as f:
            json.dump(manifest, f, indent=1, sort_keys=True)
        os.replace(manifest_path + ".part", manifest_path)
        print(f"{name}: {state}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
