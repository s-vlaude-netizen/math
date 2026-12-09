#!/usr/bin/env python3
"""revert_dangerous.py PROJ [--dry-run]

The per-edit certificate of golf.py (OleanDiff) compares the constants of a module with the original build.  It cannot see edits that change only the
*environment extensions* a module registers: the set of simp lemmas (`attribute [simp] Matrix.mul_assoc` shortened to `mul_assoc` registers a different
lemma, since `Matrix.mul_assoc` is protected), instances, reducibility, notations, and the tactic syntax stored in auto-parameters, which a downstream caller
elaborates in its own scope.  A downstream module can then fail to build (found in the full rebuild: Lib.General.LinearAlgebra.ValuedMatrix after an edit in
Lib.General.Groups.ValuationPair) or elaborate differently.

This script puts the original text back for every changed hunk that touches such a command, in every modified file of the working copy PROJ (compared
with the pristine first commit of its local git):
  * a command that is not a plain declaration (`attribute`, `scoped ... attribute`, `seal`, `notation`, `infix`, `macro`, `syntax`, `export`, `deriving`, ...),
  * a command that contains `attribute [`  (also `open X in attribute [...]`),
  * `structure`, `class`, `inductive` commands (field defaults are auto-parameters),
  * the signature of a declaration where a binder has a default value `:= by ...` (auto-parameter), and
  * a changed `variable`/`omit`/`include` line that contains `:= by`.
Plain declarations (`lemma`, `theorem`, `def`, `abbrev`, `instance`, `example`) keep their edits: their constants are compared by OleanDiff, and what they
export is the constants.  Prints what it reverts; with --dry-run it changes nothing."""
import difflib, os, re, subprocess, sys
P = sys.argv[1]; dry = '--dry-run' in sys.argv
base = subprocess.check_output(['git', '-C', P, 'rev-list', '--max-parents=0', 'HEAD']).decode().split()[-1]
files = [l for l in subprocess.check_output(['git', '-C', P, 'diff', base, '--name-only', '--', 'src']).decode().split('\n') if l.strip()]
SAFE = {'lemma', 'theorem', 'def', 'abbrev', 'instance', 'example', 'open', 'variable', 'section', 'namespace', 'end', 'universe', 'noncomputable', 'import'}
MOD = re.compile(r'^(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|nonrec|partial|unsafe)\s+)*')
def keyword(cmd):
    s = MOD.sub('', cmd.lstrip())
    m = re.match(r'(?:(?:local|scoped(?:\[[^\]]*\])?)\s+)*([A-Za-z_@!]+)', s)
    return m.group(1) if m else ''
def commands(lines):
    """list of (start, end) line ranges of top-level commands (a command starts at a line whose first character is not whitespace)"""
    starts = [i for i, l in enumerate(lines) if l and not l[0].isspace()]
    if not starts or starts[0] != 0: starts = [0] + starts
    return [(a, b) for a, b in zip(starts, starts[1:] + [len(lines)])]
def autoparam_lines(lines, a, b):
    """lines (absolute) of the signature of the command a..b that lie inside a binder default value `:= by ...`"""
    txt = '\n'.join(lines[a:b]); out = set()
    depth = 0; i = 0; n = len(txt); line = a
    stack = []
    while i < n:
        c = txt[i]
        if c == '\n': line += 1
        if c in '([{⟨⦃': depth += 1; stack.append(None)
        elif c in ')]}⟩⦄':
            depth -= 1
            z = stack.pop() if stack else None
            if z is not None:
                for k in range(z, line + 1): out.add(k)
        elif txt.startswith(':=', i):
            if depth == 0: break                       # end of the signature
            if re.match(r':=\s*by\b', txt[i:]):
                # mark from here to the matching closer: remember the start line on the current bracket
                if stack: stack[-1] = line if stack[-1] is None else min(stack[-1], line)
            i += 1
        i += 1
    return out
total = 0; reverted = 0; log = []
for f in files:
    old = subprocess.check_output(['git', '-C', P, 'show', f'{base}:{f}']).decode('utf8').split('\n')
    path = os.path.join(P, f); new = open(path, encoding='utf8').read().split('\n')
    cmds = commands(old); line_cmd = {}
    for ci, (a, b) in enumerate(cmds):
        for k in range(a, b): line_cmd[k] = ci
    danger = {}
    for ci, (a, b) in enumerate(cmds):
        text = '\n'.join(old[a:b]); kw = keyword(old[a])
        d = set()
        if kw not in SAFE or re.search(r'\battribute\s*\[', text) or kw in ('structure', 'class', 'inductive'):
            d = set(range(a, b))
        elif kw in ('lemma', 'theorem', 'def', 'abbrev', 'instance', 'example'):
            d = autoparam_lines(old, a, b)
        elif kw in ('variable', 'omit', 'include') and ':= by' in text:
            d = set(range(a, b))
        danger[ci] = d
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    out = []; changed = False
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal': out += new[j1:j2]; continue
        total += 1
        bad = [k for k in range(i1, i2) if k in line_cmd and k in danger[line_cmd[k]]]
        if bad:
            out += old[i1:i2]; reverted += 1; changed = True
            log.append((f, i1 + 1, keyword(old[cmds[line_cmd[bad[0]]][0]]), old[bad[0]][:90]))
        else: out += new[j1:j2]
    if changed and not dry:
        tmp = path + '.tmp'; open(tmp, 'w', encoding='utf8').write('\n'.join(out)); os.replace(tmp, path)
for f, ln, kw, txt in log: print(f'{f}:{ln} [{kw}] {txt}')
print(f'hunks {total}, reverted {reverted}, files {len(set(l[0] for l in log))}' + (' (dry run)' if dry else ''))
