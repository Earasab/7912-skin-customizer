# -*- coding: utf-8 -*-
"""Run the legacy end-to-end UI acceptance scripts, one isolated process per case.

Usage:
    python -X utf8 tests/run_acceptance.py
    python -X utf8 tests/run_acceptance.py -k note_studio -k percy --verbose
    python -X utf8 tests/run_acceptance.py --log-dir ..\\temp\\my-acceptance-logs

These scripts are intentionally separate from unittest discovery: they drive real Tk
windows (serial, shared desktop), while `python -m unittest discover -s tests -p test_*.py`
stays the fast unit/synthetic suite. Each case copies the real skin into a system temp
directory and cleans it up itself. Optional -k filters match case basenames.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

TESTS = Path(__file__).resolve().parent
CASES = TESTS / "acceptance" / "cases"


def discover(matches):
    names = sorted(p.stem for p in CASES.glob("test_*.py"))
    if matches:
        names = [n for n in names if any(m.casefold() in n.casefold() for m in matches)]
    return names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-k", "--match", action="append", default=[], metavar="TEXT",
                        help="only run cases whose filename contains TEXT (repeatable)")
    parser.add_argument("--list", action="store_true", help="list matching cases and exit")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each case's full output")
    parser.add_argument("--fail-fast", action="store_true", help="stop after the first failing case")
    parser.add_argument("--log-dir", metavar="DIR", help="also save one UTF-8 log per case")
    args = parser.parse_args(argv)
    names = discover(args.match)
    if args.list:
        for name in names:
            print(name)
        return 0 if names else 2
    if not names:
        print("No acceptance cases matched.", file=sys.stderr)
        return 2
    log_dir = Path(args.log_dir).resolve() if args.log_dir else None
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    failed = []
    started = time.perf_counter()
    for index, name in enumerate(names, 1):
        script = CASES / (name + ".py")
        print("[%d/%d] %s ... " % (index, len(names), name), end="", flush=True)
        t0 = time.perf_counter()
        proc = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", str(script)],
                              cwd=str(TESTS.parent), env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        code, output = proc.returncode, proc.stdout
        elapsed = time.perf_counter() - t0
        print(("PASS" if code == 0 else "FAIL exit=%d" % code) + " (%.1fs)" % elapsed, flush=True)
        if log_dir:
            (log_dir / (name + ".log")).write_text(output, encoding="utf-8")
        if args.verbose and output:
            print("\n".join("    " + line for line in output.rstrip().splitlines()), flush=True)
        if code != 0:
            failed.append(name)
            if not args.verbose and output:
                print(output.rstrip(), file=sys.stderr)
            if args.fail_fast:
                break
    total = time.perf_counter() - started
    print("\nAcceptance: %d passed, %d failed, %d selected, %.1fs" %
          (len(names) - len(failed), len(failed), len(names), total))
    if failed:
        print("Failed cases: " + ", ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
