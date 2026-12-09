#!/usr/bin/env python3
"""autoapply.py --hits HITS.tsv --out R3SRC [--only SUBSTR ...] [--min-saved N] [--dry]

Applies the HIT rows of autohave.py (one automation call instead of a long `have ... := by <block>`) to a COPY of the tree (R3SRC, a copy of the verified
src folder; the project under verification is not touched), after group-testing the edits of each file with the isolated compile and the certificate of
golf.whole_file_verify (the constants of the module must be the same as in the verified build; proofs of theorems are not compared, definitions are).
A file's edits are tried together first, then in halves (lintfix.group_test).  Output, one line per file: edits planned / accepted, characters saved."""
import argparse, collections, os, re, shutil, sys, tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import golf, havescan, lintfix

PROJ_SRC = os.path.join(golf.PROJ, 'src')


def nonws(s):
    return len(''.join(s.split()))


from cand_filter import typed, strict


def edits_for(text, hits):
    """hits: {have line (1-based): (chars, replacement)}.  Edits are (start, end, text, kind) in characters, as lintfix.apply_edits wants them."""
    lines = text.split('\n')
    starts = [0]
    for l in lines:
        starts.append(starts[-1] + len(l) + 1)
    cands = {c['have'] + 1: c for c in havescan.candidates(lines, 1)}
    edits, taken = [], []
    for hl in sorted(hits, key=lambda h: (cands[h]['b0'], -cands[h]['b1']) if h in cands else (10 ** 9, 0)):
        c = cands.get(hl)
        if c is None or not typed(lines, c) or not strict(lines, c):
            continue
        if any(t0 <= c['b0'] and c['b1'] <= t1 and (t0, t1) != (c['b0'], c['b1']) for t0, t1 in taken):
            continue                                            # nested in a block that is replaced as a whole
        chars, alt = hits[hl]
        hdr = c['hdr']
        k0 = lines[hdr].index(':= by') + len(':= by')
        end = min(starts[c['b1']] - 1, len(text)) if c['b1'] < len(lines) else len(text.rstrip('\n'))
        if alt.startswith('exact?: exact '):
            s0 = starts[hdr] + k0 - len('by')
            repl = alt[len('exact?: exact '):]
        elif alt.startswith('exact?: '):
            s0 = starts[hdr] + k0
            repl = ' ' + alt[len('exact?: '):]
        else:
            s0 = starts[hdr] + k0
            repl = ' ' + alt
        edits.append((s0, end, repl, 'auto'))
        taken.append((c['b0'], c['b1']))
    return edits


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--hits', required=True)
    ap.add_argument('--out', required=True, help='copy of the verified src folder that receives the accepted edits')
    ap.add_argument('--only', nargs='*', default=None)
    ap.add_argument('--min-saved', type=int, default=8)
    ap.add_argument('--budget', type=int, default=12)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if not os.path.isdir(a.out):
        shutil.copytree(PROJ_SRC, a.out)
    per = collections.defaultdict(dict)
    for l in open(a.hits, encoding='utf-8'):
        f = l.rstrip('\n').split('\t')
        if len(f) >= 5 and f[3] == 'HIT':
            per[f[0]][int(f[1])] = (int(f[2]), f[4])
    total = 0
    logf = open(os.path.join(a.out, '..', 'autoapply.log'), 'a')
    for path, hits in sorted(per.items()):
        if a.only and not any(o in path for o in a.only):
            continue
        rel = os.path.relpath(path, PROJ_SRC)[:-5]
        mine = os.path.join(a.out, rel + '.lean')
        text = open(mine, encoding='utf-8').read()
        edits = [e for e in edits_for(open(path, encoding='utf-8').read(), hits)]
        # the hits' line numbers refer to the verified file; the copy has not been changed yet unless this script ran before: use the verified text as the base
        base_text = open(path, encoding='utf-8').read()
        if text != base_text:
            print(f'SKIP {rel}: the copy differs from the verified file (edited before)')
            continue
        edits = [e for e in edits if nonws(base_text[e[0]:e[1]]) - nonws(e[2]) >= a.min_saved]
        if not edits:
            continue
        if a.dry:
            for e in edits:
                print(f'WOULD {rel}: {nonws(base_text[e[0]:e[1]]) - nonws(e[2]):+d}  {e[2][:100]!r}')
            continue
        acc, tries = lintfix.group_test(golf, mine, base_text, edits, rel, logf, [], a.budget)
        done = [edits[i] for i in acc]
        new = lintfix.apply_edits(base_text, done) if done else base_text
        saved = nonws(base_text) - nonws(new)
        if done:
            open(mine, 'w', encoding='utf-8').write(new)
        total += saved
        print(f'{rel}: {len(done)}/{len(edits)} accepted in {tries} compile(s), saved {saved}', flush=True)
        logf.write(f'{rel}: {len(done)}/{len(edits)} accepted in {tries} compile(s), saved {saved}\n')
        logf.flush()
    print('total saved:', total)


if __name__ == '__main__':
    main()
