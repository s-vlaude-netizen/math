#!/usr/bin/env python3
"""fill.py OUT.md  -- fills COMPACT_LOG.template.md with numbers computed from the final tree; the verification strings come from verdict.json (same folder)."""
import os, re, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
L = os.path.expanduser('~/lsernau')
P = f'{L}/grh-lean/grh-compacter'
LOGD = HERE if os.path.basename(HERE) == 'compact-log' else os.path.join(os.environ.get('REPO', HERE), 'riemann-lean', 'compact-log')
def metrics(src):
    F = Ln = C = W = 0
    for root, _, fs in os.walk(src):
        for f in fs:
            if f.endswith('.lean'):
                s = open(os.path.join(root, f), encoding='utf-8').read()
                F += 1; Ln += s.count('\n'); C += len(s); W += len(''.join(s.split()))
    return F, Ln, C, W
F, L_AFTER, C_AFTER, W_AFTER = metrics(f'{P}/src')
W_BEFORE, L_BEFORE, C_BEFORE = 4511710, 76159, 5589740
W_AUTH = 5676486
base = subprocess.check_output(['git', '-C', P, 'rev-list', '--max-parents=0', 'HEAD']).decode().split()[-1]
patch = subprocess.check_output(['git', '-C', P, 'diff', base, '--', 'src']).decode('utf8')
R = A = S = 0
for l in patch.split('\n'):
    if l.startswith('+++') or l.startswith('---'): continue
    if l.startswith('-'): R += len(re.findall(r'\bnoncomputable\b', l))
    elif l.startswith('+'):
        A += len(re.findall(r'\bnoncomputable\b', l))
        if l.strip() == '+noncomputable section': S += 1
NC_REMOVED = R - (A - S)
NC_CHARS = 13 * NC_REMOVED - 20 * S
MISC = 10
W_DELTA = W_BEFORE - W_AFTER
NS_CHARS = W_DELTA - NC_CHARS - MISC
files_changed = len([l for l in subprocess.check_output(['git', '-C', P, 'diff', base, '--name-only', '--', 'src']).decode().split('\n') if l.strip()])
def rows(p):
    try: return [l.rstrip('\n').split('\t') for l in open(p, encoding='utf8') if l.strip()]
    except FileNotFoundError: return []
r1 = rows(f'{LOGD}/results.tsv'); r2 = rows(f'{LOGD}/results_opn.tsv')
v = json.load(open(os.environ.get('VERDICT', f'{HERE}/verdict.json')))
def n(x): return f'{x:,}'
vals = {
 'W_BEFORE': n(W_BEFORE), 'W_AFTER': n(W_AFTER), 'W_DELTA': f'-{n(W_DELTA)}', 'W_DELTA_ABS': n(W_DELTA), 'W_PCT': f'{100 * W_DELTA / W_BEFORE:.2f}',
 'L_DELTA': f'{L_AFTER - L_BEFORE:+,}'.replace('+', ''), 'L_AFTER': n(L_AFTER), 'C_AFTER': n(C_AFTER),
 'P_LINES60': n(round(L_AFTER / 60)), 'P_LINES80': n(round(L_AFTER / 80)), 'P_LINES': n(round(L_AFTER / 50)), 'P_CHARS': n(round(C_AFTER / 3000)),
 'P_CHARS_YESNO': 'by characters (' + n(round(C_AFTER / 3000)) + ') and by lines (' + n(round(L_AFTER / 50)) + ')' if C_AFTER / 3000 < 1900 else 'by lines only',
 'W_VS_AUTHORS': n(W_AUTH - W_AFTER), 'PCT_VS_AUTHORS': f'{100 * (W_AUTH - W_AFTER) / W_AUTH:.1f}',
 'NS_CHARS': n(NS_CHARS), 'NC_CHARS': n(NC_CHARS), 'NC_SECTIONS': str(S), 'NC_REMOVED': str(NC_REMOVED), 'MISC_CHARS': str(MISC),
 'FILES_CHANGED': str(files_changed),
 'P1_FILES_CHANGED': str(sum(1 for r in r1 if int(r[1]) > 0)), 'P1_CHARS': n(sum(int(r[1]) for r in r1)),
 'P_SUM': n(sum(int(r[1]) for r in r1) + sum(int(r[1]) for r in r2)), 'REVERT_CHARS': n(sum(int(r[1]) for r in r1) + sum(int(r[1]) for r in r2) - W_DELTA),
 'P2_FILES': str(len(r2)), 'P2_FILES_CHANGED': str(sum(1 for r in r2 if int(r[1]) > 0)), 'P2_CHARS': n(sum(int(r[1]) for r in r2)),
}
vals.update(v)
t = open(f'{HERE}/COMPACT_LOG.template.md', encoding='utf8').read()
miss = set(re.findall(r'@([A-Z0-9_]+)@', t)) - set(vals)
if miss: print('MISSING placeholders:', sorted(miss), file=sys.stderr)
for k, x in vals.items(): t = t.replace(f'@{k}@', str(x))
open(sys.argv[1], 'w', encoding='utf8').write(t)
print(json.dumps({k: vals[k] for k in vals if k not in v}, indent=1))
