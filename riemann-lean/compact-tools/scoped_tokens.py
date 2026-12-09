#!/usr/bin/env python3
"""Which namespaces carry scoped notation, and which tokens does it add?  (a table for lintfix.py pass2)

An `open Foo` whose only job is to switch on a scoped notation leaves no trace in the compiled constants (`𝓝` is `nhds`), so the table of name prefixes
that UsedComps.lean writes calls it unused.  This script scans the sources of Mathlib (and any other package) for `scoped notation`, `scoped infix`, ...,
`scoped[NS] notation ...` commands and writes `namespace <TAB> token` lines; pass2 does not try to drop `open Foo` in a file that contains one of Foo's tokens.

usage: scoped_tokens.py [PACKAGE_DIR ...] > scoped_tokens.tsv        (default: the Mathlib of the project, ~/lsernau/grh-lean/grh-compacter/.lake/packages)
"""
import os
import re
import sys

CMD = re.compile(r'^\s*(?:@\[[^\]]*\]\s*)?(?:(?:local|private|protected)\s+)*scoped(?:\[([A-Za-z0-9_.]+)\])?\s+'
                 r'(notation3?|infix[lr]?|prefix|postfix|macro|syntax|binder_predicate|macro_rules|elab)\b')
NS = re.compile(r'^\s*namespace\s+([A-Za-z0-9_.«»]+)')
END = re.compile(r'^\s*end(?:\s+([A-Za-z0-9_.«»]+))?\s*$')
STR = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"')
TOP = re.compile(r'^(?:@\[|[a-z/])')          # a command at column 0 ends the previous one


def scan_file(path):
    out = []
    stack = []
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    i = 0
    while i < len(lines):
        l = lines[i]
        m = NS.match(l)
        if m and not l.startswith(' '):
            stack.append(m.group(1))
        else:
            e = END.match(l)
            if e and not l.startswith(' ') and e.group(1) and stack and stack[-1] == e.group(1):
                stack.pop()
        c = CMD.match(l)
        if c:
            ns = c.group(1) or '.'.join(stack)
            block = [l]
            j = i + 1
            while j < len(lines) and lines[j].startswith((' ', '\t')) and lines[j].strip():
                block.append(lines[j])
                j += 1
            for s in STR.findall(' '.join(block)):
                t = s.strip()
                if t and not re.fullmatch(r'[A-Za-z0-9_ ]+', t) or (t and len(t) > 1):
                    out.append((ns, t))
        i += 1
    return out


def main():
    roots = sys.argv[1:] or [os.path.expanduser('~/lsernau/grh-lean/grh-compacter/.lake/packages')]
    seen = set()
    for root in roots:
        for dp, _, fs in os.walk(root):
            if '/.lake' in dp.replace(root, '', 1):
                continue
            for f in fs:
                if f.endswith('.lean'):
                    for ns, t in scan_file(os.path.join(dp, f)):
                        if (ns, t) not in seen:
                            seen.add((ns, t))
    for ns, t in sorted(seen):
        print(f'{ns}\t{t}')


if __name__ == '__main__':
    main()
