#!/usr/bin/env python3
"""lean_tokscan.py - conservative list of identifier-like Lean/Mathlib tokens, read from SOURCE files.

usage: python3 -I lean_tokscan.py OUT.txt ROOT [ROOT ...]

For every .lean file below each ROOT it finds commands that can introduce a token (notation, syntax, macro,
elab, infix/infixl/infixr/prefix/postfix, declare_syntax_cat ... including scoped/local ones), takes the whole
command (its line plus the indented lines that follow) and collects every string literal in it that, after
stripping blanks, is a plain identifier ([A-Za-z_][A-Za-z0-9_']*).  Such a word cannot be used as the name of a
declaration or variable, because Lean reads it as a keyword.  Scoped notations are included on purpose: the
runtime token table (getTokenTable) only holds the notations whose namespace is open at that moment.
Output: one token per line, sorted.  Nothing is executed; files are only read."""
import os, re, sys
CMD = re.compile(r'^(?:@\[[^\]]*\]\s*)*(?:/--.*?-/\s*)?(?:(?:scoped|local|private|protected|unsafe|partial|noncomputable)\s+)*'
                 r'(notation|syntax|macro|elab|elab_rules|macro_rules|infixl|infixr|infix|prefix|postfix|declare_syntax_cat|'
                 r'binder_predicate|initialize_simps_projections|term_elab|command_elab|tactic)\b')
STR = re.compile(r'"((?:[^"\\]|\\.)*)"')
WORD = re.compile(r"^[A-Za-z_][A-Za-z0-9_']*$")
out_path, roots = sys.argv[1], sys.argv[2:]
toks = set(); nfiles = ncmds = 0
for root in roots:
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ('.git', '.lake', 'build')] if dp == root else [d for d in dn if d != '.git' and d != 'build']
        for f in fn:
            if not f.endswith('.lean'): continue
            try: lines = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read().split('\n')
            except OSError: continue
            nfiles += 1; i = 0; N = len(lines)
            while i < N:
                if CMD.match(lines[i]):
                    ncmds += 1; j = i + 1
                    while j < N and (lines[j].startswith((' ', '\t')) or lines[j] == ''): j += 1
                    for m in STR.finditer('\n'.join(lines[i:j])):
                        w = m.group(1).strip()
                        if WORD.match(w): toks.add(w)
                    i = max(j, i + 1)
                else: i += 1
with open(out_path, 'w', encoding='utf-8') as fh:
    for t in sorted(toks): fh.write(t + '\n')
print('files %d, token-introducing commands %d, identifier-like tokens %d' % (nfiles, ncmds, len(toks)))
