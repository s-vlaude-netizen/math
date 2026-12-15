#!/usr/bin/env python3
"""alpoge_mirrorcheck.py - compare a git tree listing (git ls-tree -r HEAD) with unpacked tarballs, file by file.
usage: python3 -I alpoge_mirrorcheck.py TREE.txt ROOT [ROOT ...]      (ROOT contains Arithmetic/...)
Git blob ids are computed locally (sha1 of 'blob <len>\\0' + bytes), so nothing is fetched and nothing is executed."""
import hashlib, os, sys
tree = {}
for ln in open(sys.argv[1], encoding='utf-8', errors='replace'):
    meta, _, path = ln.rstrip('\n').partition('\t')
    parts = meta.split()
    if len(parts) == 3 and parts[1] == 'blob':
        tree[path] = parts[2]
local, conflict = {}, []
for root in sys.argv[2:]:
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root)
            raw = open(p, 'rb').read()
            sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
            if rel in local and local[rel] != sha:
                conflict.append(rel)
            local[rel] = sha
same = sum(1 for k, v in local.items() if tree.get(k) == v)
diff = sorted(k for k, v in local.items() if k in tree and tree[k] != v)
only_local = sorted(k for k in local if k not in tree)
only_tree = sorted(k for k in tree if k not in local)
print('tree entries %d; local files %d (distinct paths)' % (len(tree), len(local)))
print('identical %d; same path, different content %d; only in tarballs %d; only in repo %d; path clashes between archives %d'
      % (same, len(diff), len(only_local), len(only_tree), len(conflict)))
for title, lst in (('different', diff), ('only in tarballs', only_local), ('only in repo', only_tree), ('clash', conflict)):
    for k in lst[:6]:
        print('  %s: %s' % (title, k))
