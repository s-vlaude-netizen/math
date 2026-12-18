#!/usr/bin/env python3
"""check_name_map.py MAP BUILD [MATHLIB_DIR]

Checks a rename map (`old<TAB>new` per line, as written by make_name_map.py) before the renaming is applied.
  BUILD       the build output folder with the .ilean files of the tree the map was made for (`<project>/.lake/build/lib/lean`)
  MATHLIB_DIR optional: a folder with Lean sources (Mathlib, core); every new last component is searched there as a whole word
Reports
  1. new names that two old names map to (the renamed tree would declare one name twice),
  2. new names equal to a name the project or the libraries it mentions already has (and that is not itself renamed away),
  3. capture: a new name with a changed last component that is also the last component of another constant that stays (a short reference may then resolve to the other one),
  4. new last components that occur as a word in the libraries' sources.
Exit status 1 when 1 or 2 is not empty; 3 and 4 are lists to read."""
import json, os, re, subprocess, sys


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    mp_path, build = os.path.expanduser(sys.argv[1]), os.path.expanduser(sys.argv[2])
    mathlib = os.path.expanduser(sys.argv[3]) if len(sys.argv) > 3 else None
    mp = {}
    for ln in open(mp_path, encoding='utf-8'):
        o, n = ln.rstrip('\n').split('\t')
        mp[o] = n
    known = set()
    for dp, dn, fn in os.walk(build):
        for f in fn:
            if f.endswith('.ilean'):
                d = json.load(open(os.path.join(dp, f), encoding='utf-8'))
                for k in d['references']:
                    c = json.loads(k)
                    if 'c' in c:
                        known.add(c['c']['n'])
    stay = known - set(mp)
    seen, dup = {}, []
    for o, n in mp.items():
        if n in seen:
            dup.append((seen[n], o, n))
        seen[n] = o
    clash = sorted(n for n in mp.values() if n in stay)
    last = {}
    for m in stay:
        last.setdefault(m.split('.')[-1], []).append(m)
    capture = []
    for o, n in sorted(mp.items()):
        c = n.split('.')[-1]
        if c == o.split('.')[-1]:        # only the namespace part changed: a short reference keeps its last component
            continue
        for m in last.get(c, []):
            if m != n:
                capture.append((n, m))
    print('map: %d renames; %d names known (%d stay)' % (len(mp), len(known), len(stay)))
    print('1. two old names to one new name: %d' % len(dup))
    for x in dup[:20]:
        print('   ', x)
    print('2. new name already exists: %d' % len(clash))
    for x in clash[:20]:
        print('   ', x)
    print('3. same last component as a constant that stays: %d' % len(capture))
    for x in capture[:40]:
        print('   ', x)
    if mathlib:
        comps = sorted({n.split('.')[-1] for n in mp.values()} | {p for n in mp.values() for p in n.split('.')})
        comps = [c for c in comps if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9₀-₉]*', c) and len(c) > 3]
        changed = {p for o, n in mp.items() for a, p in zip(o.split('.'), n.split('.')) if a != p}
        words = sorted(c for c in comps if c in changed)
        hits = []
        for i in range(0, len(words), 60):
            chunk = words[i:i + 60]
            r = subprocess.run(['rg', '-w', '-o', '--no-filename', '-g', '*.lean', '|'.join(chunk), mathlib],
                               capture_output=True, text=True)
            hits += sorted(set(r.stdout.split()))
        print('4. new components found as words in %s: %d (of %d searched)' % (mathlib, len(hits), len(words)))
        print('   ', ' '.join(hits[:60]))
    sys.exit(1 if dup or clash else 0)


if __name__ == '__main__':
    main()
