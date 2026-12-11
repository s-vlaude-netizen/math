#!/usr/bin/env python3
"""merge_plan.py SRC BUILD.log [CAP ...] [--jobs=4] [--out=PLAN.json --cap=N]

Plans which library files of an edition can be merged into one file, to save the `import` time every module pays (about 7 s each, a quarter of the CPU time of a build).
SRC is the `src` folder, BUILD.log a `lake build` log made with `-Dprofiler=true` (it gives the time of every module and of its import).
A group of files may be merged when no cycle arises: the edge A imports B is safe if A reaches B by no other path. Edges are merged greedily, smallest merged body first, as long as the
body time of the group stays at most CAP seconds. For every CAP the tool prints the number of files, the CPU time and the wall time of a list-scheduling model on JOBS cores
(the model is checked against the unmerged tree first). With --out and --cap the plan is written as JSON: {top module: [members, dependencies first]}.
`Statements` and `Main` stay as they are (the lakefile names them as roots)."""
import collections, heapq, json, os, re, statistics, sys

FIXED = {'Statements', 'Main'}


def read_modules(src):
    mods = {}
    for dp, _, fs in os.walk(src):
        for f in fs:
            if f.endswith('.lean'):
                p = os.path.join(dp, f)
                mods[os.path.relpath(p, src)[:-5].replace(os.sep, '.')] = p
    return mods


def read_imports(path):
    return [m.group(1) for m in (re.match(r'import\s+([\w.«»]+)\s*$', ln) for ln in open(path, encoding='utf-8')) if m]


def read_times(log):
    built, imp, cur = {}, {}, None
    for ln in open(log, encoding='utf-8', errors='replace'):
        m = re.search(r'Built (\S+) \(([\d.]+)(ms|s|m)?\)', ln)
        if m:
            cur, v, u = m.group(1), float(m.group(2)), m.group(3)
            built[cur] = v / 1000 if u == 'ms' else v * 60 if u == 'm' else v
            continue
        m = re.match(r'import took ([\d.]+)(ms|s|m)?', ln)
        if m and cur and cur not in imp:
            v, u = float(m.group(1)), m.group(2)
            imp[cur] = v / 1000 if u == 'ms' else v * 60 if u == 'm' else v
    return built, imp


def topo(nodes, deps):
    out, seen = [], set()

    def visit(n):
        stack = [(n, iter(sorted(deps[n])))]
        seen.add(n)
        while stack:
            m, it = stack[-1]
            for d in it:
                if d not in seen:
                    seen.add(d)
                    stack.append((d, iter(sorted(deps[d]))))
                    break
            else:
                out.append(m)
                stack.pop()
    for n in sorted(nodes):
        if n not in seen:
            visit(n)
    return out


def simulate(nodes, deps, cost, jobs):
    users = collections.defaultdict(set)
    for n in nodes:
        for d in deps[n]:
            users[d].add(n)
    rank = {}
    for n in reversed(topo(nodes, deps)):
        rank[n] = cost[n] + max((rank[u] for u in users[n]), default=0)
    left = {n: len(deps[n]) for n in nodes}
    ready = [(-rank[n], n) for n in nodes if not left[n]]
    heapq.heapify(ready)
    running, t, k = [], 0.0, 0
    while ready or running:
        while ready and len(running) < jobs:
            n = heapq.heappop(ready)[1]
            k += 1
            heapq.heappush(running, (t + cost[n], k, n))
        t, _, n = heapq.heappop(running)
        for u in users[n]:
            left[u] -= 1
            if not left[u]:
                heapq.heappush(ready, (-rank[u], u))
    return t


def reaches(gdeps, starts, target):
    seen, stack = set(), list(starts)
    while stack:
        x = stack.pop()
        if x == target:
            return True
        if x not in seen:
            seen.add(x)
            stack.extend(gdeps[x])
    return False


def merge(deps, body, cap):
    members = {n: [n] for n in deps}
    gdeps = {n: set(d) for n, d in deps.items()}
    gbody = dict(body)
    users = collections.defaultdict(set)
    for n, ds in gdeps.items():
        for d in ds:
            users[d].add(n)
    while True:
        cands = sorted((gbody[a] + gbody[b], a, b) for a in gdeps for b in gdeps[a]
                       if a not in FIXED and b not in FIXED and gbody[a] + gbody[b] <= cap)
        for _, a, b in cands:
            if reaches(gdeps, gdeps[a] - {b}, b):
                continue
            members[a] = members.pop(b) + members[a]
            gbody[a] += gbody.pop(b)
            gdeps[a] |= gdeps.pop(b)
            gdeps[a] -= {a, b}
            for u in users.pop(b, set()):
                if u != a:
                    gdeps[u].discard(b)
                    gdeps[u].add(a)
                    users[a].add(u)
            for d in gdeps[a]:
                users[d].discard(b)
                users[d].add(a)
            users[a].discard(a)
            break
        else:
            return members, gdeps, gbody


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opts = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--') and '=' in a)
    if len(args) < 2:
        sys.exit(__doc__)
    src, log = args[0], args[1]
    caps = [float(c) for c in args[2:]] or [30, 60, 90, 120, 180, 300]
    jobs = int(opts.get('jobs', 4))
    mods = read_modules(src)
    deps = {m: {i for i in read_imports(p) if i in mods} for m, p in mods.items()}
    built, imp = read_times(log)
    typical = statistics.median(imp.values())
    body = {m: max(built.get(m, 1.0) - imp.get(m, typical), 0.3) for m in mods}
    own = {m: imp.get(m, typical) if imp.get(m, typical) < 30 else typical for m in mods}
    cost0 = {m: body[m] + own[m] for m in mods}
    wall0 = simulate(list(mods), deps, cost0, jobs)
    print('%d modules, %d internal imports; median import %.1f s; sum of bodies %.0f s, of imports %.0f s' %
          (len(mods), sum(map(len, deps.values())), typical, sum(body.values()), sum(own.values())))
    print('unmerged: CPU %.0f s, model wall %.0f s on %d cores' % (sum(cost0.values()), wall0, jobs))
    result = {}
    for cap in caps:
        members, gdeps, gbody = merge(deps, body, cap)
        gcost = {g: gbody[g] + max(own[m] for m in members[g]) for g in members}
        wall = simulate(list(members), gdeps, gcost, jobs)
        print('cap %5.0f s: %3d files (largest body %.0f s, %d modules), CPU %.0f s (%.1f %%), model wall %.0f s (%.1f %%)' %
              (cap, len(members), max(gbody.values()), max(map(len, members.values())), sum(gcost.values()),
               100 * sum(gcost.values()) / sum(cost0.values()), wall, 100 * wall / wall0))
        result[cap] = members
    if 'out' in opts:
        cap = float(opts['cap'])
        members = result.get(cap) or merge(deps, body, cap)[0]
        json.dump({g: ms for g, ms in members.items() if len(ms) > 1}, open(opts['out'], 'w'), indent=0)
        print('wrote', opts['out'], '(groups of more than one file only)')


if __name__ == '__main__':
    main()
