#!/usr/bin/env python3
"""alpoge_subset_run.py - compile an import closure of an Alpöge project with plain `lean` (no Lake), as is or with ids renamed.

usage: python3 -I alpoge_subset_run.py --runner RUN.sh --lean LEAN_BIN --leanpath-file FILE --proj project-NN
           --roots ROOT[,ROOT...] --out OUT_DIR [--map FILE ...] [--patches FILE ...] [--lean-opt -Dname=value ...] [--jobs N] [--timeout SEC] [--prepare-only] MODULE [MODULE ...]

MODULE is a module name such as P.M01690 or Statements.AbcInequalityRationalsProved.  The tool takes the project-internal import
closure of the given modules, writes the sources to OUT_DIR/src (rewriting every numbered id [wv]DDDDDD with the --map files,
later files win; no --map = the original text), then compiles the modules in dependency order through RUN.sh (a clean-environment
runner), --jobs of them at a time.  Outputs: OUT_DIR/lib (oleans), OUT_DIR/logs (one .log and one .status per module),
OUT_DIR/summary.tsv (module, status ok / FAIL / TIMEOUT / blocked, seconds, errors, warnings, sorry warnings, first error line).
--patches FILE: exact text replacements applied to the ORIGINAL text before the ids are renamed (so one patch file serves every view).
Columns (tab separated): module, old text, new text; in the text columns the two characters \n stand for a newline and \t for a tab;
the old text must occur exactly once in the module.  Used to adapt the sources to a different Mathlib version than the authors' pin.
--lean-opt: extra flags for every `lean` call, e.g. -DmaxHeartbeats=1600000 -DsynthInstance.maxHeartbeats=200000 (resource limits only; they cannot
make a wrong proof pass, and a module that passed under the default limits passes under larger ones).
Resumable: a module whose .status says ok and whose .olean exists is not compiled again, so the run survives a restart of the machine.
Create the file OUT_DIR/STOP to make the run stop starting new modules.
LEAN_PATH comes from --leanpath-file (the Mathlib and package libs of a built project) plus OUT_DIR/lib.
Lean options per library are read from the project's lakefile.toml.  The downloaded sources are only read here, never run;
only `lean` runs on them (the sources contain no #eval, run_cmd, initialize, unsafe or IO code: see hygiene.txt)."""
import argparse, concurrent.futures as cf, os, re, subprocess, sys, threading, time
ap = argparse.ArgumentParser()
ap.add_argument('--runner', required=True); ap.add_argument('--lean', required=True); ap.add_argument('--leanpath-file', required=True)
ap.add_argument('--proj', required=True); ap.add_argument('--roots', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--map', action='append', default=[]); ap.add_argument('--patches', action='append', default=[]); ap.add_argument('--lean-opt', action='append', default=[]); ap.add_argument('--timeout', type=int, default=3600)
ap.add_argument('--jobs', type=int, default=1); ap.add_argument('--prepare-only', action='store_true')
ap.add_argument('modules', nargs='+')
a = ap.parse_args()
IMP = re.compile(r'^(?:(?:public|meta)\s+)*import\s+(?:all\s+)?(\S+)', re.M)
ATOM = re.compile(r'[wv]\d{6}')
roots = a.roots.split(',')
files = {}; lake = None
for r in roots:
    base = os.path.join(r, 'Arithmetic', a.proj)
    if os.path.exists(os.path.join(base, 'lakefile.toml')): lake = os.path.join(base, 'lakefile.toml')
    for dp, dn, fn in os.walk(os.path.join(base, 'src')):
        for f in fn:
            if f.endswith('.lean'):
                p = os.path.join(dp, f); files.setdefault(os.path.relpath(p, os.path.join(base, 'src'))[:-5].replace('/', '.'), p)
libopts = {}
if lake:
    try:
        import tomllib
        for lib in tomllib.load(open(lake, 'rb')).get('lean_lib', []):
            libopts[lib['name']] = ['-D%s=%s' % (k, str(v).lower()) for k, v in lib.get('leanOptions', {}).items()]
    except Exception as ex:
        print('lakefile not parsed (%s); no -D options' % ex)
mp = {}
for fn in a.map:
    for line in open(fn, encoding='utf-8'):
        c = line.rstrip('\n').split('\t')
        if len(c) >= 2 and re.fullmatch(r'[wv]\d{6}', c[0]): mp[c[0]] = c[1]
text = {m: open(p, encoding='utf-8', errors='surrogateescape').read() for m, p in files.items()}
unesc = lambda x: x.replace('\\n', '\n').replace('\\t', '\t')
npatch = 0; patched_mods = set()
for fn in a.patches:
    for line in open(fn, encoding='utf-8'):
        if not line.strip() or line.startswith('#'): continue
        c = line.rstrip('\n').split('\t')
        if len(c) < 3: sys.exit('bad patch line: ' + line[:80])
        m, old, new = c[0], unesc(c[1]), unesc(c[2])
        if m not in text: sys.exit('patch for unknown module ' + m)
        if text[m].count(old) != 1: sys.exit('patch does not match exactly once in %s (%d times): %r' % (m, text[m].count(old), old[:70]))
        text[m] = text[m].replace(old, new); npatch += 1; patched_mods.add(m)
if npatch: print('patches applied: %d in %d modules' % (npatch, len(patched_mods)))
deps = {}; order = []; seen = set()
def visit(m):
    stack = [(m, iter(IMP.findall(text[m])))]; seen.add(m); deps[m] = []
    while stack:
        cur, it = stack[-1]
        for i in it:
            if i in text:
                deps[cur].append(i)
                if i not in seen:
                    seen.add(i); deps[i] = []; stack.append((i, iter(IMP.findall(text[i])))); break
        else:
            order.append(cur); stack.pop()
for m in a.modules:
    if m not in text: sys.exit('unknown module ' + m)
    if m not in seen: visit(m)
src, lib, logs = [os.path.join(a.out, d) for d in ('src', 'lib', 'logs')]
for d in (src, lib, logs): os.makedirs(d, exist_ok=True)
nrep = 0; nchars = 0; nchars0 = 0
for m in order:
    t0 = text[m]; t = t0
    if mp:
        t, n = ATOM.subn(lambda x: mp.get(x.group(), x.group()), t0); nrep += n
    nchars0 += len(t0); nchars += len(t)
    p = os.path.join(src, m.replace('.', '/') + '.lean'); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', errors='surrogateescape').write(t)
print('closure: %d modules, %d id replacements, %d -> %d characters' % (len(order), nrep, nchars0, nchars)); sys.stdout.flush()
if a.prepare_only: sys.exit(0)
leanpath = open(a.leanpath_file).read().strip() + ':' + lib
status = {}; lock = threading.Lock(); t_start = time.time()
def st_path(m): return os.path.join(logs, m + '.status')
def read_status(m):
    try:
        f = open(st_path(m), encoding='utf-8').read().split('\t'); return f
    except OSError: return None
def compile_one(m):
    rel = m.replace('.', '/'); o = os.path.join(lib, rel + '.olean'); os.makedirs(os.path.dirname(o), exist_ok=True)
    cmd = [a.runner, 'env', 'LEAN_PATH=' + leanpath, a.lean, '-R', src, '-o', o, '-i', os.path.join(lib, rel + '.ilean')] \
          + libopts.get(m.split('.')[0], []) + a.lean_opt + [os.path.join(src, rel + '.lean')]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors='replace', timeout=a.timeout); out = r.stdout + r.stderr; st = 'ok' if r.returncode == 0 else 'FAIL'
    except subprocess.TimeoutExpired as ex:
        out = ex.stdout.decode('utf-8', 'replace') if isinstance(ex.stdout, bytes) else (ex.stdout or ''); st = 'TIMEOUT'
    dt = time.time() - t0
    open(os.path.join(logs, m + '.log'), 'w', encoding='utf-8').write(out)
    errs = len(re.findall(r'^\S.*: error', out, re.M)); warns = len(re.findall(r'^\S.*: warning', out, re.M))
    sorries = len(re.findall(r"declaration uses `?'?sorry", out))
    first = next((l for l in out.split('\n') if ': error' in l), '')[:200].replace('\t', ' ')
    row = [m, st, '%.1f' % dt, str(errs), str(warns), str(sorries), first]
    open(st_path(m), 'w', encoding='utf-8').write('\t'.join(row))
    return row
rows = {}
pending = {m: set(deps[m]) for m in order}; dependents = {m: [] for m in order}
for m in order:
    for d in set(deps[m]): dependents[d].append(m)
ready = [m for m in order if not pending[m]]; running = {}; done = 0; total = len(order)
def finish(m, row):
    global done
    rows[m] = row; done += 1
    bad = row[1] != 'ok'
    for x in dependents[m]:
        if bad: block(x)
        else:
            pending[x].discard(m)
            if not pending[x] and x not in rows and x not in ready: ready.append(x)
def block(x):
    if x in rows: return
    rows[x] = [x, 'blocked', '0', '0', '0', '0', 'an import failed']; open(st_path(x), 'w', encoding='utf-8').write('\t'.join(rows[x]))
    global done; done += 1
    for y in dependents[x]: block(y)
def dump():
    """summary.tsv = every module that has a .status file in OUT_DIR/logs (so partial re-runs never shrink it)"""
    allrows = {}
    for f in os.listdir(logs):
        if f.endswith('.status'):
            try:
                r = open(os.path.join(logs, f), encoding='utf-8').read().split('\t')
                if len(r) >= 6: allrows[f[:-7]] = r
            except OSError: pass
    for m, r in rows.items(): allrows[m] = r
    with open(os.path.join(a.out, 'summary.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('module\tstatus\tseconds\terrors\twarnings\tsorry\tfirst_error\n')
        for m in sorted(allrows): fh.write('\t'.join(allrows[m]) + '\n')
with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
    futs = {}
    while done < total or futs:
        while ready and len(futs) < a.jobs and not os.path.exists(os.path.join(a.out, 'STOP')):
            m = ready.pop(0)
            if m in rows: continue
            s = read_status(m)
            if s and s[1] == 'ok' and os.path.exists(os.path.join(lib, m.replace('.', '/') + '.olean')):
                finish(m, s); continue
            futs[ex.submit(compile_one, m)] = m
        if not futs:
            if done < total: print('stopped (STOP file or nothing runnable): %d of %d modules decided' % (done, total)); break
            break
        d, _ = cf.wait(list(futs), return_when=cf.FIRST_COMPLETED)
        for f in d:
            m = futs.pop(f); row = f.result(); finish(m, row)
            print('%s\t%s\t%ss\terr=%s\twarn=%s\tsorry=%s\t[%d/%d, %.0f min]' % (row[0], row[1], row[2], row[3], row[4], row[5], done, total, (time.time() - t_start) / 60)); sys.stdout.flush()
            if done % 50 == 0: dump()
dump()
ok = sum(1 for r in rows.values() if r[1] == 'ok')
print('done: %d ok, %d not ok, %d undecided of %d' % (ok, len(rows) - ok, total - len(rows), total))
