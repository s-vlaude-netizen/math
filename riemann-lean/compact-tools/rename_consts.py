#!/usr/bin/env python3
"""rename_consts.py SRC BUILD MAP OUT [--dry]

Renames declared constants of a Lean tree, exactly, using the reference files (`.ilean`) that `lake build` wrote for that same tree.
  SRC    the source tree (the one BUILD was built from; only `*.lean` files are looked at)
  BUILD  the build output folder with the .ilean files (`<project>/.lake/build/lib/lean`)
  MAP    tab-separated lines `old full name<TAB>new full name`; the two names have the same number of components (a component-wise rename)
  OUT    the new source tree (a copy of SRC with the edits); not written with --dry
How: an .ilean lists, for every constant a module mentions, the exact range of each use and of its declaration in that module's source.  The text of such a range is the
name as it was written: the whole dotted name, a tail of it (namespaces opened or entered), or only the field part (`h.foo`).  It is re-spelled by renaming the components that the
written tail covers.  Names written inside `namespace X`, `end X` and `open X` commands are not references; they are renamed by following the namespace stack of each file.
Checks: every edited range must show the old text (else the range is reported and nothing is guessed); the edited file must have the same tokens as before except for renamed
identifiers; the new names must be unique and not clash with any name the project mentions.  Prints the counts and the reasons for every range that was left alone."""
import collections, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts


def u16_to_index(line, col):
    b = line.encode('utf-16-le')
    return len(b[:2 * col].decode('utf-16-le', errors='ignore'))


def load_ileans(build, srcroot):
    out = {}
    for dp, dn, fn in os.walk(build):
        for f in fn:
            if f.endswith('.ilean'):
                d = json.load(open(os.path.join(dp, f), encoding='utf-8'))
                mod = d['module']
                p = os.path.join(srcroot, *mod.split('.')) + '.lean'
                if os.path.isfile(p):
                    out[mod] = (d, p)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    if len(args) != 4:
        sys.exit(__doc__)
    src, build, mapf, out = [os.path.expanduser(a) for a in args]
    ren = {}
    for ln in open(mapf, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln or ln.startswith('#'):
            continue
        old, new = ln.split('\t')[:2]
        if len(old.split('.')) != len(new.split('.')):
            sys.exit('component counts differ: %s -> %s' % (old, new))
        if old != new:
            ren[old] = new
    il = load_ileans(build, src)
    # names the project mentions (any module), and namespaces
    known, nsall = set(), set()
    for mod, (d, p) in il.items():
        for k in d['references']:
            c = json.loads(k)
            if 'c' in c:
                n = c['c']['n']
                known.add(n)
                cs = n.split('.')
                for i in range(1, len(cs)):
                    nsall.add(tuple(cs[:i]))
    newnames = list(ren.values())
    dup = [n for n, c in collections.Counter(newnames).items() if c > 1]
    clash = [n for n in newnames if n in known and n not in ren]
    if dup or clash:
        sys.exit('new names not unique: %s; clash with existing names: %s' % (dup[:5], clash[:5]))
    nsmap = {}
    for old, new in ren.items():
        oc, nc = old.split('.'), new.split('.')
        for i in range(len(oc)):
            if oc[i] != nc[i]:
                a, b = tuple(oc[:i + 1]), tuple(nc[:i + 1])
                if nsmap.setdefault(a, b) != b:
                    sys.exit('namespace %s renamed two ways: %s and %s' % ('.'.join(a), nsmap[a], b))
    edits = collections.defaultdict(list)       # path -> [(line, col0, col1, old, new)]
    report = collections.Counter()
    examples = collections.defaultdict(list)
    for mod, (d, p) in il.items():
        text = open(p, encoding='utf-8').read()
        lines = text.split('\n')
        for k, v in d['references'].items():
            c = json.loads(k)
            if 'c' not in c or c['c']['n'] not in ren:
                continue
            n = c['c']['n']
            oc, nc = n.split('.'), ren[n].split('.')
            ranges = []
            if v.get('definition'):
                ranges.append(v['definition'])
            ranges.extend(v.get('usages', []))
            for r in ranges:
                l0, c0, l1, c1 = r[:4]
                if l0 != l1:
                    report['multi-line range'] += 1
                    continue
                ln = lines[l0]
                i0, i1 = u16_to_index(ln, c0), u16_to_index(ln, c1)
                t = ln[i0:i1]
                lead = ''
                tt = t
                if tt.startswith('_root_.'):          # `lemma _root_.foo` declares the root name foo from inside a namespace
                    lead, tt = '_root_.', tt[len('_root_.'):]
                elif tt.startswith('.'):
                    lead, tt = '.', tt[1:]
                parts = tt.split('.')
                kk = len(parts)
                if kk > len(oc) or parts != oc[-kk:]:
                    report['text is not a tail of the name'] += 1
                    if len(examples['tail']) < 4:
                        examples['tail'].append('%s:%d %r for %s' % (mod, l0 + 1, t, n))
                    continue
                newt = lead + '.'.join(nc[-kk:])
                if newt != t:
                    edits[p].append((l0, i0, i1, t, newt))
                    report['range renamed'] += 1
    # namespace commands
    nsedits = 0
    for mod, (d, p) in il.items():
        text = open(p, encoding='utf-8').read()
        masked = ts_mask(text)
        lines = masked.split('\n')
        stack = []      # [(component tuple old full, rewritten text)]
        cur = ()
        for i, ln in enumerate(lines):
            m = re.match(r'^(\s*)(namespace|end|section|open|export)\b(.*)$', ln)
            if not m:
                continue
            kw, rest = m.group(2), m.group(3)
            if kw == 'section':
                stack.append((cur, None, 'section'))
                continue
            if kw == 'namespace':
                nm = rest.strip().split()[0] if rest.strip() else ''
                if not nm:
                    continue
                comps = tuple(nm.split('.'))
                full = cur + comps
                new = nsmap.get(full)
                newtext = nm
                if new is not None:
                    newtext = '.'.join(new[len(cur):])
                    if newtext != nm:
                        j = ln.index(nm, m.start(3))
                        edits[p].append((i, j, j + len(nm), nm, newtext))
                        nsedits += 1
                stack.append((cur, newtext, 'namespace'))
                cur = full
                continue
            if kw == 'end':
                nm = rest.strip().split()[0] if rest.strip() else ''
                if stack:
                    prev, newtext, kind = stack.pop()
                    if kind == 'namespace' and nm and newtext is not None and newtext != nm:
                        j = ln.index(nm, m.start(3))
                        edits[p].append((i, j, j + len(nm), nm, newtext))
                        nsedits += 1
                    cur = prev
                continue
            # open / export: namespaces up to `in`, `hiding`, `renaming`, `(` or the end of the line
            body = re.split(r'\s(?:in|hiding|renaming)\b|\(|--', rest)[0]
            pos = m.start(3)
            for tok in re.finditer(r'[^\s]+', body):
                nm = tok.group(0)
                if nm in ('scoped',):
                    continue
                comps = tuple(nm.split('.'))
                for cut in range(len(cur), -1, -1):
                    cand = cur[:cut] + comps
                    if cand in nsall or cand in nsmap:
                        new = nsmap.get(cand)
                        if new is not None:
                            newtext = '.'.join(new[cut:])
                            if newtext != nm:
                                j = pos + tok.start()
                                edits[p].append((i, j, j + len(nm), nm, newtext))
                                nsedits += 1
                        break
    if dry:
        print('dry run: %d constants to rename, %d range edits in %d files, %d namespace edits' % (len(ren), sum(len(v) for v in edits.values()) - nsedits, len(edits), nsedits))
        for k, v in report.items():
            print('  left alone: %s: %d %s' % (k, v, examples['tail'] if 'tail' in k else ''))
        return
    # write the tree
    bad = 0
    for dp, dn, fn in os.walk(src):
        for f in fn:
            sp = os.path.join(dp, f)
            q = os.path.join(out, os.path.relpath(sp, src))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            t = open(sp, encoding='utf-8').read() if f.endswith('.lean') else None
            if t is None:
                open(q, 'wb').write(open(sp, 'rb').read())
                continue
            ls = t.split('\n')
            es = sorted(set(edits.get(sp, [])), key=lambda e: (e[0], e[1]), reverse=True)
            last = None
            for (l, a, b, old, new) in es:
                if ls[l][a:b] != old:
                    bad += 1
                    print('MISMATCH', sp, l + 1, repr(ls[l][a:b]), repr(old))
                    continue
                if last == (l, a):
                    continue
                ls[l] = ls[l][:a] + new + ls[l][b:]
                last = (l, a)
            nt = '\n'.join(ls)
            if es and not tokens_ok(t, nt, ren):
                bad += 1
                print('TOKEN CHECK FAILED', sp)
            open(q, 'w', encoding='utf-8').write(nt)
    print('renamed %d constants; %d range edits and %d namespace edits in %d files; left alone: %s; problems: %d'
          % (len(ren), sum(len(v) for v in edits.values()) - nsedits, nsedits, len(edits), dict(report), bad))
    sys.exit(1 if bad else 0)


def ts_mask(text):
    return re.sub(r'/-.*?-/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)


def tokens_ok(old, new, ren):
    a = ts.tokens(ts.strip_comments(old))
    b = ts.tokens(ts.strip_comments(new))
    if len(a) != len(b):
        return False
    return all(x[0] == y[0] for x, y in zip(a, b))


if __name__ == '__main__':
    main()
