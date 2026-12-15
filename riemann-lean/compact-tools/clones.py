#!/usr/bin/env python3
"""clones.py MODE SRCDIR [options]: software-engineering style clone survey of a Lean source tree (read only, nothing is compiled).

  lines SRC
      Repeated line sequences inside declarations: exact (indentation ignored) and shape (identifiers and numerals erased).
      For block lengths 2, 3, 4, 6, 10 lines it reports the share of the non-whitespace characters that sit in a repeated block
      and an upper bound for the saving if every block were kept once (all other copies replaced by nothing).
  decls SRC [--min-tokens 60] [--k 8] [--jac 0.5] [--overhead 25] [--show 8] [--out FILE]
      Near-duplicate (type-3) clones at declaration level: k-token shingles over the shape token stream, Jaccard clusters,
      estimated saving if each cluster became one general lemma plus one call per further member.
  binders SRC
      Runs of binders at the start of declaration headers that repeat in several declarations.

Use: python3 -I clones.py lines SRC | decls SRC | binders SRC.  Only the shape of the text matters; names are not compared."""
import os, re, sys, argparse, collections
import numpy as np

KW = set("""lemma theorem def by fun have show from at using with only if then else match let in obtain rcases rintro intro intros exact refine apply simp simp_all simpa rw rwa
grind aesop omega linarith nlinarith positivity norm_num field_simp ring ring_nf push_cast norm_cast exact_mod_cast constructor use ext funext congr gcongr calc
induction cases by_cases by_contra contrapose absurd specialize generalize subst unfold change convert peel filter_upwards peel module abel fun_prop
open variable namespace section end instance structure class where deriving noncomputable private protected abbrev attribute local scoped include omit
∀ ∃ → ← ↔ ∧ ∨ ¬ ∈ ∉ ⊆ ≤ ≥ < > = ≠ + - * / ^ ∑ ∏ ∫ ↦ ⟨ ⟩ ( ) [ ] { } , : ; . ! ? @ # $ | _""".split())
TOK = re.compile(r"[^\W\d][\w'.!?₀-₉ᵢⱼₖ]*|\d+(?:\.\d+)?|\S", re.U)
BLOCK_COMMENT = re.compile(r"/-.*?-/", re.S)
LINE_COMMENT = re.compile(r"--[^\n]*")
MODS = r"(?:private|protected|noncomputable|nonrec|partial|unsafe)"
DECL = re.compile(r"^(?:@\[[^\n]*?\]\s*)*(?:" + MODS + r"\s+)*(lemma|theorem|def|instance|abbrev|structure|class|inductive|example|opaque)\b")
MODONLY = re.compile(r"^(?:@\[[^\n]*\]|" + MODS + r")(?:\s+" + MODS + r")*\s*$")
WS = re.compile(r"\s+")


def lean_files(src):
    out = []
    for dp, dn, fs in os.walk(src):
        dn[:] = [d for d in dn if d != '.lake']
        out += [os.path.join(dp, f) for f in fs if f.endswith('.lean')]
    return sorted(out)


def strip_comments(t):
    t = BLOCK_COMMENT.sub(lambda m: '\n' * m.group().count('\n'), t)
    return LINE_COMMENT.sub('', t)


def norm(tok):
    if tok in KW:
        return tok
    c = tok[0]
    if c.isdigit():
        return 'N'
    if c.isalpha() or c == '_':
        return 'ID'
    return tok


def decl_chunks(text):
    """Split a file into top-level chunks (a column-0 line starts one).  Yields dicts with start line, kind (None for commands), name, lines."""
    out, cur, pending = [], None, []
    for i, ln in enumerate(text.split('\n'), 1):
        if ln and ln[0] not in ' \t':
            if MODONLY.match(ln):
                if cur is not None:
                    out.append(cur); cur = None
                pending.append((i, ln)); continue
            if cur is not None:
                out.append(cur)
            m = DECL.match(ln)
            kind = m.group(1) if m else None
            cur = dict(start=pending[0][0] if pending else i, kind=kind, lines=[p[1] for p in pending] + [ln])
            pending = []
        elif cur is not None:
            cur['lines'].append(ln)
    if cur is not None:
        out.append(cur)
    for c in out:
        while c['lines'] and not c['lines'][-1].strip():
            c['lines'].pop()
        toks = TOK.findall('\n'.join(c['lines'])) if c['kind'] else []
        j = next((n for n, t in enumerate(toks) if t in ('lemma', 'theorem', 'def', 'instance', 'abbrev', 'structure', 'class', 'inductive', 'example', 'opaque')), None)
        c['name'] = toks[j + 1] if j is not None and j + 1 < len(toks) and toks[j + 1][0].isalpha() else '_'
    return out


def rolling(a, N):
    B = np.uint64(0x9E3779B97F4A7C15)
    m = len(a) - N + 1
    h = np.zeros(m, dtype=np.uint64)
    for j in range(N):
        h = h * B + a[j:j + m] + np.uint64(1)
    return h


def mode_lines(src, args):
    files = lean_files(src)
    exact, shape = {}, {}
    ex, sh, ch, where, texts = [], [], [], [], []
    sep = 0
    for fi, p in enumerate(files):
        text = strip_comments(open(p, encoding='utf-8').read())
        for c in decl_chunks(text):
            if c['kind'] is None:
                continue
            for k, ln in enumerate(c['lines']):
                s = ln.strip()
                if not s:
                    continue
                ex.append(exact.setdefault(s, len(exact) + 1))
                sh.append(shape.setdefault(' '.join(norm(t) for t in TOK.findall(s)), len(shape) + 1))
                ch.append(len(WS.sub('', s))); where.append((fi, c['start'] + k)); texts.append(s)
            sep += 1
            ex.append(10_000_000 + sep); sh.append(10_000_000 + sep); ch.append(0); where.append(None); texts.append('')
    chars = np.array(ch, dtype=np.int64)
    tot = chars.sum()
    print(f'{len(files)} files, {sum(1 for w in where if w)} lines inside declarations, {tot} non-whitespace characters')
    for label, stream in (('exact lines', ex), ('shape lines (identifiers erased)', sh)):
        a = np.array(stream, dtype=np.uint64)
        print(f'\n## {label}\n\n| block length (lines) | repeated windows | characters in repeated blocks | share | upper bound of saving (all but one copy) | share |\n|---:|---:|---:|---:|---:|---:|')
        shown = None
        for N in (2, 3, 4, 6, 10):
            h = rolling(a, N)
            u, inv, cnt = np.unique(h, return_inverse=True, return_counts=True)
            mult = cnt[inv]
            pos = np.nonzero(mult >= 2)[0]
            mp = np.zeros(len(a), dtype=np.int64)
            for j in range(N):
                np.maximum.at(mp, pos + j, mult[pos])
            cov = mp >= 2
            cc = chars[cov].sum()
            sv = (chars[cov] * (1 - 1 / mp[cov])).sum()
            print(f'| {N} | {len(pos)} | {cc} | {100 * cc / tot:.2f} % | {sv:.0f} | {100 * sv / tot:.2f} % |')
            if N == 4:
                shown = (h, inv, cnt, N)
        h, inv, cnt, N = shown
        # most valuable repeated 4-line blocks, overlapping ones skipped
        first = {}
        for i, g in enumerate(inv):
            if cnt[g] >= 2 and g not in first:
                first[g] = i
        score = sorted(first.items(), key=lambda kv: -(cnt[kv[0]] - 1) * chars[kv[1]:kv[1] + N].sum())
        used, k = set(), 0
        print(f'\nTop repeated 4-line blocks ({label}):\n')
        for g, i in score:
            if any(x in used for x in range(i, i + N)):
                continue
            used.update(range(i, i + N)); k += 1
            locs = [where[x] for x in np.nonzero(inv == g)[0][:3]]
            print(f'- x{cnt[g]}, {chars[i:i + N].sum()} chars per copy, first at {os.path.relpath(files[locs[0][0]], src)}:{locs[0][1]}')
            for t in texts[i:i + N]:
                print('      ' + t[:110])
            if k >= args.show:
                break


def uf_clusters(n, ei, ej):
    par = list(range(n))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for a, b in zip(ei.tolist(), ej.tolist()):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[ra] = rb
    g = collections.defaultdict(list)
    for x in set(ei.tolist()) | set(ej.tolist()):
        g[find(x)].append(x)
    return list(g.values())


def mode_decls(src, args):
    files = lean_files(src)
    recs, ids, stream, cid = [], {}, [], []
    for fi, p in enumerate(files):
        text = strip_comments(open(p, encoding='utf-8').read())
        for c in decl_chunks(text):
            if c['kind'] is None:
                continue
            toks = TOK.findall('\n'.join(c['lines']))
            if len(toks) < args.min_tokens:
                continue
            r = dict(file=os.path.relpath(p, src), line=c['start'], name=c['name'], ntok=len(toks), text='\n'.join(c['lines']), first=len(stream))
            recs.append(r)
            for t in toks:
                stream.append(ids.setdefault(norm(t), len(ids) + 1)); cid.append(len(recs) - 1)
            stream.append(10_000_000); cid.append(-1)
    a = np.array(stream, dtype=np.uint64); cid = np.array(cid, dtype=np.int64)
    NC = len(recs); k = args.k
    all_tokens = sum(r['ntok'] for r in recs)
    print(f'{len(files)} files, {NC} declarations with >= {args.min_tokens} tokens ({all_tokens} tokens)')
    h = rolling(a, k)
    ok = (cid[:len(h)] >= 0) & (cid[:len(h)] == cid[k - 1:k - 1 + len(h)])
    H, C = h[ok], cid[:len(h)][ok]
    o = np.lexsort((H, C)); H, C = H[o], C[o]
    keep = np.ones(len(H), dtype=bool); keep[1:] = (H[1:] != H[:-1]) | (C[1:] != C[:-1])
    H, C = H[keep], C[keep]                       # one entry per (declaration, shingle)
    nsh = np.bincount(C, minlength=NC)
    o = np.lexsort((C, H)); Hs, Cs = H[o], C[o]
    b = np.flatnonzero(Hs[1:] != Hs[:-1]) + 1
    starts = np.r_[0, b]; sizes = np.diff(np.r_[starts, len(Hs)])
    CAP = args.cap
    print(f'{len(Hs)} (declaration, shingle) entries; shingles in more than {CAP} declarations are ignored: {int((sizes > CAP).sum())} of {len(sizes)} distinct shingles')
    keys = []
    for s in range(2, CAP + 1):
        st = starts[sizes == s]
        if len(st) == 0:
            continue
        M = Cs[st[:, None] + np.arange(s)]
        for i in range(s):
            for j in range(i + 1, s):
                keys.append(M[:, i] * NC + M[:, j])
    keys = np.concatenate(keys) if keys else np.zeros(0, dtype=np.int64)
    uk, shared = np.unique(keys, return_counts=True)
    pi, pj = uk // NC, uk % NC
    jac = shared / (nsh[pi] + nsh[pj] - shared)
    cont = shared / np.minimum(nsh[pi], nsh[pj])
    print(f'{len(uk)} declaration pairs share at least one shingle')
    sets = {}

    def shingle_set(i):
        if i not in sets:
            sets[i] = np.unique(H[C == i])
        return sets[i]

    print('\n| Jaccard threshold | clusters | member declarations | tokens in members | ideal saving (tokens) | share | realistic saving (tokens) | share |\n|---:|---:|---:|---:|---:|---:|---:|---:|')
    best = None
    for thr in (0.9, 0.7, 0.5):
        sel = jac >= thr
        cl = uf_clusters(NC, pi[sel], pj[sel])
        ideal = real = members = mtok = 0
        rows = []
        for g in cl:
            g = sorted(g, key=lambda x: -recs[x]['ntok'])
            m = g[0]; sm = shingle_set(m)
            si = sr = 0
            for x in g[1:]:
                common = len(np.intersect1d(sm, shingle_set(x), assume_unique=True))
                shared_tok = min(recs[x]['ntok'], common + k - 1) if common else 0
                si += shared_tok; sr += max(0, shared_tok - args.overhead)
            rows.append((sr, si, g))
            ideal += si; real += sr; members += len(g); mtok += sum(recs[x]['ntok'] for x in g)
        print(f'| {thr} | {len(cl)} | {members} | {mtok} | {ideal} | {100 * ideal / all_tokens:.2f} % | {real} | {100 * real / all_tokens:.2f} % |')
        if thr == args.jac:
            best = rows
    if best is None:
        sel = jac >= args.jac
        cl = uf_clusters(NC, pi[sel], pj[sel]); best = []
        for g in cl:
            g = sorted(g, key=lambda x: -recs[x]['ntok']); best.append((0, 0, g))
    best.sort(key=lambda r: (-r[0], -r[1]))
    print(f'\nLargest clusters at Jaccard >= {args.jac} (realistic saving, ideal saving, members):\n')
    out = open(args.out, 'w', encoding='utf-8') if args.out else None
    for n, (sr, si, g) in enumerate(best[:args.show]):
        names = ', '.join(f"{recs[x]['name']}({recs[x]['ntok']})" for x in g[:6]) + (' ...' if len(g) > 6 else '')
        print(f'- {len(g)} members, realistic {sr}, ideal {si}: {names}')
        print(f"      {recs[g[0]]['file']}:{recs[g[0]]['line']}")
        if out:
            out.write(f'==== cluster {n}: {len(g)} members, realistic {sr}, ideal {si}\n')
            for x in g[:4]:
                out.write(f"---- {recs[x]['file']}:{recs[x]['line']} {recs[x]['name']} ({recs[x]['ntok']} tokens)\n{recs[x]['text']}\n")
    if out:
        out.close()


def mode_binders(src, args):
    OPEN, CLOSE = '([{⦃', ')]}⦄'
    heads = []
    for p in lean_files(src):
        text = strip_comments(open(p, encoding='utf-8').read())
        for c in decl_chunks(text):
            if c['kind'] not in ('lemma', 'theorem', 'def', 'instance', 'abbrev'):
                continue
            toks = TOK.findall('\n'.join(c['lines']))
            j = next(n for n, t in enumerate(toks) if t in ('lemma', 'theorem', 'def', 'instance', 'abbrev'))
            i = j + 2 if toks[j + 1][0].isalpha() or toks[j + 1][0] == '_' else j + 1
            items = []
            while i < len(toks):
                t = toks[i]
                if t in OPEN:
                    d = 0; s = i
                    while i < len(toks):
                        d += (toks[i] in OPEN) - (toks[i] in CLOSE); i += 1
                        if d == 0:
                            break
                    items.append(tuple((x if args.exact else norm(x)) for x in toks[s:i]))
                elif t[0].isalpha() and t not in KW:
                    items.append((t if args.exact else 'ID',)); i += 1
                else:
                    break
            heads.append(items)
    allt = sum(len(it) for h in heads for it in h)
    print(f'{len(heads)} headers, {sum(len(h) for h in heads)} binders, {allt} binder tokens')
    for n in (1, 2, 3, 4, 6):
        cnt = collections.Counter()
        for h in heads:
            for s in range(len(h) - n + 1):
                cnt[tuple(h[s:s + n])] += 1
        rows = [(v, key) for key, v in cnt.items() if v >= args.minrun]
        cover = sum(v * sum(len(b) for b in key) for v, key in rows)
        save = sum((v - 1) * sum(len(b) for b in key) for v, key in rows)
        print(f'runs of {n} binders occurring >= {args.minrun} times: {len(rows)} kinds, {cover} tokens in them, saving bound {save}')
        for v, key in sorted(rows, key=lambda r: -(r[0] - 1) * sum(len(b) for b in r[1]))[:(8 if args.exact else 3)]:
            print(f'      x{v}: ' + ' '.join(' '.join(b) for b in key)[:150])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['lines', 'decls', 'binders'])
    ap.add_argument('src')
    ap.add_argument('--min-tokens', type=int, default=60)
    ap.add_argument('--k', type=int, default=8)
    ap.add_argument('--jac', type=float, default=0.5)
    ap.add_argument('--overhead', type=int, default=25)
    ap.add_argument('--cap', type=int, default=30)
    ap.add_argument('--show', type=int, default=8)
    ap.add_argument('--out')
    ap.add_argument('--exact', action='store_true', help='binders: keep the identifiers (default: erase them)')
    ap.add_argument('--minrun', type=int, default=3, help='binders: smallest number of occurrences listed')
    a = ap.parse_args()
    {'lines': mode_lines, 'decls': mode_decls, 'binders': mode_binders}[a.mode](a.src, a)
