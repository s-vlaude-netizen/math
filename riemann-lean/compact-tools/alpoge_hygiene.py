#!/usr/bin/env python3
"""alpoge_hygiene.py - text-level hygiene scan of the Alpoge-Anonymous-Claude Lean sources (NOT a verification).
Counts, over the distinct file contents, the constructs that could hide an unproved step or run code while Lean
elaborates the file, plus comments and docstrings.  usage: python3 -I alpoge_hygiene.py ROOT [ROOT ...]"""
import collections, hashlib, os, re, sys
PAT = collections.OrderedDict([
    ('sorry', r'\bsorry\b'), ('axiom', r'^[ \t]*(?:@\[[^\]\n]*\][ \t]*)*(?:private[ \t]+|protected[ \t]+)?axiom\b'),
    ('native_decide / ofReduceBool', r'native_decide|ofReduceBool|decide[ \t]*\+native|trustCompiler'),
    ('unsafe / implemented_by / extern', r'\bunsafe\b|implemented_by|@\[[ \t]*extern|@\[[ \t]*export'),
    ('opaque', r'^[ \t]*(?:@\[[^\]\n]*\][ \t]*)*(?:private[ \t]+|protected[ \t]+)?(?:noncomputable[ \t]+)?opaque\b'),
    ('#eval / run_cmd / run_elab / run_meta', r'#eval|run_cmd|run_elab|run_meta|#guard_msgs|#print[ \t]+axioms'),
    ('initialize / builtin_initialize', r'^[ \t]*(?:builtin_)?initialize\b'),
    ('elab / macro / syntax / macro_rules', r'^[ \t]*(?:@\[[^\]\n]*\][ \t]*)*(?:local[ \t]+|scoped[ \t]+)?(?:elab|elab_rules|macro|macro_rules|syntax|declare_syntax_cat)\b'),
    ('notation / infix', r'^[ \t]*(?:local[ \t]+|scoped[ \t]+)?(?:notation|infix|infixl|infixr|prefix|postfix)\b'),
    ('IO / Lean.Elab / Lean.Meta use', r'\bIO\.|Lean\.Elab|Lean\.Meta|Lean\.Environment|addDecl'),
    ('set_option (any)', r'^[ \t]*set_option\b'),
    ('attribute [local/simp] ...', r'^[ \t]*attribute[ \t]*\['),
    ('doc comment /--', r'/--'), ('module doc /-!', r'/-!'), ('block comment /-', r'/-(?![-!])'), ('line comment --', r'(?m)^[ \t]*--|[ \t]--[ \t]'),
])
CP = {k: re.compile(v, re.M) for k, v in PAT.items()}
files = 0; seen = set(); tot = collections.Counter(); nfile = collections.Counter(); sample = collections.defaultdict(list)
lines = 0
for r in sys.argv[1:]:
    for dp, dn, fs in os.walk(r):
        for f in sorted(fs):
            if not f.endswith('.lean'): continue
            b = open(os.path.join(dp, f), 'rb').read(); h = hashlib.sha1(b).digest()
            if h in seen: continue
            seen.add(h); files += 1; t = b.decode('utf-8', 'replace'); lines += t.count('\n')
            for k, c in CP.items():
                ms = list(c.finditer(t))
                if ms:
                    tot[k] += len(ms); nfile[k] += 1
                    if len(sample[k]) < 3:
                        m = ms[0]; ln = t.count('\n', 0, m.start()) + 1
                        sample[k].append('%s:%d: %s' % (os.path.relpath(os.path.join(dp, f), r).split('/src/')[-1], ln, t[m.start():t.find('\n', m.start())][:110].strip()))
print('distinct files: %d, lines: %d' % (files, lines))
for k in PAT:
    print('%-40s files %6d  occurrences %8d' % (k, nfile[k], tot[k]))
    if k in ('sorry', 'axiom', 'native_decide / ofReduceBool', 'unsafe / implemented_by / extern', 'opaque', '#eval / run_cmd / run_elab / run_meta', 'initialize / builtin_initialize', 'elab / macro / syntax / macro_rules', 'IO / Lean.Elab / Lean.Meta use'):
        for s in sample[k]: print('      e.g. ' + s)
