#!/usr/bin/env python3
"""imports.py plan|apply [options] import_scan.tsv        -- unused project imports

import_scan.tsv is written by ImportScan.lean: for every project module its direct imports and the project modules that define the constants its
declarations mention (providers).  An `import P` line of module M is unused if, after deleting it, every provider of M and of every module that
(transitively) imports M is still reachable and Mathlib is still reachable wherever it was needed.  `plan` prints the greedy plan; `apply` compiles each
changed module in isolation (golf.compile_text, against the existing oleans) with its import lines deleted, accepts the group of deletions of that module
only if it compiles and OleanDiff says SAME (statements and definitions unchanged), writes the file, and records the row in --out.

Notations, tactics, macros (the project has none of its own), simp sets and instances that were never used leave no trace in the constants, so the plan can be
too optimistic for a downstream module: the full `lake build` that follows is the real test.

    imports.py plan import_scan.tsv [--src DIR]
    imports.py apply import_scan.tsv [--src DIR] [--jobs 3] [--out results.tsv] [--list modules.txt]
"""
import argparse, collections, multiprocessing, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

IMPORT = re.compile(r'(?m)^import[ \t]+([A-Za-z0-9_.«»]+)[ \t]*\n')


def load(tsv):
    imps, prov, outside, ext = {}, {}, {}, {}
    for l in open(tsv, encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) < 4:
            continue
        m = p[0]
        imps[m] = [x for x in p[1].split() if x]
        prov[m] = set(x for x in p[2].split() if x)
        outside[m] = int(p[3])
        ext[m] = [x for x in (p[4].split() if len(p) > 4 else []) if x]
    return imps, prov, outside, ext


class Graph:
    def __init__(self, imps, prov, outside, ext):
        self.imps = {m: list(v) for m, v in imps.items()}
        self.prov, self.outside, self.ext = prov, outside, ext
        self.rev = collections.defaultdict(set)
        for m, v in self.imps.items():
            for i in v:
                self.rev[i].add(m)
        self.memo = {}

    def reach(self, m):
        """(modules reachable from m, True if Mathlib/core is reachable)"""
        if m in self.memo:
            return self.memo[m]
        seen, mathlib, stack = set(), bool(self.ext.get(m)), list(self.imps.get(m, []))
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            if self.ext.get(x):
                mathlib = True
            stack.extend(self.imps.get(x, []))
        self.memo[m] = (seen, mathlib)
        return self.memo[m]

    def downstream(self, m):
        seen, stack = {m}, [m]
        while stack:
            x = stack.pop()
            for y in self.rev.get(x, ()):
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return seen

    def ok(self, m):
        seen, mathlib = self.reach(m)
        return self.prov.get(m, set()) <= seen and (mathlib or not self.outside.get(m))

    def try_remove(self, m, i):
        """delete the edge m -> i if every module that depends on m still reaches what it needs; True if done"""
        self.imps[m].remove(i)
        self.rev[i].discard(m)
        affected = self.downstream(m)
        saved = {x: self.memo.pop(x, None) for x in affected}
        if all(self.ok(x) for x in affected):
            return True
        self.imps[m].append(i)
        self.rev[i].add(m)
        for x in affected:
            self.memo.pop(x, None)
            if saved[x] is not None:
                self.memo[x] = saved[x]
        return False


def plan(g, src):
    """greedy: modules in file order, the imports of a module longest first; returns {module: [removed imports]}"""
    out = {}
    for m in sorted(g.imps):
        for i in sorted(g.imps[m], key=lambda x: (-len(x), x)):
            if i in g.prov[m] and len(g.imps[m]) == 1:
                continue
            if g.try_remove(m, i):
                out.setdefault(m, []).append(i)
    return out


def edits_for(text, removed):
    ed = []
    for mt in IMPORT.finditer(text):
        if mt.group(1) in removed:
            ed.append((mt.start(), mt.end(), '', 'imp'))
    return ed


def work(job):
    path, rel, removed, log_dir = job
    import golf, lintfix
    text = open(path, encoding='utf-8').read()
    edits = edits_for(text, set(removed))
    if not edits:
        return rel, 0, 0, 0
    os.makedirs(log_dir, exist_ok=True)
    log = open(os.path.join(log_dir, rel.replace('/', '__') + '.imports.log'), 'a')
    acc, tries = lintfix.group_test(golf, path, text, edits, rel, log, [], 12)
    done = [edits[i] for i in acc]
    new = lintfix.apply_edits(text, done) if done else text
    saved = lintfix.nonws(text) - lintfix.nonws(new)
    if done:
        open(path, 'w', encoding='utf-8').write(new)
    log.write(f'{rel}: {len(done)}/{len(edits)} import lines removed in {tries} compile(s), saved {saved}\n')
    log.close()
    return rel, len(edits), len(done), saved


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cmd', choices=['plan', 'apply'])
    ap.add_argument('tsv')
    ap.add_argument('--src', default=os.path.expanduser('~/lsernau/grh-lean/grh-compacter/src'))
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out', default=None)
    ap.add_argument('--list', default=None, help='file with the modules (Lib.Foo.Bar) to work on, one per line')
    ap.add_argument('--logdir', default=os.environ.get('LINTFIX_LOGDIR', '/tmp/lintfix_logs'))
    ap.add_argument('--dump', default=None, help='plan: write the plan as module TAB removed imports')
    a = ap.parse_args()
    g = Graph(*load(a.tsv))
    bad = [m for m in g.imps if not g.ok(m)]
    print(f'{len(g.imps)} modules, {sum(len(v) for v in g.imps.values())} project import lines; {len(bad)} modules do not reach all their providers now: {bad[:5]}')
    pl = plan(g, a.src)
    n = sum(len(v) for v in pl.values())
    chars = 0
    for m, v in pl.items():
        chars += sum(len('import') + len(i) for i in v)
    print(f'plan: {n} import lines in {len(pl)} modules, {chars} non-whitespace characters')
    if a.dump:
        with open(a.dump, 'w', encoding='utf-8') as f:
            for m, v in sorted(pl.items()):
                f.write(m + '\t' + ' '.join(v) + '\n')
    if a.cmd == 'plan':
        for m, v in list(sorted(pl.items()))[:15]:
            print(' ', m, '-', ' '.join(v))
        return
    if a.list:
        want = {l.strip() for l in open(a.list) if l.strip()}
        pl = {m: v for m, v in pl.items() if m in want}
    done_before = set()
    if a.out and os.path.exists(a.out):
        done_before = {l.split('\t')[0] for l in open(a.out, encoding='utf-8')}
    root = os.path.dirname(a.src.rstrip('/'))
    os.environ.setdefault('PROJ', root)
    jobs = []
    for m, v in sorted(pl.items()):
        rel = m.replace('.', '/')
        if rel in done_before or m in ('Main', 'Statements'):
            continue
        jobs.append((os.path.join(a.src, rel + '.lean'), rel, v, a.logdir))
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    print(f'{len(jobs)} modules to compile')
    with multiprocessing.Pool(a.jobs) as pool:
        total = 0
        for rel, n, k, saved in pool.imap_unordered(work, jobs):
            total += saved
            row = f'{rel}\t{n}\t{k}\t{saved}'
            print(row, flush=True)
            if out:
                out.write(row + '\n')
                out.flush()
    print('saved', total)


if __name__ == '__main__':
    main()
