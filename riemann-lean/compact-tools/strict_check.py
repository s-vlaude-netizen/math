#!/usr/bin/env python3
"""strict_check.py MODULE...   (e.g. Lib/Adelic/Witt/MaximalCompact)
Compiles the CURRENT source of each module at its module path (as golf.py does) and compares the result strictly (OleanStrict.lean: constant names including
auxiliary ones, binder names and binder annotations) with the original build of the module.  Tells whether an edit can change the byte stream of `leanexport`."""
import os, sys, subprocess, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import golf
STRICT = os.path.join(golf.HERE, 'OleanStrict.lean')
for rel in sys.argv[1:]:
    rel = rel[:-5] if rel.endswith('.lean') else rel
    text = open(os.path.join(golf.PROJ, 'src', rel + '.lean'), encoding='utf-8').read()
    wd = tempfile.mkdtemp(prefix='strict_')
    errs, rc, ol = golf.compile_text(text, rel, wd)
    if errs or rc != 0:
        print(rel, 'COMPILE FAILED', str(errs[:1])[:300], flush=True); shutil.rmtree(wd, ignore_errors=True); continue
    orig = os.path.join(golf.PROJ, '.lake/build/lib/lean', rel + '.olean')
    p = subprocess.run([golf.LK, 'env', 'lean', '--run', STRICT, orig, ol], capture_output=True, text=True, timeout=900)
    print(rel, '->', (p.stdout + p.stderr).strip().replace('\n', ' | ')[:1500], flush=True)
    shutil.rmtree(wd, ignore_errors=True)
