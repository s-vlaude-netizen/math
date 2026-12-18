#!/usr/bin/env python3
"""layout_scan.py OLD_TREE NEW_TREE [--fix] [--all-savers] [--files=F1,F2,..]

Finds (and with --fix repairs) places where a rename moved text sideways and may have changed how Lean's column-sensitive parser reads the lines below it.

Why: Lean saves the column of some tokens (`let`, `have`, `suffices`, `calc`, the first alternative `|` of a `match`, the first token after `by`, `{`, `do`, `where`, ...) and compares
the columns of later tokens on other lines with it (`checkColGt`, `checkColGe`, `checkColEq`: application arguments, tactic lines, structure fields).  A rename earlier on the same
line moves such a token, the later lines stay where they are, and the comparison can come out differently.  Observed in the readable edition v2: `x ∈ besselH) := let f : ... :=`
with the arguments on the next line stopped parsing after `besselH` became `frameStabilizer` (error "expected ';' or line break").  rename_consts.py already repairs the case `by` +
first tactic; this tool covers the other savers.

How: both trees are tokenised the same way (comments and strings masked, a renamed identifier stays one token), the tokens are paired by position in the file, and for every candidate
"saver" token S whose column changed, every later token T of the same declaration on another line, at the same bracket depth (Lean clears the saved column inside brackets), that can start
an application argument or a tactic, is checked: the comparison of its column with S's (<, =, >) must not turn from `>` into `=`/`<`, nor from `=` into anything else.  For `let`/`have`/
`suffices` the check stops where the old text ended the declaration part (the first later line that starts at or left of the saver's old column, unless the line before ended in an operator such as `:=`, so that the value is still to come): the body is not compared.
Over-approximation: tactic-mode `let`/`have` do not save a column, but cannot be told from the term-mode ones without parsing; cutting them is harmless.
--fix: the tail of the line from S on is moved to a new line at S's old column (all text below keeps its meaning), and the scan is repeated until nothing is left (at most 8 rounds).
Without --fix the new tree is not touched; exit status 1 if hazards (or unpairable files) are left.  --all-savers: every moved token is a saver (many false alarms; for experiments)."""
import os, re, sys

KW = {'let', 'have', 'suffices', 'haveI', 'letI', 'let_fun', '|'}      # `withPosition` / `many1Indent` start here (`by` itself does not save a column: the first tactic after it does)
DECL = {'let', 'have', 'suffices', 'haveI', 'letI', 'let_fun'}         # saver token + declaration part; the body after it is not compared
AFTER = {'by', '{', 'do', 'where', 'calc'}                              # the first token after these opens an indented sequence (tactic block, structure fields, steps)
OPEN, CLOSE = set('([⟨{⌊⌈'), set(')]⟩}⌋⌉')                              # inside brackets Lean clears the saved position
INFIX = set('= ≠ < > ≤ ≥ ∧ ∨ → ↔ + - * / ^ ∘ ∈ ∉ ⊆ ⊂ ∣ , ; : := <| $ |> |>. <;> ⊓ ⊔ × ⊗ ≡ ≃ ≅ ∩ ∪ ▸ ⬝ᵥ ᵥ* *ᵥ • ∘ₗ →* →+ →ₗ ≫ <|>'.split())      # a line that starts with one of these goes on with the term before it; one that starts with `∀`, `∃`, `∑`, `¬`, `fun`, ... cannot
OPERATORS = set(':= = ≠ < > ≤ ≥ ∧ ∨ → ↔ ¬ + - * / ^ ∘ ∈ ∉ ⊆ ⊂ ∣ , ; : ← ↦ => <| $ |> |>. <;> ∑ ∏ ∀ ∃ ⊓ ⊔ × ⊗ ≡ ≃ ≅ ∩ ∪ ▸ ⬝ᵥ ᵥ* *ᵥ • ∘ₗ →* →+ →ₗ ≫ <|>'.split())      # after one of these comes an operand, not an application argument
NOT_START = {'then', 'else', 'at', 'using', 'with', 'from', 'in', 'only', 'to', 'generalizing', 'says', 'termination_by', 'decreasing_by', 'deriving', 'where', 'if', 'for', 'do'}
MULTI = ['|>.', '<;>', '<|>', '|>', '<|', ':=', '=>', '->', '<-', '..']
ID0 = re.compile(r"[A-Za-z_\u0370-\u03ff\u1f00-\u1fff\u2100-\u214f\U0001d400-\U0001d7ff\u00c0-\u024f]")
IDC = re.compile(r"[A-Za-z0-9_'!?\u0370-\u03ff\u1f00-\u1fff\u2080-\u209c\u1d62-\u1d6a\u2100-\u214f\U0001d400-\U0001d7ff\u00c0-\u024f]")


def tokenize(text):
    """-> list of (line, col, string) for the code tokens (0-based line and column in characters); comments are dropped, a string literal is one token `"str"`."""
    toks, i, n, line, ls = [], 0, len(text), 0, 0       # ls = index of the start of the current line
    while i < n:
        ch = text[i]
        if ch == '\n':
            line += 1; ls = i + 1; i += 1
        elif ch in ' \t\r':
            i += 1
        elif text.startswith('--', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
        elif text.startswith('/-', i):
            depth, i = 1, i + 2
            while i < n and depth:
                if text.startswith('/-', i):
                    depth += 1; i += 2
                elif text.startswith('-/', i):
                    depth -= 1; i += 2
                else:
                    if text[i] == '\n':
                        line += 1; ls = i + 1
                    i += 1
        elif ch == '"':
            c0, l0 = i - ls, line
            i += 1
            while i < n and text[i] != '"':
                if text[i] == '\\':
                    i += 1
                if i < n and text[i] == '\n':
                    line += 1; ls = i + 1
                i += 1
            i += 1
            toks.append((l0, c0, '"str"'))
        elif ID0.match(ch) and ch not in 'λΠΣ':
            j = i + 1
            while j < n and (IDC.match(text[j]) or (text[j] == '.' and j + 1 < n and ID0.match(text[j + 1]))):
                j += 1
            toks.append((line, i - ls, text[i:j]))
            i = j
        elif ch.isdigit():
            j = i + 1
            while j < n and text[j].isdigit():
                j += 1
            toks.append((line, i - ls, text[i:j]))
            i = j
        else:
            for m in MULTI:
                if text.startswith(m, i):
                    toks.append((line, i - ls, m)); i += len(m)
                    break
            else:
                toks.append((line, i - ls, ch)); i += 1
    return toks


def is_ident(t):
    return bool(ID0.match(t[0])) and t[0] not in 'λΠΣ'


def starts_argument(t, saver):
    if saver == '|':
        return t == '|'
    return (is_ident(t) and t not in NOT_START) or t[0].isdigit() or t == '"str"' or t in OPEN or t in ('@', '_', '←', '↑', '¬', '‹', 'fun', 'λ', '·', '?')


def scan(old, new, all_savers):
    """-> (hazards, error); a hazard is (new line index, new col, old col, saver, line of the later token, its column, its text)."""
    to, tn = tokenize(old), tokenize(new)
    if len(to) != len(tn):
        return None, 'token counts differ: %d vs %d' % (len(to), len(tn))
    for a, b in zip(to, tn):
        if a[2] != b[2] and not (is_ident(a[2]) and is_ident(b[2])):
            return None, 'token mismatch at old line %d: %r vs %r' % (a[0] + 1, a[2], b[2])
    n = len(to)
    depth, d = [0] * (n + 1), 0              # bracket depth in front of each token (the same in both versions)
    for k in range(n):
        if to[k][2] in CLOSE:
            d -= 1
        depth[k] = d
        if to[k][2] in OPEN:
            d += 1
    depth[n] = d
    nxt0 = [n] * (n + 1)                      # the next token at column 0 (the start of the next declaration) in both versions
    for k in range(n - 1, -1, -1):
        nxt0[k] = k if (to[k][1] == 0 and tn[k][1] == 0) else nxt0[k + 1]
    first_on_line = [k == 0 or to[k][0] != to[k - 1][0] for k in range(n)]
    out = []
    for s in range(n):
        co, cn = to[s][1], tn[s][1]
        if co == cn or first_on_line[s]:
            continue
        saver = to[s][2]
        if not all_savers:
            prev = to[s - 1][2] if s else ''
            if saver not in KW and prev not in AFTER:
                continue
        end = nxt0[s + 1]
        for t in range(s + 1, end):
            if depth[t] < depth[s]:
                break                                         # the bracket around the saver is closed: its saved column is gone
            if saver in DECL and to[t][2] == ';' and depth[t] == depth[s]:
                break                                         # `let x := v; body`: the body starts after the semicolon
            if saver in DECL and first_on_line[t] and depth[t] == depth[s] and to[t][1] <= co and to[t][2] not in INFIX and to[t][2] not in CLOSE and to[t - 1][2] not in OPERATORS:
                break                                         # the declaration part ended here (nothing is left to continue it: the line before did not end in an operator), what follows is the body
            if depth[t] != depth[s] or not starts_argument(to[t][2], saver) or (saver != '|' and to[t - 1][2] in OPERATORS):
                continue                                      # inside a bracket opened later the column is not compared; operands after operators are not arguments
            if to[t][0] == to[s][0] and tn[t][0] == tn[s][0]:
                continue                                      # same line before and after: the order of tokens on a line cannot change
            a = (to[t][1] > co) - (to[t][1] < co)
            b = (tn[t][1] > cn) - (tn[t][1] < cn)
            if (a == 1 and b <= 0) or (a == 0 and b != 0):
                out.append((tn[s][0], cn, co, saver, tn[t][0] + 1, tn[t][1], tn[t][2]))
                break
    return out, None


def cut(new, hazards):
    """move the tail of the line from each saver on to a new line at the saver's old column (rightmost first, so that the columns of the others stay valid)."""
    lines = new.split('\n')
    by_line = {}
    for h in hazards:
        by_line.setdefault(h[0], set()).add((h[1], h[2]))
    for l in sorted(by_line, reverse=True):
        ln = lines[l]
        pieces = []
        for (cn, co) in sorted(by_line[l], reverse=True):
            pieces.append(' ' * co + ln[cn:])
            ln = ln[:cn].rstrip()
        pieces.append(ln)
        lines[l:l + 1] = list(reversed(pieces))
    return '\n'.join(lines)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2:
        sys.exit(__doc__)
    old, new = [os.path.expanduser(a) for a in args]
    only = None
    for a in sys.argv[1:]:
        if a.startswith('--files='):
            only = set(a[8:].split(','))
    allsav, fix = '--all-savers' in sys.argv, '--fix' in sys.argv
    nfiles = nhaz = nbad = nfixed = ncuts = 0
    for dp, dn, fn in sorted(os.walk(new)):
        for f in sorted(fn):
            if not f.endswith('.lean'):
                continue
            pn = os.path.join(dp, f)
            rel = os.path.relpath(pn, new)
            if only and rel not in only:
                continue
            po = os.path.join(old, rel)
            if not os.path.isfile(po):
                continue
            to, tn = open(po, encoding='utf-8').read(), open(pn, encoding='utf-8').read()
            if to == tn:
                continue
            nfiles += 1
            changed = False
            res = []
            for rnd in range(8 if fix else 1):
                res, err = scan(to, tn, allsav)
                if err:
                    nbad += 1
                    print('UNPAIRABLE %s: %s' % (rel, err))
                    res = []
                    break
                if not res or not fix:
                    break
                ncuts += len(set((h[0], h[1]) for h in res))
                tn = cut(tn, res)
                changed = True
                res = []                    # re-scanned in the next round; after the last round the hazards of that scan are reported below
            if fix and rnd == 7:
                res, err = scan(to, tn, allsav)
            if changed:
                open(pn, 'w', encoding='utf-8').write(tn)
                nfixed += 1
            for (l, cn, co, sx, l2, c2, tx) in (res or []):
                nhaz += 1
                print('%s:%d: `%s` moved %d -> %d; later token `%s` at %d:%d compares differently' % (rel, l + 1, sx, co, cn, tx, l2, c2))
    print('files compared: %d, hazards left: %d, unpairable: %d%s' % (nfiles, nhaz, nbad, (', lines cut: %d in %d files' % (ncuts, nfixed)) if fix else ''))
    sys.exit(1 if (nhaz or nbad) else 0)


if __name__ == '__main__':
    main()
