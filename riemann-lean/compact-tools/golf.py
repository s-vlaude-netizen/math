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
import os, re, sys, json, subprocess, time, tempfile, shutil, collections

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

OPEN_RE = re.compile(r'(?m)^open\b([^\n]*)')
NS_RE = re.compile(r'(?m)^namespace\s+(\S+)')

def opened_in(text):
    """namespaces made available by the `open` lines and `namespace` lines of `text` (over-approximation: scoping ignored)"""
    res = set()
    for m in OPEN_RE.finditer(text):
        for w in re.split(r'\s+', m.group(1).strip()):
            if w in ('scoped', 'in', ''): continue
            if w in ('hiding', 'renaming') or w.startswith('('): break
            if re.fullmatch(r"[A-Za-z_][\w'.]*", w): res.add(w)
    for m in NS_RE.finditer(text):
        parts = m.group(1).split('.')
        for i in range(1, len(parts) + 1): res.add('.'.join(parts[:i]))
    return res

def parse_file(text):
    lines = text.split('\n')
    lines = [l + '\n' for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    out = []
    scope = set()
    for s, e, parts in split_chunks(lines):
        L = Lemma(); L.start = s; L.end = e
        ds, de = parts[-1]
        L.prefix = ''.join(lines[s:ds]); L.decl = ''.join(lines[ds:de]); L.is_lemma = False
        L.scope = scope | opened_in(L.prefix)
        if not L.prefix.strip() or True:
            scope = scope | opened_in(''.join(lines[s:e]) if not L.prefix.rstrip().endswith(' in') and not re.search(r'(^|\s)in\s*$', L.prefix.rstrip()) else '')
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

QUAL_PAT = re.compile(r"(?<![\w.'`#$])(@?)((?:[A-Za-z_][\w']*\.)+)(?=[A-Za-z_])")

ONLY_NS = None          # if a set: only these namespaces are stripped (used right after `open+` added them)

def strip_ns_prefix(comps, scope, only_ns):
    """length (in components) of the longest prefix of comps that is an opened namespace (and equal to only_ns, if given); 0 if none"""
    for k in range(len(comps), 0, -1):
        ns = '.'.join(comps[:k])
        if ns in scope and (only_ns is None or ns == only_ns) and (ONLY_NS is None or ns in ONLY_NS): return k
    return 0

def shorten_names(s, scope, only_ns=None, start=0, end=None):
    """strip `NS.` from qualified names `NS.x` in s[start:end] when NS is an opened namespace; returns the new text"""
    end = len(s) if end is None else end
    mid = s[start:end]; out = []; pos = 0
    for m in QUAL_PAT.finditer(mid):
        comps = m.group(2)[:-1].split('.')
        k = strip_ns_prefix(comps, scope, only_ns)
        if k == 0: continue
        cut = m.start() + len(m.group(1))
        out.append(mid[pos:cut]); pos = cut + len('.'.join(comps[:k])) + 1
    out.append(mid[pos:])
    return s[:start] + ''.join(out) + s[end:]

def namespaces_used(s, scope, start=0, end=None):
    end = len(s) if end is None else end
    res = set()
    for m in QUAL_PAT.finditer(s[start:end]):
        comps = m.group(2)[:-1].split('.')
        k = strip_ns_prefix(comps, scope, None)
        if k: res.add('.'.join(comps[:k]))
    return res

def variants_ns(L, kinds):
    """'ns': strip opened namespaces in the proof; 'nsS': in the statement (after the declared name).  One variant for everything, and
    one per namespace if there are several."""
    s = L.decl; a = L.assign; out = []
    scope = getattr(L, 'scope', None)
    if not scope: return out
    parts = []
    if 'ns' in kinds: parts.append(('ns', a + 2, None))
    if 'nsS' in kinds: parts.append(('nsS', L.m.end(), a))
    for kind, st, en in parts:
        allv = shorten_names(s, scope, None, st, en)
        if allv != s: out.append((kind, allv))
        nss = namespaces_used(s, scope, st, en)
        if len(nss) > 1:
            for ns in sorted(nss):
                v = shorten_names(s, scope, ns, st, en)
                if v != s and v != allv: out.append((kind + ':' + ns, v))
    return out

AUTO = ['grind', 'simp', 'simp_all', 'omega', 'aesop', 'positivity', 'norm_num', 'tauto', 'fun_prop']
def variants_auto(L):
    s = L.decl; a = L.assign
    body = s[a + 2:]
    if nonws(body) < 70 or nonws(body) > 3000: return []
    return [('auto:' + t, s[:a + 2] + ' by ' + t + '\n') for t in AUTO]

LIBCANDS = {}      # module path -> {theorem name: [library theorem names]}, from FuzzyMatch.lean's fuzzy_match.tsv
def load_lib(path):
    """fuzzy_match.tsv: module, theorem, first line, last line, proof size, binders, library theorems whose conclusion has the same shape"""
    for l in open(path, encoding='utf-8'):
        q = l.rstrip('\n').split('\t')
        if len(q) < 7: continue
        LIBCANDS.setdefault(q[0].replace('.', '/'), {})[q[1]] = q[6].split()

def attach_lib(lemmas, rel):
    """match by name (the source name is the theorem's full name minus the enclosing namespaces), so edits above a lemma cannot misplace candidates"""
    tbl = LIBCANDS.get(rel, {})
    for L in lemmas:
        L.libs = []
        if not getattr(L, 'is_lemma', False): continue
        for full, names in tbl.items():
            if full == L.name or full.endswith('.' + L.name): L.libs += [n.lstrip('*') for n in names]

def variants_lib(L):
    """the whole proof replaced by one library theorem whose conclusion has the shape of this lemma's (deprecated library theorems included:
    `exact?` never suggests those)"""
    names = getattr(L, 'libs', [])
    if not names: return []
    s = L.decl; a = L.assign
    res = []
    for n in names[:8]:
        res.append(('lib:' + n + ':term', s[:a + 2] + ' ' + n + ' ..\n'))
        res.append(('lib:' + n + ':apply', s[:a + 2] + ' by apply ' + n + ' <;> assumption\n'))
    return res

def make_variants(L, kinds):
    v = []
    if 'lib' in kinds: v += variants_lib(L)
    if 'arg' in kinds: v += variants_lists(L)
    if 'line' in kinds: v += variants_lines(L)
    if 'auto' in kinds: v += variants_auto(L)
    if 'ns' in kinds or 'nsS' in kinds: v += variants_ns(L, kinds)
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
    if 'lib' in kinds:
        if os.environ.get('GOLF_LIB') and not LIBCANDS: load_lib(os.environ['GOLF_LIB'])
        attach_lib(lemmas, module_rel(path))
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

# ------------------------------------------------------------------ verification against the original build
OLEANDIFF = os.path.join(HERE, 'OleanDiff.lean')

def module_rel(path):
    """module path of a source file: `.../src/Lib/Foo/Bar.lean` -> `Lib/Foo/Bar`; flat copies `Lib__Foo__Bar.lean` work too"""
    p = os.path.abspath(path)
    if '/src/' in p: return p.rsplit('/src/', 1)[1][:-5]
    b = os.path.basename(p)
    b = b[:-5] if b.endswith('.lean') else b
    if b.endswith('.cand'): b = b[:-5]
    return b.replace('__', '/')

def compile_text(text, rel, wd, timeout=3000):
    """compile `text` as module `rel` inside a private source tree below wd (so private names and positions are those of the real module);
    returns (errors, rc, olean path)"""
    tree = os.path.join(wd, 'tree'); f = os.path.join(tree, rel + '.lean')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w', encoding='utf-8').write(text)
    ol = os.path.join(wd, 'cand.olean')
    if os.path.exists(ol): os.remove(ol)
    cmd = [LK, 'env', 'lean', '--json', f'--root={tree}', '-o', ol] + LEANOPTS + [f]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout); out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as ex:
        out = (ex.stdout or b'').decode() if isinstance(ex.stdout, bytes) else (ex.stdout or ''); rc = -9
    msgs = []
    for l in out.split('\n'):
        l = l.strip()
        if l.startswith('{'):
            try: msgs.append(json.loads(l))
            except Exception: pass
    return [m for m in msgs if m.get('severity') == 'error'], rc, ol

def olean_diff(rel, ol, timeout=900):
    """compare the compiled candidate with the original build of the module; (same, lines)"""
    orig = os.path.join(PROJ, '.lake/build/lib/lean', rel + '.olean')
    p = subprocess.run([LK, 'env', 'lean', '--run', OLEANDIFF, orig, ol], capture_output=True, text=True, timeout=timeout)
    return p.returncode == 0, [l for l in p.stdout.split('\n') if l.strip()]

NAME_RE = re.compile(r"^(?:@\[[^\]\n]*\]\s*)?(?:(?:private|protected|noncomputable|unsafe|partial|nonrec|scoped|local)\s+)*"
                     r"(?:def|abbrev|instance|structure|class|inductive|opaque|theorem|lemma|axiom)\b\s*(?P<name>[^\s:({\[⦃]+)?")

def chunk_name(L):
    if getattr(L, 'is_lemma', False): return L.name
    m = NAME_RE.match(L.decl)
    return m.group('name') if m and m.group('name') else None

def name_matches(diffname, cname):
    return diffname == cname or diffname.endswith('.' + cname) or diffname.startswith(cname + '.') or ('.' + cname + '.') in diffname

def apply_and_verify(path, new_text, changed, log=None, rel=None):
    """compile the candidate as the real module and compare its constants with the original build (OleanDiff); chunks (lemmas or other
    declarations) that produce an error or a difference are reverted to the original text; returns the final text"""
    old = open(path, encoding='utf-8').read()
    olines, olemmas = parse_file(old)
    rel = rel or module_rel(path)
    wd = tempfile.mkdtemp(prefix='golfv_')
    cur = new_text; changed = set(changed)
    try:
        for attempt in range(6):
            lines, lemmas = parse_file(cur)
            if len(lemmas) != len(olemmas):
                if log: print('  chunk structure changed; candidate discarded', file=log, flush=True)
                return old
            errs, rc, ol = compile_text(cur, rel, wd)
            revert = set()
            if errs or rc != 0:
                bad_lines = errors_by_line([{'pos': e['pos'], 'severity': 'error'} for e in errs])
                for idx in changed:
                    L = lemmas[idx]
                    if any(L.start < ln <= L.end for ln in bad_lines): revert.add(idx)
                why = f'errors at {bad_lines[:5]}'
            else:
                same, dl = olean_diff(rel, ol)
                if same:
                    if log: print('  verified: ' + (dl[0] if dl else ''), file=log, flush=True)
                    return cur
                names = [l.split()[-1] for l in dl if l.startswith('DIFF')]
                for idx in changed:
                    cn = chunk_name(lemmas[idx])
                    if cn and any(name_matches(n, cn) for n in names): revert.add(idx)
                why = 'olean differs: ' + '; '.join(dl[:3])
            if not revert: revert = set(changed)       # cause unknown: give up on everything changed
            if log: print(f'  verify attempt {attempt}: {why}; reverting {len(revert)} chunk(s)', file=log, flush=True)
            out = []
            for idx, L in enumerate(lemmas):
                out.append(''.join(olines[olemmas[idx].start:olemmas[idx].end]) if idx in revert else ''.join(lines[L.start:L.end]))
            cur = ''.join(out); changed = changed - revert
            if not changed: return old
        return old
    finally:
        shutil.rmtree(wd, ignore_errors=True)

# ------------------------------------------------------------------ definitions and other non-lemma chunks, whole-file transformations
HEAD_RE = re.compile(r"^(?:@\[[^\]\n]*\]\s*)?(?:(?:private|protected|noncomputable|unsafe|partial|nonrec|scoped|local)\s+)*"
                     r"(?:def|abbrev|instance|structure|class|inductive|opaque|theorem|lemma|axiom)\b\s*(?:[^\s:({\[⦃]+)?")
SHORT_OK = ('def', 'abbrev', 'instance', 'structure', 'class', 'inductive', 'noncomputable', '@[', 'attribute', 'private', 'protected', 'local',
            'scoped', 'unsafe', 'opaque', 'deriving', 'theorem')

def nonlemma_edits(lines, lemmas):
    """{chunk index: new decl text} for the non-lemma chunks in which an opened namespace prefix can be stripped"""
    edits = {}
    for idx, L in enumerate(lemmas):
        if L.is_lemma: continue
        d = L.decl
        if not d.startswith(SHORT_OK): continue
        m = HEAD_RE.match(d)
        st = m.end() if m else (len('attribute') if d.startswith('attribute') else 0)
        if d.startswith('attribute'):
            # `attribute [local simp] Foo.bar ...`: the attribute list in brackets stays, the names after it are shortened
            mm = re.match(r'attribute\s*\[[^\]]*\]', d); st = mm.end() if mm else len(d)
        sc = getattr(L, 'scope', None)
        if not sc: continue
        nd = shorten_names(d, sc, None, st)
        if nd != d: edits[idx] = nd
    return edits

NC_DECL = re.compile(r"(?m)^((?:@\[[^\]\n]*\]\s*)?(?:(?:private|protected|nonrec|unsafe|partial)\s+)*)noncomputable\s+(?=(?:def|instance|abbrev|opaque|structure|class|inductive|theorem|lemma)\b)")
IMPORT_LINE = re.compile(r"(?m)^import\b.*$")

def transform_noncomputable(text):
    """at least two `noncomputable def/instance/...` in the file: drop the modifiers and put one `noncomputable section` after the imports
    (a section opened at the top contains every namespace of the file, so the `end` lines still match)"""
    if re.search(r'(?m)^noncomputable section\b', text): return text
    if len(NC_DECL.findall(text)) < 2: return text
    new = NC_DECL.sub(lambda m: m.group(1), text)
    imps = list(IMPORT_LINE.finditer(new))
    if not imps: return text
    ins = imps[-1].end()
    return new[:ins] + '\nnoncomputable section' + new[ins:]

def transform_trailing_end(text):
    ls = text.rstrip('\n').split('\n')
    n = 0
    while ls and re.fullmatch(r'end(\s+\S+)?', ls[-1].strip()): ls.pop(); n += 1
    return '\n'.join(ls) + '\n' if n else text

def transform_merge_opens(text):
    ls = text.split('\n'); out = []
    PURE = re.compile(r"^open(?: (?!(?:in|scoped|hiding|renaming)\b)[A-Za-z_][\w.']*)+$")
    for l in ls:
        if out and PURE.match(l) and PURE.match(out[-1]): out[-1] = out[-1] + l[4:]
        else: out.append(l)
    return '\n'.join(out)

# ------------------------------------------------------------------ pruning of attribute lists and open lines (reference-based candidates)
USED = {}
def load_used(path):
    """USED[module path] = (name components referenced by the module's declarations, namespace prefixes referenced)"""
    for l in open(path, encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) < 3: continue
        USED[p[0].split('/lib/lean/')[1][:-6]] = (set(p[1].split()), set(p[2].split()))

ATTR_OK = {'local', 'scoped', 'simp', 'grind', 'instance', 'ext', 'norm_cast', 'push_cast', 'aesop', 'fun_prop', 'gcongr', 'bound', 'mono',
           'continuity', 'measurability', 'positivity', 'refl', 'symm', 'trans', 'congr', 'safe', 'unsafe', 'norm', 'unfold', 'apply', 'forward',
           '.', '←', '=', '→', '!', '←='}
ATTR_HEAD = re.compile(r"(?m)^attribute\s*\[([^\]\n]*)\][ \t]*")
TOKEN = re.compile(r"←?\s*[^\s←]+")

def chunk_end(text, pos):
    """end offset of the top-level chunk that contains position pos: the next line that starts in column 0 with a non-blank character"""
    m = re.compile(r"(?m)\n(?=[^\s])").search(text, pos)
    return m.start() + 1 if m else len(text)

def prune_spans(text, comps, prefs):
    """candidate deletions: [(kind, start, end)] where kind 'A' = attribute item, 'O' = open namespace"""
    spans = []
    for m in ATTR_HEAD.finditer(text):
        spec = m.group(1).replace(',', ' ').split()
        if not spec or any(w not in ATTR_OK for w in spec) or '-' in m.group(1): continue
        if 'local' not in spec or 'scoped' in spec: continue           # a global or scoped attribute can matter for the modules downstream
        end = chunk_end(text, m.end())
        for t in TOKEN.finditer(text, m.end(), end):
            name = t.group(0).lstrip('←').strip()
            if not name or name.startswith(('(', '[', '@')): continue
            if name.split('.')[-1] not in comps: spans.append(('A', t.start(), t.end()))
    if re.search(r"(?m)^[ \t]*export\b", text): return spans         # an `export` alias is resolved through the opens and the certificate cannot see it
    # an `open` word is usually relative (`open CategoryTheory Limits` opens `CategoryTheory.Limits`), while `prefs` holds full names:
    # a word counts as used when it is a dotted suffix of some referenced prefix
    sfx = set()
    for p in prefs:
        cs = p.split('.')
        for i in range(len(cs)): sfx.add('.'.join(cs[i:]))
    for m in re.finditer(r"(?m)^open\b([^\n]*)", text):
        body = m.group(1)
        words = body.split()
        if text[m.end() + 1:m.end() + 2] in (' ', '\t'): continue       # the `open` goes on in the next line: leave it alone
        if any(w in ('hiding', 'renaming', 'scoped') or w.startswith('(') for w in words): continue
        pos = m.start(1)
        for w in re.finditer(r"\S+", body):
            if w.group(0) in ('in',): continue
            word = w.group(0)[7:] if w.group(0).startswith('_root_.') else w.group(0)
            if word not in sfx: spans.append(('O', pos + w.start(), pos + w.end()))
    return spans

def apply_spans(text, spans):
    """delete the given spans, then drop `open` lines and `attribute` chunks that became empty"""
    dead = sorted(spans, key=lambda x: x[1], reverse=True)
    out = text
    for kind, a, b in dead:
        if a > 0 and out[a - 1] in ' \t': a -= 1
        elif b < len(out) and out[b] in ' \t': b += 1
        out = out[:a] + out[b:]
    out = re.sub(r"(?m)^open(?:[ \t]+in)?[ \t]*\n", "", out)
    out = re.sub(r"(?m)^open(?:[ \t]+in)?[ \t]*$", "", out)
    res = []; pos = 0
    for m in ATTR_HEAD.finditer(out):
        if m.start() < pos: continue
        end = chunk_end(out, m.end())
        if not out[m.end():end].strip():
            res.append(out[pos:m.start()]); pos = end
    res.append(out[pos:])
    return ''.join(res)

def prune_file(path, text, kinds, rel, log, budget=10):
    """group testing: try all candidate deletions of the file at once, then halves; every accepted state compiles and is OleanDiff-equal"""
    if rel not in USED: return text
    comps, prefs = USED[rel]
    spans = [sp for sp in prune_spans(text, comps, prefs) if ('prA' in kinds and sp[0] == 'A') or ('prO' in kinds and sp[0] == 'O')]
    if not spans: return text
    base = nonws(text)
    queue = [spans]; accepted = []; tries = 0
    while queue and tries < budget:
        grp = queue.pop(0)
        cand = apply_spans(text, accepted + grp)
        tries += 1
        if whole_file_verify(path, cand, log=log, rel=rel):
            accepted += grp; continue
        if len(grp) > 1:
            h = len(grp) // 2
            queue = [grp[:h], grp[h:]] + queue
    final = apply_spans(text, accepted) if accepted else text
    if log: print(f'  prune: {len(spans)} candidates, {len(accepted)} accepted in {tries} compile(s), saved {base - nonws(final)} chars', file=log, flush=True)
    return final

# ------------------------------------------------------------------ adding `open` namespaces for names that are qualified over and over
def open_candidates(text, prefs, min_gain=12):
    """[(namespace, occurrences, gain)]: namespaces that occur as a prefix of qualified names but are not opened in the file"""
    opened = opened_in(text)
    cnt = collections.Counter()
    for m in QUAL_PAT.finditer(text):
        comps = m.group(2)[:-1].split('.')
        for k in range(len(comps), 0, -1):
            ns = '.'.join(comps[:k])
            if ns in opened: break
            if ns in prefs: cnt[ns] += 1; break
    res = [(ns, k, k * (len(ns) + 1) - (len(ns) + 1)) for ns, k in cnt.items()]
    return [r for r in sorted(res, key=lambda x: -x[2]) if r[2] >= min_gain]

def add_opens_text(text, nss):
    if not nss: return text
    imps = list(IMPORT_LINE.finditer(text))
    ins = imps[-1].end() if imps else 0
    return text[:ins] + '\nopen ' + ' '.join(nss) + text[ins:]

def add_opens(path, text, rel, log, budget=8):
    """group testing on the namespaces: the file must still compile to the same constants with the extra `open`"""
    if rel not in USED: return text, []
    cands = open_candidates(text, USED[rel][1])
    if not cands: return text, []
    nss = [c[0] for c in cands][:12]
    # cheap pre-test on a stub that has only the imports and one `open` line per candidate: drops names that are not (unambiguous) namespaces
    imports = [l for l in text.split('\n') if l.startswith('import ')]
    stub = '\n'.join(imports + ['open ' + n for n in nss]) + '\n'
    wd = tempfile.mkdtemp(prefix='golfs_')
    try:
        errs, rc, _ = compile_text(stub, 'GolfStub', wd)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    bad = set(errors_by_line([{'pos': e['pos'], 'severity': 'error'} for e in errs]))
    nss = [n for i, n in enumerate(nss) if (len(imports) + 1 + i) not in bad]
    if not nss: return text, []
    queue = [nss]; accepted = []; tries = 0
    while queue and tries < budget:
        grp = queue.pop(0)
        tries += 1
        if whole_file_verify(path, add_opens_text(text, accepted + grp), log=log, rel=rel):
            accepted += grp; continue
        if len(grp) > 1:
            h = len(grp) // 2
            queue = [grp[:h], grp[h:]] + queue
    if log: print(f'  open+: candidates {nss}, accepted {accepted} ({tries} compile(s))', file=log, flush=True)
    return add_opens_text(text, accepted), accepted

FILE_TRANSFORMS = {'nc': transform_noncomputable, 'end': transform_trailing_end, 'open': transform_merge_opens}

def whole_file_verify(path, new_text, log=None, rel=None):
    rel = rel or module_rel(path)
    wd = tempfile.mkdtemp(prefix='golfw_')
    try:
        errs, rc, ol = compile_text(new_text, rel, wd)
        if errs or rc != 0:
            if log: print(f'  whole-file candidate: errors at {errors_by_line([{"pos": e["pos"], "severity": "error"} for e in errs])[:5]}', file=log, flush=True)
            return False
        same, dl = olean_diff(rel, ol)
        if log: print('  whole-file candidate: ' + ('verified: ' if same else 'olean differs: ') + '; '.join(dl[:3]), file=log, flush=True)
        return same
    finally:
        shutil.rmtree(wd, ignore_errors=True)

def golf_file(path, kinds, max_rounds=int(os.environ.get('GOLF_ROUNDS', '1')), log=sys.stderr):
    if 'opn' in kinds:
        if os.environ.get('GOLF_USED') and not USED: load_used(os.environ['GOLF_USED'])
        orig = open(path, encoding='utf-8').read()
        with_opens, added = add_opens(path, orig, module_rel(path), log)
        if not added: return 0
        open(path, 'w', encoding='utf-8').write(with_opens)
        global ONLY_NS
        ONLY_NS = set(added)
        try: saved = golf_file_inner(path, kinds - {'opn'}, max_rounds, log)
        finally: ONLY_NS = None
        # the extra `open` line must pay for itself; otherwise restore the original
        if nonws(open(path, encoding='utf-8').read()) >= nonws(orig):
            open(path, 'w', encoding='utf-8').write(orig)
            if log: print('  open+: no net gain, file restored', file=log, flush=True)
            return 0
        return nonws(orig) - nonws(open(path, encoding='utf-8').read())
    return golf_file_inner(path, kinds, max_rounds, log)

def golf_file_inner(path, kinds, max_rounds, log):
    start_size = nonws(open(path, encoding='utf-8').read())
    lk = {k for k in kinds if k in ('arg', 'line', 'auto', 'ns', 'nsS', 'lib')}
    only = None
    if lk:
        for r in range(max_rounds):
            new_text, changed, saved = one_round(path, lk, only, log=log)
            if not changed: break
            final = apply_and_verify(path, new_text, changed, log=log)
            old = open(path, encoding='utf-8').read()
            if final == old: break
            open(path, 'w', encoding='utf-8').write(final)
            lines, lemmas = parse_file(final)
            olines, olemmas = parse_file(old)
            only = {i for i in range(len(lemmas)) if ''.join(lines[lemmas[i].start:lemmas[i].end]) != ''.join(olines[olemmas[i].start:olemmas[i].end])}
            if log: print(f'  round {r}: {len(only)} lemma(s) shortened, file now {nonws(final)} non-blank chars', file=log, flush=True)
            if not only: break
    if 'nsD' in kinds:
        old = open(path, encoding='utf-8').read()
        lines, lemmas = parse_file(old)
        ed = nonlemma_edits(lines, lemmas)
        if ed:
            # the prefix lines of a chunk are not part of `decl`: put them back
            out = [(lemmas[i].prefix + ed[i]) if i in ed else ''.join(lines[lemmas[i].start:lemmas[i].end]) for i in range(len(lemmas))]
            final = apply_and_verify(path, ''.join(out), set(ed), log=log)
            if final != old:
                open(path, 'w', encoding='utf-8').write(final)
                if log: print(f'  nsD: file now {nonws(final)} non-blank chars', file=log, flush=True)
    if 'prA' in kinds or 'prO' in kinds:
        if os.environ.get('GOLF_USED') and not USED: load_used(os.environ['GOLF_USED'])
        old = open(path, encoding='utf-8').read()
        new = prune_file(path, old, kinds, module_rel(path), log)
        if new != old: open(path, 'w', encoding='utf-8').write(new)
    for key, fn in FILE_TRANSFORMS.items():
        if key not in kinds: continue
        old = open(path, encoding='utf-8').read()
        new = fn(old)
        if new != old and whole_file_verify(path, new, log=log):
            open(path, 'w', encoding='utf-8').write(new)
            if log: print(f'  transform {key}: file now {nonws(new)} non-blank chars', file=log, flush=True)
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
            n = collections.Counter(); nl = 0
            for L in lemmas:
                if L.is_lemma:
                    nl += 1
                    for k, t, s in make_variants(L, kinds): n[k.split(':')[0]] += 1
            print(f'{f}: lemmas={nl} variants {dict(n)}'); tot += sum(n.values())
        print('total variants', tot)
    elif cmd in ('round', 'run'):
        for f in files:
            t0 = time.time()
            logdir = os.environ.get('GOLF_LOGDIR')
            logp = open(os.path.join(logdir, module_rel(f).replace('/', '__') + '.log') if logdir else f + '.golf.log', 'a')
            if cmd == 'round': saved = golf_file(f, kinds, max_rounds=1, log=logp)
            else: saved = golf_file(f, kinds, log=logp)
            print(f'{f}: saved {saved} non-blank chars ({time.time()-t0:.0f}s)', flush=True)
            print(f'saved {saved}', file=logp); logp.close()

if __name__ == '__main__':
    main()
