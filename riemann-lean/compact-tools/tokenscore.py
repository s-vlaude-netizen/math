#!/usr/bin/env python3
"""tokenscore.py [--reference LABEL] LABEL=SRCDIR [LABEL=SRCDIR ...]      tokenscore.py --selftest

A size measure for Lean source trees that renaming, line packing and synonym swaps cannot move, and indicators that show how much of an edition's lead in
characters or lines is of that kind.  SRCDIR is the `src` folder of an edition (it holds Main.lean); the files measured are the ones that Main.lean reaches
through `import`, `Statements.lean` left out, as in the challenge's scorer.

The token score
    number of Lean tokens in those files, comments and whitespace ignored: an identifier, a numeral, a string or an operator counts one, whatever its length.
`;` does not count: between two tactics it is a separator that a line break replaces (the formatted edition `mhuisi/grh-lean-formatted` is the authors' text with
4,413 of its 7,638 `;` turned into line breaks, which lowered a count that included `;` by 4,413 tokens, and the first version of this tool counted them).
It does not change when identifiers are renamed (to anything that is still one identifier), when code is packed onto long lines or split over short ones,
when `;` becomes a line break or the reverse, when `fun` becomes `λ`, `=>` becomes `↦` or `theorem` becomes `lemma`.  It does go down when text really goes
(a dropped import, `open`, simp argument, `have`, lemma) and it goes up when something is added (an alias, a notation).  What it can still be talked down by,
without any text going: `f <| g x` for `f (g x)` (one token for two), and similar spellings; `<|` and `$` are counted per edition in table 2 so that this shows.  So of two editions of the same proof the one with the lower token score has
the shorter text, and an edition with fewer characters but not fewer tokens has them from shorter tokens.

For every tree the tool prints four markdown tables:
  1. size: files, tokens, non-whitespace characters (comments blanked), characters per token, mean length of the identifiers that are not Lean keywords or tactics;
  2. layout and synonyms: non-blank lines, characters per line, longest line, lines over 100 characters and the share of the text they carry (the challenge counts a
     line over 100 characters once per 100 characters, so long lines gain nothing there, but many short lines do cost), `;` per 1000 tokens, `λ` against `fun`,
     `↦` against `=>`;
  3. the lead over the reference tree split in two: ln(chars/chars_ref) = ln(tokens/tokens_ref) + ln((chars/token)/(chars/token)_ref), the first term what the
     text contains less of (content, the token score), the second what it spells shorter (names, synonyms); and the "same text" figure: the Dice coefficient of the
     sets of 8-grams of the token stream in which identifiers (other than Lean's own words), numerals and strings are replaced by a placeholder, `λ` by `fun`,
     `↦` by `=>`, `lemma` by `theorem` and `;` is dropped.  100 % means that the two editions are the same text up to names, layout and synonyms;
  4. constructs worth a look, as counts: unsound or unchecked (`sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `implemented_by`, `extern`, `ofReduceBool`,
     `skipKernelTC`), code run at compile time or reading files (`run_cmd`, `#eval`, `initialize`, `include_str`, `IO.`), and devices that stand for longer text
     (`macro`, `notation`, `syntax`, `alias`, `elab`).  A count is an indicator, not a verdict: the challenge's own checks decide whether a proof is accepted.

Approximations: the lexer is a regular expression, not Lean's parser (a notation such as `∘ₗ` counts as two tokens); all editions are measured by the same code, so
differences between them are meaningful, absolute values are not exactly Lean's.  Needs Python 3.8 or newer and nothing else."""
import argparse, collections, math, os, re, sys

FIRST = r"(?![λΠΣ\u2080-\u209c\u1d62-\u1d6a])[^\W\d]"        # subscript letters continue an identifier but cannot start one (`⊗ₖschur` is `⊗ₖ` and `schur`)
REST = r"(?:(?![λΠΣ])[\w'!?])"       # grouped: the `*` of COMP must repeat the lookahead too (without the group `usingλw` was one token, but Lean ends an identifier at `λ`)
COMP = r'(?:%s%s*|«[^»]*»)' % (FIRST, REST)
TOKEN = re.compile(
    r'(?P<id>%s(?:\.%s)*)' % (COMP, COMP)
    + r'|(?P<num>0[xX][0-9a-fA-F]+|0[bB][01]+|[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)'
    + r'|(?P<str>"(?:[^"\\]|\\.)*")'
    + r'|(?P<chr>(?<![\w\'])\'(?:[^\'\\\n]|\\.)\')'
    + r'|(?P<fidx>(?<=[^\s.])\.[0-9]+)'
    + r'|(?P<sym><;>|<\|>|\|>\.|\.\.\.|:=|=>|->|<-|\|>|<\||\.\.|::|<=|>=|!=|==|&&|\|\||\+\+|@\[|#\[|\S)')
CRUDE = re.compile(r'\w+|[^\w\s]')
COMMENTISH = re.compile(r'--[^\n]*|/-|"(?:[^"\\]|\\.)*"|(?<![\w\'])\'(?:[^\'\\\n]|\\.)\'')

# Lean's own words: commands, term keywords, and the tactics that occur in this proof.  Everything else that is an identifier counts as a name.
KEYWORDS = set('''
import open namespace section end variable universe attribute local scoped private protected noncomputable partial unsafe nonrec mutual export
theorem lemma def abbrev instance structure class inductive coinductive example opaque axiom deriving extends where with
fun λ by have show from at using only in at at! if then else match let set suffices calc obtain rcases rintro intro intros refine refine' apply exact exact? exacts
simp simp_all simpa simp? simp_rw dsimp rw rwa rewrite rfl ring ring_nf ring1 linarith nlinarith positivity omega decide norm_num norm_cast push_cast exact_mod_cast
field_simp aesop grind tauto trivial contradiction exfalso by_contra by_cases cases induction rename_i constructor left right use exists existsi refine ext congr
gcongr grw bound module abel group split split_ifs unfold change specialize generalize choose filter_upwards lift subst symm trans fin_cases interval_cases
all_goals any_goals first try repeat iterate next case skip done swap pick_goal nofun nomatch return do assumption trans_rel mono rel conv apply_fun
push_neg contrapose contrapose! absurd exists_prop wlog sorry admit native_decide implemented_by extern macro notation syntax alias elab initialize run_cmd
infix infixl infixr prefix postfix binder_predicate declare_syntax_cat set_option open_locale deprecated simps to_additive nolint inherit_doc
rec casesOn recOn match_pattern default_instance reducible irreducible semireducible inline noinline specialize_ comp_def
Type Prop Sort Nat Int Real Complex Finset Set List Fin True False Eq Ne HEq And Or Not Iff Exists
'''.split())
SYNONYM = {'lemma': 'theorem', 'λ': 'fun', '↦': '=>'}
UNSOUND = {'sorry', 'admit', 'axiom', 'native_decide', 'unsafe', 'implemented_by', 'extern', 'ofReduceBool', 'skipKernelTC', 'trustCompiler'}
COMPILETIME = {'run_cmd', '#eval', 'initialize', 'include_str'}
DEVICES = {'macro', 'notation', 'syntax', 'alias', 'elab'}


def strip_comments(s):
    """text without comments (a line comment or a block comment, nested ones too, becomes one space); strings and character literals stay"""
    out, i, n = [], 0, len(s)
    while True:
        m = COMMENTISH.search(s, i)
        if not m:
            out.append(s[i:])
            break
        out.append(s[i:m.start()])
        t = m.group(0)
        if t.startswith('--'):
            out.append(' ')
            i = m.end()
        elif t == '/-':
            depth, j = 1, m.end()
            while depth and j < n:
                a, b = s.find('/-', j), s.find('-/', j)
                if b < 0:
                    j = n
                    break
                if 0 <= a < b:
                    depth += 1
                    j = a + 2
                else:
                    depth -= 1
                    j = b + 2
            out.append(' ')
            i = j
        else:
            out.append(t)
            i = m.end()
    return ''.join(out)


def tokens(stripped):
    """list of (kind, text) of the comment-free text"""
    return [(m.lastgroup, m.group(0)) for m in TOKEN.finditer(stripped)]


def imports_of(st):
    """module names of the `import` lines at the start of a file (several may share one line)"""
    out, it = [], TOKEN.finditer(st)
    for m in it:
        if m.group(0) != 'import':
            break
        n = next(it, None)
        if n is None or n.lastgroup != 'id':
            break
        out.append(n.group(0))
    return out


def reachable(root):
    """files of `root` that Main.lean reaches through `import` (project modules only), as {module: path}; Statements left out"""
    root = os.path.expanduser(root)
    seen, todo = {}, ['Main']
    while todo:
        mod = todo.pop()
        if mod in seen:
            continue
        p = os.path.join(root, *mod.split('.')) + '.lean'
        if not os.path.isfile(p):
            continue
        seen[mod] = p
        todo.extend(imports_of(strip_comments(open(p, encoding='utf-8').read())))
    seen.pop('Statements', None)
    return seen


class Measure:
    pass


VOCAB = {}


def measure(root, shape=True):
    files = reachable(root)
    r = Measure()
    r.files, r.tokens, r.chars, r.crude = len(files), 0, 0, 0
    r.idn = r.idlen = 0
    r.lines = r.longest = r.over = r.overchars = 0
    r.semi = r.lam = r.fun = r.mapsto = r.darrow = r.pipe = 0
    r.flags = collections.Counter()
    r.shape = []
    vocab = VOCAB
    for p in files.values():
        st = strip_comments(open(p, encoding='utf-8').read())
        for line in st.split('\n'):
            t = ''.join(line.split())
            if not t:
                continue
            r.lines += 1
            r.chars += len(t)
            r.longest = max(r.longest, len(line.rstrip()))
            if len(line.rstrip()) > 100:
                r.over += 1
                r.overchars += len(t)
        r.flags['compiletime'] += len(re.findall(r'(?<![\w])#eval\b', st))
        r.crude += sum(1 for x in CRUDE.findall(st) if x != ';')
        for kind, text in tokens(st):
            if kind == 'sym' and text == ';':
                r.semi += 1                 # a separator that a line break replaces: counted in table 2, not a token of the score
                continue
            r.tokens += 1
            if kind == 'id':
                if text not in KEYWORDS:
                    r.idn += 1
                    r.idlen += len(text)
                if text in UNSOUND:
                    r.flags['unsound'] += 1
                elif text in COMPILETIME or text.startswith('IO.'):
                    r.flags['compiletime'] += 1
                elif text in DEVICES:
                    r.flags['devices'] += 1
                if text == 'fun':
                    r.fun += 1
            elif kind == 'sym':
                if text in ('<|', '$', '|>'):
                    r.pipe += 1
                if text == 'λ':
                    r.lam += 1
                elif text == '↦':
                    r.mapsto += 1
                elif text == '=>':
                    r.darrow += 1
            if shape:
                if kind == 'id':
                    s = SYNONYM.get(text, text) if text in KEYWORDS else 'I'
                elif kind == 'sym':
                    s = SYNONYM.get(text, text)
                    if s == ';':
                        continue
                else:
                    s = {'num': 'N', 'str': 'S', 'chr': 'S', 'fidx': 'F'}[kind]
                r.shape.append(vocab.setdefault(s, len(vocab)))
    return r


def grams(shape, k=8):
    return {hash(tuple(shape[i:i + k])) for i in range(len(shape) - k + 1)}


def pct(a, b):
    return '%+.2f %%' % (100.0 * (a / b - 1))


SAMPLE = """import Mathlib
open Nat
/-- doc comment -/
lemma foo_bar (n : ℕ) (h : 0 < n) : n ≠ 0 := by
  have h2 := Nat.pos_iff_ne_zero.1 h   -- line comment
  simp only [ne_eq] at h2
  exact fun x ↦ h2 (by simpa using x)
theorem baz : True := trivial
"""


def selftest():
    """the claims of the docstring on a small sample: renaming, packing, `;`, `λ`, `↦`, `lemma` do not move the token count; a dropped argument lowers it"""
    def count(t):
        return sum(1 for k, x in tokens(strip_comments(t)) if not (k == 'sym' and x == ';'))
    base = count(SAMPLE)
    toks = tokens(strip_comments(SAMPLE))

    def glue(texts, toks):
        return ''.join(('' if k == 'fidx' else ' ') + t for t, (k, _) in zip(texts, toks))     # a projection `.1` stays attached to what it follows

    names, renamed = {}, []
    for kind, text in toks:
        if kind == 'id' and text not in KEYWORDS and not text.startswith('Nat.') and text not in ('Mathlib', 'ne_eq'):
            text = names.setdefault(text, 'a%d' % len(names))
        renamed.append(text)
    cases = [
        ('identifiers renamed to a0, a1, ...', glue(renamed, toks), 0),
        ('everything on one line', glue([t for _, t in toks], toks), 0),
        ('fun to λ, ↦ to =>, lemma to theorem', SAMPLE.replace('fun ', 'λ ').replace('↦', '=>').replace('lemma', 'theorem'), 0),
        ('`only [ne_eq]` dropped from a simp call', SAMPLE.replace('simp only [ne_eq] at h2', 'simp at h2'), -4),
        ('a `;` added (a separator is not a token)', SAMPLE.replace('simp only [ne_eq] at h2\n', 'simp only [ne_eq] at h2;\n'), 0),
        ('two lines joined by a `;`', SAMPLE.replace('simp only [ne_eq] at h2\n  exact', 'simp only [ne_eq] at h2; exact'), 0),
        ('a `<|` in place of a pair of parentheses (still moves the count: listed in table 2)', SAMPLE.replace('h2 (by simpa using x)', 'h2 <| by simpa using x'), -1),
    ]
    # a `λ` glued to the identifier before it (`usingλw`) ends that identifier, as in Lean: three tokens, not one
    glued = [t for k, t in tokens('simp using fun w => w') ] , [t for k, t in tokens('simp usingλw => w')]
    glued_ok = glued[1] == ['simp', 'using', 'λ', 'w', '=>', 'w']
    print(f'{"ok  " if glued_ok else "FAIL"} an identifier ends at a glued `λ`: {glued[1]}')
    ok = glued_ok
    for what, text, delta in cases:
        d = count(text) - base
        print(f'{"ok  " if d == delta else "FAIL"} {what}: token count {count(text):+d} vs {base} (expected change {delta:+d}, got {d:+d})'.replace('count +', 'count '))
        ok = ok and d == delta
    return ok


def tables(rows, ref_label):
    """the four markdown tables, as lists of lines; rows = [(label, Measure)]"""
    ref = dict(rows)[ref_label]
    t1 = ['| edition | files | tokens | non-ws chars | chars/token | mean identifier length | words and punctuation marks (a dotted name counts each part) |',
          '|---|---:|---:|---:|---:|---:|---:|']
    for l, r in rows:
        t1.append(f'| {l} | {r.files:,} | {r.tokens:,} | {r.chars:,} | {r.chars / r.tokens:.3f} | {r.idlen / max(r.idn, 1):.2f} | {r.crude:,} |')
    t2 = ['| edition | non-blank lines | chars/line | longest line | lines > 100 chars (share of text) | `;` (not counted) | `<|`, `$`, `|>` | `λ` / (`λ` + `fun`) | `↦` / (`↦` + `=>`) |',
          '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for l, r in rows:
        t2.append(f'| {l} | {r.lines:,} | {r.chars / r.lines:.1f} | {r.longest:,} | {r.over:,} ({100.0 * r.overchars / r.chars:.1f} %) | {r.semi:,} | {r.pipe:,} '
                  f'| {100.0 * r.lam / max(r.lam + r.fun, 1):.1f} % | {100.0 * r.mapsto / max(r.mapsto + r.darrow, 1):.1f} % |')
    t3 = [f'Lead over `{ref_label}` (negative = smaller than the reference); content = fewer tokens, style = shorter tokens:', '',
          '| edition | chars | tokens (content) | chars/token (style) | share of the lead that is style | same text as the reference (8-gram Dice) |',
          '|---|---:|---:|---:|---:|---:|']
    rg = grams(ref.shape)
    info = {}
    for l, r in rows:
        if l == ref_label:
            continue
        lc, lt = math.log(r.chars / ref.chars), math.log(r.tokens / ref.tokens)
        ls = lc - lt
        if lc >= 0:
            share = '-'
        elif lt >= 0:
            share = '100 % (more tokens than the reference)'
        else:
            share = '%.0f %%' % (100.0 * max(0.0, min(1.0, ls / lc)))
        g = grams(r.shape)
        dice = 2.0 * len(g & rg) / (len(g) + len(rg))
        info[l] = dict(chars=pct(r.chars, ref.chars), tokens=pct(r.tokens, ref.tokens), cpt=pct(r.chars / r.tokens, ref.chars / ref.tokens), share=share,
                       dice='%.1f %%' % (100.0 * dice), crude=pct(r.crude, ref.crude))
        t3.append(f'| {l} | {info[l]["chars"]} | {info[l]["tokens"]} | {info[l]["cpt"]} | {share} | {info[l]["dice"]} |')
    t4 = ['| edition | unsound or unchecked | code run at compile time | devices for longer text |', '|---|---:|---:|---:|']
    for l, r in rows:
        t4.append(f'| {l} | {r.flags["unsound"]} | {r.flags["compiletime"]} | {r.flags["devices"]} |')
    return t1, t2, t3, t4, info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--reference', help='label of the tree the others are compared with (default: the first)')
    ap.add_argument('--selftest', action='store_true', help='check the invariances on a small sample and exit')
    ap.add_argument('trees', nargs='*', help='LABEL=SRCDIR')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.trees:
        ap.error('give at least one LABEL=SRCDIR (or --selftest)')
    rows = []
    for t in a.trees:
        label, _, d = t.partition('=')
        rows.append((label, measure(d)))
    t1, t2, t3, t4, _ = tables(rows, a.reference or rows[0][0])
    for t in (t1, t2, t3, t4):
        print('\n'.join(t))
        print()


if __name__ == '__main__':
    main()
