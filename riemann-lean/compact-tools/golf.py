#!/usr/bin/env python3
"""golf.py -- shorten Lean proofs by trial and error, with Lean as the oracle.

For every lemma/theorem in a file we generate *variants* of its proof (delete one element of a simp/grind/... argument list,
delete one tactic line, replace the whole proof by a single automation call).  All variants of a file are compiled in ONE Lean run:
the variants are inserted (renamed, without attributes) in front of the original lemma, and every other lemma proof of the file is
replaced by `sorry` (only statements matter for later declarations), so the run costs little more than the variants themselves.
A variant that compiles without an error is a valid shorter proof of the same statement.  The best variant per lemma is applied,
the file is re-checked as a whole, and the procedure is repeated for the lemmas that changed.

usage:
  golf.py stats  FILE...                 number of candidate variants per file
  golf.py round  FILE [--kinds a,b,c]    one round on the file in place (writes FILE.golf.log); returns the saved non-blank characters
  golf.py run    FILE...                 rounds until nothing changes
Environment: LSERNAU (default ~/lsernau), PROJ (project folder, default $LSERNAU/grh-lean/grh-compacter), GOLF_HB (heartbeats for a variant, default 400000).
Nothing here is trusted: every accepted edit is re-compiled in the real file and the final result is verified by a full `lake build`.
"""
import os, re, sys, json, subprocess, time, tempfile

LSERNAU = os.environ.get('LSERNAU', os.path.expanduser('~/lsernau'))
PROJ = os.environ.get('PROJ', os.path.join(LSERNAU, 'grh-lean/grh-compacter'))
HERE = os.path.dirname(os.path.abspath(__file__))
LK = os.path.join(HERE, 'lk')
HB = int(os.environ.get('GOLF_HB', '400000'))
HB_AUTO = int(os.environ.get('GOLF_HB_AUTO', '60000'))
LEANOPTS = ['--tstack=400000', '-DmaxHeartbeats=4000000', '-DautoImplicit=false', '-DrelaxedAutoImplicit=false',
            '-Dpp.unicode.fun=true', '-DmaxSynthPendingDepth=3', '-DmaxErrors=1000000']
SENTINEL = 'GOLF_SENTINEL_END_OF_TRIAL'

def nonws(s): return len(''.join(s.split()))

# ------------------------------------------------------------------ parsing
def split_chunks(lines):
    """top-level chunks: [start, end) line ranges; a chunk starts at a line with nothing in column 0 but a non-blank character"""
    starts = [i for i, l in enumerate(lines) if l.strip() and not l[0].isspace()]
    chunks = []
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(lines)
        chunks.append([s, e])
    # merge prefix chunks ("... in", lone attribute lines) with the following chunk
    merged = []; cur = None
    for s, e in chunks:
        txt = ''.join(lines[s:e]).rstrip()
        if cur is None: cur = [s, e, [(s, e)]]
        else: cur[1] = e; cur[2].append((s, e))
        if re.search(r'(^|\s)in$', txt) or re.fullmatch(r'@\[[^\n]*\]', txt):
            continue
        merged.append(cur); cur = None
    if cur: merged.append(cur)
    return merged

DECL_RE = re.compile(r'^(?P<attr>@\[[^\]\n]*\]\s*)?(?P<mods>(?:(?:private|protected|noncomputable|nonrec)\s+)*)(?P<kw>lemma|theorem)\s+(?P<name>[^\s:({\[⦃]+)')
OPEN = '([{⟨⦃'; CLOSE = ')]}⟩⦄'

def find_assign(s, start):
    """index of the first `:=` at bracket depth 0 at or after `start`, or -1"""
    d = 0; i = start; n = len(s)
    while i < n:
        c = s[i]
        if c == '"':
            i += 1
            while i < n and s[i] != '"':
                if s[i] == '\\': i += 1
                i += 1
        elif c in OPEN: d += 1
        elif c in CLOSE: d -= 1
        elif c == ':' and d == 0 and s.startswith(':=', i): return i
        i += 1
    return -1

class Lemma:
    pass

def parse_file(text):
    lines = text.split('\n')
    lines = [l + '\n' for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    out = []
    for s, e, parts in split_chunks(lines):
        L = Lemma(); L.start = s; L.end = e
        ds, de = parts[-1]
        L.prefix = ''.join(lines[s:ds]); L.decl = ''.join(lines[ds:de]); L.is_lemma = False
        m = DECL_RE.match(L.decl)
        if m and '.{' not in m.group('name'):
            a = find_assign(L.decl, m.end())
            if a > 0:
                L.is_lemma = True; L.name = m.group('name'); L.assign = a; L.m = m
        out.append(L)
    return lines, out

# ------------------------------------------------------------------ variants
LIST_TACS = r'(?:simp_all|simpa|simp|dsimp|grind|aesop|norm_num|field_simp|nlinarith|linarith|positivity|fun_prop|gcongr|push_cast|norm_cast|simp_arith|lia|omega|bound|simp_rw|rw|rwa|grw|rw_mod_cast|simpa_rw|filter_upwards|apply_rules|exact_mod_cast)'
SITE_RE = re.compile(r'(?<![\w.\'])' + LIST_TACS + r'[?!]?(?:\s+(?:only|\+\w+|-\w+|\([a-zA-Z]+\s*:=[^()]*\)))*\s*\[')

def list_elements(s, lb):
    """s[lb] == '[': return (rb, elements) with elements = [(start, end)] of the top-level comma separated items, or None"""
    d = 0; i = lb; n = len(s); els = []; cur = lb + 1
    while i < n:
        c = s[i]
        if c == '"':
            i += 1
            while i < n and s[i] != '"':
                if s[i] == '\\': i += 1
                i += 1
        elif c in OPEN: d += 1
        elif c in CLOSE:
            d -= 1
            if d == 0:
                if s[cur:i].strip(): els.append((cur, i))
                return i, els
        elif c == ',' and d == 1:
            els.append((cur, i)); cur = i + 1
        i += 1
    return None

def delete_element(s, lb, rb, els, k):
    """text with element k of the list s[lb:rb+1] removed (the comma and the following blank are removed with it)"""
    a, b = els[k]
    # trim whitespace of the element
    while a < b and s[a].isspace(): a += 1
    while b > a and s[b - 1].isspace(): b -= 1
    if len(els) == 1:                                   # list becomes empty: drop the brackets and the blank before them
        j = lb
        while j > 0 and s[j - 1] in ' \t': j -= 1
        return s[:j] + s[rb + 1:]
    if k + 1 < len(els):                                # remove element, its comma, and the whitespace up to the next element
        nxt = els[k + 1][0]
        while nxt < len(s) and s[nxt].isspace(): nxt += 1
        return s[:a] + s[nxt:]
    # last element: remove from the end of the previous element
    pe = els[k - 1][1]
    while pe > 0 and s[pe - 1].isspace(): pe -= 1
    return s[:pe] + s[b:]

def variants_lists(L):
    s = L.decl; body0 = L.assign + 2; out = []
    for m in SITE_RE.finditer(s, body0):
        lb = m.end() - 1
        r = list_elements(s, lb)
        if not r: continue
        rb, els = r
        for k in range(len(els)):
            out.append(('arg', delete_element(s, lb, rb, els, k)))
    return out

LINE_TACS = {'have', 'simp', 'simp_all', 'simpa', 'rw', 'rwa', 'grw', 'norm_num', 'push_cast', 'norm_cast', 'field_simp', 'ring_nf', 'dsimp',
             'unfold', 'change', 'show', 'obtain', 'rcases', 'set', 'subst', 'clear', 'generalize', 'specialize', 'nontriviality', 'haveI',
             'letI', 'replace', 'suffices', 'simp_rw', 'lift', 'induction', 'by_cases', 'refine', 'apply', 'exact', 'grind', 'aesop', 'rintro', 'intro'}

def variants_lines(L):
    s = L.decl; a = L.assign; out = []
    lines = s.split('\n')
    # character offset of each line
    offs = []; o = 0
    for l in lines: offs.append(o); o += len(l) + 1
    first = next(i for i, off in enumerate(offs) if off + len(lines[i]) >= a)       # line containing `:=`
    def indent(l): return len(l) - len(l.lstrip())
    for i in range(first + 1, len(lines)):
        l = lines[i]
        if not l.strip(): continue
        tok = re.match(r'\s*([A-Za-z_][\w?!]*)', l)
        if not tok or tok.group(1) not in LINE_TACS: continue
        ind = indent(l)
        j = i + 1
        while j < len(lines) and (not lines[j].strip() or indent(lines[j]) > ind): j += 1
        if i == first + 1 and not s[:offs[i]].rstrip().endswith('by'):
            pass
        new = '\n'.join(lines[:i] + lines[j:])
        out.append(('line', new))
    return out

AUTO = ['grind', 'simp', 'simp_all', 'omega', 'aesop', 'positivity', 'norm_num', 'tauto', 'fun_prop']
def variants_auto(L):
    s = L.decl; a = L.assign
    body = s[a + 2:]
    if nonws(body) < 70 or nonws(body) > 3000: return []
    return [('auto:' + t, s[:a + 2] + ' by ' + t + '\n') for t in AUTO]

def make_variants(L, kinds):
    v = []
    if 'arg' in kinds: v += variants_lists(L)
    if 'line' in kinds: v += variants_lines(L)
    if 'auto' in kinds: v += variants_auto(L)
    base = nonws(L.decl)
    res = []; seen = set()
    for kind, text in v:
        if not text.endswith('\n'): text += '\n'
        if text in seen or text == L.decl: continue
        seen.add(text)
        sav = base - nonws(text)
        if sav > 0: res.append((kind, text, sav))
    return res

# ------------------------------------------------------------------ trial files
def strip_decl(decl, name, newname, m):
    """variant text: no attributes / modifiers, new name"""
    kw = m.group('kw')
    rest = decl[m.end():]
    return f'{kw} {newname}' + rest

def sorry_decl(L):
    return L.decl[:L.assign] + ':= sorry\n'

def build_trial(lines, lemmas, kinds, only=None, sorry_others=True):
    """returns (text, variants) with variants = list of dict(id, lemma_index, kind, text, saved, first_line, last_line) (1-based lines in the trial)"""
    out = []; cur = 1; variants = []; vid = 0
    def emit(t):
        nonlocal cur
        out.append(t); cur += t.count('\n')
    for idx, L in enumerate(lemmas):
        if not L.is_lemma:
            emit(''.join(lines[L.start:L.end])); continue
        vs = make_variants(L, kinds) if (only is None or idx in only) else []
        for kind, text, sav in vs:
            vid += 1
            hdr = f'set_option maxHeartbeats {HB_AUTO if kind.startswith("auto") else HB} in\n'
            chunk = hdr + L.prefix + strip_decl(text, L.name, f'__golf{vid}', L.m)
            if not chunk.endswith('\n'): chunk += '\n'
            first = cur
            emit(chunk)
            variants.append(dict(id=vid, lemma=idx, kind=kind, text=text, saved=sav, first=first, last=cur - 1))
        if sorry_others: emit(L.prefix + sorry_decl(L))
        else: emit(''.join(lines[L.start:L.end]))
    emit(f'#print "{SENTINEL}"\n')
    return ''.join(out), variants

def run_lean(path, timeout=3000):
    cmd = [LK, 'env', 'lean', '--json'] + LEANOPTS + [path]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as ex:
        out = (ex.stdout or b'').decode() if isinstance(ex.stdout, bytes) else (ex.stdout or ''); rc = -9
    msgs = []
    for l in out.split('\n'):
        l = l.strip()
        if l.startswith('{'):
            try: msgs.append(json.loads(l))
            except Exception: pass
    return msgs, rc

def errors_by_line(msgs):
    return sorted({m['pos']['line'] for m in msgs if m.get('severity') == 'error'})

def check_file(path, timeout=3000):
    msgs, rc = run_lean(path, timeout)
    return [m for m in msgs if m.get('severity') == 'error'], rc

# ------------------------------------------------------------------ rounds
def one_round(path, kinds, only=None, workdir=None, log=None):
    text = open(path, encoding='utf-8').read()
    lines, lemmas = parse_file(text)
    trial, variants = build_trial(lines, lemmas, kinds, only)
    if not variants: return text, set(), 0
    wd = workdir or tempfile.mkdtemp(prefix='golf_')
    tp = os.path.join(wd, os.path.basename(path).replace('.lean', '') + '_trial.lean')
    open(tp, 'w', encoding='utf-8').write(trial)
    t0 = time.time()
    msgs, rc = run_lean(tp)
    err_lines = errors_by_line(msgs)
    # a variant passes iff no error lies in its line range; lean stops reporting on a fatal problem, so we also need the run to have finished
    finished = rc in (0, 1) and any(SENTINEL in m.get('data', '') for m in msgs)
    passed = {}
    for v in variants:
        bad = any(v['first'] <= ln <= v['last'] for ln in err_lines)
        if not bad and finished: passed.setdefault(v['lemma'], []).append(v)
    if log: print(f'  trial {os.path.basename(path)}: {len(variants)} variants, {sum(len(x) for x in passed.values())} passed, rc={rc}, {time.time()-t0:.0f}s, {len(err_lines)} error lines', file=log, flush=True)
    # apply the best variant per lemma
    changed = set(); saved = 0
    new_decl = {}
    for idx, vs in passed.items():
        best = max(vs, key=lambda v: v['saved'])
        new_decl[idx] = best; changed.add(idx); saved += best['saved']
    if not changed: return text, set(), 0
    out = []
    for idx, L in enumerate(lemmas):
        if idx in new_decl:
            out.append(L.prefix + new_decl[idx]['text'])
        else:
            out.append(''.join(lines[L.start:L.end]))
    return ''.join(out), changed, saved

def apply_and_verify(path, new_text, changed, kinds, log=None):
    """write the candidate, compile the real file; revert lemmas that produce errors (by bisection on error lines)"""
    old = open(path, encoding='utf-8').read()
    lines, lemmas = parse_file(new_text)
    olines, olemmas = parse_file(old)
    if len(lemmas) != len(olemmas):
        if log: print('  chunk structure changed; candidate discarded', file=log, flush=True)
        return old
    tmp = path + '.cand.lean'
    cur_text = new_text
    for attempt in range(4):
        open(tmp, 'w', encoding='utf-8').write(cur_text)
        errs, rc = check_file(tmp)
        if not errs and rc == 0: break
        # revert the changed lemmas that contain error lines
        lines, lemmas = parse_file(cur_text)
        bad_lines = errors_by_line([{'pos': e['pos'], 'severity': 'error'} for e in errs])
        revert = set()
        for idx in changed:
            L = lemmas[idx]
            if any(L.start < ln <= L.end for ln in bad_lines): revert.add(idx)
        if not revert: revert = set(changed)       # unknown cause: give up on everything changed
        if log: print(f'  verify attempt {attempt}: errors at {bad_lines[:5]}, reverting {len(revert)} lemma(s)', file=log, flush=True)
        out = []
        for idx, L in enumerate(lemmas):
            out.append(''.join(olines[olemmas[idx].start:olemmas[idx].end]) if idx in revert else ''.join(lines[L.start:L.end]))
        cur_text = ''.join(out); changed = changed - revert
        if not changed: break
    else:
        cur_text = old
    os.remove(tmp) if os.path.exists(tmp) else None
    return cur_text

def golf_file(path, kinds, max_rounds=4, log=sys.stderr):
    start_size = nonws(open(path, encoding='utf-8').read())
    only = None
    for r in range(max_rounds):
        new_text, changed, saved = one_round(path, kinds, only, log=log)
        if not changed: break
        final = apply_and_verify(path, new_text, changed, kinds, log=log)
        old = open(path, encoding='utf-8').read()
        if final == old: break
        open(path, 'w', encoding='utf-8').write(final)
        lines, lemmas = parse_file(final)
        olines, olemmas = parse_file(old)
        only = {i for i in range(len(lemmas)) if ''.join(lines[lemmas[i].start:lemmas[i].end]) != ''.join(olines[olemmas[i].start:olemmas[i].end])}
        if log: print(f'  round {r}: {len(only)} lemma(s) shortened, file now {nonws(final)} non-blank chars', file=log, flush=True)
        if not only: break
    end_size = nonws(open(path, encoding='utf-8').read())
    return start_size - end_size

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    cmd = a[0]; kinds = {'arg', 'line', 'auto'}
    if '--kinds' in a:
        i = a.index('--kinds'); kinds = set(a[i + 1].split(',')); del a[i:i + 2]
    files = [f for f in a[1:]]
    if cmd == 'stats':
        tot = 0
        for f in files:
            text = open(f, encoding='utf-8').read(); lines, lemmas = parse_file(text)
            n = [0, 0, 0]; nl = 0
            for L in lemmas:
                if L.is_lemma:
                    nl += 1
                    for k, t, s in make_variants(L, kinds):
                        n[0 if k == 'arg' else 1 if k == 'line' else 2] += 1
            print(f'{f}: lemmas={nl} variants arg={n[0]} line={n[1]} auto={n[2]}'); tot += sum(n)
        print('total variants', tot)
    elif cmd in ('round', 'run'):
        for f in files:
            t0 = time.time()
            logp = open(f + '.golf.log', 'a')
            if cmd == 'round': saved = golf_file(f, kinds, max_rounds=1, log=logp)
            else: saved = golf_file(f, kinds, log=logp)
            print(f'{f}: saved {saved} non-blank chars ({time.time()-t0:.0f}s)', flush=True)
            print(f'saved {saved}', file=logp); logp.close()

if __name__ == '__main__':
    main()
