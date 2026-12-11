#!/usr/bin/env python3
"""apply_fixups.py TREE FIXUPS.tsv

Hand-made repairs after the automatic renaming. Each line of FIXUPS is `file<TAB>old text<TAB>new text` (the file relative to TREE; lines starting with # are comments).
The old text must occur exactly once in the file, otherwise the script stops, so that a repair never lands in the wrong place or goes stale unnoticed."""
import os, sys

tree, fixups = sys.argv[1:3]
done = 0
for ln in open(fixups, encoding='utf-8'):
    ln = ln.rstrip('\n')
    if not ln.strip() or ln.startswith('#'):
        continue
    f, old, new = ln.split('\t')
    p = os.path.join(tree, f)
    s = open(p, encoding='utf-8').read()
    if s.count(old) != 1:
        sys.exit('fixup failed: %r occurs %d times in %s' % (old, s.count(old), f))
    open(p, 'w', encoding='utf-8').write(s.replace(old, new))
    done += 1
print('fixups applied: %d' % done)
