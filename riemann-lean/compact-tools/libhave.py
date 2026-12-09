#!/usr/bin/env python3
"""libhave.py [options] fuzzy_haves.tsv

Tries to replace long local `have ... := by <block>` steps by one library theorem.  The candidates come from FuzzyMatch.lean (fuzzy_haves.tsv): the
conclusion of the `have` has the same shape as the conclusion of a Mathlib or core theorem (deprecated theorems included, which `exact?` never suggests;
this is how the Astra edition's `Ideal.card_primesOverFinset_le_finrank` substitution is found).  For every such `have` a scratch copy of the file gets

    have ... := by first | (exact M ..; trace "HIT M") | (apply M <;> assumption; trace "HAPPLY M") | ...

in place of the block; Lean runs once per round of non-overlapping candidates; the `trace` message that comes back at the line says which alternative
worked.  Output (also appended to --out): file, line, block characters, status (HIT / MISS / ERR), replacement text `:= M ..` or `:= by apply M <;> assumption`.
Nothing in the project is changed (haveapply.py applies the hits, then the file is verified as a whole).
"""
import argparse, collections, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import havescan


def probe(path, lines, cs, a):
    """cs: candidates with an added key 'libs' (names).  Returns {index: (status, replacement)}"""
    new, where = [], {}
    pos = 0
    for n, c in enumerate(cs):
        new.extend(lines[pos:c['b0']])
        alts = []
        for m in c['libs'][:8]:
            alts.append(f'(exact {m} ..; trace "HIT {m}")')
            alts.append(f'(apply {m} <;> assumption; trace "HAPPLY {m}")')
        new.append(c['head'] + ' first | ' + ' | '.join(alts))
        where[len(new)] = n
        pos = c['b1']
    new.extend(lines[pos:])
    scratch = os.path.join(a.tmp, os.path.relpath(os.path.abspath(path), a.src).replace(os.sep, '_'))
    open(scratch, 'w', encoding='utf-8').write('\n'.join(new) + '\n')
    r = subprocess.run([a.lk, 'env', 'lean'] + havescan.OPTS + [scratch], capture_output=True, text=True, env=dict(os.environ, PROJ=a.proj))
    msgs, cur = [], None
    for l in (r.stdout + r.stderr).split('\n'):
        m = re.match(r'^(.*?):(\d+):(\d+): (info|error|warning): ?(.*)$', l)
        if m and m.group(1).endswith(os.path.basename(scratch)):
            cur = [int(m.group(2)), m.group(4), m.group(5)]
            msgs.append(cur)
        elif cur is not None:
            cur[2] += '\n' + l
    res = {}
    for ln, sev, text in msgs:
        if ln not in where:
            continue
        n = where[ln]
        t = text.strip()
        if sev == 'info' and (t.startswith('HIT ') or t.startswith('HAPPLY ')):
            kind, lib = t.split(None, 1)
            lib = lib.strip()
            res[n] = ('HIT', f':= {lib} ..' if kind == 'HIT' else f':= by apply {lib} <;> assumption')
        elif n not in res:
            res[n] = ('ERR' if sev == 'error' else 'MISS', re.sub(r'\s+', ' ', t)[:100])
    return res, r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('tsv')
    ap.add_argument('--min', type=int, default=60, help='least non-whitespace characters of a block to probe')
    ap.add_argument('--proj', default=os.environ.get('PROJ', os.path.expanduser('~/lsernau/grh-lean/grh-compacter')))
    ap.add_argument('--src', default=None)
    ap.add_argument('--lk', default=os.path.join(HERE, 'lk'))
    ap.add_argument('--tmp', default=None)
    ap.add_argument('--out', default=None)
    ap.add_argument('--only', nargs='*', default=None, help='module names (Lib.Foo.Bar) to restrict to')
    a = ap.parse_args()
    a.src = a.src or os.path.join(a.proj, 'src')
    a.tmp = a.tmp or tempfile.mkdtemp(prefix='libhave_')
    os.makedirs(a.tmp, exist_ok=True)
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    rows = collections.defaultdict(list)          # module -> [(theorem, havename, libs)]
    for l in open(a.tsv, encoding='utf-8'):
        q = l.rstrip('\n').split('\t')
        if len(q) < 7:
            continue
        if a.only is not None and q[0] not in a.only:
            continue
        rows[q[0]].append((q[1], q[4], [x.lstrip('*') for x in q[6].split()]))
    for mod, items in sorted(rows.items()):
        f = os.path.join(a.src, mod.replace('.', '/') + '.lean')
        lines = open(f, encoding='utf-8').read().split('\n')
        if lines and lines[-1] == '':
            lines.pop()
        cands = []
        # the lemma chunks of the file as they are now (line numbers of the built olean may be out of date): found again by name
        import golf
        flines, chunks = golf.parse_file('\n'.join(lines) + '\n')
        span = {}
        for L in chunks:
            if getattr(L, 'is_lemma', False):
                span[L.name] = (L.start, L.end)
        for c in havescan.candidates(lines, a.min):
            m = re.match(r'^\s*(?:·\s*)?have\s+([^\s:({\[]+)', lines[c['have']])
            name = m.group(1) if m else 'this'
            libs = []
            for thm, hn, ls in items:
                for sname, (s0, s1) in span.items():
                    if (thm == sname or thm.endswith('.' + sname)) and s0 <= c['have'] < s1 and hn == name:
                        libs += [x for x in ls if x not in libs]
            if libs:
                c['libs'] = libs
                cands.append(c)
        for rd in havescan.rounds(cands):
            res, rc = probe(f, lines, rd, a)
            for n, c in enumerate(rd):
                st, rep = res.get(n, ('ERR', 'no message'))
                row = '\t'.join([f, str(c['have'] + 1), str(c['chars']), st, rep])
                print(row, flush=True)
                if out:
                    out.write(row + '\n')
                    out.flush()


if __name__ == '__main__':
    main()
