"""Scan of prescribed automorphisms for the Erdős 609 instance k = 4, N = 17: for every cycle type of a permutation sigma of the 17 vertices with order (lcm) >= minlcm
and each of the 5 conjugacy classes of colour permutations pi, run oddcycle_sym.py (colour(sigma u, sigma v) = pi(colour(u, v))).
usage: SCRATCH=<dir for colourings> PYBIN=<python with python-sat> python sym_scan.py L minlcm timeout_seconds   (run in this directory)
"""
import subprocess, sys, math, itertools
from functools import reduce
import os
SP = os.environ.get("SCRATCH", "/tmp")
PY = os.environ.get("PYBIN", "python3")
def partitions(n, m=None):
    if m is None: m = n
    if n == 0: yield []; return
    for i in range(min(n, m), 0, -1):
        for p in partitions(n - i, i): yield [i] + p
L = int(sys.argv[1]); minlcm = int(sys.argv[2]); tmo = int(sys.argv[3])
perms = ["", "1,0,2,3", "1,0,3,2", "1,2,0,3", "1,2,3,0"]
parts = [p for p in partitions(17) if reduce(lambda a, b: a * b // math.gcd(a, b), p) >= minlcm]
parts.sort(key=lambda p: -reduce(lambda a, b: a * b // math.gcd(a, b), p))
print(len(parts), "cycle types", flush=True)
for p in parts:
    cyc = ",".join(map(str, p))
    for pm in perms:
        cmd = [PY, "oddcycle_sym.py", "--cycles", cyc, "--L", str(L), "--out", f"{SP}/sym_{cyc.replace(',', '_')}_{pm.replace(',', '')}_L{L}.txt"]
        if pm: cmd += ["--perm", pm]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=tmo)
            line = [l for l in r.stdout.splitlines() if "SAT" in l]
            print(line[0] if line else ("ERR " + r.stderr[-200:]), flush=True)
        except subprocess.TimeoutExpired:
            print(f"cycles {cyc} perm {pm or None}: TIMEOUT {tmo} s", flush=True)
