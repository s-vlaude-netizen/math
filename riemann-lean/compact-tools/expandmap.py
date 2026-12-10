#!/usr/bin/env python3
"""expandmap.py KEYWORDS.tsv SRC OUT

Writes a copy of the Lean tree SRC to OUT in which every character of the entry's own respelling map is a token of its own, and a character that stands for
several Lean tokens (`by simp [ * ]`, `noncomputable section`, ...) is replaced by what it stands for.  KEYWORDS.tsv has the columns `token`, `stands for`,
`kind` (the layout of `maps/keywords.tsv` of the entries that spell keywords as single characters).  Strings, character literals and comments are left alone;
aliases (field-notation names made of identifier characters) are left alone, since one name stands for one name.

Why: tokenscore.py counts a character that stands for `by simp [ * ]` as one token, and glues a notation character to the identifier next to it (Python's `\\w`
takes Cyrillic letters, Lean's identifiers do not), so a respelling lowers the count without making the proof shorter.  Run tokenscore.py on OUT to see the
count in ordinary Lean spelling.  This is a text-level expansion, a lower bound for the effect (the notations of constants stay one token each, as they were)."""
import csv, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts

LITERAL = re.compile(r'"(?:[^"\\]|\\.)*"|(?<![\w\'])\'(?:[^\'\\\n]|\\.)\'')


def load(path):
    rows = list(csv.reader(open(path, encoding='utf-8'), delimiter='\t'))
    out, many = {}, 0
    for r in rows[1:]:
        if len(r) < 3 or not r[0] or r[2].startswith('alias'):
            continue
        exp = r[1].strip()
        if len(ts.tokens(exp)) > 1:
            out[r[0]] = ' %s ' % exp
            many += 1
        else:
            out[r[0]] = ' %s ' % r[0]       # one token: only keep it apart from its neighbours
    return out, many


def expand(text, table, pat):
    parts, i = [], 0
    for m in LITERAL.finditer(text):
        parts.append(pat.sub(lambda k: table[k.group(0)], text[i:m.start()]))
        parts.append(m.group(0))
        i = m.end()
    parts.append(pat.sub(lambda k: table[k.group(0)], text[i:]))
    return ''.join(parts)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    table, many = load(sys.argv[1])
    pat = re.compile('|'.join(re.escape(k) for k in sorted(table, key=len, reverse=True)))
    src, out = sys.argv[2], sys.argv[3]
    files = changed = 0
    for dp, dn, fn in os.walk(src):
        for f in fn:
            if not f.endswith('.lean'):
                continue
            p = os.path.join(dp, f)
            q = os.path.join(out, os.path.relpath(p, src))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            s = open(p, encoding='utf-8').read()
            t = expand(ts.strip_comments(s), table, pat)
            open(q, 'w', encoding='utf-8').write(t)
            files += 1
            changed += t != s
    print('map: %d characters, %d of them stand for several tokens; %d files written, %d changed' % (len(table), many, files, changed))


if __name__ == '__main__':
    main()
