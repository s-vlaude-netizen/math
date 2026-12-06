#!/usr/bin/env python3
# Count distinct fractions Q/m^2 among the (m,Q) records written by nvar_check (numpy; independent of nvar.c's hashing).
# Usage: python3 -I nvar_check.py out.bin
import sys, numpy as np
a = np.fromfile(sys.argv[1], dtype=np.uint64)
m = (a & np.uint64(255)).astype(np.int64); Q = (a >> np.uint64(8)).astype(np.int64)
den = m * m
g = np.gcd(Q, den)
num = Q // g; d = den // g
key = (num.astype(np.uint64) << np.uint64(24)) | d.astype(np.uint64)
assert int(d.max()) < (1 << 24)
print(len(a), "pairs ->", len(np.unique(key)), "distinct variances")
