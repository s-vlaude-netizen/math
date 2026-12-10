#!/usr/bin/env python3
"""restore_docs.py BASE OURS THEIRS OUT

Puts the documentation of THEIRS back into OURS.  BASE is the comment-free tree both come from (grh-compacter), OURS the tree to document (the record tree),
THEIRS the same project with its comments (the upstream compact edition).  All three are `src` folders with the same file names.  Per file: a three-way
merge (`git merge-file --ours`: conflicts go to OURS), then every doc comment `/-- ... -/` whose next code line is not the start of a declaration (a round of
edits moved things around) is dropped.  A second pass then looks at every declaration of OURS that still has no doc comment (the merge loses the ones next
to edited lines) and puts the doc comment THEIRS has for the same keyword and name in front of it, after any `omit ... in` lines; a file without module doc
gets THEIRS's after its imports.  The result must have the very same tokens as OURS once comments are removed, otherwise OURS is written unchanged.
Prints one summary line: files, docstrings and module docs before and after, files that fell back."""
import os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokenscore as ts

DECL = re.compile(r'^(?:@\[[^\n]*\]\s*)*(?:(?:private|protected|noncomputable|unsafe|partial|nonrec|scoped|local)\s+)*'
                  r'(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|macro|syntax|notation|infix|infixl|infixr|prefix|postfix|elab|declare_syntax_cat|macro_rules|attribute)\b')
DOC = re.compile(r'/--.*?-/', re.S)


def drop_misplaced(text):
    """remove doc comments that are not directly followed by a declaration; returns (text, kept, dropped)"""
    out, i, kept, dropped = [], 0, 0, 0
    for m in DOC.finditer(text):
        rest = text[m.end():]
        nxt = ''
        for line in rest.split('\n'):
            s = line.strip()
            if s and not s.startswith('--'):
                nxt = s
                break
        out.append(text[i:m.start()])
        if DECL.match(nxt) or nxt.startswith('@['):
            out.append(m.group(0))
            kept += 1
        else:
            dropped += 1
        i = m.end()
    out.append(text[i:])
    return ''.join(out), kept, dropped

ATTR = r'(?:@\[[^\n]*?\]\s*)?'
MODS = r'(?:(?:private|protected|noncomputable|unsafe|partial|nonrec)\s+)*'
HEAD = re.compile(r'^[ \t]*' + ATTR + MODS + r'(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b[ \t]*' + ATTR
                  + r'(?:\(priority\s*:=[^)]*\)[ \t]*)?([^\s(){}\[\]⦃⦄:,]+)?')
ANY_COMMENT = re.compile(r'/-.*?-/', re.S)


def mask(text):
    """same text with the inside of every block comment blanked (newlines kept), so keyword searches see code only"""
    return ANY_COMMENT.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text)


def declarations(text):
    """[(line index, kind, name or None)] for the declaration lines of text (comments are blanked first)"""
    out = []
    for i, line in enumerate(mask(text).split('\n')):
        m = HEAD.match(line)
        if m:
            out.append((i, m.group(1), m.group(2)))
    return out


def theirs_docs(text):
    """{(kind, name): [doc comment text]} for the doc comments of text that sit in front of a named declaration"""
    res = {}
    mlines = mask(text).split('\n')
    for m in DOC.finditer(text):
        end_line = text.count('\n', 0, m.end())
        cand = [text[m.end():].split('\n', 1)[0]] + mlines[end_line + 1:end_line + 4]
        found = None
        for c in cand:
            if not c.strip() or c.strip().startswith('--'):
                continue
            h = HEAD.match(c)
            if h:
                found = (h.group(1), h.group(2))
                break
            if c.strip().startswith('@['):
                continue
            break
        if found and found[1]:
            res.setdefault(found, []).append(m.group(0))
    return res


def add_missing_docs(merged, theirs):
    """second pass: doc comments by declaration name; returns (text, number added, module docs added)"""
    docs = theirs_docs(theirs)
    lines = merged.split('\n')
    decls = declarations(merged)
    masked = mask(merged).split('\n')
    ours_count = {}
    for _, k, n in decls:
        ours_count[(k, n)] = ours_count.get((k, n), 0) + 1
    comment_end = {}
    for m in ANY_COMMENT.finditer(merged):
        comment_end[m.end()] = m.start()
    offsets, pos = [], 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln) + 1
    used = {}
    inserts = []                                   # (line index, doc text)
    for i, k, n in decls:
        if not n or (k, n) not in docs or len(docs[(k, n)]) != ours_count[(k, n)]:
            continue
        head = HEAD.match(masked[i])
        if head and '/--' in lines[i][:head.start(1)]:
            continue                                # the doc comment sits on the declaration's own line, in front of the keyword
        j = i                                       # climb over attribute and modifier lines that belong to the declaration
        while j > 0 and re.fullmatch(r'\s*(?:@\[[^\n]*\]|(?:private|protected|noncomputable|unsafe|partial|nonrec))\s*', lines[j - 1]):
            j -= 1
        before = merged[:offsets[j]].rstrip()
        s0 = comment_end.get(len(before))
        if s0 is not None and merged.startswith('/--', s0):
            continue                                # already documented
        idx = used.get((k, n), 0)
        used[(k, n)] = idx + 1
        inserts.append((j, docs[(k, n)][idx]))
    for j, doc in sorted(inserts, reverse=True):
        lines.insert(j, doc)
    out = '\n'.join(lines)
    added_mod = 0
    if '/-!' not in out:
        tm = re.search(r'/-!.*?-/', theirs, re.S)
        if tm:
            ls = out.split('\n')
            k = 0
            while k < len(ls) and (ls[k].startswith('import ') or not ls[k].strip()):
                k += 1
            ls.insert(k, tm.group(0))
            out = '\n'.join(ls)
            added_mod = 1
    return out, len(inserts), added_mod



def merge(base, ours, theirs):
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, content in (('ours', ours), ('base', base), ('theirs', theirs)):
            p = os.path.join(d, name)
            open(p, 'w', encoding='utf-8').write(content)
            paths.append(p)
        r = subprocess.run(['git', 'merge-file', '-p', '--ours'] + paths, capture_output=True, text=True)
        return r.stdout, r.returncode


def same_code(a, b):
    return ts.tokens(ts.strip_comments(a)) == ts.tokens(ts.strip_comments(b))


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    base, ours, theirs, out = sys.argv[1:]
    files = fall = 0
    docs_before = docs_after = mods_before = mods_after = dropped_all = 0
    for dp, dn, fn in sorted(os.walk(ours)):
        for f in sorted(fn):
            if not f.endswith('.lean'):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, ours)
            o = open(p, encoding='utf-8').read()
            q = os.path.join(out, rel)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            res, ok = o, False
            try:
                b = open(os.path.join(base, rel), encoding='utf-8').read()
                t = open(os.path.join(theirs, rel), encoding='utf-8').read()
                merged, rc = merge(b, o, t)
                docs_before += len(DOC.findall(t))
                mods_before += t.count('/-!')
                merged, kept, dropped = drop_misplaced(merged)
                dropped_all += dropped
                m2, added, added_mod = add_missing_docs(merged, t)
                if same_code(m2, o) and drop_misplaced(m2)[2] == 0:     # no doc comment may be doubled or misplaced
                    merged, kept = m2, kept + added
                if same_code(merged, o) and drop_misplaced(merged)[2] == 0:
                    res, ok = merged, True
                    docs_after += kept
                    mods_after += merged.count('/-!')
            except FileNotFoundError:
                pass
            if not ok:
                fall += 1
            files += 1
            open(q, 'w', encoding='utf-8').write(res)
    print('files %d, fell back to the undocumented text %d; doc comments: %d upstream, %d kept (%d misplaced ones dropped); module docs: %d upstream, %d kept'
          % (files, fall, docs_before, docs_after, dropped_all, mods_before, mods_after))


if __name__ == '__main__':
    main()
