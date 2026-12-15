#!/usr/bin/env python3
"""alpoge_index.py - text-level index of the numbered identifiers (w123456 / v123456) in the
Alpoge-Anonymous-Claude Lean sources published by MIT. Read-only: it never compiles or runs anything.

usage:  python3 -I alpoge_index.py OUTDIR ROOT [ROOT ...]
  ROOT  a directory that contains Arithmetic/project-*/src (one per unpacked tarball; projects that span
        several tarballs are merged by project name).
writes OUTDIR/summary.txt, atoms_top.tsv, rosetta.tsv, imports.tsv

Files with identical bytes are counted once (the projects share most of their library).
"""
import bisect, collections, hashlib, os, re, sys, time

ATOM = re.compile(r'\b[wv]\d{6}\b')
KW = r'(?:def|lemma|theorem|structure|class|instance|abbrev|inductive|opaque|axiom|namespace)'
DECL = re.compile(r'^[ \t]*(?:@\[[^\]\n]*\][ \t]*)*(?:(?:private|protected|noncomputable|unsafe|partial|nonrec|public|scoped|local)[ \t]+)*('
                  + KW + r')[ \t]+([^\s:({\[]+)', re.M)
FIELD = re.compile(r'^[ \t]+([wv]\d{6})[ \t]*(?:[:({\[]|$)', re.M)
CTOR = re.compile(r'^[ \t]*\|[ \t]*([wv]\d{6})\b', re.M)
IMPORT = re.compile(r'^(?:public[ \t]+)?import[ \t]+([\w.]+)', re.M)
ROS = re.compile(r'@([\w.]+)[ \t\n]*=[ \t\n]*@_root_\.([\w.]+)')
PRIO = {'namespace': 1, 'ns-part': 0, 'field': 2, 'ctor': 2}   # every declaration keyword has priority 3
SEEN_ATOM = re.compile(r'^[wv]\d{6}$')


def walk_files(roots):
    out = []
    for r in roots:
        ar = os.path.join(r, 'Arithmetic')
        if not os.path.isdir(ar):
            continue
        for proj in sorted(os.listdir(ar)):
            src = os.path.join(ar, proj, 'src')
            for dp, dn, fs in os.walk(src):
                for f in fs:
                    if f.endswith('.lean'):
                        p = os.path.join(dp, f)
                        out.append((proj, os.path.relpath(p, src), p))
    out.sort()
    return out


def main():
    outdir, roots = sys.argv[1], sys.argv[2:]
    os.makedirs(outdir, exist_ok=True)
    files = walk_files(roots)
    print('files:', len(files), file=sys.stderr)
    cnt = collections.Counter()
    best = {}                       # atom -> (prio, kind, fullname, proj, rel, line, text)
    seen_hash = {}                  # sha1 -> index into members
    members = []                    # per unique content: [(proj, rel), ...]
    imports = []                    # per unique content: list of imported modules
    sizes = []                      # per unique content: (lines, chars)
    kinds = collections.Counter(); numbered_decl = 0; all_decl = 0
    ndecl = collections.Counter()   # atom -> number of declarations that end in it
    ros_rows = []
    t0 = time.time()
    for n, (proj, rel, p) in enumerate(files):
        b = open(p, 'rb').read()
        h = hashlib.sha1(b).digest()
        if h in seen_hash:
            members[seen_hash[h]].append((proj, rel))
            continue
        seen_hash[h] = len(members); members.append([(proj, rel)])
        t = b.decode('utf-8', 'replace')
        imports.append(IMPORT.findall(t)); sizes.append((t.count('\n'), len(t)))
        cnt.update(ATOM.findall(t))

        def offer(atom, prio, kind, full, pos, nm=None):
            cur = best.get(atom)
            if cur is None or prio > cur[0]:
                line = t.count('\n', 0, pos) + 1
                e = t.find('\n', pos)
                best[atom] = (prio, kind, full, proj, rel, line, t[pos:e if e != -1 else None][:170].strip().replace('\t', ' '))

        for m in DECL.finditer(t):
            kind, name = m.group(1), m.group(2)
            parts = name.split('.')
            all_decl += 1
            if kind != 'namespace':
                kinds[kind] += 1
                if SEEN_ATOM.match(parts[-1]):
                    numbered_decl += 1
                    ndecl[parts[-1]] += 1
            for k, c in enumerate(parts):
                if SEEN_ATOM.match(c):
                    last = k == len(parts) - 1
                    if kind == 'namespace':
                        offer(c, 1, 'namespace', name, m.start())
                    elif last:
                        offer(c, 3, kind, name, m.start())
                    else:
                        offer(c, 0, 'ns-part', name, m.start())
        for m in FIELD.finditer(t):
            offer(m.group(1), 2, 'field', m.group(1), m.start())
        for m in CTOR.finditer(t):
            offer(m.group(1), 2, 'ctor', m.group(1), m.start())
        if rel.startswith('Statements') and 'Proved' in os.path.basename(rel):
            for a, bb in ROS.findall(t):
                ros_rows.append((proj, os.path.basename(rel), a, bb))
        if n % 10000 == 0:
            print(n, 'of', len(files), '%.0fs' % (time.time() - t0), file=sys.stderr)

    # ---- outputs
    tot = sum(cnt.values())
    ranked = cnt.most_common()
    with open(os.path.join(outdir, 'atoms_top.tsv'), 'w', encoding='utf-8') as f:
        f.write('rank\tatom\tcount\tndecl\tkind\tfullname\tproject\tmodule\tline\ttext\n')
        for i, (a, c) in enumerate(ranked[:30000]):
            e = best.get(a)
            if e:
                f.write('%d\t%s\t%d\t%d\t%s\t%s\t%s\t%s\t%d\t%s\n' % (i + 1, a, c, ndecl[a], e[1], e[2], e[3], e[4], e[5], e[6]))
            else:
                f.write('%d\t%s\t%d\t%d\t-\t-\t-\t-\t0\t\n' % (i + 1, a, c, ndecl[a]))
    with open(os.path.join(outdir, 'rosetta.tsv'), 'w', encoding='utf-8') as f:
        f.write('project\tfile\treadable\tnumbered\n')
        for r in sorted(set(ros_rows)):
            f.write('\t'.join(r) + '\n')
    with open(os.path.join(outdir, 'imports.tsv'), 'w', encoding='utf-8') as f:
        f.write('project\tmodule\tlines\timports\n')
        for i, mem in enumerate(members):
            for proj, rel in mem:
                f.write('%s\t%s\t%d\t%s\n' % (proj, rel[:-5].replace('/', '.'), sizes[i][0], ' '.join(imports[i])))
    pref = {}
    for K in (10, 100, 1000, 10000, 100000):
        pref[K] = sum(c for _, c in ranked[:K]) / tot
    half = next((i + 1 for i, s in enumerate(itertools_acc([c for _, c in ranked])) if s >= tot / 2), None)
    p80 = next((i + 1 for i, s in enumerate(itertools_acc([c for _, c in ranked])) if s >= tot * .8), None)
    with open(os.path.join(outdir, 'summary.txt'), 'w', encoding='utf-8') as f:
        w = lambda *a: print(*a, file=f)
        w('files read:', len(files), '| unique contents:', len(members), '| lines (unique):', sum(s[0] for s in sizes), '| chars (unique):', sum(s[1] for s in sizes))
        w('distinct atoms:', len(cnt), '| w:', sum(1 for a in cnt if a[0] == 'w'), '| v:', sum(1 for a in cnt if a[0] == 'v'), '| occurrences:', tot)
        w('declarations (not namespace):', sum(kinds.values()), '| with a numbered last component:', numbered_decl, '(%.1f%%)' % (100 * numbered_decl / max(1, sum(kinds.values()))))
        w('declaration kinds:', dict(kinds))
        w('share of all occurrences covered by the top K atoms:', {k: '%.1f%%' % (100 * v) for k, v in pref.items()})
        w('atoms needed for 50%% / 80%% of occurrences: %s / %s' % (half, p80))
        w('rosetta pairs:', len(set(ros_rows)))
    print(open(os.path.join(outdir, 'summary.txt')).read())


def itertools_acc(xs):
    s = 0
    for x in xs:
        s += x
        yield s


if __name__ == '__main__':
    main()
