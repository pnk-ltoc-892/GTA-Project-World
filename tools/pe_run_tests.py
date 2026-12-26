"""Run every test file in four processes at once (about 20 seconds)."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def part(names):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(ROOT/p) for p in ("tests", "tools")))
    return subprocess.run([sys.executable, "-B", "-m", "unittest", *names], cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)


if __name__ == "__main__":
    names = sorted(p.stem for p in (ROOT/"tests").glob("test_*.py"))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(part, [names[n::4] for n in range(4)]))
    for result in results:
        if result.returncode:
            print(result.stderr[-3000:])
    count = sum(int(n) for r in results for n in re.findall(r"^Ran (\d+) tests?", r.stderr, re.M))
    failed = sum(bool(r.returncode) for r in results)
    print(count, "tests,", f"{failed} of 4 parts failed" if failed else "all passed")
    raise SystemExit(bool(failed))
