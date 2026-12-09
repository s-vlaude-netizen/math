#!/usr/bin/env python3
"""campaign.py PROJ_SRC STATE_DIR [--kinds a,b,c] [--workers N] [--list FILE [--top K]]

Runs golf.py on every .lean file below PROJ_SRC (except Main.lean and Statements.lean at the top, whose text must stay verbatim), smallest
files first (or, with --list, the first K files of FILE, in its order; one module path per line, with or without `.lean`), N files at a time.  Resumable: STATE_DIR/results.tsv lists the finished files.  Every ~20 minutes the changed sources are committed
in the project's local git repository.  Create STATE_DIR/STOP to finish the running files and exit.
"""
import os, sys, subprocess, time, threading, concurrent.futures as cf

src = os.path.abspath(sys.argv[1]); state = os.path.abspath(sys.argv[2]); os.makedirs(state, exist_ok=True)
kinds = 'ns,nsS,nsD,nc,end,open'; workers = 3
a = sys.argv[3:]
if '--kinds' in a: kinds = a[a.index('--kinds') + 1]
if '--workers' in a: workers = int(a[a.index('--workers') + 1])
HERE = os.path.dirname(os.path.abspath(__file__))
GOLF = os.path.join(HERE, 'golf.py')
proj = os.path.dirname(src)
resf = os.path.join(state, 'results.tsv'); logdir = os.path.join(state, 'logs'); os.makedirs(logdir, exist_ok=True)
done = set()
if os.path.exists(resf):
    for l in open(resf):
        p = l.rstrip('\n').split('\t')
        if len(p) >= 4 and p[3] == 'ok': done.add(p[0])
files = []
for dp, _, fs in os.walk(src):
    for f in fs:
        if f.endswith('.lean'):
            full = os.path.join(dp, f); rel = os.path.relpath(full, src)
            if rel in ('Main.lean', 'Statements.lean'): continue
            files.append((os.path.getsize(full), rel))
files.sort()
todo = [r for _, r in files if r not in done]
if '--list' in a:
    order = [l.strip() for l in open(a[a.index('--list') + 1]) if l.strip()]
    order = [o if o.endswith('.lean') else o + '.lean' for o in order]
    if '--top' in a: order = order[:int(a[a.index('--top') + 1])]
    have = {r for _, r in files}
    todo = [r for r in order if r in have and r not in done]
print(f'{len(files)} files, {len(done)} done, {len(todo)} to do, kinds={kinds}, workers={workers}', flush=True)
lock = threading.Lock(); last_commit = [time.time()]; finished = [0]

def git(*args):
    return subprocess.run(['git', '-C', proj] + list(args), capture_output=True, text=True)

def commit(msg):
    git('add', '-A', 'src')
    r = git('commit', '-q', '-m', msg)
    return r.returncode == 0

def work(rel):
    if os.path.exists(os.path.join(state, 'STOP')): return
    path = os.path.join(src, rel); t0 = time.time()
    env = dict(os.environ, GOLF_LOGDIR=logdir)
    try:
        p = subprocess.run(['python3', GOLF, 'run', '--kinds', kinds, path], capture_output=True, text=True, timeout=3600, env=env)
        out = p.stdout.strip().split('\n')[-1] if p.stdout.strip() else ''
        saved = out.split('saved ')[1].split(' ')[0] if 'saved ' in out else '?'
        status = 'ok' if p.returncode == 0 and saved != '?' else f'rc{p.returncode}'
        if status != 'ok': print(rel, 'FAILED', p.stderr[-500:], flush=True)
    except subprocess.TimeoutExpired:
        saved, status = '0', 'timeout'
    with lock:
        open(resf, 'a').write(f'{rel}\t{saved}\t{time.time()-t0:.0f}\t{status}\n')
        finished[0] += 1
        if time.time() - last_commit[0] > 1200:
            commit(f'golf campaign: {finished[0]} files processed in this run'); last_commit[0] = time.time()

with cf.ThreadPoolExecutor(max_workers=workers) as ex:
    list(ex.map(work, todo))
with lock:
    commit(f'golf campaign: run finished ({finished[0]} files)')
print('campaign finished', flush=True)
