#!/usr/bin/env python3
"""hoist.py: move binder lists that several declarations of a file repeat verbatim into one `variable` line (round 3; an idea of Ahalikai's edition).

    hoist.py plan  SRC [--min N]            text only: the candidates per file and the tokens they would save
    hoist.py run   SRC --out DST ...        (added below) each file's candidates are tried with the isolated compile and the certificate of `golf`

A candidate is a binder prefix P (the binder groups `{..}`, `[..]`, `(..)`, `⦃..⦄` that stand right after the name of a declaration) that k >= 2 declarations of one
scope (namespace / section) share token for token, and every named binder of which occurs again in the rest of each of those declarations (so that Lean includes the
variable: a variable that is not mentioned is left out of a theorem, and the type would change).  The edit deletes P in the k declarations and writes `variable P` before
the first one.  Declarations of the same scope after it that mention a variable of the same name would see the new variable, so when the group is not at the end of its
scope the group is wrapped in `section ... end` (two more tokens) if it is contiguous.  The certificate (OleanDiff: same constants, alpha-equivalent types) decides.

Saved tokens of a candidate: k*|P| - |P| - 1 (the `variable` keyword), minus 2 for a wrapper."""
import argparse, collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts

OPEN = {'{': '}', '[': ']', '(': ')', '⦃': '⦄'}
CLOSE = set(OPEN.values()) | {'⟩'}
DECL = {'theorem', 'lemma', 'def', 'abbrev', 'instance'}
MODS = {'private', 'protected', 'noncomputable', 'partial', 'unsafe', 'nonrec', 'local', 'scoped'}


class Tok:
    __slots__ = ('t', 's', 'e')

    def __init__(self, t, s, e):
        self.t, self.s, self.e = t, s, e


def lex(text):
    return [Tok(m.group(0), m.start(), m.end()) for m in ts.TOKEN.finditer(text)]


def match_close(toks, i):
    """index of the token that closes the bracket opened at toks[i] (any of ( [ { ⦃ ⟨ and their closers, nested)"""
    depth = 0
    for j in range(i, len(toks)):
        t = toks[j].t
        if t in OPEN or t == '⟨' or t == '@[':
            depth += 1
        elif t in CLOSE:
            depth -= 1
            if depth == 0:
                return j
    return -1


def binder_groups(toks, i):
    """consecutive binder groups starting at toks[i]: list of (first index, last index)"""
    out = []
    while i < len(toks) and toks[i].t in OPEN:
        if toks[i].t == '(' and i + 1 < len(toks) and toks[i + 1].t == 'priority':
            break
        j = match_close(toks, i)
        if j < 0:
            break
        out.append((i, j))
        i = j + 1
    return out


def declarations(text, toks):
    """list of dicts: kind, name, kw (token index of the keyword), groups, end (token index of the end of the declaration), scope (id of the innermost scope), mods_start"""
    scope_stack, scope_id, nid = [0], 0, 0
    starts = []
    cmds = []                                   # (index, kind) of scope commands and declaration keywords
    for i, tk in enumerate(toks):
        t = tk.t
        prev = toks[i - 1].t if i else ''
        if t in ('namespace', 'section', 'mutual') and prev != 'noncomputable' or (t == 'section' and prev == 'noncomputable'):
            cmds.append((i, 'push'))
        elif t == 'end':
            cmds.append((i, 'pop'))
        elif t in DECL and prev != 'deriving':
            cmds.append((i, 'decl'))
    decls = []
    stack = [0]
    nid = 0
    for k, (i, kind) in enumerate(cmds):
        if kind == 'push':
            nid += 1
            stack.append(nid)
        elif kind == 'pop':
            if len(stack) > 1:
                stack.pop()
        else:
            tk = toks[i]
            j = i + 1
            name = None
            if tk.t != 'instance' or (j < len(toks) and re.match(r'[^\W\d]', toks[j].t) and toks[j].t not in ('priority',)):
                name = toks[j].t if j < len(toks) else None
                j += 1
            groups = binder_groups(toks, j)
            nxt = cmds[k + 1][0] if k + 1 < len(cmds) else len(toks)
            decls.append(dict(kind=tk.t, name=name, kw=i, groups=groups, end=nxt, scope=stack[-1], depth=len(stack), idx=len(decls)))
    return decls


def plan_file(text, minsave=1):
    """candidate hoists of one file: list of dicts(P (tuple of token strings), members (indices of declarations), save, contiguous)"""
    toks = lex(text)
    ds = declarations(text, toks)
    # named binders of a group, to check that they are mentioned again
    def names(g):
        i, j = g
        inner = [t.t for t in toks[i + 1:j]]
        if toks[i].t == '[':
            return []                     # instance binders come with their dependencies
        out = []
        for t in inner:
            if t in (':', ':=') or t in OPEN or t in CLOSE:
                break
            if re.match(r'[^\W\d]', t):
                out.append(t)
        return out
    cands = []
    by_scope = collections.defaultdict(list)
    for d in ds:
        if d['groups'] and d['kind'] != 'instance':       # unnamed instances: binders follow the keyword; named ones are handled like theorems
            by_scope[d['scope']].append(d)
        elif d['groups']:
            by_scope[d['scope']].append(d)
    for scope, lst in by_scope.items():
        live = list(lst)
        while True:
            cnt = collections.defaultdict(list)
            for d in live:
                gt = [tuple(t.t for t in toks[a:b + 1]) for a, b in d['groups']]
                for j in range(1, len(gt) + 1):
                    cnt[tuple(gt[:j])].append(d)
            best = None
            for P, mem in cnt.items():
                if len(mem) < 2:
                    continue
                ntok = sum(len(g) for g in P)
                # every named binder must occur again in the rest of each member
                ok = True
                for d in mem:
                    a0 = d['groups'][len(P) - 1][1] + 1
                    stop = d['end']
                    if d['kind'] in ('theorem', 'lemma'):        # a theorem includes a variable only if its signature mentions it
                        for q in range(a0, d['end']):
                            if toks[q].t in (':=', 'where') or (toks[q].t == '|' and toks[q - 1].t != '('):
                                stop = q
                                break
                    rest = {t.t for t in toks[a0:stop]}
                    for g in d['groups'][:len(P)]:
                        if any(n not in rest for n in names(g)):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                save = (len(mem) - 1) * ntok - 1
                if best is None or save > best[0]:
                    best = (save, P, mem)
            if best is None or best[0] < minsave:
                break
            save, P, mem = best
            idxs = sorted(d['idx'] for d in mem)
            contiguous = idxs == list(range(idxs[0], idxs[-1] + 1))
            last_in_scope = all(d['idx'] <= idxs[-1] for d in ds if d['scope'] == scope)
            cands.append(dict(P=P, members=idxs, save=save - (0 if (last_in_scope or True) else 2), contiguous=contiguous, scope=scope, last=last_in_scope))
            live = [d for d in live if d['idx'] not in set(idxs)]
    return toks, ds, cands


# ------------------------------------------------------------------ edits
PREFIX_CMDS = {'omit', 'include', 'open', 'set_option', 'variable', 'attribute', 'local', 'scoped'}


def command_start(text, toks, kw):
    """offset where the command of the declaration keyword toks[kw] begins: before modifiers, attributes and `omit/include/open/set_option ... in` prefixes"""
    j = kw - 1
    while j >= 0:
        t = toks[j].t
        if t in MODS:
            j -= 1
        elif t == ']':
            d, q = 0, j
            while q >= 0:
                if toks[q].t == ']':
                    d += 1
                elif toks[q].t in ('@[', '['):
                    d -= 1
                    if d == 0:
                        break
                q -= 1
            if q >= 0 and toks[q].t == '@[':
                j = q - 1
            else:
                break
        elif t == 'in':
            q = j - 1
            while q >= 0 and j - q < 80 and toks[q].t not in PREFIX_CMDS and toks[q].t not in DECL and toks[q].t != ':=':
                q -= 1
            if q >= 0 and toks[q].t in ('omit', 'include', 'open', 'set_option', 'variable'):
                j = q - 1
            else:
                break
        else:
            break
    off = toks[j + 1].s if j + 1 < len(toks) else len(text)
    return off


def line_start_if_alone(text, off):
    """off moved to the start of its line when only blanks precede it there"""
    b = text.rfind('\n', 0, off) + 1
    return b if not text[b:off].strip() else off


def del_span(text, a, z):
    """the span [a, z) widened for deletion: the blanks before it go too; when that leaves a blank line, the whole line goes"""
    b = a
    while b > 0 and text[b - 1] in ' \t':
        b -= 1
    y = z
    while y < len(text) and text[y] in ' \t':
        y += 1
    if (b == 0 or text[b - 1] == '\n') and (y >= len(text) or text[y] == '\n'):
        return b, min(len(text), y + 1)
    return b, z


def ins_at(text, off, body):
    """(position, text) that inserts the lines `body` (ending in a newline) before the command that starts at off"""
    b = text.rfind('\n', 0, off) + 1
    if not text[b:off].strip():
        return b, body
    return off, '\n' + body


def edits_for(text, toks, ds, cands_all, cmds_after=None):
    """edit list [(start, end, replacement)] for a set of candidates (all of them applied together)"""
    edits = []
    for c in cands_all:
        mem = [ds[i] for i in c['members']]
        if c.get('kind') == 'omit':
            for d, sp in zip(mem, c['spans']):
                b, z = del_span(text, toks[sp[0][0]].s, toks[sp[-1][1]].e)
                edits.append((b, z, ''))
            off = toks[c['spans'][0][0][0]].s
            body = ''.join(' '.join(text[toks[a].s:toks[j - 1].e].split()) + '\n' for a, j in c['spans'][0])    # the original spelling of the commands, `in` left off
            pos, ins = ins_at(text, off, ('section\n' if c.get('wrap') else '') + body)
            edits.append((pos, pos, ins))
            if c.get('wrap'):
                pos, ins = ins_at(text, c.get('next_off'), 'end\n')
                edits.append((pos, pos, ins))
            continue
        ng = len(c['P'])
        for d in mem:
            b, z = del_span(text, toks[d['groups'][0][0]].s, toks[d['groups'][ng - 1][1]].e)
            edits.append((b, z, ''))
        first = mem[0]
        p_text = text[toks[first['groups'][0][0]].s: toks[first['groups'][ng - 1][1]].e]
        p_text = ' '.join(p_text.split())
        off = command_start(text, toks, first['kw'])
        wrap = c.get('wrap')
        pos, ins = ins_at(text, off, ('section\n' if wrap else '') + 'variable ' + p_text + '\n')
        edits.append((pos, pos, ins))
        if wrap:
            pos, ins = ins_at(text, c.get('next_off'), 'end\n')
            edits.append((pos, pos, ins))
    return edits


def prefix_cmds(toks, kw, text):
    """leading `omit ... in` / `include ... in` commands of the declaration whose keyword is toks[kw]: list of (first token index, index of the `in`)"""
    off = command_start(text, toks, kw)
    i = next((q for q, t in enumerate(toks) if t.s >= off), kw)
    out = []
    while i < kw and toks[i].t in ('omit', 'include'):
        j, depth = i, 0
        while j < kw:
            t = toks[j].t
            if t in OPEN or t == '@[':
                depth += 1
            elif t in CLOSE:
                depth -= 1
            elif t == 'in' and depth == 0:
                break
            j += 1
        if j >= kw or toks[j].t != 'in':
            break
        out.append((i, j))
        i = j + 1
    return out


def plan_omit(text, minsave=1):
    """runs of >= 2 adjacent declarations of one scope that carry the same `omit/include ... in` prefix commands: the prefix is written once, in a `section`"""
    toks = lex(text)
    ds = declarations(text, toks)
    pre = [prefix_cmds(toks, d['kw'], text) for d in ds]
    sig = [tuple(tuple(t.t for t in toks[a:b]) for a, b in p_) for p_ in pre]
    cands = []
    i = 0
    while i < len(ds):
        if not sig[i]:
            i += 1
            continue
        j = i + 1
        while j < len(ds) and sig[j] == sig[i] and ds[j]['scope'] == ds[i]['scope']:
            j += 1
        k = j - i
        if k >= 2:
            ntok = sum(len(c) + 1 for c in sig[i])
            hoisted = sum(len(c) for c in sig[i])
            last = all(d['idx'] <= j - 1 for d in ds if d['scope'] == ds[i]['scope'])
            save = k * ntok - hoisted - (0 if last else 2)
            if save >= minsave:
                cands.append(dict(kind='omit', P=sig[i], members=list(range(i, j)), save=save, contiguous=True, scope=ds[i]['scope'], last=last,
                                  wrap=not last, spans=[pre[m] for m in range(i, j)]))
        i = j
    return toks, ds, cands


def apply_edits(text, edits):
    out = text
    for k, (s, e, r) in sorted(enumerate(edits), key=lambda x: (x[1][0], x[1][1], x[0]), reverse=True):
        out = out[:s] + r + out[e:]
    return out


def prepare(text, minsave=1, kind='hoist'):
    toks, ds, cands = plan_omit(text, minsave) if kind == 'omit' else plan_file(text, minsave)
    # next command offsets for wrappers
    cmds = sorted([(d['kw'], 'decl') for d in ds])
    for c in cands:
        last = ds[c['members'][-1]]
        c['wrap'] = (not c['last']) and c['contiguous']
        if c.get('kind') == 'omit':
            c['wrap'] = not c['last']
        nxt_decls = [d for d in ds if d['idx'] > last['idx']]
        if nxt_decls:
            c['next_off'] = command_start(text, toks, nxt_decls[0]['kw'])
        else:
            c['next_off'] = len(text)
            c['wrap'] = False
        if c['wrap'] and c.get('kind') != 'omit':
            c['save'] -= 2
    cands = [c for c in cands if c['save'] >= minsave]
    return toks, ds, cands


def check_tokens(text, new):
    """sanity: the new text lexes to the old tokens minus the hoisted binder tokens plus the `variable` lines (net change reported)"""
    a = [t.t for t in lex(text)]
    b = [t.t for t in lex(new)]
    return len(a) - len(b)


# ------------------------------------------------------------------ verification
def verify(path, rel, text, cands, toks, ds, log, budget=10):
    """group test: all candidates together, then halves; returns the accepted candidates"""
    import golf
    queue, accepted, tries = [list(range(len(cands)))], [], 0
    while queue and tries < budget:
        grp = queue.pop(0)
        cur = [cands[i] for i in sorted(accepted + grp)]
        new = apply_edits(text, edits_for(text, toks, ds, cur))
        tries += 1
        if golf.whole_file_verify(path, new, log=log, rel=rel):
            accepted += grp
            continue
        if len(grp) > 1:
            h = len(grp) // 2
            queue = [grp[:h], grp[h:]] + queue
        elif cands[grp[0]].get('wrap') is False and cands[grp[0]]['contiguous'] and not cands[grp[0]]['last']:
            pass
    return [cands[i] for i in sorted(accepted)], tries


def work(job):
    path, rel, out, kind = job
    import io
    text = open(path, encoding='utf-8').read()
    log = io.StringIO()
    if ts.strip_comments(text) != text:
        return rel, 0, 0, 0, 'has comments'
    toks, ds, cands = prepare(text, 1, kind)
    if not cands:
        return rel, 0, 0, 0, 'no candidates'
    acc, tries = verify(path, rel, text, cands, toks, ds, log)
    saved = sum(c['save'] for c in acc)
    if acc:
        new = apply_edits(text, edits_for(text, toks, ds, acc))
        dst = path if out is None else os.path.join(out, rel + '.lean')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'w', encoding='utf-8').write(new)
        got = check_tokens(text, new)
        return rel, len(cands), len(acc), saved, f'{tries} compiles; tokens saved {got}'
    return rel, len(cands), 0, 0, f'{tries} compiles, nothing accepted'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'run', 'show'])
    ap.add_argument('src')
    ap.add_argument('--min', type=int, default=1)
    ap.add_argument('--show', type=int, default=0)
    ap.add_argument('--out', default=None, help='run: folder that receives the accepted files (same layout as SRC); without it the files of SRC are changed in place')
    ap.add_argument('--kind', choices=['hoist', 'omit'], default='hoist')
    ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--only', default=None, help='run/show: only this module, e.g. Lib.Shimura.IntegralModel.NeatLevel')
    ap.add_argument('--results', default=None)
    a = ap.parse_args()
    root = os.path.expanduser(a.src)
    files = ts.reachable(root)
    if a.cmd == 'show':
        p = files[a.only]
        text = open(p, encoding='utf-8').read()
        toks, ds, cands = prepare(text, 1, a.kind)
        new = apply_edits(text, edits_for(text, toks, ds, cands))
        import difflib
        sys.stdout.writelines(difflib.unified_diff(text.splitlines(True), new.splitlines(True), a.only, a.only + ' (hoisted)', n=1))
        print(f'tokens saved (counted by the lexer): {check_tokens(text, new)}; estimate {sum(c["save"] for c in cands)}')
        return
    if a.cmd == 'run':
        import multiprocessing
        out = os.path.expanduser(a.out) if a.out else None
        mods = [m for m in files if (a.only is None or m == a.only)]
        done_before = set()
        if a.results and os.path.exists(os.path.expanduser(a.results)):
            done_before = {l.split('\t')[0] for l in open(os.path.expanduser(a.results), encoding='utf-8')}
        jobs = [(files[m], m.replace('.', '/'), out, a.kind) for m in mods if m.replace('.', '/') not in done_before]
        print(f'{len(jobs)} files to do ({len(done_before)} done before)', flush=True)
        res = []
        with multiprocessing.Pool(a.jobs) as pool:
            for r in pool.imap_unordered(work, jobs):
                res.append(r)
                line = '\t'.join(str(x) for x in r)
                print(line, flush=True)
                if a.results:
                    open(os.path.expanduser(a.results), 'a', encoding='utf-8').write(line + '\n')
        print('accepted candidates:', sum(r[2] for r in res), ' estimated tokens saved:', sum(r[3] for r in res))
        return
    tot = tot_c = nfile = nc = nc_c = 0
    rows = []
    for mod, p in files.items():
        text = open(p, encoding='utf-8').read()
        if ts.strip_comments(text) != text:
            continue
        toks, ds, cands = prepare(text, a.min, a.kind)
        s = sum(c['save'] for c in cands)
        sc = sum(c['save'] for c in cands if c['contiguous'])
        if cands:
            nfile += 1
            nc += len(cands)
            nc_c += sum(1 for c in cands if c['contiguous'])
        tot += s
        tot_c += sc
        rows.append((s, mod, cands))
    print(f'{nfile} files with candidates, {nc} candidates ({nc_c} contiguous); tokens saved: {tot} (all, wrappers counted), {tot_c} (contiguous only)')
    rows.sort(reverse=True, key=lambda r: r[0])
    for s, mod, cands in rows[:a.show]:
        print(f'{s:5d} {mod}')
        for c in cands:
            print('       ', c['save'], len(c['members']), 'decls', 'contig' if c['contiguous'] else 'scattered', 'wrap' if c.get('wrap') else '', ' '.join(t for g in c['P'] for t in g)[:110])


if __name__ == '__main__':
    main()
