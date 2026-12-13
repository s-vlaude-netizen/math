#!/usr/bin/env python3
"""outline.py CONES.tsv PROJECT_SRC OUT.md [--depth N] [--min LINES]

A top-down outline of the proof, from the dependency graph between declarations (the `N` and `E` records that `cones.sh` / `Cones.lean` write).

Declaration d *dominates* declaration e when every path from the five theorems of `Main` to e passes through d. The declarations that d dominates
are the ones that exist only to support d, so they are the "tower" under d: read d and you have read its whole tower; a shorter proof of d (or of
one statement inside the tower) saves the tower's lines, nothing else does. The declarations that nothing but the root dominates are the shared base.
The edges are the references that the final kernel terms contain, so what a simp lemma or a coercion needs while elaborating is not in the graph.

`python3 outline.py --selftest` checks the dominator code on a small graph.
"""
import collections, os, re, sys


def dominators(n, succ, roots):
    """Cooper, Harvey, Kennedy. Nodes 0..n-1, virtual root n. Returns idom (the root's idom is itself) and the reverse post order."""
    R = n
    succ = {i: list(succ.get(i, ())) for i in range(n)}
    succ[R] = list(roots)
    order, seen, stack = [], set([R]), [(R, iter(succ[R]))]
    while stack:
        v, it = stack[-1]
        for w in it:
            if w not in seen:
                seen.add(w)
                stack.append((w, iter(succ[w])))
                break
        else:
            order.append(v)
            stack.pop()
    rpo = order[::-1]
    num = {v: i for i, v in enumerate(rpo)}
    pred = collections.defaultdict(list)
    for v in rpo:
        for w in succ[v]:
            pred[w].append(v)
    idom = {R: R}
    changed = True
    while changed:
        changed = False
        for v in rpo[1:]:
            new = None
            for p in pred[v]:
                if p in idom:
                    new = p if new is None else intersect(p, new, idom, num)
            if new is not None and idom.get(v) != new:
                idom[v] = new
                changed = True
    return idom, rpo


def intersect(a, b, idom, num):
    while a != b:
        while num[a] > num[b]:
            a = idom[a]
        while num[b] > num[a]:
            b = idom[b]
    return a


def selftest():
    # 0 -> 1 -> 3 ; 0 -> 2 -> 3 (diamond: 3 is dominated by the root only) ; 1 -> 4 -> 5 (tower under 1) ; 2 -> 6
    succ = {0: [1, 2], 1: [3, 4], 2: [3, 6], 4: [5]}
    idom, _ = dominators(7, succ, [0])
    assert idom[7] == 7 and idom[0] == 7
    assert idom[1] == 0 and idom[2] == 0 and idom[3] == 0
    assert idom[4] == 1 and idom[5] == 4 and idom[6] == 2
    # a cycle: 0 -> 1 -> 2 -> 1, 2 -> 3
    idom, _ = dominators(4, {0: [1], 1: [2], 2: [1, 3]}, [0])
    assert idom[1] == 0 and idom[2] == 1 and idom[3] == 2
    print('selftest ok')


def doc_of(srcdir, mod, l0):
    """first sentence of the doc comment that starts at line l0 of module mod, else the head of the declaration"""
    path = os.path.join(srcdir, *mod.split('.')) + '.lean'
    try:
        lines = open(path, encoding='utf-8').read().split('\n')
    except OSError:
        return ''
    i = l0 - 1
    if i < 0 or i >= len(lines):
        return ''
    if lines[i].lstrip().startswith('/--'):
        buf = []
        while i < len(lines):
            buf.append(lines[i])
            if '-/' in lines[i]:
                break
            i += 1
        t = ' '.join(buf)
        t = re.sub(r'^\s*/--\s*', '', t.strip())
        t = re.sub(r'\s*-/.*$', '', t)
        t = re.sub(r'\s+', ' ', t)
        m = re.match(r'(.{20,170}?[.!?])(\s|$)', t)
        return m.group(1) if m else t[:170]
    t = ' '.join(l.strip() for l in lines[i:i + 3])
    t = re.sub(r'@\[[^\]]*\]\s*', '', t)
    t = re.sub(r':=.*$', '', t)
    return re.sub(r'\s+', ' ', t)[:130]


def main(argv):
    if '--selftest' in argv:
        return selftest()
    args = [a for a in argv if not a.startswith('--')]
    depth, minl = 4, 300
    for k, a in enumerate(argv):
        if a == '--depth': depth = int(argv[k + 1]); args.remove(argv[k + 1])
        if a == '--min': minl = int(argv[k + 1]); args.remove(argv[k + 1])
    tsv, src, out = args[0], args[1], args[2]
    names, mods, own, l0s, masks, succ = [], [], [], [], [], {}
    for line in open(tsv, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if f[0] == 'N':
            assert int(f[1]) == len(names)
            names.append(f[2]); mods.append(f[3]); own.append(int(f[4])); l0s.append(int(f[5])); masks.append(int(f[6]))
        elif f[0] == 'E':
            succ[int(f[1])] = [int(x) for x in f[2:]]
    n = len(names)
    roots = [i for i in range(n) if mods[i] == 'Main']
    idom, rpo = dominators(n, succ, roots)
    reach = [v for v in rpo if v != n]
    unreached = n - len(reach)
    kids = collections.defaultdict(list)
    for v in reach:
        kids[idom[v]].append(v)
    dom = {}
    cnt = {}
    for v in reversed(rpo):          # children before parents in reverse of the reverse post order is not guaranteed in cyclic graphs, so sum over the tree
        pass
    # tree sums by an explicit post order over the dominator tree
    post, stack = [], [(n, iter(kids[n]))]
    while stack:
        v, it = stack[-1]
        for w in it:
            stack.append((w, iter(kids[w])))
            break
        else:
            post.append(v); stack.pop()
    for v in post:
        if v == n:
            continue
        dom[v] = own[v] + sum(dom[c] for c in kids[v])
        cnt[v] = 1 + sum(cnt[c] for c in kids[v])
    total = sum(own[v] for v in reach)
    fold = lambda m: '.'.join(m.split('.')[:2])
    fcnt = {}
    for v in post:
        if v == n:
            continue
        c = collections.Counter({fold(mods[v]): own[v]})
        for ch in kids[v]:
            c.update(fcnt[ch])
        fcnt[v] = c
    kfmt = lambda x: ('%.1fK' % (x / 1000.0)) if x >= 1000 else str(x)
    comp = lambda v, k=4: ', '.join('%s %s' % (f, kfmt(l)) for f, l in fcnt[v].most_common(k))
    base = [v for v in kids[n]]      # the five theorems
    edges = sum(len(x) for x in succ.values())
    L = []
    w = L.append
    abc = lambda m: ''.join(c for c, b in (('A', 1), ('B', 2), ('C', 4)) if m & b) or '-'
    w('# Outline of the proof from the dependency graph (declaration level)')
    w('')
    w('Generated by `compact-tools/outline.py` from `analysis/cones/cones.tsv` (`Cones.lean`), on the verified readable edition. '
      '*d dominates e* when every path from the five theorems of `Main` to e passes through d. The declarations that d dominates exist only to support d: they are its *tower*. '
      'Reading d means reading its tower, and a shorter proof of d (or of something inside the tower) saves exactly the tower\'s lines. '
      'The edges are the references that the final kernel terms contain, so what a `simp` lemma or a coercion needs only while elaborating is not in the graph. '
      'Line counts are source lines of the declarations, doc comments included; they are not the challenge\'s line score.')
    w('')
    w('%s declarations, %s edges, %s lines; %s declarations are not reached from `Main` in this graph.' % (format(len(reach), ','), format(edges, ','), format(total, ','), unreached))
    w('')
    # shared base: nodes whose immediate dominator is the root-level theorem or the virtual root
    w('## 1. How tangled the proof is')
    w('')
    # lines by depth of the node in the dominator tree
    depth_of = {n: -1}
    for v in rpo:
        if v == n: continue
        depth_of[v] = depth_of[idom[v]] + 1
    bydepth = collections.Counter(); linesd = collections.Counter()
    for v in reach:
        d = min(depth_of[v], 12)
        bydepth[d] += 1; linesd[d] += own[v]
    w('Depth in the dominator tree (0 = the five theorems of `Main`). A deep node has a long chain of declarations that all of its paths pass through; a flat tree means the declarations are shared widely.')
    w('')
    w('| depth | declarations | source lines | share of lines |')
    w('|---:|---:|---:|---:|')
    for d in sorted(bydepth):
        w('| %s | %s | %s | %.1f %% |' % (('%d+' % d if d == 12 else str(d)), format(bydepth[d], ','), format(linesd[d], ','), 100.0 * linesd[d] / total))
    # children of the roots: how much hangs directly below
    w('')
    top = sorted(((dom[v], v) for v in base), reverse=True)
    w('Directly under the root (the five theorems of `Main` and what they share): ' + '; '.join('`%s` %s lines' % (names[v], format(dom[v], ',')) for _, v in top[:6]) + ('; and %d smaller ones.' % (len(top) - 6) if len(top) > 6 else '.'))
    # biggest children of the base theorems
    direct = collections.Counter()
    for r in base:
        for c in kids[r]:
            direct[c] = dom[c]
    w('')
    # 2 outline
    w('## 2. Outline (depth %d, towers of at least %d lines)' % (depth, minl))
    w('')
    w('Each entry: the declaration, its module, its own lines, the lines of its tower (itself included) and the number of declarations in it, which of the steps A, B, C reach it, and the first sentence of its doc comment (or the head of its declaration).')
    w('')
    def entry(v):
        d = doc_of(src, mods[v], l0s[v])
        extra = ' Made of: %s.' % comp(v) if dom[v] >= 1000 else ''
        return '`%s` (%s) own %s, tower %s lines in %s declarations, %s. %s%s' % (names[v], mods[v], format(own[v], ','), format(dom[v], ','), format(cnt[v], ','), abc(masks[v]), d, extra)
    def walk(v, dpt):
        w('%s- %s' % ('  ' * dpt, entry(v)))
        if dpt + 1 >= depth:
            return
        cs = sorted((c for c in kids[v] if dom[c] >= minl), key=lambda c: -dom[c])
        small = sum(dom[c] for c in kids[v] if dom[c] < minl)
        for c in cs:
            walk(c, dpt + 1)
        if small:
            w('%s  - (smaller towers below `%s`: %s lines in %d declarations, together with `%s` itself %s lines)' % ('  ' * dpt, names[v].split('.')[-1], format(small, ','), sum(cnt[c] for c in kids[v] if dom[c] < minl), names[v].split('.')[-1], format(own[v], ',')))
    for _, v in top:
        walk(v, 0)
    w('')
    # 3 small statement, big tower
    w('## 3. Short declarations that carry a large tower')
    w('')
    w('Declarations of at most 120 own lines, ranked by the lines they alone support (tower minus own). A mathematically shorter proof of one of these saves the whole tower below it, so these are the places to look first.')
    w('')
    w('| declaration | module | own | tower | declarations in tower | steps |')
    w('|---|---|---:|---:|---:|---|')
    cand = sorted((v for v in reach if own[v] <= 120 and dom[v] - own[v] > 0), key=lambda v: -(dom[v] - own[v]))[:40]
    for v in cand:
        w('| `%s` | %s | %s | %s | %s | %s |' % (names[v], mods[v], own[v], format(dom[v], ','), format(cnt[v], ','), abc(masks[v])))
    w('')
    # 4 what the big towers are made of
    w('## 4. What the big towers are made of')
    w('')
    w('Towers of at least 2,000 lines, with the folders that hold their lines (two path components). A tower inside another tower is counted in both.')
    w('')
    w('| declaration | tower | declarations | made of |')
    w('|---|---:|---:|---|')
    for v in sorted((v for v in reach if dom[v] >= 2000), key=lambda v: -dom[v]):
        w('| `%s` | %s | %s | %s |' % (names[v], format(dom[v], ','), format(cnt[v], ','), comp(v, 6)))
    w('')
    # 5 the shared part below the inequality
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('wrote', out, len(L), 'lines;', len(reach), 'declarations; towers of the five theorems:', [(names[v], dom[v]) for _, v in top])


if __name__ == '__main__':
    main(sys.argv[1:])
