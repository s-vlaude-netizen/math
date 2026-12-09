#!/usr/bin/env python3
"""semisplit.py -- replace the `;` between tactics (or do-items) by a line break, in a copy of a source tree, and prove that the parse did not change.

  semisplit.py run --src SRC --dst DST [--jobs 2] [--shard 12] [--only REL ...] [--list FILE] [--report TSV] [--full]
  semisplit.py selftest

Why this is safe.  Lean reads `tac1; tac2` and `tac1⏎tac2` (the second item in the column of the first one) as the same tactic sequence: `sepByIndent` takes a
`;` or a line break before an item in the column where the sequence started.  `SemiSites.lean` (run by `lean --run`) parses a file with the project's own
imports, as Lean does, and prints for every `;` the column of the first item of the sequence it separates; this script replaces the `;` and the blanks around
it by a line break and that many spaces.  Then `SemiSites.lean --canon` parses the edited file again and prints a fingerprint of every command's syntax tree
that leaves out the separators; the fingerprints of the original and of the edited file must agree command by command.  A command whose fingerprint
changed is put back (all its `;`), and the file is checked again.  Equal syntax trees elaborate in the same way, so the edit changes the layout only; the
full rebuild and the kernel checks of the final tree are still the real test.

Nothing is touched in SRC.  DST gets a copy of every file that changed (path relative to SRC, same name).  The non-whitespace characters saved are the number
of `;` replaced.  Sites that are left alone: `;` followed by a comment, a closing bracket, or the end of the block; `;` that does not separate a tactic/do
sequence (term-level `have x := v; body`, listed in the report); a `;` whose first item has no position.
"""
import argparse, collections, concurrent.futures, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
LK = os.path.join(HERE, 'lk')
TOOL = os.path.join(HERE, 'SemiSites.lean')


def nonws(s):
    return len(''.join(s.split()))


def list_files(src):
    out = []
    for dp, dn, fn in os.walk(src):
        dn.sort()
        for f in sorted(fn):
            if f.endswith('.lean'):
                out.append(os.path.relpath(os.path.join(dp, f), src))
    return out


def has_semi(text):
    return re.search(r'(?<!<);(?!>)', text) is not None


def run_tool(paths, canon=True, full=False, timeout=7200):
    """run SemiSites.lean on the files; returns {path: dict(sites=[...], unclassified=[...], canon=[...], error=str|None)}"""
    cmd = [LK, 'env', 'lean', '--run', TOOL] + (['--canon'] if canon else []) + (['--full'] if full else []) + list(paths)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    res, cur = {}, None
    for line in p.stdout.split('\n'):
        f = line.split('\t')
        if f[0] == 'F':
            cur = res[f[1]] = dict(sites=[], unclassified=[], canon=[], error=None)
        elif f[0] == 'S' and cur is not None:
            cur['sites'].append((int(f[1]), int(f[2]), int(f[3]), int(f[4]), f[5]))
        elif f[0] == 'U' and cur is not None:
            cur['unclassified'].append((int(f[1]), int(f[2])))
        elif f[0] == 'C' and cur is not None:
            cur['canon'].append((int(f[1]), f[2]))
        elif f[0] == 'E':
            res[f[1]] = dict(sites=[], unclassified=[], canon=[], error=f[2] if len(f) > 2 else '?')
        elif f[0] == 'D':
            cur = None
    for q in paths:
        if q not in res:
            res[q] = dict(sites=[], unclassified=[], canon=[], error='no output (tool died?): ' + p.stderr[-300:])
    return res


def line_starts(text):
    offs, o = [0], 0
    for l in text.split('\n')[:-1]:
        o += len(l) + 1
        offs.append(o)
    return offs


TERM_KINDS = {'Lean.Parser.Term.have', 'Lean.Parser.Term.let', 'Lean.Parser.Term.suffices', 'Lean.Parser.Term.let_fun', 'Lean.Parser.Term.letrec',
              'Lean.Parser.Term.show_', 'Lean.Parser.Term.let_delayed', 'Lean.Parser.Term.let_tmp'}


def allowed_kind(kind):
    """the `;` of a tactic, conv or do sequence, or of a term-level `have`/`let`/`suffices`; not, for example, the row separator of `!![1, 2; 3, 4]`"""
    return kind.endswith('Seq1Indented') or kind == 'doSeq' or kind in TERM_KINDS


def plan(text, sites):
    """edits (start, end, replacement, line) for the `;` sites; and a list of (line, why) for the sites that are left alone"""
    offs = line_starts(text)
    edits, left = [], []
    for (ln, col, sl, sc, kind) in sites:
        if not allowed_kind(kind):
            left.append((ln, f'`;` in a {kind.rsplit(".", 1)[-1]}'))
            continue
        if sc < 0:
            left.append((ln, 'no position for the first item'))
            continue
        if ln - 1 >= len(offs):
            left.append((ln, 'line out of range'))
            continue
        p = offs[ln - 1] + col
        if p >= len(text) or text[p] != ';':
            left.append((ln, 'no `;` at the reported position'))
            continue
        # blanks before the `;`
        a = p
        while a > 0 and text[a - 1] in ' \t':
            a -= 1
        if a == 0 or text[a - 1] == '\n':
            left.append((ln, '`;` at the start of a line'))
            continue
        # whitespace after the `;`, up to the next token
        b = p + 1
        while b < len(text) and text[b] in ' \t\n':
            b += 1
        if b >= len(text):
            left.append((ln, '`;` at the end of the file'))
            continue
        nxt = text[b:b + 2]
        if nxt.startswith('--') or nxt == '/-':
            left.append((ln, 'comment after the `;`'))
            continue
        if text[b] in ')]}⟩⦄':
            left.append((ln, 'closing bracket after the `;`'))
            continue
        edits.append((a, b, '\n' + ' ' * sc, ln))
    return edits, left


def apply_edits(text, edits):
    for a, b, r, _ in sorted(edits, reverse=True):
        text = text[:a] + r + text[b:]
    return text


def command_of_line(canon_old, ln):
    """index of the command (of the original file) that contains line `ln`: the last command that starts at or before it"""
    idx = -1
    for i, (sl, _) in enumerate(canon_old):
        if sl <= ln:
            idx = i
        else:
            break
    return idx


def strip_check(old, new, n_replaced):
    """the new text equals the old one with whitespace and the replaced `;` removed"""
    a = ''.join(old.split())
    b = ''.join(new.split())
    return len(a) - len(b) == n_replaced and a.replace(';', '') == b.replace(';', '') and a.count(';') - b.count(';') == n_replaced


def shards(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]


def run(args):
    src = os.path.abspath(os.path.expanduser(args.src))
    dst = os.path.abspath(os.path.expanduser(args.dst))
    if args.list:
        rels = [l.strip() for l in open(args.list, encoding='utf-8') if l.strip()]
    elif args.only:
        rels = list(args.only)
    else:
        rels = [r for r in list_files(src) if has_semi(open(os.path.join(src, r), encoding='utf-8').read())]
    t0 = time.time()
    print(f'{len(rels)} files with a `;` (of the {len(list_files(src))} below {src})', flush=True)
    paths = [os.path.join(src, r) for r in rels]

    # stage 1: sites and fingerprints of the original files
    info = {}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as ex:
        futs = {ex.submit(run_tool, sh, True, args.full): sh for sh in shards(paths, args.shard)}
        for fu in concurrent.futures.as_completed(futs):
            info.update(fu.result())
            print(f'  stage 1: {len(info)}/{len(paths)} files, {time.time() - t0:.0f}s', flush=True)

    # plan the edits
    texts, work = {}, {}
    for r, pth in zip(rels, paths):
        i = info[pth]
        texts[r] = open(pth, encoding='utf-8').read()
        if i['error']:
            work[r] = None
            continue
        edits, left = plan(texts[r], i['sites'])
        work[r] = dict(edits=edits, left=left, unclassified=i['unclassified'], canon=i['canon'], dropped=set())

    def write_new(r):
        w = work[r]
        edits = [e for e in w['edits'] if command_of_line(w['canon'], e[3]) not in w['dropped']]
        new = apply_edits(texts[r], edits) if edits else texts[r]
        w['final'] = edits
        w['new'] = new
        if edits:
            assert strip_check(texts[r], new, len(edits)), r
            out = os.path.join(dst, r)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8').write(new)
        else:
            out = os.path.join(dst, r)
            if os.path.exists(out):
                os.remove(out)
        return out

    todo = [r for r in rels if work[r] and work[r]['edits']]
    for r in todo:
        write_new(r)

    # stage 2: fingerprints of the edited files; commands that changed are put back
    for rnd in range(4):
        check = [r for r in todo if work[r]['final']]
        if not check:
            break
        newinfo = {}
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as ex:
            futs = [ex.submit(run_tool, sh, True, args.full) for sh in shards([os.path.join(dst, r) for r in check], args.shard)]
            for fu in concurrent.futures.as_completed(futs):
                newinfo.update(fu.result())
        bad_files = 0
        for r in check:
            w = work[r]
            ni = newinfo[os.path.join(dst, r)]
            old = w['canon']
            if ni['error'] or len(ni['canon']) != len(old):
                # structure changed: give the whole file up
                w['dropped'] = set(range(-1, len(old) + 1))
                w['why'] = 'error or different number of commands: ' + (ni['error'] or f'{len(old)} vs {len(ni["canon"])}')
                bad_files += 1
            else:
                diff = {i for i, (a, b) in enumerate(zip(old, ni['canon'])) if a[1] != b[1]}
                if diff:
                    w['dropped'] |= diff
                    bad_files += 1
            write_new(r)
        print(f'  stage 2, round {rnd}: {len(check)} files checked, {bad_files} with a changed fingerprint, {time.time() - t0:.0f}s', flush=True)
        if not bad_files:
            break
    else:
        print('  stage 2 did not converge; the files still listed as changed below are NOT verified', flush=True)

    # report
    tot_sites = tot_edits = 0
    reasons = collections.Counter()
    rows = []
    for r in rels:
        w = work[r]
        if w is None:
            rows.append((r, 'ERROR', info[os.path.join(src, r)]['error']))
            continue
        n_sites = len(w['edits']) + len(w['left'])
        n_final = len(w.get('final', []))
        tot_sites += n_sites
        tot_edits += n_final
        for _, why in w['left']:
            reasons[why] += 1
        reasons['term-level or unclassified `;`'] += len(w['unclassified'])
        reasons['put back (fingerprint changed)'] += len(w['edits']) - n_final
        rows.append((r, n_final, len(w['edits']), len(w['left']), len(w['unclassified'])))
    if args.report:
        with open(args.report, 'w', encoding='utf-8') as f:
            for row in rows:
                f.write('\t'.join(str(x) for x in row) + '\n')
    print(f'{tot_edits} `;` replaced by a line break in {sum(1 for r in rels if work[r] and work[r].get("final"))} files ({time.time() - t0:.0f}s)')
    for k, v in reasons.most_common():
        print(f'  left alone: {v:6d}  {k}')
    errs = [x for x in rows if x[1] == 'ERROR']
    if errs:
        print(f'{len(errs)} files could not be processed:')
        for e in errs[:10]:
            print('  ', e[0], e[2][:150])


def selftest():
    text = 'theorem t : True := by\n  constructor; exact hp ;  exact hq\nexample := by try simp; trivial\n'
    sites = [(2, 13, 2, 2, 'x'), (2, 24, 2, 2, 'x'), (3, 22, 3, 18, 'x')]
    edits, left = plan(text, sites)
    assert not left, left
    new = apply_edits(text, edits)
    assert new == 'theorem t : True := by\n  constructor\n  exact hp\n  exact hq\nexample := by try simp\n                  trivial\n', repr(new)
    assert strip_check(text, new, 3)
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--src', required=True)
    r.add_argument('--dst', required=True)
    r.add_argument('--jobs', type=int, default=2)
    r.add_argument('--shard', type=int, default=1, help='files per Lean process; keep 1 (a second import of Mathlib in one process can fail)')
    r.add_argument('--only', nargs='*')
    r.add_argument('--list')
    r.add_argument('--report')
    r.add_argument('--full', action='store_true')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        selftest()
    else:
        run(a)


if __name__ == '__main__':
    main()
