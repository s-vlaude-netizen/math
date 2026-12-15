#!/usr/bin/env python3
"""alpoge_shorten.py - what do the numbered identifiers (and a few other mechanical things) cost in the
Alpoge-Anonymous-Claude Lean sources, and how much would a frequency-ordered, collision-aware renaming save?
Text level only. Read-only on the sources; nothing is compiled or executed.
usage: python3 -I alpoge_shorten.py [--exclude TOKENS.txt] [--map-out MAP.tsv] OUT_DIR ROOT [ROOT ...]      (ROOT contains Arithmetic/project-*/src)
  --exclude: one token per line (Lean/Mathlib token table); no new name may equal one.  --map-out: atom, new name, count for every atom.
writes OUT_DIR/shorten_summary.txt, clones_exact_top.tsv, clones_shape_top.tsv
"""
import collections, hashlib, itertools, os, re, string, sys

args = sys.argv[1:]; excl_file = map_out = None
while args and args[0].startswith('--'):
    if args[0] == '--exclude': excl_file = args[1]
    elif args[0] == '--map-out': map_out = args[1]
    else: sys.exit('unknown option ' + args[0])
    args = args[2:]
out_dir, roots = args[0], args[1:]
os.makedirs(out_dir, exist_ok=True)
EXCL = set(l.strip() for l in open(excl_file, encoding='utf-8')) - {''} if excl_file else set()
to_atoms = set()
ATOM = re.compile(r'[wv]\d{6}')
TOK = re.compile(r"[^\W\d][\w'!?]*")
IDC = set(string.ascii_letters + string.digits + "_'!?")
DECL = re.compile(r"(?:@\[[^\]\n]*\]\s*)?(?:(?:private|protected|noncomputable|partial|unsafe|nonrec)\s+)*"
                  r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|example)\b")
HEAD = {'import', 'set_option', 'open', 'namespace', 'end', 'section', 'variable', 'universe', 'attribute',
        'noncomputable', 'local', 'scoped', 'omit', 'include', 'macro', 'syntax', 'notation'}
RESERVED = set("""at by do if in fun let mut for try of to as is or and not else then from have show calc with end open
section namespace variable universe theorem lemma def instance structure class inductive abbrev example axiom where
deriving extends mutual private protected partial unsafe import export attribute macro syntax notation infix prefix
postfix local scoped term tactic elab Type Sort Prop forall exists true false sorry this rfl id fst snd mp mpr ih inst
left right val mk rec cases ext simp rw exact intro apply omega norm_num ring linarith""".split())
MINBLOCK = 150

seen = set(); nseen = 0
tot = collections.Counter()
atoms = collections.Counter(); shapes = collections.Counter()
prefixes = collections.Counter(); suffixes = collections.Counter()
short_tokens = set(); heads = collections.Counter()
exact = {}; shape = {}
variants = collections.defaultdict(list)

def key(t):
    return hashlib.blake2b(t.encode('utf-8', 'replace'), digest_size=12).digest()

for root in roots:
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d != '.lake')
        for f in sorted(fn):
            if not f.endswith('.lean'):
                continue
            p = os.path.join(dp, f)
            try:
                raw = open(p, 'rb').read()
            except OSError:
                continue
            nseen += 1
            h = hashlib.sha1(raw).digest()
            if h in seen:
                continue
            seen.add(h)
            text = raw.decode('utf-8', 'replace'); n = len(text)
            rel = p.split('/src/', 1)[1] if '/src/' in p else f
            variants[rel].append((p, n))
            tot['files'] += 1; tot['chars'] += n; tot['lines'] += text.count('\n') + 1
            tot['nonws'] += n - text.count(' ') - text.count('\n') - text.count('\t') - text.count('\r')
            for m in ATOM.finditer(text):
                s, e = m.span()
                a = s > 0 and text[s - 1] in IDC
                b = e < n and text[e] in IDC
                shapes[(a, b)] += 1; atoms[m.group()] += 1
                if a and text[s - 2:s] == 'to': to_atoms.add(m.group())
                if a:
                    k = s
                    while k > 0 and k > s - 8 and text[k - 1] in IDC:
                        k -= 1
                    prefixes[text[k:s]] += 1
                if b:
                    k = e
                    while k < n and k < e + 8 and text[k] in IDC:
                        k += 1
                    suffixes[text[e:k]] += 1
            short_tokens.update(t for t in TOK.findall(text) if len(t) <= 6)
            cur = None; blocks = []
            for ln in text.split('\n'):
                if ln and ln[0] not in ' \t':
                    if cur:
                        blocks.append(cur)
                    cur = [ln]
                elif cur is not None:
                    cur.append(ln)
            if cur:
                blocks.append(cur)
            for b in blocks:
                first = b[0]; w = first.split(None, 1)[0] if first.strip() else ''
                if DECL.match(first):
                    t = '\n'.join(b).rstrip()
                    if len(t) < MINBLOCK:
                        heads['<decl, short>'] += len(t); continue
                    heads['<decl, long>'] += len(t)
                    k1 = key(t); r = exact.get(k1)
                    if r:
                        r[0] += 1
                        if rel not in r[4] and len(r[4]) < 3: r[4].append(rel)
                    else: exact[k1] = [1, len(t), rel, first[:110], [rel]]
                    idm = {}
                    k2 = key(ATOM.sub(lambda m: idm.setdefault(m.group(), 'A%d' % len(idm)), t)); r = shape.get(k2)
                    if r:
                        r[0] += 1
                        if rel not in r[4] and len(r[4]) < 3: r[4].append(rel)
                    else: shape[k2] = [1, len(t), rel, first[:110], [rel]]
                elif w in HEAD:
                    heads[w] += sum(len(x) + 1 for x in b)
                else:
                    heads['<other>'] += sum(len(x) + 1 for x in b)

L = []
def P(s=''):
    L.append(s); print(s)

C, NW = tot['chars'], tot['nonws']
P('files read %d, distinct contents %d; chars %d, non-whitespace chars %d, lines %d' % (nseen, tot['files'], C, NW, tot['lines']))
P('top-level text by kind (chars, share of all chars):')
for k, v in heads.most_common():
    P('  %-16s %12d  %5.1f %%' % (k, v, 100 * v / C))
occ = sum(atoms.values())
P('\nnumbered atoms: %d distinct, %d occurrences = %d chars (%.1f %% of all chars)' % (len(atoms), occ, 7 * occ, 100 * 7 * occ / C))
P('  boundary shape (embedded-before, embedded-after): ' + ', '.join('%s=%d' % (k, v) for k, v in shapes.most_common()))
P('  embedded prefixes: ' + ', '.join('%s x%d' % kv for kv in prefixes.most_common(8)))
P('  embedded suffixes: ' + ', '.join('%s x%d' % kv for kv in suffixes.most_common(8)))
taken = short_tokens | RESERVED | EXCL
ranked = [a for a, _ in atoms.most_common()]; cnt = [atoms[a] for a in ranked]
P('  distinct tokens of length <= 6 in the corpus (names a renaming must avoid): %d; extra excluded tokens: %d; atoms used as to<id>: %d' % (len(short_tokens), len(EXCL), len(to_atoms)))

def alnum_names(first, rest, minlen):
    gen = (''.join(c) for Ln in itertools.count(minlen) for c in itertools.product(first, *([rest] * (Ln - 1))))
    out = []
    for a in ranked:
        while True:
            nm = next(gen)
            if nm in taken or nm.startswith('to') or (a in to_atoms and ('to' + nm) in taken):
                continue
            break
        out.append(nm)
    return out

NAMES2 = alnum_names(string.ascii_letters, string.ascii_letters + string.digits, 2)
NAMES1 = alnum_names(string.ascii_letters, string.ascii_letters + string.digits, 1)
assert len(set(NAMES2)) == len(NAMES2) and not (set(NAMES2) & taken), 'name clash'
schemes = [('decimal rank, prefix letter kept (w0, w1, ... w9, w10, ...)', [1 + len(str(i)) for i in range(len(ranked))]),
           ('ASCII letters/digits, >= 2 chars, avoiding corpus tokens', [len(n) for n in NAMES2]),
           ('ASCII letters/digits, >= 1 char, avoiding corpus tokens', [len(n) for n in NAMES1])]
P('\nrenaming schemes, frequency ordered (7 chars per id today); saving counts every occurrence:')
for name, lens in schemes:
    sav = sum(c * (7 - l) for c, l in zip(cnt, lens))
    hist = collections.Counter()
    for c, l in zip(cnt, lens):
        hist[l] += c
    P('  %s\n    saves %d chars = %.1f %% of all chars, %.1f %% of non-whitespace; occurrences by new length: %s' %
      (name, sav, 100 * sav / C, 100 * sav / NW, ', '.join('%d:%.0f%%' % (k, 100 * v / occ) for k, v in sorted(hist.items()))))
if map_out:
    with open(map_out, 'w', encoding='utf-8') as fh:
        for a, nm, c in zip(ranked, NAMES2, cnt):
            fh.write('%s\t%s\t%d\n' % (a, nm, c))
P('  hard cap (every id one char): %d chars = %.1f %% of all chars' % (6 * occ, 100 * 6 * occ / C))

def dups(d, fname, label):
    rows = sorted(d.values(), key=lambda r: -(r[0] - 1) * r[1])
    sav = sum((r[0] - 1) * r[1] for r in rows); grp = sum(1 for r in rows if r[0] > 1)
    P('\n%s clones among declaration blocks of >= %d chars: %d groups with copies, removable chars %d = %.2f %% of all chars' %
      (label, MINBLOCK, grp, sav, 100 * sav / C))
    with open(os.path.join(out_dir, fname), 'w', encoding='utf-8') as fh:
        fh.write('copies\tchars\tsaving\tfile\tfirst line\n')
        for r in rows[:300]:
            if r[0] > 1:
                fh.write('%d\t%d\t%d\t%s\t%s\n' % (r[0], r[1], (r[0] - 1) * r[1], r[2], r[3].replace('\t', ' ')))
    one = sum((r[0] - 1) * r[1] for r in rows if r[0] > 1 and len(r[4]) == 1)
    many = sum((r[0] - 1) * r[1] for r in rows if r[0] > 1 and len(r[4]) > 1)
    P('   copies under one module name (variants of a module): %d chars; under different module names: %d chars (%.2f %% of all chars)' % (one, many, 100 * many / C))
    for r in [r for r in rows if r[0] > 1 and len(r[4]) > 1][:6]:
        P('   different modules x%d, %d chars: %s  [%s]' % (r[0], r[1], r[3][:70], ' | '.join(r[4])))
    for r in rows[:3]:
        if r[0] > 1:
            P('   x%d, %d chars: %s  [%s]' % (r[0], r[1], r[3][:80], r[2]))
dups(exact, 'clones_exact_top.tsv', 'exact')
dups(shape, 'clones_shape_top.tsv', 'shape (atoms abstracted)')

groups = [(rel, v) for rel, v in variants.items() if len(v) > 1]
extra_files = sum(len(v) - 1 for _, v in groups); extra_chars = already = 0
for rel, v in groups[:30000]:
    try:
        base = set(open(v[0][0], encoding='utf-8', errors='replace').read().split('\n'))
        for p, n in v[1:]:
            ls = open(p, encoding='utf-8', errors='replace').read().split('\n')
            extra_chars += n; already += sum(len(x) + 1 for x in ls if x in base)
    except OSError:
        pass
P('\nmodule names with several distinct contents: %d names, %d extra files, %d chars; %d chars (%.0f %%) of those lines already occur in the first variant'
  % (len(groups), extra_files, extra_chars, already, 100 * already / max(1, extra_chars)))
open(os.path.join(out_dir, 'shorten_summary.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
