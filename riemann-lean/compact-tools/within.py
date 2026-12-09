#!/usr/bin/env python3
"""within.py SRCDIR N exact|norm [ROWS]: repeats inside a single declaration.

A declaration here is a run of lines that starts at column 0 and continues on indented lines.  Counts the token windows of length N that
occur at least twice inside the same declaration; with `norm`, identifiers that are not Lean keywords or tactic names are replaced by one
placeholder first (so copy-and-rename repeats match).  The estimate of what a restructuring could save counts one copy of every repeat as
saveable, i.e. half of the covered characters.  Prints the total and the ROWS (default 25) declarations with the largest estimate.
Companion of repeats.py and shape_repeats.py, which look for repeats across the whole text."""
import os, re, sys, collections
src = sys.argv[1]; N = int(sys.argv[2]); norm = sys.argv[3] == 'norm'; ROWS = int(sys.argv[4]) if len(sys.argv) > 4 else 25
KW = set("""lemma theorem def by fun have show from at using with only if then else match let in obtain rcases rintro intro intros exact refine apply simp simp_all simpa rw rwa
grind aesop omega linarith nlinarith positivity norm_num field_simp ring ring_nf push_cast norm_cast exact_mod_cast constructor use ext funext congr gcongr calc
induction cases by_cases by_contra contrapose absurd specialize generalize subst unfold change convert peel filter_upwards module abel fun_prop
open variable namespace section end instance structure class where deriving noncomputable private protected abbrev attribute local scoped include omit
∀ ∃ → ← ↔ ∧ ∨ ¬ ∈ ∉ ⊆ ≤ ≥ < > = ≠ + - * / ^ ∑ ∏ ∫ ↦ ⟨ ⟩ ( ) [ ] { } , : ; . ! ? @ # $ | _""".split())
TOK = re.compile(r"[^\W\d][\w'.!?₀-₉ᵢⱼₖ]*|\d+(?:\.\d+)?|\S", re.U)
rows = []
tot = 0; totsave = 0
for dp, _, fs in os.walk(src):
    if '.lake' in dp: continue
    for f in sorted(fs):
        if not f.endswith('.lean'): continue
        p = os.path.join(dp, f)
        lines = open(p, encoding='utf-8').read().split('\n')
        chunks = []; cur = []
        for ln in lines:
            if ln and not ln[0].isspace() and cur:
                chunks.append(cur); cur = []
            cur.append(ln)
        if cur: chunks.append(cur)
        for ch in chunks:
            text = '\n'.join(ch)
            toks = TOK.findall(text)
            if not toks: continue
            keys = [(t if (not norm or t in KW or not (t[0].isalpha() or t[0] == '_')) else 'ID') for t in toks]
            lens = [len(t) for t in toks]
            n = len(toks); tot += sum(lens)
            if n < 2 * N: continue
            cnt = collections.Counter(tuple(keys[i:i+N]) for i in range(n - N + 1))
            cov = [False] * n
            for i in range(n - N + 1):
                if cnt[tuple(keys[i:i+N])] >= 2:
                    for j in range(i, i + N): cov[j] = True
            c = sum(l for l, b in zip(lens, cov) if b)
            if c == 0: continue
            # saveable ~ (k-1)/k of covered: approximate by half
            save = c / 2
            totsave += save
            rows.append((save, sum(lens), os.path.relpath(p, src), ch[0][:70]))
rows.sort(reverse=True)
print(f'N={N} norm={norm}: total chars {tot}, sum of half-covered within-chunk repeats {totsave:.0f} ({100*totsave/tot:.2f} %), chunks with repeats {len(rows)}')
for r in rows[:ROWS]: print(f'{r[0]:8.0f} of {r[1]:6d}  {r[2]}  | {r[3]}')
