#!/usr/bin/env python3
"""profile_summary.py BUILD.log [TOP]

Summarises a `lake build` log made with `-Dprofiler=true -Dprofiler.threshold=T` (see edition_chain.sh and the lakefile of an edition's build copy):
  - total build time as the sum of the "Built <module> (Ns)" lines (the last one per module), and the time spent in `import`;
  - time in the profiler entries above the threshold, by kind (simp, typeclass inference, grind, omega, linarith, elaboration, type checking, ...);
  - the TOP declarations (file:line) and the TOP modules by profiled time.
Only entries above the threshold are in the log, so the sums are lower bounds of what each kind costs.
Blocks that Lake marks `Replayed` (modules built in an earlier attempt of the same log) are skipped, so nothing is counted twice; before 2026-12-11 they were counted, which made
the import share of the v0 profile 24.5 % instead of the 16.1 % (12.9 % without the two cold-cache modules) that it is."""
import collections, re, sys


def secs(x):
    m = re.fullmatch(r'([\d.]+)(ms|s|m|min)?', x)
    v = float(m.group(1))
    u = m.group(2)
    return v / 1000 if u == 'ms' else v * 60 if u in ('m', 'min') else v


def kind_of(text):
    t = text.strip()
    t = re.sub(r'^(tactic execution of|elaboration of|type checking of|compilation of|simp|typeclass inference of)\s+', lambda m: m.group(1) + ' ', t)
    m = re.match(r'tactic execution of ([\w.]+)', t)
    if m:
        return 'tactic ' + m.group(1).split('.')[-1]
    if t.startswith('typeclass inference'):
        return 'typeclass inference'
    for k in ('type checking', 'elaboration', 'compilation', 'linting', 'parsing', 'interpretation', 'grind', 'simp', 'omega', 'linarith', 'norm_num', 'decide', 'ring'):
        if t.startswith(k):
            return k
    return re.sub(r'\s+', ' ', t)[:40]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    top = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    built, imp = {}, 0.0
    kinds = collections.Counter()
    counts = collections.Counter()
    decl = collections.Counter()
    modt = collections.Counter()
    pat = re.compile(r'^info: (\S+?):(\d+):\d+: (.*) took ([\d.]+\s?(?:ms|s|m|min)?)\s*$')
    skip = False
    for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
        line = line.rstrip('\n')
        m = re.match(r'^\S+ \[\d+/\d+\] (Built|Replayed|Building)\b', line)
        if m:
            skip = m.group(1) != 'Built'   # a Replayed block repeats the log of a module built in an earlier attempt; a Building block is a cut-off one
        m = re.search(r'Built (\S+) \(([\d.]+)(ms|s|m)?\)', line)
        if m:
            v = float(m.group(2))
            built[m.group(1)] = v / 1000 if m.group(3) == 'ms' else v * 60 if m.group(3) == 'm' else v
            continue
        if skip:
            continue
        m = re.match(r'^import took ([\d.]+\s?(?:ms|s|m|min)?)', line)
        if m:
            imp += secs(m.group(1).replace(' ', ''))
            continue
        m = pat.match(line)
        if m:
            f, ln, what, t = m.groups()
            v = secs(t.replace(' ', ''))
            k = kind_of(what)
            kinds[k] += v
            counts[k] += 1
            decl[(f, int(ln))] += v
            modt[f] += v
    tot = sum(built.values())
    print('modules built: %d, sum of Built times: %.0f s (%.1f min); import: %.0f s (%.1f %% of it)' % (len(built), tot, tot / 60, imp, 100 * imp / max(tot, 1)))
    prof = sum(kinds.values())
    print('profiled entries above the threshold: %d, %.0f s (%.1f %% of the build time)\n' % (sum(counts.values()), prof, 100 * prof / max(tot, 1)))
    print('| kind | entries | seconds | share of build |\n|---|---:|---:|---:|')
    for k, v in kinds.most_common(top):
        print('| %s | %d | %.0f | %.1f %% |' % (k, counts[k], v, 100 * v / max(tot, 1)))
    print('\n| declaration (file:line) | seconds |\n|---|---:|')
    for (f, ln), v in decl.most_common(top):
        print('| %s:%d | %.1f |' % (f, ln, v))
    print('\n| module file | profiled seconds | Built seconds |\n|---|---:|---:|')
    for f, v in modt.most_common(top):
        mod = re.sub(r'^src/', '', f)[:-5].replace('/', '.')
        print('| %s | %.0f | %s |' % (f, v, '%.0f' % built[mod] if mod in built else ''))


if __name__ == '__main__':
    main()
