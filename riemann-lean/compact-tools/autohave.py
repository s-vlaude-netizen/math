#!/usr/bin/env python3
"""autohave.py [options] FILE.lean [FILE.lean ...]

Tries to replace long local `have ... := by <block>` steps by ONE automation call.  For every such block a scratch copy of the file gets

    have ... := by first | (omega; trace "HIT omega") | (simp; done; trace "HIT simp") | ... | (grind; trace "HIT grind")

in place of the block, Lean is run once per round of non-overlapping blocks, and the `trace` message that comes back at the line says which alternative closed the goal.
Output (also appended to --out), tab separated: file, line of the `have`, block characters, HIT / MISS / ERR, the alternative or Lean's message.
Nothing in the project is changed (autoapply.py applies hits and compiles the real file).  Reuses havescan.py (candidates, rounds, OPTS)."""
import argparse, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
sys.path.insert(0, TOOLS)
import havescan
from cand_filter import typed, strict
OPTS = list(havescan.OPTS)

# (replacement text, scratch tactic): cheap-to-fail first, expensive last
ALTS = [
    ('omega', 'omega'),
    ('simp', 'simp; done'),
    ('norm_num', 'norm_num; done'),
    ('positivity', 'positivity'),
    ('linarith', 'linarith'),
    ('ring', 'ring1'),
    ('tauto', 'tauto'),
    ('simp_all', 'simp_all; done'),
    ('fun_prop', 'fun_prop'),
    ('grind', 'grind'),
    ('aesop', 'aesop; done'),
]


def probe(path, lines, cs, a):
    new, where = [], {}
    pos = 0
    for n, c in enumerate(cs):
        new.extend(lines[pos:c['b0']])
        alts = ' | '.join(f'({t}; trace "HIT {r}")' for r, t in ALTS)
        new.append(c['head'] + ' first | ' + alts + ' | exact?')
        where[len(new)] = n
        pos = c['b1']
    new.extend(lines[pos:])
    scratch = os.path.join(a.tmp, os.path.relpath(os.path.abspath(path), a.src).replace(os.sep, '_'))
    open(scratch, 'w', encoding='utf-8').write('\n'.join(new) + '\n')
    msgs, rc = havescan.run_json(a.lk, a.proj, scratch, timeout=a.timeout, opts=OPTS)
    res = {}
    for ln, sev, text in msgs:
        if ln not in where:
            continue
        n = where[ln]
        t = text.strip()
        if sev == 'info' and t.startswith('HIT '):
            res[n] = ('HIT', t[4:].strip())
        elif sev == 'info' and t.startswith('Try this:'):
            sg = re.sub(r'\s+', ' ', t[len('Try this:'):].strip())
            sg = re.sub(r'^\[apply\] ', '', sg)
            res[n] = ('HIT', 'exact?: ' + sg)
        elif n not in res:
            res[n] = ('ERR' if sev == 'error' else 'MISS', re.sub(r'\s+', ' ', t)[:100])
    return res, rc


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--min', type=int, default=60)
    ap.add_argument('--proj', default=os.environ.get('PROJ', os.path.expanduser('~/lsernau/grh-lean/grh-compacter')))
    ap.add_argument('--src', default=None)
    ap.add_argument('--lk', default=os.path.join(TOOLS, 'lk'))
    ap.add_argument('--tmp', default=None)
    ap.add_argument('--out', default=None)
    ap.add_argument('--timeout', type=int, default=1500)
    a = ap.parse_args()
    a.src = a.src or os.path.join(a.proj, 'src')
    a.tmp = a.tmp or tempfile.mkdtemp(prefix='autohave_')
    os.makedirs(a.tmp, exist_ok=True)
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    for f in a.files:
        lines = open(f, encoding='utf-8').read().split('\n')
        if lines and lines[-1] == '':
            lines.pop()
        cands = [c for c in havescan.candidates(lines, a.min) if typed(lines, c) and strict(lines, c)]
        t0 = time.time()
        for rd in havescan.rounds(cands):
            res, rc = probe(f, lines, rd, a)
            for n, c in enumerate(rd):
                st, rep = res.get(n, ('ERR', 'no message (rc %s)' % rc))
                row = '\t'.join([f, str(c['have'] + 1), str(c['chars']), st, rep])
                print(row, flush=True)
                if out:
                    out.write(row + '\n')
                    out.flush()
        print('# %s: %d blocks, %.0f s' % (f, len(cands), time.time() - t0), file=sys.stderr, flush=True)


if __name__ == '__main__':
    main()
