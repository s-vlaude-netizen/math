#!/usr/bin/env python3
"""lintfix.py -- apply the deletions that Lean's own linters ask for, and keep what compiles and leaves every statement unchanged.

A full `lake build` prints, per module, warnings that name text which can go without changing what the proof proves:

  seq      `Unused tactic linter: `<;>` should be replaced with `;` or be removed.`  (and `Used `tac1 <;> tac2` where `(tac1; tac2)` would suffice`)
           -> ` <;>` becomes `;`   (the two tactics stay where they are; this is not a change of layout)
  simparg  `This simp argument is unused:`                                           -> the argument is dropped from the `simp [...]` list
  noattr   `` `foo` does not have the `[simp]` attribute `` (from `attribute [-simp] foo ...`) -> the name is dropped (the whole command if it was the last)

The warnings are read from the build log of the tree that is being edited (the chunk after the last `== build start` line, or after --marker).
For every file all edits are compiled together as module `rel` (golf.whole_file_verify: no errors, and OleanDiff finds every statement and every
definition unchanged); if that fails the edits are bisected.  Nothing else is trusted: the final tree gets a full `lake build` and the kernel checks.

usage:
  lintfix.py plan  --log BUILD.log [--src SRC] [--skip PATH ...]          what would be edited, characters saved per kind
  lintfix.py apply --log BUILD.log [--src SRC] [--skip PATH ...] [--only PATH ...] [--jobs N] [--out TSV]
  lintfix.py wrapplan | wrap [--src SRC] [--only PATH ...] [--jobs N] [--out TSV]     tactic wrappers around terms (no log needed):
      `by exact X` -> `X`,  `by apply X` -> `X ..`,  `by rfl` -> `rfl`
  lintfix.py pass2 --used USED.tsv [--kinds wrap,prune] [--list FILE] [--jobs N] [--out TSV] [--stop FILE]
      the wrapper edits and the pruning of unused `open` names / local attribute items (golf.prune_spans) of each file, tested together in one compile
"""
import argparse
import datetime, json, os, re, sys, collections, multiprocessing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

OPEN = '([{⟨⦃'
CLOSE = ')]}⟩⦄'
LOGDIR = os.environ.get('LINTFIX_LOGDIR', '/tmp/lintfix_logs')


def nonws(s):
    return len(''.join(s.split()))


# ------------------------------------------------------------------ the log
def parse_log(path, marker=None):
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    starts = [i for i, l in enumerate(lines) if l.startswith('== build start')]
    if marker:
        i0 = next(i for i in starts if lines[i].startswith(marker))
    else:
        i0 = starts[-1]
    msgs, cur = [], None
    for l in lines[i0:]:
        m = re.match(r'^warning: (src/[^:]+\.lean):(\d+):(\d+): (.*)$', l)
        if m:
            cur = dict(file=m.group(1), line=int(m.group(2)), col=int(m.group(3)), first=m.group(4), rest=[])
            msgs.append(cur)
        elif re.match(r'^(✔|⚠|✖|⏎|ℹ|== |warning: |error: |info: |Build completed|real|user|sys)', l):
            cur = None
        elif cur is not None:
            cur['rest'].append(l)
    seen, out = set(), []
    for m in msgs:                       # the same warning can be replayed twice
        k = (m['file'], m['line'], m['col'], m['first'])
        if k not in seen:
            seen.add(k)
            out.append(m)
    return out


def kind(m):
    f = m['first']
    if f.startswith('Unused tactic linter: `<;>`') or f.startswith('Used `tac1 <;> tac2`'):
        return 'seq'
    if f.startswith('This simp argument is unused'):
        return 'simparg'
    if 'does not have the `[simp]` attribute' in f:
        return 'noattr'
    return None


# ------------------------------------------------------------------ edits: (start, end, replacement, kind)
def line_starts(text):
    offs = [0]
    for m in re.finditer('\n', text):
        offs.append(m.end())
    return offs


def edit_seq(text, off):
    if not text.startswith('<;>', off):
        return None
    a = off
    while a > 0 and text[a - 1] in ' \t':
        a -= 1
    if a == 0 or text[a - 1] == '\n':      # `<;>` starts a continuation line: `;` takes its place there
        return (off, off + 3, ';', 'seq')
    return (a, off + 3, ';', 'seq')


def edit_seqdead(text, off):
    """`t1 <;> t2` where t1 already closes every goal: `t2` never runs, so ` <;> t2` goes (the `;` edit would fail with `no goals`)"""
    if not text.startswith('<;>', off):
        return None
    a = off
    while a > 0 and text[a - 1] in ' \t':
        a -= 1
    if a == 0 or text[a - 1] == '\n':
        return None
    ls = text.rfind('\n', 0, off) + 1
    indent = len(text[ls:]) - len(text[ls:].lstrip(' '))
    end = term_end(text, off + 3, indent)
    if end <= off + 3:
        return None
    return (a, end, '', 'seqdead')


def term_end(text, start, indent):
    """end offset of the tactic or term that begins at or after `start`: it stops before a closing bracket that is not its own, before a top-level
    `;` `<;>` ` |`, and at the end of the line when the next line is not indented deeper than `indent`"""
    i, n, depth = start, len(text), 0
    while i < n and text[i] in ' \t\n':
        i += 1
    end = i
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                if text[i] == '\\':
                    i += 1
                i += 1
        elif c in OPEN:
            depth += 1
        elif c in CLOSE:
            if depth == 0:
                break
            depth -= 1
        elif c == '\n' and depth == 0:
            j = i + 1
            while j < n and text[j] == ' ':
                j += 1
            if j >= n or text[j] == '\n' or (j - i - 1) <= indent:
                break
        elif depth == 0 and (text.startswith('<;>', i) or c == ';' or text.startswith(' |', i)):
            break
        i += 1
        end = i
    while end > start and text[end - 1] in ' \t\n':
        end -= 1
    return end


def code_mask(text):
    """text with every comment and string literal blanked out (same length, line breaks kept)"""
    out, i, n = list(text), 0, len(text)
    while i < n:
        c = text[i]
        if c == '-' and text.startswith('--', i):
            j = text.find('\n', i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = ' '
            i = j
        elif c == '/' and text.startswith('/-', i):
            d, j = 1, i + 2
            while j < n and d > 0:
                if text.startswith('/-', j):
                    d += 1
                    j += 2
                elif text.startswith('-/', j):
                    d -= 1
                    j += 2
                else:
                    j += 1
            for k in range(i, j):
                if out[k] != '\n':
                    out[k] = ' '
            i = j
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            for k in range(i, min(j + 1, n)):
                if out[k] != '\n':
                    out[k] = ' '
            i = j + 1
        else:
            i += 1
    return ''.join(out)


def scan_wrap(text):
    """tactic wrappers around a term: `by exact X` -> `X`, `by apply X` -> `X ..`, `by rfl` -> `rfl`.  Only where the block is just that one tactic:
    nothing like `<;>` or `;` follows it, and an `apply` argument stays on one line."""
    mask = code_mask(text)
    edits = []

    def alone(end):
        return not re.match(r'[ \t]*(<;>|;)', mask[end:end + 8])

    for m in re.finditer(r'(?<![\w.\'])by (exact|rfl|apply)(?![\w\'?!])', mask):
        kind = m.group(1)
        ls = text.rfind('\n', 0, m.start()) + 1
        indent = len(text[ls:]) - len(text[ls:].lstrip(' '))
        end = term_end(mask, m.end(), indent)
        if kind == 'rfl':
            if alone(m.end()):
                edits.append((m.start(), m.end(), 'rfl', 'wraprfl'))
            continue
        if end <= m.end() or not alone(end):
            continue
        if kind == 'exact':
            edits.append((m.start(), m.end(), '', 'wrapexact'))
        else:
            body = text[m.end():end]
            if '\n' in body.strip():
                continue
            edits.append((m.start(), end, body.strip() + ' ..', 'wrapapply'))
    edits.sort()
    out, last = [], -1
    for e in edits:
        if e[0] >= last:
            out.append(e)
            last = e[1]
    return out


def scan_only(text):
    """`simp only [..]` -> `simp [..]` (also `simpa`, `simp_all`, `dsimp`): the full simp set plus the same lemmas often still does the job"""
    mask = code_mask(text)
    return [(m.end(1), m.end(), '', 'onlysimp')
            for m in re.finditer(r"(?<![\w.'])(simp|simpa|simp_all|dsimp) only(?![\w'])", mask)]


def scan_inline(text):
    """a one-line `have h : T := v` whose `h` is mentioned exactly once afterwards in the same declaration: the line goes and `(v)` takes the place of `h`
    (the type `T` is dropped with it; the compile decides).  One edit per site: from the start of the `have` line to the end of the use."""
    mask = code_mask(text)
    edits = []
    bounds = [m.start() for m in re.finditer(r'(?m)^(?=[^\s])', mask)] + [len(mask)]
    for a, b in zip(bounds, bounds[1:]):
        ch = mask[a:b]
        for m in re.finditer(r'(?m)^([ \t]*)have[ \t]+(\w+)[ \t]*(?::[^\n]*?)?:=[ \t]*([^\n]*[^\s])[ \t]*$', ch):
            name, val = m.group(2), m.group(3)
            if name == 'this' or re.search(r'(by|=>|↦|:=|,|\(|\[|\{|⟨|<;>|;)$', val):
                continue
            nxt = re.match(r'[ \t]*\n([ \t]*)\S', ch[m.end():])
            if not nxt or len(nxt.group(1)) <= len(m.group(1)) and False:
                pass
            if nxt and len(nxt.group(1)) > len(m.group(1)):
                continue                      # the value goes on in the next line
            uses = [u for u in re.finditer(r"(?<![\w.'@])" + re.escape(name) + r"(?![\w'])", ch[m.end():])]
            if len(uses) != 1:
                continue
            u0, u1 = a + m.end() + uses[0].start(), a + m.end() + uses[0].end()
            before, after = mask[max(a, u0 - 8):u0], mask[u1:u1 + 1]
            plain = re.search(r'(exact|using|from|:=)[ \t]$', before) is not None and (after in ('', '\n', ')', ']', ',', ';', ' '))
            if after == ' ':
                plain = plain and re.match(r'[ \t]*(\n|\)|\]|,|;|<;>)', mask[u1:u1 + 8]) is not None
            repl = text[a + m.start(3):a + m.end(3)]
            atomic = re.fullmatch(r"[\w.'₀-₉]+", repl) is not None
            if not (plain or atomic):
                repl = '(' + repl + ')'
            l0 = a + m.start()
            l1 = a + m.end() + 1
            if u0 < l1:
                continue
            edits.append((l0, u1, text[l1:u0] + repl, 'inline'))
    edits.sort()
    out, last = [], -1
    for e in edits:
        if e[0] >= last:
            out.append(e)
            last = e[1]
    return out


def scan_nc(text):
    """a `noncomputable section` line (no name, column 0): Lean compiles every definition that can be compiled, also without the section, so the line is dead weight in a
    file where every definition compiles.  One edit per such line; a definition that does need it makes the compile fail and the edit is rejected."""
    return [(m.start(), m.end(), '', 'ncsec') for m in re.finditer(r'(?m)^noncomputable section[ \t]*\n', code_mask(text))]


def load_ncdef(path):
    """module path -> last name components of the definitions Lean can compile although they are marked noncomputable (NcDefs.lean)"""
    d = collections.defaultdict(set)
    for l in open(path, encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) == 3 and p[2] == '1':
            d[p[0].replace('.', '/')].add(p[1].split('.')[-1])
    return d


def scan_ncdef(text, names):
    """`noncomputable def/abbrev/instance` of a definition that Lean can compile after all (`names`: last components of such constants in this module): the modifier goes"""
    mask = code_mask(text)
    anon = any(n.startswith('inst') for n in names)
    edits = []
    for m in re.finditer(r"(?<![\w.'])noncomputable[ \t]+(def|abbrev|instance)\b(?:[ \t]+([^\s:\[({]+))?", mask):
        nm = m.group(2)
        ok = (nm.split('.')[-1] in names) if nm else (m.group(1) == 'instance' and anon)
        if ok:
            edits.append((m.start(), m.start(1), '', 'ncdef'))
    return edits


SETOPT_KEEP = re.compile(r'(linter|warning|pp|trace|diagnostics|profiler)\b')


def scan_setopt(text):
    """`set_option X V` as a line of its own, or `set_option X V in` in front of a command: the compile says whether it is needed (options that only silence warnings are kept)"""
    mask = code_mask(text)
    return [(m.start(), m.end(), '', 'setopt')
            for m in re.finditer(r"(?m)^set_option[ \t]+([\w.]+)[ \t]+[\w.]+(?:[ \t]+in)?[ \t]*(?:\n|(?=\S))", mask)
            if not SETOPT_KEEP.match(m.group(1))]


ETA_BAD = {'by', 'fun', 'at', 'with', 'then', 'else', 'from', 'do', 'if', 'in', 'show', 'have', 'let', 'exact', 'exacts', 'intro', 'intros', 'match', 'calc', 'using', 'simp',
           'rw', 'apply', 'refine', 'omega', 'norm_num', 'linarith', 'positivity', 'grind', 'aesop', 'decide', 'trivial', 'ring', 'tauto', 'cases', 'rcases', 'obtain',
           'constructor', 'ext', 'funext', 'congr', 'gcongr', 'bound', 'use', 'induction', 'nlinarith', 'field_simp', 'simpa', 'norm_cast', 'push_cast', 'split', 'subst',
           'specialize', 'unfold', 'change', 'left', 'right', 'exfalso', 'contradiction', 'push_neg', 'rintro', 'refine'}


ASCR_BAD = re.compile(r"(by|fun|λ|mod_cast|exact_mod_cast|[⟨.\d_?])")


def scan_ascr(text):
    """`have h : T := v` -> `have h := v` and `obtain pat : T := v` -> `obtain pat := v`: one-line steps whose value is a name or an application, so that Lean may be
    able to read the type off the value.  The value does not start like something that needs the expected type (`by`, `fun`, `⟨`, `mod_cast`, a numeral, `.name`, `_`); the compile decides the rest."""
    mask = code_mask(text)
    edits = []
    pat = re.compile(r"(?m)^[ \t]*(?:have|obtain)[ \t]+(⟨[^\n]*?⟩|[\w']+)([ \t]*:(?!=)[ \t]*([^\n]*?))[ \t]*:=[ \t]*([^\n]*[^\s])[ \t]*$")
    for m in pat.finditer(mask):
        v = m.group(4)
        if ASCR_BAD.match(v) or re.search(r"(by|:=|,|\(|\[|\{|⟨|<;>|;)$", v) or ' := ' in m.group(3):
            continue
        edits.append((m.start(2), m.end(2), '', 'ascr'))
    return edits


def scan_show(text):
    """a `show T` tactic that stands alone (its line goes) or is followed by `;` (it goes with the `;`).  `show T from e` and `show T by ..` are terms and stay."""
    mask = code_mask(text)
    edits = []
    for m in re.finditer(r"(?m)^([ \t]*)show(?![\w'])[ \t]", mask):
        ind = len(m.group(1))
        end = term_end(mask, m.end(), ind)
        body = mask[m.end():end]
        if re.search(r"(?<![\w'])(from|by|with)(?![\w'])", body):
            continue
        j = end
        while j < len(mask) and mask[j] in ' \t':
            j += 1
        if mask.startswith('<;>', j):
            continue
        if mask.startswith(';', j):
            k = j + 1
            while k < len(mask) and mask[k] in ' \t':
                k += 1
            edits.append((m.start() + ind, k, '', 'show'))
        elif j >= len(mask) or mask[j] == '\n':
            l1 = mask.find('\n', end)
            edits.append((m.start(), len(mask) if l1 < 0 else l1 + 1, '', 'show'))
    return edits



def scan_eta(text):
    """`fun x ↦ f x` -> `f` (`f` an identifier that does not mention `x`; the lambda must be the whole of its enclosing term), the parentheses around it going too"""
    mask = code_mask(text)
    edits = []
    pat = re.compile(r"(?<![\w.'])fun[ \t]+(\w+)[ \t]*(?:=>|↦)[ \t\n]*([A-Za-z_][\w.'₀-₉]*)[ \t]+(\w+)(?![\w.'])")
    for m in pat.finditer(mask):
        x, head, arg = m.group(1), m.group(2), m.group(3)
        if arg != x or head == x or head.split('.')[0] == x or head in ETA_BAD:
            continue
        s0, e0 = m.start(), m.end()
        j = e0
        while j < len(mask) and mask[j] in ' \t':
            j += 1
        nxt = mask[j:j + 1]
        if nxt not in (')', ',', ']', '⟩', '}', '\n', ''):
            continue
        if nxt == '\n':
            ls = text.rfind('\n', 0, s0) + 1
            ind = len(text[ls:]) - len(text[ls:].lstrip(' '))
            m2 = re.match(r'\s*\n([ \t]*)\S', mask[j:])
            if m2 and len(m2.group(1)) > ind:
                continue                        # the next line may go on with an argument
        k = s0
        while k > 0 and mask[k - 1] in ' \t':
            k -= 1
        if mask[k - 1:k] == '(' and nxt == ')':
            edits.append((k - 1, j + 1, head, 'eta'))
        else:
            edits.append((s0, e0, head, 'eta'))
    return edits


def enclosing_bracket(text, off, limit=6000):
    depth, i = 0, off - 1
    while i >= 0 and off - i < limit:
        c = text[i]
        if c in CLOSE:
            depth += 1
        elif c in OPEN:
            if depth == 0:
                return i if c == '[' else None
            depth -= 1
        i -= 1
    return None


def list_elements(s, lb):
    """s[lb] == '[': (rb, [(start, end)]) of the top-level comma separated items"""
    d, i, n, els, cur = 0, lb, len(s), [], lb + 1
    while i < n:
        c = s[i]
        if c == '"':
            i += 1
            while i < n and s[i] != '"':
                if s[i] == '\\':
                    i += 1
                i += 1
        elif c in OPEN:
            d += 1
        elif c in CLOSE:
            d -= 1
            if d == 0:
                if s[cur:i].strip():
                    els.append((cur, i))
                return i, els
        elif c == ',' and d == 1:
            els.append((cur, i))
            cur = i + 1
        i += 1
    return None


def norm(s):
    return re.sub(r'[\s←↑↓]+', '', s)


def edits_simparg(text, warns, offs, erase=False):
    """one edit per `[...]` list: the unused items are dropped (erase=True: the items `-foo` of a simp list that name a lemma without the simp attribute)"""
    lists = collections.OrderedDict()
    problems = []
    for w in warns:
        off = offs[w['line'] - 1] + w['col']
        if erase:
            if text[off] != '-' and off > 0 and text[off - 1] == '-':
                off -= 1                     # the message points at the name, the item starts at the minus sign
            if text[off] != '-':
                problems.append((w, 'no minus sign at the position'))
                continue
        lb = enclosing_bracket(text, off)
        if lb is None:
            problems.append((w, 'no list'))
            continue
        r = list_elements(text, lb)
        if r is None:
            problems.append((w, 'list not closed'))
            continue
        rb, els = r
        hit = [k for k, (s, e) in enumerate(els) if s <= off < e]
        want = norm(w['rest'][0]) if (w['rest'] and not erase) else ('-' if erase else '')
        if len(hit) != 1 or not want or want not in norm(text[els[hit[0]][0]:els[hit[0]][1]]):
            problems.append((w, 'item mismatch'))
            continue
        lists.setdefault(lb, (rb, els, set()))[2].add(hit[0])
    res = []
    for lb, (rb, els, dead) in lists.items():
        body = text[lb:rb + 1]
        if '--' in body or '/-' in body:
            problems.append((dict(file='?', line=0, col=0), 'comment in list'))
            continue
        kept = [e for k, e in enumerate(els) if k not in dead]
        if not kept:
            a = lb
            while a > 0 and text[a - 1] in ' \t':
                a -= 1
            res.append((a, rb + 1, '', 'simparg'))
            continue
        parts = []
        for n, (s, e) in enumerate(kept):
            item = text[s:e]
            if n == 0:
                f0 = text[els[0][0]:els[0][1]]
                item = f0[:len(f0) - len(f0.lstrip())] + item.lstrip()
            parts.append(item)
        res.append((lb, rb + 1, '[' + ','.join(parts) + ']', 'simparg'))
    return res, problems


def edits_noattr(text, warns, offs):
    """`attribute [-simp] a b c in`: drop the flagged names, or the whole command when nothing is left"""
    bylines = collections.defaultdict(list)
    for w in warns:
        bylines[w['line']].append(w)
    res, problems = [], []
    for ln, ws in bylines.items():
        a, b = offs[ln - 1], (offs[ln] if ln < len(offs) else len(text))
        line = text[a:b].rstrip('\n')
        m = re.match(r'^(attribute\s*\[\s*-simp\s*\])(.*)$', line)
        if not m:
            problems.append((ws[0], 'not a one-line attribute [-simp] command'))
            continue
        base = len(m.group(1))
        toks = [(base + t.start(), base + t.end(), t.group(0)) for t in re.finditer(r'\S+', m.group(2))]
        dead = {w['col'] for w in ws}
        names = [t for t in toks if t[2] != 'in']
        gone = [t for t in names if t[0] in dead]
        if len(gone) != len(dead):
            problems.append((ws[0], 'position does not match a name'))
            continue
        if len(gone) == len(names):
            res.append((a, b, '', 'noattr'))                     # the whole line, `in` and line break included
        else:
            for s, e, _ in sorted(gone, reverse=True):
                res.append((a + s - 1, a + e, '', 'noattr'))
    return res, problems


def plan_file(text, warns):
    offs = line_starts(text)
    edits, problems = [], []
    seq = [w for w in warns if kind(w) == 'seq']
    for w in seq:
        e = edit_seq(text, offs[w['line'] - 1] + w['col'])
        if e:
            edits.append(e)
        else:
            problems.append((w, 'seq: text at the position is not an inline `<;>`'))
    e, p = edits_simparg(text, [w for w in warns if kind(w) == 'simparg'], offs)
    edits += e
    problems += p
    na = [w for w in warns if kind(w) == 'noattr']
    isattr = lambda w: text[offs[w['line'] - 1]:].startswith('attribute')
    e, p = edits_noattr(text, [w for w in na if isattr(w)], offs)
    edits += e
    problems += p
    e, p = edits_simparg(text, [w for w in na if not isattr(w)], offs, erase=True)
    edits += [(a, b, r, 'noattr') for a, b, r, _ in e]
    problems += p
    edits.sort()
    # drop edits that overlap an earlier (outer) one
    out, end = [], -1
    for ed in edits:
        if ed[0] >= end:
            out.append(ed)
            end = ed[1]
        else:
            problems.append((dict(file='?', line=0, col=0), f'overlap at {ed[0]}'))
    return out, problems


def apply_edits(text, edits):
    for s, e, r, _ in sorted(edits, reverse=True):
        text = text[:s] + r + text[e:]
    return text


# ------------------------------------------------------------------ verification
def group_test(golf, path, text, edits, rel, log, base, budget, post=None, rej=None):
    """indices of the edits that can be applied together with `base` (a list of edits); `post` cleans the text after the edits;
    `rej` (a list) receives the indices of single edits that were tried and failed"""
    queue, accepted, tries = [list(range(len(edits)))], [], 0
    while queue and tries < budget:
        grp = queue.pop(0)
        cand = apply_edits(text, base + [edits[i] for i in sorted(accepted + grp)])
        if post:
            cand = post(cand)
        tries += 1
        if golf.whole_file_verify(path, cand, log=log, rel=rel):
            accepted += grp
            continue
        if len(grp) > 1:
            h = len(grp) // 2
            queue = [grp[:h], grp[h:]] + queue
        elif rej is not None:
            rej.append(grp[0])
    return sorted(accepted), tries


def verify_file(path, text, edits, rel, log, budget=12):
    """returns (accepted edits, compiles used); a `<;>` that cannot become `;` gets a second chance as `seqdead`"""
    import golf
    acc, tries = group_test(golf, path, text, edits, rel, log, [], budget)
    done = [edits[i] for i in acc]
    rejected = [edits[i] for i in range(len(edits)) if i not in acc and edits[i][3] == 'seq']
    alt = []
    for e in rejected:
        d = edit_seqdead(text, e[1] - 3)
        if d and all(d[1] <= x[0] or d[0] >= x[1] for x in done):
            alt.append(d)
    if alt:
        acc2, t2 = group_test(golf, path, text, alt, rel, log, done, budget)
        done += [alt[i] for i in acc2]
        tries += t2
    return done, tries


def work(job):
    path, rel, warns, out = job
    import golf
    text = open(path, encoding='utf-8').read()
    edits, problems = plan_file(text, warns)
    if not edits:
        return rel, 0, 0, 0, 'no edits'
    os.makedirs(LOGDIR, exist_ok=True)
    log = open(os.path.join(LOGDIR, rel.replace('/', '__') + '.log'), 'a')
    acc, tries = verify_file(path, text, edits, rel, log)
    new = apply_edits(text, acc) if acc else text
    saved = nonws(text) - nonws(new)
    if acc:
        open(path, 'w', encoding='utf-8').write(new)
    kinds = collections.Counter(e[3] for e in acc)
    log.write(f'{rel}: {len(acc)}/{len(edits)} edits accepted in {tries} compile(s), saved {saved}\n')
    log.close()
    return rel, len(edits), len(acc), saved, ' '.join(f'{k}={v}' for k, v in sorted(kinds.items()))


def cleanup_empty(text):
    """an `open` line or an `attribute [..]` command left without names would not parse: drop it"""
    import golf
    out = re.sub(r"(?m)^open(?:[ \t]+in)?[ \t]*\n", "", text)
    out = re.sub(r"(?m)^open(?:[ \t]+in)?[ \t]*$", "", out)
    res, pos = [], 0
    for m in golf.ATTR_HEAD.finditer(out):
        if m.start() < pos:
            continue
        end = golf.chunk_end(out, m.end())
        if not out[m.end():end].strip():
            res.append(out[pos:m.start()])
            pos = end
    res.append(out[pos:])
    return ''.join(res)


def prune_edits(text, used):
    """golf.prune_spans as edits: the name goes together with one neighbouring blank"""
    import golf
    if not used:
        return []
    out = []
    for kind, a, b in golf.prune_spans(text, used[0], used[1]):
        if a > 0 and text[a - 1] in ' \t':
            a -= 1
        elif b < len(text) and text[b] in ' \t':
            b += 1
        out.append((a, b, '', 'prune' + kind))
    return out


NOTATION_STOP = {'with', 'in', 'at', 'then', 'else', 'fun', 'from', 'to', 'by', 'for', 'using', 'where', 'let', 'have'}


def load_notation(path):
    """namespace -> tokens of its scoped notations (scoped_tokens.py); one ASCII punctuation character or a stop word tells nothing"""
    tab = collections.defaultdict(list)
    if path and os.path.exists(path):
        for l in open(path, encoding='utf-8'):
            ns, _, t = l.rstrip('\n').partition('\t')
            t = t.strip()
            if not t or t in NOTATION_STOP or re.fullmatch(r'[!-/:-@\[-`{-~]', t):
                continue
            tab[ns].append(t)
    return tab


_SCOPED, _RFL = {}, {}


def load_scoped(path):
    """namespaces that have scoped entries (instances, simp lemmas, notations, ...) in the imported modules (ScopedInfo.lean)"""
    if path not in _SCOPED:
        _SCOPED[path] = {l.strip() for l in open(path, encoding='utf-8') if l.strip()} if path and os.path.exists(path) else set()
    return _SCOPED[path]


def scoped_ns_used(sn, w):
    """does `open w` (w may be relative, so a dotted suffix matches both ways) switch scoped entries on?  Nothing in a proof term shows that."""
    w = w[7:] if w.startswith('_root_.') else w
    return any(k == w or k.endswith('.' + w) or w.endswith('.' + k) for k in sn)


def load_rfl(path):
    """last name components of the theorems whose proof is `rfl` (ScopedInfo.lean): simp and dsimp use them without leaving their name in the proof term"""
    if path not in _RFL:
        _RFL[path] = {l.strip() for l in open(path, encoding='utf-8') if l.strip()} if path and os.path.exists(path) else set()
    return _RFL[path]


def notation_in_use(tab, ns, text):
    """does the file contain a token of a scoped notation that `open ns` switches on?"""
    for k, toks in tab.items():
        if k == ns or k.endswith('.' + ns) or ns.endswith('.' + k):
            for t in toks:
                if re.fullmatch(r'[a-z]+', t):
                    if re.search(r'(?<![\w.])' + re.escape(t) + r'(?![\w])', text):
                        return True
                elif t in text:
                    return True
    return False


def load_stats(path):
    """name -> [accepted, rejected] from the shared table of `open` names that earlier files accepted or rejected"""
    st = collections.defaultdict(lambda: [0, 0])
    if path and os.path.exists(path):
        for l in open(path, encoding='utf-8'):
            p = l.rstrip('\n').split('\t')
            if len(p) == 2:
                st[p[0]][0 if p[1] == 'A' else 1] += 1
    return st


def needed(st, name):
    """an `open` name that was rejected at least twice and mostly rejected is not tried again (a notation namespace such as Topology)"""
    a, r = st[name] if name in st else (0, 0)
    return r >= 2 and r > 3 * a


def nonoverlapping(edits):
    out, last = [], -1
    for e in sorted(edits):
        if e[0] >= last:
            out.append(e)
            last = e[1]
    return out


def work_pass2(job):
    path, rel, used_path, kinds, stats_path, notation_path, scoped_path, rfl_path = job
    import golf
    if used_path and not golf.USED:
        golf.load_used(used_path)
    text = open(path, encoding='utf-8').read()
    text0 = text
    os.makedirs(LOGDIR, exist_ok=True)
    log = open(os.path.join(LOGDIR, rel.replace('/', '__') + '.pass2.log'), 'a')
    n_edits, done_all, tries_all = 0, [], 0
    for phase in ('nc', 'ncdef', 'setopt', 'wrap', 'eta', 'ascr', 'show', 'prune', 'inline'):          # cheapest and most often accepted first; `inline` (a `have` replaced by its value) fails most often
        if phase not in kinds:
            continue
        if phase == 'nc':
            ok = os.environ.get('LINTFIX_NC_OK')          # file with the modules whose build has no constant marked noncomputable (NcInfo.lean): only they can drop the section
            edits = scan_nc(text) if not ok or rel in {l.strip() for l in open(ok, encoding='utf-8')} else []
        elif phase == 'ncdef':
            nd = os.environ.get('LINTFIX_NCDEF')
            edits = scan_ncdef(text, load_ncdef(nd).get(rel, set())) if nd else []
        elif phase == 'setopt':
            edits = scan_setopt(text)
        elif phase == 'eta':
            edits = scan_eta(text)
        elif phase == 'ascr':
            edits = scan_ascr(text)
        elif phase == 'show':
            edits = scan_show(text)
        elif phase == 'inline':
            edits = scan_inline(text)
        elif phase == 'wrap':
            edits = scan_wrap(text) + (scan_only(text) if 'only' in kinds else [])      # `simp only` to `simp` fails more often: its own kind
        else:
            st, nt = load_stats(stats_path), load_notation(notation_path)
            sn, rf = load_scoped(scoped_path), load_rfl(rfl_path)
            edits = [e for e in prune_edits(text, golf.USED.get(rel))
                     if not (e[3] == 'pruneO' and (needed(st, text[e[0]:e[1]].strip()) or notation_in_use(nt, text[e[0]:e[1]].strip(), text)
                                                   or scoped_ns_used(sn, text[e[0]:e[1]].strip())))
                     and not (e[3] == 'pruneA' and text[e[0]:e[1]].strip().lstrip('←').strip().split('.')[-1] in rf)]
        edits = nonoverlapping(edits)
        if not edits:
            continue
        n_edits += len(edits)
        rej = []
        acc, tries = group_test(golf, path, text, edits, rel, log, [], {'nc': 1, 'ncdef': 4, 'setopt': 6, 'wrap': 8, 'eta': 6, 'ascr': 8, 'show': 6, 'prune': 10, 'inline': 4}[phase], post=cleanup_empty, rej=rej)
        tries_all += tries
        done = [edits[i] for i in acc]
        if stats_path:
            rows = [text[edits[i][0]:edits[i][1]].strip() + '\tA\n' for i in acc if edits[i][3] == 'pruneO']
            rows += [text[edits[i][0]:edits[i][1]].strip() + '\tR\n' for i in rej if edits[i][3] == 'pruneO']
            if rows:
                fd = os.open(stats_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT)
                os.write(fd, ''.join(rows).encode('utf-8'))
                os.close(fd)
        if done:
            text = cleanup_empty(apply_edits(text, done))
            open(path, 'w', encoding='utf-8').write(text)
            done_all += done
    saved = nonws(text0) - nonws(text)
    kc = collections.Counter(e[3] for e in done_all)
    log.write(f'{rel}: {len(done_all)}/{n_edits} edits accepted in {tries_all} compile(s), saved {saved}\n')
    log.close()
    if not n_edits:
        return rel, 0, 0, 0, 'no edits'
    return rel, n_edits, len(done_all), saved, ' '.join(f'{k}={v}' for k, v in sorted(kc.items()))


def main_pass2(a):
    root = os.path.dirname(a.src.rstrip('/'))
    os.environ.setdefault('PROJ', root)
    import golf
    golf.load_used(a.used)
    kinds = set(a.kinds.split(','))
    if a.list:
        rels = [l.strip() for l in open(a.list) if l.strip()]
    else:
        rels = sorted(golf.USED)
    jobs = []
    for rel in rels:
        if rel in ('Main', 'Statements'):
            continue
        path = os.path.join(a.src, rel + '.lean')
        if os.path.exists(path):
            jobs.append((path, rel, a.used, kinds, a.stats, a.notation, a.scopedns, a.rfl))
    print(f'{len(jobs)} files, kinds {sorted(kinds)}')
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    done_before = set()
    if a.out and os.path.exists(a.out):
        done_before = {l.split('\t')[0] for l in open(a.out, encoding='utf-8')}
    jobs = [j for j in jobs if j[1] not in done_before]
    print(f'{len(jobs)} still to do')
    with multiprocessing.Pool(a.jobs) as pool:
        total = 0
        for rel, n, k, saved, info in pool.imap(work_pass2, jobs):
            total += saved
            row = f'{rel}\t{n}\t{k}\t{saved}\t{info}'
            print(row, flush=True)
            if out:
                out.write(row + '\n')
                out.flush()
            if a.stop and os.path.exists(a.stop):
                print('stop file found', flush=True)
                pool.terminate()
                break
            if a.until and datetime.datetime.utcnow() >= datetime.datetime.fromisoformat(a.until):
                print('deadline reached', flush=True)
                pool.terminate()
                break
    print('saved', total)


def work_wrap(job):
    path, rel = job
    text = open(path, encoding='utf-8').read()
    edits = scan_wrap(text)
    if not edits:
        return rel, 0, 0, 0, 'no edits'
    os.makedirs(LOGDIR, exist_ok=True)
    import golf
    log = open(os.path.join(LOGDIR, rel.replace('/', '__') + '.wrap.log'), 'a')
    acc, tries = group_test(golf, path, text, edits, rel, log, [], 40)
    done = [edits[i] for i in acc]
    new = apply_edits(text, done) if done else text
    saved = nonws(text) - nonws(new)
    if done:
        open(path, 'w', encoding='utf-8').write(new)
    kinds = collections.Counter(e[3] for e in done)
    log.write(f'{rel}: {len(done)}/{len(edits)} edits accepted in {tries} compile(s), saved {saved}\n')
    log.close()
    return rel, len(edits), len(done), saved, ' '.join(f'{k}={v}' for k, v in sorted(kinds.items()))


def main_wrap(a):
    root = os.path.dirname(a.src.rstrip('/'))
    os.environ.setdefault('PROJ', root)
    jobs, tot = [], collections.Counter()
    for dp, _, fs in os.walk(a.src):
        for f in sorted(fs):
            if not f.endswith('.lean'):
                continue
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, a.src)[:-5]
            if rel in ('Main', 'Statements') or (a.only is not None and 'src/' + rel + '.lean' not in a.only):
                continue
            ed = scan_wrap(open(full, encoding='utf-8').read())
            for e in ed:
                tot[e[3]] += 1
            if ed:
                jobs.append((full, rel))
    print(f'{len(jobs)} files, sites {dict(tot)}')
    if a.cmd == 'plan':
        return
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    with multiprocessing.Pool(a.jobs) as pool:
        total = 0
        for rel, n, k, saved, info in pool.imap_unordered(work_wrap, jobs):
            total += saved
            row = f'{rel}\t{n}\t{k}\t{saved}\t{info}'
            print(row, flush=True)
            if out:
                out.write(row + '\n')
                out.flush()
    print('saved', total)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cmd', choices=['plan', 'apply', 'wrapplan', 'wrap', 'pass2'])
    ap.add_argument('--used', default=None, help='pass2: table written by UsedComps.lean')
    ap.add_argument('--kinds', default='wrap,prune', help='pass2: wrap, prune')
    ap.add_argument('--list', default=None, help='pass2: file with module paths (Lib/Foo/Bar), best first')
    ap.add_argument('--stop', default=None, help='pass2: stop after the current files when this file exists')
    ap.add_argument('--until', default=None, help='pass2: stop after the file in progress once this UTC time (YYYY-MM-DDTHH:MM) has passed')
    ap.add_argument('--notation', default=None, help='pass2: table written by scoped_tokens.py (an `open` whose scoped notation the file uses is kept)')
    ap.add_argument('--scopedns', default=None, help='pass2: scoped_ns.txt written by ScopedInfo.lean (an `open` of a namespace with scoped entries is kept)')
    ap.add_argument('--rfl', default=None, help='pass2: rfl_names.txt written by ScopedInfo.lean (a local attribute item naming an rfl theorem is kept)')
    ap.add_argument('--stats', default=None, help='pass2: shared table of accepted/rejected `open` names (learns which namespaces are needed)')
    ap.add_argument('--log', default=None)
    ap.add_argument('--marker', default=None)
    ap.add_argument('--src', default=os.path.expanduser('~/lsernau/grh-lean/grh-compacter/src'))
    ap.add_argument('--skip', nargs='*', default=[], help='module paths (src/Lib/X.lean) to leave alone')
    ap.add_argument('--only', nargs='*', default=None)
    ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    if a.cmd == 'pass2':
        return main_pass2(a)
    if a.cmd in ('wrapplan', 'wrap'):
        a.cmd = a.cmd[:-4] if a.cmd == 'wrapplan' and False else ('plan' if a.cmd == 'wrapplan' else 'apply')
        return main_wrap(a)
    if not a.log:
        ap.error('--log is required')
    root = os.path.dirname(a.src.rstrip('/'))
    os.environ.setdefault('PROJ', root)
    warns = [w for w in parse_log(a.log, a.marker) if kind(w)]
    byfile = collections.defaultdict(list)
    for w in warns:
        if w['file'] in a.skip or (a.only is not None and w['file'] not in a.only):
            continue
        byfile[w['file']].append(w)
    totals = collections.Counter()
    saved_by = collections.Counter()
    jobs = []
    for f, ws in sorted(byfile.items()):
        path = os.path.join(root, f)
        text = open(path, encoding='utf-8').read()
        edits, problems = plan_file(text, ws)
        for ed in edits:
            totals[ed[3]] += 1
            saved_by[ed[3]] += nonws(text[ed[0]:ed[1]]) - nonws(ed[2])
        for w, why in problems:
            print(f'  skipped {w["file"]}:{w["line"]}:{w["col"]}: {why}', file=sys.stderr)
        if edits:
            jobs.append((path, f[len('src/'):-len('.lean')], ws, a.out))
    print(f'{len(jobs)} files, edits {dict(totals)}, characters saved if all succeed {dict(saved_by)} (total {sum(saved_by.values())})')
    if a.cmd == 'plan':
        return
    out = open(a.out, 'a', encoding='utf-8') if a.out else None
    with multiprocessing.Pool(a.jobs) as pool:
        tot = 0
        for rel, n, k, saved, info in pool.imap_unordered(work, jobs):
            tot += saved
            row = f'{rel}\t{n}\t{k}\t{saved}\t{info}'
            print(row, flush=True)
            if out:
                out.write(row + '\n')
                out.flush()
    print('saved', tot)


if __name__ == '__main__':
    main()
