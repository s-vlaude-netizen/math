#!/usr/bin/env python3
"""python3 -I summarize_bisect.py   (run in the directory with the NAME__a_original.out ... files written by run_variants.sh): for each of the eight modules, the auxiliary-constant numbers (`_auto_N`) or the binder names (`fwd`/`fwd_1`) reported by the snippet, and whether deleting only the module doc gives the same as the stripped copy."""
import sys, re
mods = [('Lib_DiscreteSeries_CuspKernel_BumpConvolution', 'auto'), ('Lib_ClassField_GaloisCohomology_ContinuousCocycles', 'auto'), ('Lib_General_Groups_ValuationPair', 'auto'),
        ('New_Data_Magnitudes', 'auto'), ('Lib_DiscreteSeries_Haar_CompactDualMeasure', 'auto'),
        ('New_Columns_JetExponentBound', 'fwd'), ('Lib_CM_LocalHeight_IntegralParameter', 'fwd'), ('New_Curve_DepthPairs', 'fwd')]
def rows(path):
    out = []
    for l in open(path, encoding='utf8', errors='replace'):
        l = l.rstrip('\n')
        if '#[' in l and '.lean:' not in l: out.append(l)
    return out
def sig(rs, kind):
    if kind == 'auto':
        import collections
        nums = sorted(int(m) for l in rs for m in re.findall(r'_auto_(\d+)', l.split(' #[')[0]) )
        return 'private _auto numbers: ' + ','.join(map(str, nums))
    return '; '.join(rs)
print('module\tvariant\tresult')
for m, kind in mods:
    res = {}
    for v in ('a_original', 'b_no_moduledoc', 'c_stripped_compacter'):
        p = f'{m}__{v}.out'
        rs = rows(p); res[v] = (rs, sig(rs, kind))
        print(f'{m.replace("_",".")}\t{v}\t{res[v][1] if kind=="auto" else res[v][1]}')
    if 'c_stripped_compacter' in res:
        a, b, c = (res[k][0] for k in ('a_original', 'b_no_moduledoc', 'c_stripped_compacter'))
        print(f'  -> original differs from stripped: {a != c}; module doc removed alone equals stripped: {b == c}')
    else:
        a, b = (res[k][0] for k in ('a_original', 'b_no_moduledoc'))
        print(f'  -> original differs from module-doc-removed: {a != b}')

print()
print('BumpConvolution, further variants (what else besides the module doc could matter):')
ref = rows('Lib_DiscreteSeries_CuspKernel_BumpConvolution__a_original.out')
for v, what in (('v2_no_docstrings','all /-- doc comments removed'),('v3_no_moduledoc_no_docstrings','module doc and doc comments removed'),('v4_no_blank_lines','blank lines removed')):
    r = rows(v+'.out'); print(f'{what}\t{sig(r, "auto")}\tsame as original: {r == ref}')
