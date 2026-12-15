#!/usr/bin/env python3
"""alpoge_dossier.py - print, for chosen numbered atoms (w123456 / v123456), what the sources say about them:
occurrence count, number of declarations ending in the atom, the declaration header and the first body lines of
a few sites. Known names (from a names file) are substituted so that later atoms read better. Read-only.

usage:  python3 -I alpoge_dossier.py [--names NAMES.tsv] [--sample N] [--maxlen N] [--closure PROJECT MODULE] ROOT [ROOT ...] -- ATOM [ATOM ...]
  --closure PROJECT MODULE   only look at modules in the import closure of MODULE (e.g. project-02 P.M22562): the same
                             number is reused for unrelated things, and the closure is what a use site can actually see
  ROOT   directory that contains Arithmetic/project-*/src (one per unpacked tarball)
  NAMES  tab-separated file, first column atom (or dotted atoms), second column proposed name (lines starting with # ignored)
"""
import os, re, sys

ATOM = re.compile(r'\b[wv]\d{6}\b')
KW = r'(?:def|lemma|theorem|structure|class|instance|abbrev|inductive|opaque|axiom)'
DECL = re.compile(r'^[ \t]*(?:@\[[^\]\n]*\][ \t]*)*(?:(?:private|protected|noncomputable|unsafe|partial|nonrec|public|scoped|local)[ \t]+)*('
                  + KW + r')[ \t]+([^\s:({\[]+)', re.M)
NS = re.compile(r'^[ \t]*namespace[ \t]+([^\s]+)', re.M)


def load_names(path):
    names = {}
    if path:
        for ln in open(path, encoding='utf-8'):
            if ln.startswith('#') or not ln.strip():
                continue
            c = ln.rstrip('\n').split('\t')
            if len(c) >= 2 and c[1]:
                names[c[0]] = c[1]
    return names


def subst(text, names):
    # longest dotted keys first so that "w1.w2" beats "w2"
    return ATOM.sub(lambda m: names.get(m.group(0), m.group(0)), text)


def header(lines, i, maxlen):
    out = []
    for k in range(i, min(i + 14, len(lines))):
        out.append(lines[k].strip())
        if ':=' in lines[k] or lines[k].rstrip().endswith('where') or lines[k].strip() == '':
            break
    h = re.sub(r'\s+', ' ', ' '.join(out))
    body = []
    j = k + 1
    while j < len(lines) and len(body) < 2:
        if lines[j].strip():
            body.append(lines[j].strip())
        j += 1
    return h[:maxlen], re.sub(r'\s+', ' ', ' | '.join(body))[:maxlen // 2]


def main():
    a = sys.argv[1:]
    names_path = None; sample = 3; maxlen = 420; closure = None
    while a and a[0].startswith('--') and a[0] != '--':
        if a[0] == '--names': names_path = a[1]; a = a[2:]
        elif a[0] == '--sample': sample = int(a[1]); a = a[2:]
        elif a[0] == '--maxlen': maxlen = int(a[1]); a = a[2:]
        elif a[0] == '--closure': closure = (a[1], a[2]); a = a[3:]
        else: raise SystemExit('unknown option ' + a[0])
    i = a.index('--')
    roots, atoms = a[:i], a[i + 1:]
    names = load_names(names_path)
    want = set(atoms)
    cnt = {x: 0 for x in atoms}; nd = {x: 0 for x in atoms}; sites = {x: [] for x in atoms}; nsites = {x: [] for x in atoms}
    seen_files = set()
    allowed = None
    if closure:
        mod2path = {}
        for r in roots:
            src = os.path.join(r, 'Arithmetic', closure[0], 'src')
            for dp, dn, fs in os.walk(src):
                for f in fs:
                    if f.endswith('.lean'):
                        pth = os.path.join(dp, f)
                        mod2path[os.path.relpath(pth, src)[:-5].replace('/', '.')] = pth
        allowed = set(); todo = [closure[1]]
        while todo:
            m = todo.pop()
            if m in allowed or m not in mod2path:
                continue
            allowed.add(m)
            todo += re.findall(r'^(?:public[ \t]+)?import[ \t]+([\w.]+)', open(mod2path[m], encoding='utf-8', errors='replace').read(), re.M)
        allowed = {mod2path[m] for m in allowed}
        print('# import closure of %s %s: %d modules' % (closure + (len(allowed),)))
    for r in roots:
        ar = os.path.join(r, 'Arithmetic')
        for proj in sorted(os.listdir(ar)):
            src = os.path.join(ar, proj, 'src')
            for dp, dn, fs in os.walk(src):
                for f in sorted(fs):
                    if not f.endswith('.lean'):
                        continue
                    p = os.path.join(dp, f)
                    if allowed is not None and p not in allowed:
                        continue
                    b = open(p, 'rb').read()
                    key = hash(b)
                    if key in seen_files:
                        continue
                    seen_files.add(key)
                    t = b.decode('utf-8', 'replace')
                    found = want.intersection(ATOM.findall(t))
                    if not found:
                        continue
                    for x in found:
                        cnt[x] += len(re.findall(r'\b' + x + r'\b', t))
                    lines = None
                    for m in DECL.finditer(t):
                        last = m.group(2).split('.')[-1]
                        if last in found:
                            nd[last] += 1
                            if len(sites[last]) < sample:
                                if lines is None: lines = t.split('\n')
                                ln = t.count('\n', 0, m.start())
                                sites[last].append((os.path.relpath(p, src), ln + 1, m.group(1), m.group(2)) + header(lines, ln, maxlen))
                    for m in NS.finditer(t):
                        if any(c in found for c in m.group(1).split('.')) and len(nsites[[c for c in m.group(1).split('.') if c in found][0]]) < 2:
                            nsites[[c for c in m.group(1).split('.') if c in found][0]].append((os.path.relpath(p, src), t.count('\n', 0, m.start()) + 1, m.group(1)))
    for x in atoms:
        print('### %s  occurrences %d  declarations ending in it %d%s' % (x, cnt[x], nd[x], '  [named: %s]' % names[x] if x in names else ''))
        for rel, ln, kind, full, h, body in sites[x]:
            print('  %s:%d  %s' % (rel, ln, subst(h, names)))
            if kind in ('def', 'abbrev', 'structure', 'class', 'inductive', 'instance') and body:
                print('      body: ' + subst(body, names))
        for rel, ln, full in nsites[x]:
            print('  ns %s:%d  namespace %s' % (rel, ln, subst(full, names)))


if __name__ == '__main__':
    main()
