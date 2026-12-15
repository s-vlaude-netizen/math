#!/usr/bin/env python3
"""spec_try.py SRC CANDS.tsv OUT.tsv [--workers N]  -- compile-test the specialisation candidates of `spec_report.py --emit`.

For every candidate pair (B, A) the proof of B is replaced, in a private copy of B's module (the source tree is not touched), by `A ..` and by `by apply A <;> assumption`
(golf.py's `lib` variants, all variants of a module in one Lean run, every other proof of the module replaced by `sorry`).  OUT.tsv: module, B, variant, characters saved,
PASS/fail.  A PASS is a valid shorter proof of B's statement; it still has to go through the full build and the kernel checks before it is believed."""
import os, sys, tempfile, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golf

src, cands, out = sys.argv[1:4]
workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 2
src = os.path.abspath(src)
golf.load_lib(cands)
mods = sorted({l.split('\t')[0] for l in open(cands, encoding='utf-8') if l.strip()})


def compile_trial(text):
    wd = tempfile.mkdtemp(prefix='spectry_')
    tp = os.path.join(wd, 'trial.lean')
    open(tp, 'w', encoding='utf-8').write(text)
    msgs, rc = golf.run_lean(tp)
    finished = rc in (0, 1) and any(golf.SENTINEL in m.get('data', '') for m in msgs)
    return msgs, finished


def try_module(mod):
    path = os.path.join(src, *mod.split('.')) + '.lean'
    text = open(path, encoding='utf-8').read()
    lines, lemmas = golf.parse_file(text)
    golf.attach_lib(lemmas, golf.module_rel(path))
    trial, variants = golf.build_trial(lines, lemmas, ['lib'])
    if not variants:
        return [(mod, '-', 'no variant (name not matched or nothing shorter)', 0, 'fail')]
    msgs, finished = compile_trial(trial)
    err = golf.errors_by_line(msgs)
    res = []
    for v in variants:
        bad = any(v['first'] <= ln <= v['last'] for ln in err)
        verdict = 'PASS?' if (finished and not bad) else ('fail' if finished else 'unfinished')
        if verdict == 'PASS?':
            # a syntax error in a variant is reported where the parser gives up, which can be outside the variant's own lines (a `let x := ..` in the statement
            # fools golf's search for the `:=` of the proof): compile the variant alone and demand a trial without any error
            idx = v['lemma']
            only = golf.variants_lib
            golf.variants_lib = lambda L, kind=v['kind']: [x for x in only(L) if x[0] == kind]
            try:
                solo, vs = golf.build_trial(lines, lemmas, ['lib'], only={idx})
            finally:
                golf.variants_lib = only
            m2, fin2 = compile_trial(solo)
            errs = [m for m in m2 if m.get('severity') == 'error']
            verdict = 'PASS' if (fin2 and not errs) else 'fail(solo)'
        res.append((mod, lemmas[v['lemma']].name, v['kind'], v['saved'], verdict))
    return res


with open(out, 'w', encoding='utf-8') as fh, cf.ThreadPoolExecutor(workers) as ex:
    for n, res in enumerate(ex.map(try_module, mods), 1):
        for r in res:
            fh.write('\t'.join(str(x) for x in r) + '\n')
        fh.flush()
        print(f'{n}/{len(mods)} modules; passes so far: {sum(1 for l in open(out, encoding="utf-8") if l.rstrip().endswith("PASS"))}', file=sys.stderr, flush=True)
