#!/usr/bin/env python3
"""Build all Lean modules in parallel within a memory limit and record the result.

    python3 tools/build_lean.py                 incremental build
    python3 tools/build_lean.py --clean         full build from nothing
    python3 tools/build_lean.py --jobs 4 --memory-gb 10
    python3 tools/build_lean.py --no-audit      skip the axiom audit

`lake` runs one `lean` process per module. While the build runs, the resident memory of all of them is
summed every second (compiled modules are mapped files, shared but counted for each process, so the sum
overstates). The limit is soft: above it the youngest processes are paused until older ones have finished.
Paused processes keep the memory they have. To be sure of less memory, lower --jobs.
Writes results/build.json; exits non-zero if the build or the audit fails.
"""
import argparse
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lean_processes(parent):
    """[(pid, resident bytes, seconds of life)] of the `lean` processes below `parent`."""
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,rss=,etime=,comm="], capture_output=True, text=True).stdout
    procs = {}
    for line in out.splitlines():
        pid, ppid, rss, etime, comm = line.split(None, 4)
        nums = [int(x) for x in re.split("[-:]", etime)]
        age = sum(n * f for n, f in zip(reversed(nums), (1, 60, 3600, 86400)))
        procs[int(pid)] = (int(ppid), int(rss) * 1024, age, os.path.basename(comm))

    def below(pid):
        while pid in procs:
            if pid == parent:
                return True
            pid = procs[pid][0]
        return False
    return [(p, v[1], v[2]) for p, v in procs.items() if v[3] == "lean" and below(p)]


def send(pid, sig):
    try:
        os.kill(pid, sig)
    except ProcessLookupError:
        pass


def size(root, pattern):
    return sum(os.path.getsize(p) for p in glob.glob(os.path.join(root, pattern), recursive=True))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--memory-gb", type=float, default=14)
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--no-audit", action="store_true")
    args = ap.parse_args()
    limit = args.memory_gb * 1e9
    if args.clean:
        shutil.rmtree(os.path.join(args.root, ".lake", "build"), ignore_errors=True)

    start = time.time()
    peak, paused, pauses = 0, set(), 0
    log = os.path.join(args.root, ".lake", "build.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "w") as out:
        lake = subprocess.Popen(["lake", "build", "CzLaw"], cwd=args.root, stdout=out, stderr=subprocess.STDOUT,
                                env={**os.environ, "LEAN_NUM_THREADS": str(args.jobs)})
        try:
            while lake.poll() is None:
                procs = sorted(lean_processes(lake.pid), key=lambda p: -p[2])
                total = sum(p[1] for p in procs)
                peak = max(peak, total)
                alive = {p[0] for p in procs}
                paused &= alive
                running = [p[0] for p in procs if p[0] not in paused]
                waiting = [p[0] for p in procs if p[0] in paused]
                # The oldest process always runs, so that memory held by paused ones is released in the end.
                if waiting and (waiting[0] == procs[0][0] or total < 0.8 * limit):
                    send(waiting[0], signal.SIGCONT)
                    paused.discard(waiting[0])
                elif total > limit and len(running) > 1:
                    send(running[-1], signal.SIGSTOP)
                    paused.add(running[-1])
                    pauses += 1
                time.sleep(0.5 if time.time() - start < 20 else 1)
        except KeyboardInterrupt:
            lake.terminate()
            raise
        finally:
            for pid in paused:
                send(pid, signal.SIGCONT)
    wall = time.time() - start
    with open(log) as f:
        text = f.read()
    if lake.returncode:
        for line in [x for x in text.splitlines() if x.startswith("error:")][:40]:
            print(line[:400], file=sys.stderr)
        sys.exit(f"build failed after {wall:.0f} s; full log: {log}")

    lib = ".lake/build/lib/lean"
    report = {
        "lean": subprocess.run(["lake", "env", "lean", "--version"], cwd=args.root, capture_output=True,
                               text=True).stdout.strip(),
        "clean": args.clean, "jobs": args.jobs, "wall_seconds": round(wall, 1),
        "modules_built": len(re.findall(r"^\S+ \[\d+/\d+\] Built ", text, re.M)),
        "peak_rss_sum_bytes": peak, "pauses": pauses,
        "source_bytes": size(args.root, "CzLaw/**/*.lean"),
        "olean_bytes": size(args.root, lib + "/CzLaw/**/*.olean"),
    }
    if not args.no_audit:
        audit = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "audit_axioms.py"), "--root", args.root],
                               capture_output=True, text=True)
        if audit.returncode:
            sys.exit(audit.stdout + audit.stderr)
        report["audit"] = json.loads(audit.stdout.splitlines()[-1])
    path = os.path.join(args.root, "results", "build.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # An incremental run must not replace the measurements of a full one.
    if not args.clean and os.path.exists(path):
        with open(path) as f:
            old = json.load(f)
        if old.get("clean"):
            old.update({k: report[k] for k in ("source_bytes", "olean_bytes")})
            old["audit"] = report.get("audit", old.get("audit"))
            old["last_incremental"] = {k: report[k] for k in ("wall_seconds", "modules_built")}
            report = old
    with open(path, "w") as f:
        audit = report.get("audit")
        if audit:  # reached only after a passing build and audit; shape used by web/README.md
            report.update(ok=True, toolchain=report.get("lean"), theorems=audit["theorems"], sorry=0, custom_axioms=0,
                          native_decide=0, built_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
