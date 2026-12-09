#!/usr/bin/env python3
"""Compare the statements of two lean4export files at the level of the export format (a third, independent reader).

usage: python3 -I compare_exports.py CHALLENGE.ndjson MAIN.ndjson THEOREM...

For every export file it computes a canonical 128-bit hash of every name, level and expression (alpha-equivalence:
binder names and binder infos are ignored, as in Lean's `Expr` `==`), by one streaming pass; ids are dense and children
come before parents, so this is one pass with arrays indexed by id.  Then, for each declaration of the CHALLENGE file, it looks up
the declaration with the same name in the MAIN file and compares kind, universe parameters, type and (except for the
theorems named on the command line, whose challenge side is a `sorry` placeholder) value.  Prints a verdict per declaration.
"""
import sys, json, hashlib, array

def H(*parts):
    h = hashlib.blake2b(digest_size=16)
    for p in parts:
        if isinstance(p, bytes): h.update(len(p).to_bytes(4, 'little')); h.update(p)
        elif isinstance(p, str): b = p.encode(); h.update(len(b).to_bytes(4, 'little')); h.update(b)
        else: h.update(b'#'); h.update(int(p).to_bytes(16, 'little'))  # a hash (as int) or a small number
    return int.from_bytes(h.digest(), 'little')

DECL_KEYS = ('axiom', 'def', 'thm', 'opaque', 'quot', 'inductive')

def read(path):
    names = [H('anon')]          # name id -> hash ; id 0 = anonymous
    namestr = ['']               # name id -> string
    levels = [H('lzero')]        # level id -> hash ; id 0 = zero
    exprs = []                   # expr id -> hash
    decls = {}                   # full name string -> (kind, uparams-hash, type-hash, value-hash or None)
    meta = None
    with open(path, 'rb') as f:
        for line in f:
            o = json.loads(line)
            if 'meta' in o: meta = o['meta']; continue
            if 'in' in o:
                i = o['in']
                if 'str' in o:
                    pre = o['str']['pre']; s = o['str']['str']
                    names.append(H('nstr', names[pre], s)); namestr.append((namestr[pre] + '.' if pre else '') + s)
                else:
                    pre = o['num']['pre']; k = o['num']['i']
                    names.append(H('nnum', names[pre], k)); namestr.append((namestr[pre] + '.' if pre else '') + str(k))
                assert i == len(names) - 1, ('name ids not dense', i, len(names))
            elif 'il' in o:
                i = o['il']
                if 'succ' in o: v = H('lsucc', levels[o['succ']])
                elif 'max' in o: v = H('lmax', levels[o['max'][0]], levels[o['max'][1]])
                elif 'imax' in o: v = H('limax', levels[o['imax'][0]], levels[o['imax'][1]])
                elif 'param' in o: v = H('lparam', names[o['param']])
                else: raise ValueError(('unknown level', o))
                levels.append(v); assert i == len(levels) - 1
            elif 'ie' in o:
                i = o['ie']
                if 'bvar' in o: v = H('bvar', o['bvar'])
                elif 'sort' in o: v = H('sort', levels[o['sort']])
                elif 'const' in o: v = H('const', names[o['const']['name']], *[levels[u] for u in o['const']['us']])
                elif 'app' in o: v = H('app', exprs[o['app']['fn']], exprs[o['app']['arg']])
                elif 'lam' in o: v = H('lam', exprs[o['lam']['type']], exprs[o['lam']['body']])
                elif 'forallE' in o: v = H('pi', exprs[o['forallE']['type']], exprs[o['forallE']['body']])
                elif 'letE' in o:
                    l = o['letE']; v = H('let', exprs[l['type']], exprs[l['value']], exprs[l['body']])
                elif 'proj' in o:
                    p = o['proj']; v = H('proj', names[p['typeName']], p['idx'], exprs[p['struct']])
                elif 'natVal' in o: v = H('nat', str(o['natVal']))
                elif 'strVal' in o: v = H('str', o['strVal'])
                elif 'mdata' in o: v = exprs[o['mdata']['expr']]   # metadata is transparent to the kernel
                else: raise ValueError(('unknown expr', o))
                exprs.append(v); assert i == len(exprs) - 1
            else:
                for k in DECL_KEYS:
                    if k in o:
                        d = o[k]
                        if k == 'inductive':
                            for t in d.get('types', []):
                                decls[namestr[t['name']]] = ('inductive', H(*[names[u] for u in t.get('levelParams', [])]), exprs[t['type']], None)
                            for c in d.get('ctors', []):
                                decls[namestr[c['name']]] = ('ctor', H(*[names[u] for u in c.get('levelParams', [])]), exprs[c['type']], None)
                            for r in d.get('recs', []):
                                decls[namestr[r['name']]] = ('rec', H(*[names[u] for u in r.get('levelParams', [])]), exprs[r['type']], None)
                        else:
                            nm = namestr[d['name']]
                            val = exprs[d['value']] if 'value' in d else None
                            decls[nm] = (k, H(*[names[u] for u in d.get('levelParams', [])]), exprs[d['type']], val)
                        break
                else:
                    raise ValueError(('unknown record', list(o)[:3]))
    return meta, decls, (len(names), len(levels), len(exprs))

def main():
    ch, mn = sys.argv[1], sys.argv[2]
    thms = set(sys.argv[3:])
    mc, dc, cc = read(ch); print('challenge export:', mc['lean'], 'names/levels/exprs', cc, 'declarations', len(dc)); sys.stdout.flush()
    mm, dm, cm = read(mn); print('main export:     ', mm['lean'], 'names/levels/exprs', cm, 'declarations', len(dm)); sys.stdout.flush()
    bad = 0
    for nm in sorted(dc):
        kind, up, ty, val = dc[nm]
        if nm not in dm:
            print('MISSING in main:', nm, kind); bad += 1; continue
        kind2, up2, ty2, val2 = dm[nm]
        ok_ty = (ty == ty2); ok_up = (up == up2)
        if nm in thms:
            status = 'statement identical' if ok_ty and ok_up and kind == 'thm' and kind2 == 'thm' else 'STATEMENT DIFFERS'
            print(f'  {nm}: {status}; challenge side kind={kind}, main side kind={kind2}, main has value={val2 is not None}')
            if status != 'statement identical': bad += 1
        else:
            same = ok_ty and ok_up and (kind == kind2) and (val == val2)
            if not same:
                print(f'  DIFFERS: {nm} (kind {kind}/{kind2}, type same {ok_ty}, uparams same {ok_up}, value same {val == val2})'); bad += 1
    print('declarations in the challenge export:', len(dc), '; mismatches:', bad)
    print('ALL CHALLENGE DECLARATIONS ARE PRESENT IDENTICALLY IN THE MAIN EXPORT' if bad == 0 else 'MISMATCH')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
