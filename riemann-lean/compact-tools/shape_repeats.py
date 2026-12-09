#!/usr/bin/env python3
"""shape_repeats.py SRCDIR [N] [K]: like repeats.py, but identifiers that are not Lean keywords / tactic names are replaced by one placeholder
before the n-gram comparison, so that copy-and-rename duplicates are found.  Reports covered token fraction and the largest repeated shapes."""
import os, re, sys, collections
import numpy as np
src = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 40; K = int(sys.argv[3]) if len(sys.argv) > 3 else 2
KW = set("""lemma theorem def by fun have show from at using with only if then else match let in obtain rcases rintro intro intros exact refine apply simp simp_all simpa rw rwa
grind aesop omega linarith nlinarith positivity norm_num field_simp ring ring_nf push_cast norm_cast exact_mod_cast constructor use ext funext congr gcongr calc
induction cases by_cases by_contra contrapose absurd specialize generalize subst unfold change convert peel filter_upwards peel module abel fun_prop
open variable namespace section end instance structure class where deriving noncomputable private protected abbrev attribute local scoped include omit
∀ ∃ → ← ↔ ∧ ∨ ¬ ∈ ∉ ⊆ ≤ ≥ < > = ≠ + - * / ^ ∑ ∏ ∫ ↦ ⟨ ⟩ ( ) [ ] { } , : ; . ! ? @ # $ | _""".split())
TOK = re.compile(r"[^\W\d][\w'.!?₀-₉ᵢⱼₖ]*|\d+(?:\.\d+)?|\S", re.U)
ids = {}; stream = []; chars = []
files = []
for dp, _, fs in os.walk(src):
    if '.lake' in dp: continue
    for f in sorted(fs):
        if f.endswith('.lean'): files.append(os.path.join(dp, f))
files.sort()
sep = 0
for p in files:
    for t in TOK.findall(open(p, encoding='utf-8').read()):
        key = t if (t in KW or not (t[0].isalpha() or t[0] == '_')) else 'ID'
        stream.append(ids.setdefault(key, len(ids) + 1)); chars.append(len(t))
    sep += 1; stream.append(10_000_000 + sep); chars.append(0)
a = np.array(stream, dtype=np.uint64); ch = np.array(chars, dtype=np.int64)
print(f'tokens {len(a)} nonblank chars {ch.sum()}')
B = np.uint64(0x9E3779B97F4A7C15); m = len(a) - N + 1
h = np.zeros(m, dtype=np.uint64)
for j in range(N): h = h * B + a[j:j + m] + np.uint64(1)
u, inv, cnt = np.unique(h, return_inverse=True, return_counts=True)
rep = cnt[inv] >= K
diff = np.zeros(len(a) + 1, dtype=np.int64)
pos = np.nonzero(rep)[0]
np.add.at(diff, pos, 1); np.add.at(diff, pos + N, -1)
cov = np.cumsum(diff[:-1]) > 0
print(f'N={N} K={K}: windows in repeated shapes {rep.sum()}, tokens covered {cov.sum()} ({100*cov.sum()/len(a):.2f} %), chars covered {ch[cov].sum()} ({100*ch[cov].sum()/ch.sum():.2f} %)')
