"""deadchain.py [SRC]

Which declarations of a Lean source tree can be removed without any risk for the rest of the tree?  A `lemma`/`theorem`/`def`/`abbrev` without an attribute is
dead if its name (last component) is not mentioned, as an identifier, anywhere in the tree outside dead declarations: not in another declaration, not in an
`attribute [..]` command, not in a `simp [..]` list.  Declarations with an attribute (`@[simp]`, `@[norm_cast]`, ...) and every other kind of command (`instance`,
`structure`, `notation`, ...) count as roots, because elaboration can use them without naming them.  The result of the run in COMPACT_LOG_ROUND2.md section 5: none
(8,726 attribute-free declarations, all reachable).  Pure text analysis: no Lean needed.  The five main theorems in `Main.lean` are left out."""
import os, re, sys, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lintfix
src = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/lsernau/grh-lean/grh-compacter/src')
TOK = re.compile(r"[\w'][\w'!?]*")
DECL = re.compile(r"(?m)^((?:@\[[^\]\n]*\][ \t]*\n?)*)((?:private[ \t]+|protected[ \t]+|noncomputable[ \t]+|nonrec[ \t]+)*)(lemma|theorem|def|abbrev)[ \t]+([^\s:({\[⟨]+)")
CMD = re.compile(r"(?m)^(?=[^\s\-/])")
decls = []          # (file, name, last, start, end, attributed)
roots = collections.Counter()   # tokens referenced from text outside attribute-free named declarations
total_text = {}
for dp, _, fs in os.walk(src):
    for f in fs:
        if not f.endswith('.lean'): continue
        p = os.path.join(dp, f); t = open(p, encoding='utf-8').read(); m = lintfix.code_mask(t)
        rel = os.path.relpath(p, src)[:-5]
        spans = []
        for d in DECL.finditer(m):
            attrs, mods, kw, name = d.groups()
            name = name.rstrip('.'); last = name.split('.')[-1]
            ls = m.rfind('\n', 0, d.start()); prev = m[m.rfind('\n', 0, max(ls, 0)) + 1: ls] if ls > 0 else ''
            attributed = bool(attrs.strip()) or prev.lstrip().startswith('@[')
            nxt = CMD.search(m, d.end()); end = nxt.start() if nxt else len(m)
            decls.append((rel, name, last, d.start(), end, attributed, m[d.start():end]))
            if not attributed and rel != 'Main': spans.append((d.start(), end))
        # root text = everything except the attribute-free named declaration spans
        pos = 0; rootparts = []
        for a, b in sorted(spans):
            rootparts.append(m[pos:a]); pos = b
        rootparts.append(m[pos:])
        for w in TOK.findall(''.join(rootparts)): roots[w] += 1
        # attributed declarations & Main are roots too: their text is inside `rootparts` (not in spans) already
free = [d for d in decls if not d[5] and d[0] != 'Main']
refd = set(roots)
tokens_of = {id(d): set(TOK.findall(d[6])) - {d[2]} for d in free}
changed = True; alive = set()
while changed:
    changed = False
    for d in free:
        if id(d) in alive: continue
        if d[2] in refd:
            alive.add(id(d)); changed = True
            before = len(refd); refd |= tokens_of[id(d)]
dead = [d for d in free if id(d) not in alive]
tot = sum(lintfix.nonws(d[6]) for d in dead)
print(len(free), 'attribute-free named declarations;', len(dead), 'unreachable from roots by name,', tot, 'non-ws chars')
for d in sorted(dead, key=lambda d: -lintfix.nonws(d[6]))[:30]:
    print(lintfix.nonws(d[6]), d[0], d[1])
if dead and len(sys.argv) > 2:
    json.dump([(d[0], d[1], lintfix.nonws(d[6])) for d in dead], open(sys.argv[2], 'w'))
