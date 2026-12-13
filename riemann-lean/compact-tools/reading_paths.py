#!/usr/bin/env python3
"""reading_paths.py CONES.tsv PROJECT_SRC OUT.md [--min LINES]

Cuts the proof into reading units and lists, for each unit, the modules in an order in which every module comes after the modules it imports, so that a unit can be read from the
bottom up. The units are
  * the endgame: everything outside the tower of `star_inequality` (the step from the inequality to the theorems, `Main`, the statements),
  * each tower directly below `star_inequality` of at least --min lines (default 1,000), and
  * the shared rest below `star_inequality`: lemmas that several of the big towers use.
Every declaration of the proof is in exactly one unit (see outline.py for what a tower is). For each module of a unit the table gives the number of the unit's declarations and lines in
that module and the first words of the module's own doc comment.
"""
import collections, importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('outline', os.path.join(HERE, 'outline.py'))
outline = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(outline)


def module_path(src, mod):
    return os.path.join(src, *mod.split('.')) + '.lean'


def module_doc(src, mod):
    try:
        t = open(module_path(src, mod), encoding='utf-8').read()
    except OSError:
        return ''
    m = re.search(r'/-!(.*?)-/', t, re.S)
    if not m:
        return ''
    body = m.group(1).strip()
    title = ''
    paras = [p.strip() for p in re.split(r'\n\s*\n', body) if p.strip()]
    rest = []
    for p in paras:
        if p.startswith('#') and not title:
            title = re.sub(r'^#+\s*', '', p.split('\n')[0]).strip()
            tail = '\n'.join(p.split('\n')[1:]).strip()
            if tail:
                rest.append(tail)
        else:
            rest.append(p)
    first = re.sub(r'\s+', ' ', rest[0]) if rest else ''
    mm = re.match(r'(.{20,150}?[.!?])(\s|$)', first)
    first = mm.group(1) if mm else first[:150]
    return (title + '. ' if title else '') + first if first else title


def import_order(src, projmods):
    imports = {}
    for m in projmods:
        try:
            lines = open(module_path(src, m), encoding='utf-8').read().split('\n')
        except OSError:
            imports[m] = []
            continue
        imports[m] = [x for l in lines if l.startswith('import ') for x in l.split()[1:] if x in projmods]
    order, seen = {}, set()
    for m0 in sorted(projmods):
        if m0 in seen:
            continue
        stack = [(m0, iter(imports[m0]))]
        seen.add(m0)
        while stack:
            m, it = stack[-1]
            for w in it:
                if w not in seen:
                    seen.add(w)
                    stack.append((w, iter(imports[w])))
                    break
            else:
                order[m] = len(order)
                stack.pop()
    return order


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    minl = 1000
    for k, a in enumerate(argv):
        if a == '--min':
            minl = int(argv[k + 1]); args.remove(argv[k + 1])
    tsv, src, out = args[0], args[1], args[2]
    names, mods, own, l0s, succ = [], [], [], [], {}
    for line in open(tsv, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if f[0] == 'N':
            names.append(f[2]); mods.append(f[3]); own.append(int(f[4])); l0s.append(int(f[5]))
        elif f[0] == 'E':
            succ[int(f[1])] = [int(x) for x in f[2:]]
    n = len(names)
    roots = [i for i in range(n) if mods[i] == 'Main']
    idom, rpo = outline.dominators(n, succ, roots)
    reach = [v for v in rpo if v != n]
    kids = collections.defaultdict(list)
    for v in reach:
        kids[idom[v]].append(v)

    def subtree(v):
        out_, st = [], [v]
        while st:
            x = st.pop()
            out_.append(x)
            st.extend(kids[x])
        return out_

    star = [i for i in range(n) if names[i] == 'star_inequality'][0]
    star_nodes = set(subtree(star))
    tower = {c: sum(own[x] for x in subtree(c)) for c in kids[star]}
    big = sorted((c for c in kids[star] if tower[c] >= minl), key=lambda c: -tower[c])
    units = []
    taken = set()
    units.append(('The endgame: from the inequality to the theorems', '`grh`, `eventually_primeError_le_rpow`, the criterion, `Main` and the statements', [v for v in reach if v not in star_nodes]))
    for c in big:
        nodes = subtree(c)
        taken.update(nodes)
        units.append(('`%s`' % names[c], outline.doc_of(src, mods[c], l0s[c]), nodes))
    shared = [v for v in star_nodes if v not in taken]
    units.append(('The shared rest below `star_inequality`', 'lemmas that several of the big towers use, with `star_inequality` itself', shared))
    projmods = set(mods)
    for fn in []:
        pass
    # every project module that exists on disk takes part in the import order
    for dp, dn, fns in os.walk(src):
        for f in fns:
            if f.endswith('.lean'):
                projmods.add(os.path.relpath(os.path.join(dp, f), src)[:-5].replace(os.sep, '.'))
    order = import_order(src, projmods)
    total = sum(own[v] for v in reach)
    fold = lambda m: '.'.join(m.split('.')[:2])
    kfmt = lambda x: ('%.1fK' % (x / 1000.0)) if x >= 1000 else str(x)
    L = []
    w = L.append
    w('# The proof cut into reading units')
    w('')
    w('Generated by `compact-tools/reading_paths.py` from `analysis/cones/cones.tsv` on the verified readable edition. The proof is cut along the dominator tree of the declaration graph (`analysis/outline.md`): '
      'everything outside the tower of `star_inequality` is the endgame, each tower directly below it with at least %s lines is a unit, and the rest is the shared lemmas. '
      'Every declaration is in exactly one unit. Inside a unit the modules are listed so that each comes after the modules it imports: read a unit from the top of its table to the bottom. '
      'The counts are source lines of the declarations of that unit in that module (doc comments included), not the challenge\'s line score; a module can serve several units.' % format(minl, ','))
    w('')
    w('| # | unit | declarations | lines | share | modules | mostly in |')
    w('|---:|---|---:|---:|---:|---:|---|')
    rows = []
    for k, (name, doc, nodes) in enumerate(units, 1):
        fc = collections.Counter()
        for v in nodes:
            fc[fold(mods[v])] += own[v]
        ln = sum(own[v] for v in nodes)
        rows.append((k, name, doc, nodes, ln))
        w('| %d | %s | %s | %s | %.1f %% | %d | %s |' % (k, name, format(len(nodes), ','), format(ln, ','), 100.0 * ln / total, len(set(mods[v] for v in nodes)),
                                                        ', '.join('%s %s' % (f, kfmt(l)) for f, l in fc.most_common(3))))
    w('')
    docs = {}
    for k, name, doc, nodes, ln in rows:
        w('## %d. %s' % (k, name))
        w('')
        if doc:
            w(doc)
            w('')
        per = collections.defaultdict(lambda: [0, 0])
        for v in nodes:
            per[mods[v]][0] += 1
            per[mods[v]][1] += own[v]
        w('%s declarations, %s lines in %d modules.' % (format(len(nodes), ','), format(ln, ','), len(per)))
        w('')
        w('| module | declarations | lines | what the module says |')
        w('|---|---:|---:|---|')
        for m in sorted(per, key=lambda m: order.get(m, 10 ** 9)):
            if m not in docs:
                docs[m] = module_doc(src, m).replace('|', '/')
            w('| `%s` | %d | %s | %s |' % (m, per[m][0], format(per[m][1], ','), docs[m]))
        w('')
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('wrote', out, len(L), 'lines;', len(units), 'units;', [(r[1], r[4]) for r in rows])


if __name__ == '__main__':
    main(sys.argv[1:])
