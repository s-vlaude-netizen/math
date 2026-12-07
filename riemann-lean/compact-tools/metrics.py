#!/usr/bin/env python3
"""metrics.py [SRC_DIR]  size of a Lean source tree: lines, non-blank lines, characters, non-whitespace characters (comments should be stripped already)."""
import os, sys
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get('LSERNAU', os.path.expanduser('~/lsernau')), 'grh-lean/grh-compacter/src')
L = N = C = W = F = 0
for root, _, fs in os.walk(src):
    for f in fs:
        if f.endswith('.lean'):
            s = open(os.path.join(root, f), encoding='utf-8').read()
            F += 1; L += s.count('\n'); N += sum(1 for l in s.split('\n') if l.strip()); C += len(s); W += len(''.join(s.split()))
print(f"files={F} lines={L} nonblank={N} chars={C} nonws_chars={W}  pages(50 lines)={L/50:.0f} pages(3000 chars)={C/3000:.0f}")
