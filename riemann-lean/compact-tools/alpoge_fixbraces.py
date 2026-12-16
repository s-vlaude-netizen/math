#!/usr/bin/env python3
"""alpoge_fixbraces.py - turn "unexpected token '}'; expected '|'" errors into whitespace-only patches.

usage: python3 -I alpoge_fixbraces.py OUT_DIR PATCHES.tsv MODULE [MODULE ...] [--dry]
With the Mathlib/Lean of this machine a set literal {a b} whose argument list continues on a second line, to the left of the
opening brace, no longer parses (the enclosing term position is checked); the authors' version accepted it.  For every such
error in OUT_DIR/logs/MODULE.log the tool finds the opening brace, joins the lines inside the braces into one line and appends
the replacement to PATCHES.tsv (module, old text, new text; \\n = newline).  Only whitespace changes.  The old text is taken from
OUT_DIR/src, i.e. after the patches that are already in the file, so the entries must stay in this order.
Prints each replacement; --dry prints without writing."""
import os, re, sys
args = sys.argv[1:]; dry = '--dry' in args; args = [a for a in args if a != '--dry']
out, patches, mods = args[0], args[1], args[2:]
ERR = re.compile(r"^\S+?:(\d+):(\d+): error: unexpected token '\}'; expected '\|'", re.M)
esc = lambda x: x.replace('\n', '\\n').replace('\t', '\\t')
new_lines = []
for m in mods:
    log = open(os.path.join(out, 'logs', m + '.log'), encoding='utf-8', errors='replace').read()
    p = os.path.join(out, 'src', m.replace('.', '/') + '.lean'); text = open(p, encoding='utf-8').read()
    lines = text.split('\n'); starts = [0]
    for l in lines: starts.append(starts[-1] + len(l) + 1)
    cur = text
    spots = sorted({(int(a), int(b)) for a, b in ERR.findall(log)}, reverse=True)
    for (ln, col) in spots:
        off = starts[ln - 1] + col
        if cur[off:off + 1] != '}':
            print('%s %d:%d: no } at the error position, skipped' % (m, ln, col)); continue
        depth = 0; i = off - 1
        while i >= 0:
            c = cur[i]
            if c == '}': depth += 1
            elif c == '{':
                if depth == 0: break
                depth -= 1
            i -= 1
        if i < 0: print('%s %d:%d: no opening brace found' % (m, ln, col)); continue
        old = cur[i:off + 1]
        if '\n' not in old: print('%s %d:%d: brace pair on one line, skipped' % (m, ln, col)); continue
        new = re.sub(r'\s*\n\s*', ' ', old)
        k = 0
        while cur.count(old) != 1 and k < 40:
            k += 1; old2 = cur[i - k:off + 1]; 
            if cur.count(old2) == 1: old, new = old2, re.sub(r'\s*\n\s*', ' ', old2); break
        if cur.count(old) != 1: print('%s %d:%d: text not unique, skipped' % (m, ln, col)); continue
        print('%s %d:%d\n  old: %r\n  new: %r' % (m, ln, col, old[:150], new[:150]))
        new_lines.append('%s\t%s\t%s\n' % (m, esc(old), esc(new)))
        cur = cur.replace(old, new)
if new_lines and not dry:
    with open(patches, 'a', encoding='utf-8') as fh: fh.writelines(reversed(new_lines) if False else new_lines)
    print('appended %d patch lines to %s' % (len(new_lines), patches))
