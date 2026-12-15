#!/usr/bin/env python3
"""alpoge_clones.py - exact duplicate declaration blocks INSIDE each Alpoge project (different modules of one project,
or the same text twice), the redundancy a project-level compaction could remove. Text level only; read-only.
Whether a copy can really be replaced by an import depends on its local context (namespace, variable, open): that
needs a compile, so these are upper bounds.
usage: python3 -I alpoge_clones.py OUT_DIR ROOT [ROOT ...]      (ROOT contains Arithmetic/project-*/src)
writes OUT_DIR/clones_summary.txt and OUT_DIR/clones_groups.tsv"""
import collections, hashlib, os, re, sys

out_dir, roots = sys.argv[1], sys.argv[2:]
os.makedirs(out_dir, exist_ok=True)
DECL = re.compile(r"(?:@\[[^\]\n]*\]\s*)?(?:(?:private|protected|noncomputable|partial|unsafe|nonrec)\s+)*"
                  r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|example)\b")
MIN = 150
cache = {}; projects = collections.defaultdict(dict)

def blocks(text):
    out = []; cur = None; allb = []
    for ln in text.split('\n'):
        if ln and ln[0] not in ' \t':
            if cur: allb.append(cur)
            cur = [ln]
        elif cur is not None:
            cur.append(ln)
    if cur: allb.append(cur)
    for b in allb:
        if DECL.match(b[0]):
            t = '\n'.join(b).rstrip()
            if len(t) >= MIN:
                out.append((hashlib.blake2b(t.encode('utf-8', 'replace'), digest_size=12).digest(), len(t), b[0][:100], b[0].startswith('private')))
    return out

for root in roots:
    base = os.path.join(root, 'Arithmetic')
    if not os.path.isdir(base): continue
    for proj in sorted(os.listdir(base)):
        src = os.path.join(base, proj, 'src')
        for dp, dn, fn in os.walk(src):
            dn[:] = [d for d in dn if d != '.lake']
            for f in fn:
                if not f.endswith('.lean'): continue
                p = os.path.join(dp, f); rel = os.path.relpath(p, src)
                if rel in projects[proj]: continue
                raw = open(p, 'rb').read(); sh = hashlib.sha1(raw).digest()
                if sh not in cache:
                    cache[sh] = (len(raw), blocks(raw.decode('utf-8', 'replace')))
                projects[proj][rel] = sh
L = []
def P(s=''):
    L.append(s); print(s)
T = collections.Counter(); groups = []
P('%-20s %11s | %10s %6s | %10s %10s | %10s %5s' % ('project', 'chars', 'dup blocks', '%', 'private', 'public', 'dup modules', '%'))
for proj in sorted(projects):
    files = projects[proj]
    chars = sum(cache[sh][0] for sh in files.values())
    cnt = collections.Counter(); info = {}; where = collections.defaultdict(list)
    for rel, sh in files.items():
        for k, n, first, priv in cache[sh][1]:
            cnt[k] += 1; info[k] = (n, first, priv)
            if len(where[k]) < 4: where[k].append(rel)
    dup = [(k, c) for k, c in cnt.items() if c > 1]
    rem = sum((c - 1) * info[k][0] for k, c in dup)
    rem_priv = sum((c - 1) * info[k][0] for k, c in dup if info[k][2])
    byhash = collections.defaultdict(list)
    for rel, sh in files.items(): byhash[sh].append(rel)
    dm = sum((len(v) - 1) * cache[sh][0] for sh, v in byhash.items() if len(v) > 1)
    P('%-20s %11d | %10d %5.1f%% | %10d %10d | %10d %4.1f%%' % (proj, chars, rem, 100 * rem / chars, rem_priv, rem - rem_priv, dm, 100 * dm / chars))
    T['chars'] += chars; T['rem'] += rem; T['priv'] += rem_priv; T['dm'] += dm
    for k, c in dup:
        groups.append(((c - 1) * info[k][0], proj, c, info[k][0], info[k][2], info[k][1], ' | '.join(where[k])))
P('\nas published (sum over projects): %d chars; duplicate blocks removable %d (%.1f %%), of which private %d; whole duplicate modules %d (%.1f %%)' % (
    T['chars'], T['rem'], 100 * T['rem'] / T['chars'], T['priv'], T['dm'], 100 * T['dm'] / T['chars']))
groups.sort(reverse=True)
with open(os.path.join(out_dir, 'clones_groups.tsv'), 'w', encoding='utf-8') as fh:
    fh.write('saving\tproject\tcopies\tchars\tprivate\tfirst line\tmodules\n')
    for g in groups[:400]:
        fh.write('\t'.join(str(x).replace('\t', ' ') for x in g) + '\n')
P('top groups (saving, project, copies, chars, private, first line):')
for g in groups[:8]:
    P('  %d  %s  x%d  %d  %s  %s  [%s]' % (g[0], g[1], g[2], g[3], 'private' if g[4] else 'public', g[5][:60], g[6][:90]))
sz = collections.Counter()
for g in groups:
    sz['<500' if g[3] < 500 else '<2000' if g[3] < 2000 else '<10000' if g[3] < 10000 else '>=10000'] += g[0]
P('saving by block size: ' + ', '.join('%s: %d' % kv for kv in sorted(sz.items())))
open(os.path.join(out_dir, 'clones_summary.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
