#!/usr/bin/env python3
"""havescan.py [options] FILE.lean [FILE.lean ...]

Looks for long local `have ... := by <block>` steps that one library lemma would prove.  For every such block, a scratch copy of the file gets
`exact?` in place of the block; Lean is run once on the scratch copy; every `Try this: exact t` message that comes back at the line of an
`exact?` is a candidate replacement `have ... := t`.  (This is the idea behind two of the Mathlib substitutions of the Astra edition, which the
earlier whole-theorem scan, LibScan.lean, could not see: a `have` inside a proof is not a declaration.)

Output (one line per candidate, tab separated, also written to --out):  file  have_line  block_chars  status  suggestion
status is HIT (exact? found a term), MISS (could not close the goal) or ERR (anything else at that line).

Needs the project to be built.  Paths: --proj is the folder with lakefile.toml (default $PROJ or ~/lsernau/grh-lean/grh-compacter), --lk the helper
that runs `lake` (default: compact-tools/lk next to this script).  The scratch copies go to --tmp (default: a new temporary folder).  Nothing in the
project is changed.  Blocks nested in another probed block are probed in a second round (an outer block is replaced as a whole first).
"""
import argparse, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OPTS = ['--tstack=400000', '-DautoImplicit=false', '-DrelaxedAutoImplicit=false', '-DmaxSynthPendingDepth=3', '-Dpp.unicode.fun=true',
        '-DmaxHeartbeats=4000000']
HAVE = re.compile(r'^(\s*(?:·\s*)?)have\b')


def run_json(lk, proj, scratch, timeout=3000, opts=None):
    """Runs `lean --json` on the scratch file; returns ([(line, severity, text)], returncode).  Information messages (`Try this`, `trace`) carry no position in
    the plain-text output, so the text output cannot be used to tell which block a message belongs to."""
    import json
    try:
        r = subprocess.run([lk, 'env', 'lean', '--json'] + (opts or OPTS) + [scratch], capture_output=True, text=True, env=dict(os.environ, PROJ=proj), timeout=timeout)
        out, rc = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, rc = (e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or '')), -9
    msgs = []
    for l in out.split('\n'):
        l = l.strip()
        if not l.startswith('{'):
            continue
        try:
            j = json.loads(l)
        except ValueError:
            continue
        sev = {'information': 'info'}.get(j.get('severity'), j.get('severity'))
        msgs.append((j['pos']['line'], sev, j.get('data', '')))
    return msgs, rc


def nonws(s):
    return len(''.join(s.split()))


def indent(l):
    return len(l) - len(l.lstrip(' '))


def candidates(lines, minchars):
    """`have ... := by <proof>` steps that start a line (optionally after a bullet).  The header ends at the first line that contains ':= by';
    the proof is the text after that `:= by` (on the same line) plus the following lines indented deeper than the `have`."""
    out = []
    for i, l in enumerate(lines):
        m = HAVE.match(l)
        if not m:
            continue
        col = len(m.group(1))
        hdr = None
        for j in range(i, min(i + 8, len(lines))):
            if j > i and lines[j].strip() and indent(lines[j]) <= col:
                break
            if ':= by' in lines[j]:
                hdr = j
                break
        if hdr is None:
            continue
        k0 = lines[hdr].index(':= by') + len(':= by')
        head, rest = lines[hdr][:k0], lines[hdr][k0:]
        k = hdr + 1
        while k < len(lines) and (not lines[k].strip() or indent(lines[k]) > col):
            k += 1
        chars = nonws(rest) + nonws('\n'.join(lines[hdr + 1:k]))
        if chars >= minchars:
            out.append(dict(have=i, col=col, hdr=hdr, head=head, b0=hdr, b1=k, chars=chars))
    return out


def rounds(cands):
    """Split into rounds of pairwise disjoint blocks, outer blocks first."""
    left = sorted(cands, key=lambda c: (c['b0'], -c['b1']))
    res = []
    while left:
        cur, rest, end = [], [], -1
        for c in left:
            if c['b0'] >= end:
                cur.append(c)
                end = c['b1']
            else:
                rest.append(c)
        res.append(cur)
        left = rest
    return res


def probe(path, lines, cs, a):
    """Write the scratch copy for the blocks cs, run Lean, return {candidate index: (status, suggestion)}."""
    new, where = [], {}
    pos = 0
    for n, c in enumerate(cs):
        new.extend(lines[pos:c['b0']])
        new.append(c['head'] + ' exact?')
        where[len(new)] = n  # 1-based line number of the exact? line
        pos = c['b1']
    new.extend(lines[pos:])
    scratch = os.path.join(a.tmp, os.path.relpath(os.path.abspath(path), a.src).replace(os.sep, '_'))
    open(scratch, 'w', encoding='utf-8').write('\n'.join(new) + '\n')
    msgs, rc = run_json(a.lk, a.proj, scratch)
    res = {}
    for ln, sev, text in msgs:
        if ln in where:
            n = where[ln]
            t = text.strip()
            if sev == 'info' and t.startswith('Try this:'):
                sg = re.sub(r'\s+', ' ', t[len('Try this:'):].strip())
                sg = re.sub(r'^\[apply\] ', '', sg)
                res[n] = ('HIT', sg)
            elif n not in res or res[n][0] != 'HIT':
                res[n] = ('MISS' if 'could not close' in t or 'exact?' in t else 'ERR', re.sub(r'\s+', ' ', t)[:120])
    return res, rc


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--min', type=int, default=100, help='least non-whitespace characters of a block to probe (default 100)')
    ap.add_argument('--proj', default=os.environ.get('PROJ', os.path.expanduser('~/lsernau/grh-lean/grh-compacter')))
    ap.add_argument('--src', default=None, help='source root used to name scratch files (default PROJ/src)')
    ap.add_argument('--lk', default=os.path.join(HERE, 'lk'))
    ap.add_argument('--tmp', default=None)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    a.src = a.src or os.path.join(a.proj, 'src')
    a.tmp = a.tmp or tempfile.mkdtemp(prefix='havescan_')
    os.makedirs(a.tmp, exist_ok=True)
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    for f in a.files:
        lines = open(f, encoding='utf-8').read().split('\n')
        if lines and lines[-1] == '':
            lines.pop()
        cands = candidates(lines, a.min)
        for rd in rounds(cands):
            res, rc = probe(f, lines, rd, a)
            for n, c in enumerate(rd):
                st, sug = res.get(n, ('ERR', 'no message'))
                row = '\t'.join([f, str(c['have'] + 1), str(c['chars']), st, sug])
                print(row, flush=True)
                if out:
                    out.write(row + '\n')
                    out.flush()


if __name__ == '__main__':
    main()
