#!/usr/bin/env python3
"""Lexer-aware comment stripper for Lean 4 sources (read the file, write the stripped text; never edits in place).

usage: python3 -I strip_comments.py SRC_DIR OUT_DIR      copy every .lean file of SRC_DIR to OUT_DIR with comments removed
       python3 -I strip_comments.py --stats SRC_DIR      only print statistics

What is removed: `-- ...` line comments, `/- ... -/` block comments (nested), including `/-- doc -/` and `/-! module doc -/`.
What is kept exactly: everything else (string literals, char literals, `«...»` identifiers, indentation of code lines).
A comment inside a line is replaced by one space (so tokens never fuse); a line that holds only a comment (or becomes blank)
is dropped; trailing whitespace is removed; runs of blank lines are removed altogether.
"""
import os, re, sys

IDCH = re.compile(r"[A-Za-z0-9_'.!?\u0080-￿]")

def strip(text):
    out = []          # list of output chars
    i, n = 0, len(text)
    removed_comment_chars = 0
    while i < n:
        c = text[i]
        two = text[i:i + 2]
        if two == '--':                      # line comment
            j = text.find('\n', i)
            if j < 0: j = n
            removed_comment_chars += j - i
            out.append('\x00')               # marker: a comment was here
            i = j
            continue
        if two == '/-':                      # block comment, nested
            depth, j = 1, i + 2
            while j < n and depth > 0:
                if text.startswith('/-', j): depth += 1; j += 2
                elif text.startswith('-/', j): depth -= 1; j += 2
                else: j += 1
            removed_comment_chars += j - i
            out.append('\x00')
            i = j
            continue
        if c == '"':                         # string literal (also after s!, f!, m!, r etc.; raw strings r#"..."#)
            # raw string?  r"..." / r#"..."#
            k = i - 1
            hashes = 0
            while k >= 0 and text[k] == '#': hashes += 1; k -= 1
            if k >= 0 and text[k] == 'r' and (k == 0 or not IDCH.match(text[k - 1])):
                end = '"' + '#' * hashes
                j = text.find(end, i + 1)
                j = n if j < 0 else j + len(end)
            else:
                j = i + 1
                while j < n:
                    if text[j] == '\\': j += 2; continue
                    if text[j] == '"': j += 1; break
                    j += 1
            out.append(text[i:j]); i = j; continue
        if c == "'":                         # char literal, but not the prime of an identifier
            prev = text[i - 1] if i > 0 else ' '
            if not IDCH.match(prev):
                m = re.match(r"'(\\x[0-9a-fA-F]{2}|\\u\{?[0-9a-fA-F]+\}?|\\.|[^\\'\n])'", text[i:i + 12])
                if m:
                    out.append(m.group(0)); i += len(m.group(0)); continue
        if c == '«':                         # «escaped identifier»
            j = text.find('»', i)
            j = n if j < 0 else j + 1
            out.append(text[i:j]); i = j; continue
        out.append(c); i += 1
    s = ''.join(out)
    lines = []
    for ln in s.split('\n'):
        # a comment marker that starts a line (only blanks before it) vanishes, any other one becomes a single space
        parts = ln.split('\x00')
        ln2 = parts[0]
        for part in parts[1:]:
            ln2 += ('' if ln2.strip() == '' else ' ') + part
        ln2 = ln2.rstrip()
        if not ln2.strip(): continue         # blank line or line that held only comments
        lines.append(ln2)
    return '\n'.join(lines) + '\n', removed_comment_chars

def main():
    args = sys.argv[1:]
    stats_only = False
    if args and args[0] == '--stats': stats_only = True; args = args[1:]
    src = args[0]; dst = args[1] if len(args) > 1 else None
    tot_in_lines = tot_out_lines = tot_in_bytes = tot_out_bytes = 0
    nfiles = 0
    for dp, dn, fs in os.walk(src):
        dn[:] = [d for d in dn if d not in ('.lake', '.git')]
        for f in fs:
            if not f.endswith('.lean'): continue
            p = os.path.join(dp, f)
            raw = open(p, encoding='utf8').read()
            new, _ = strip(raw)
            nfiles += 1
            tot_in_lines += raw.count('\n'); tot_out_lines += new.count('\n')
            tot_in_bytes += len(raw.encode()); tot_out_bytes += len(new.encode())
            if not stats_only:
                q = os.path.join(dst, os.path.relpath(p, src))
                os.makedirs(os.path.dirname(q), exist_ok=True)
                open(q, 'w', encoding='utf8').write(new)
    print(f'{nfiles} files: lines {tot_in_lines} -> {tot_out_lines}; bytes {tot_in_bytes} -> {tot_out_bytes}')

if __name__ == '__main__':
    main()
