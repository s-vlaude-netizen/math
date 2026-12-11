#!/usr/bin/env python3
"""Scan greedy sets avoiding a x + b y = c z for k-automatic structure (finite k-kernel in some base)."""
import subprocess, sys, math
BIN = '/tmp/claude-0/s/631182517182/scratchpad/greedy'
N = 1 << 18
L = 32

def run(a, b, c, start, mode):
    out = subprocess.run([BIN, str(a), str(b), str(c), str(N), str(start), str(mode)], capture_output=True, text=True, timeout=120).stdout.strip()
    return out

def kernel_counts(s, B):
    """number of distinct subsequences (1_G(B^e n + r))_{n<L} over all e<=E, r<B^e, for each e: cumulative distinct count"""
    seen = set(); counts = []
    e = 0
    while B ** e * L + B ** e <= len(s):
        Be = B ** e
        for r in range(Be):
            seen.add(s[r:r + Be * L:Be])
        counts.append(len(seen))
        e += 1
    return counts

if __name__ == '__main__':
    amax = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    rows = []
    for a in range(1, amax + 1):
        for b in range(a, amax + 1):
            for c in range(1, amax + 2):
                for start in (0, 1):
                    for mode in (0, 1):
                        s = run(a, b, c, start, mode)
                        size = s.count('1')
                        if size < 8: continue
                        best = None
                        for B in range(2, 8):
                            kc = kernel_counts(s, B)
                            if len(kc) < 4: continue
                            # stabilised: last three cumulative counts equal and small
                            if kc[-1] == kc[-2] == kc[-3] and kc[-1] <= 200:
                                if best is None or kc[-1] < best[1]: best = (B, kc[-1], kc[-6:])
                        rows.append((a, b, c, start, mode, size, best))
                        if best:
                            print(f"AUTOMATIC? a,b,c={a},{b},{c} start={start} mode={mode} |G|={size} base {best[0]} kernel size {best[1]} {best[2]}", flush=True)
    print("scanned", len(rows), "cases")
