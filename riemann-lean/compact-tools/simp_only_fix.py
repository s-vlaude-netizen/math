#!/usr/bin/env python3
"""simp_only_fix.py PROJECT SRC_FILE [--apply] [--kinds=simp,simpa,simp_all] [--rounds=4] [--timeout=1500]

Replaces the `simp`, `simpa` and `simp_all` calls of one Lean file by the `simp only [...]`, `simpa only [...] using ...` and `simp_all only [...]` that Lean itself suggests
(`simp?` and friends), so that the whole default simp set is not searched any more. This is for the fast edition: the text gets longer, the build gets cheaper.
  1. probe: every call site gets a `?`; the probe is compiled against the built PROJECT (`lake env lean --json`) and the "Try this" messages are read, they carry the range of each call;
  2. edit: sites with exactly one suggestion are replaced; sites with several different suggestions (a `<;>` runs the call on several goals) or none stay as they are;
  3. check: the edited file is compiled. An error in it reverts the edit nearest before the error (up to --rounds times); what is left must compile without errors.
With --apply the checked text is written over SRC_FILE. The compile times of the original and of the result are printed. PROJECT is a built project (see bench_options.sh)."""
import bisect, json, os, re, subprocess, sys, tempfile, time

TC = os.path.expanduser('~/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0/bin')
LAST = re.compile(r'(?:\bby|\btry|\brepeat|\bfirst|\ball_goals|\bany_goals|\bfocus|\bthen|\belse|\bdo|·|;|<;>|=>|\||\(|\{|<\|>)$')


def blank(t):
    """t with comments and string literals replaced by spaces (newlines kept), so offsets stay the same."""
    out, i, n, depth = list(t), 0, len(t), 0

    def fill(a, b):
        for k in range(a, min(b, n)):
            if out[k] != '\n':
                out[k] = ' '
    while i < n:
        if depth:
            if t.startswith('/-', i):
                depth += 1
                fill(i, i + 2)
                i += 2
            elif t.startswith('-/', i):
                depth -= 1
                fill(i, i + 2)
                i += 2
            else:
                fill(i, i + 1)
                i += 1
        elif t.startswith('/-', i):
            depth = 1
            fill(i, i + 2)
            i += 2
        elif t.startswith('--', i):
            j = t.find('\n', i)
            j = n if j < 0 else j
            fill(i, j)
            i = j
        elif t[i] == '"':
            j = i + 1
            while j < n and t[j] != '"':
                j += 2 if t[j] == '\\' else 1
            fill(i, j + 1)
            i = j + 1
        elif t[i] == "'" and (i == 0 or not (t[i - 1].isalnum() or t[i - 1] in "_'.")) and re.match(r"'(\\.[^']*|[^\\'\n])'", t[i:i + 12]):
            j = t.index("'", i + 2 if t[i + 1] != '\\' else i + 3) + 1
            fill(i, j)
            i = j
        else:
            i += 1
    return ''.join(out)


def sites(text, kinds):
    """Offsets (start, end of the keyword) of the calls that can be asked for a suggestion."""
    b = blank(text)
    found = []
    for m in re.finditer(r"(?<![\w.'@«»])(%s)(?![\w'?!])" % '|'.join(sorted(kinds, key=len, reverse=True)), b):
        if re.match(r'\s*only\b', b[m.end():m.end() + 12]):
            continue
        ls = b.rfind('\n', 0, m.start()) + 1
        pre = b[ls:m.start()].rstrip()
        if pre:
            ok = LAST.search(pre) is not None
        else:       # first on its line: a tactic unless the line before ends inside a list
            prev = b[:ls].rstrip()
            ok = not prev.endswith((',', '['))
        if ok:
            found.append((m.start(), m.end()))
    return found


def match_close(s, k):
    """Index after the bracket that closes the one at s[k]."""
    depth, n = 0, len(s)
    for j in range(k, n):
        if s[j] in '([{':
            depth += 1
        elif s[j] in ')]}':
            depth -= 1
            if depth == 0:
                return j + 1
    return n


def head_end(s, i):
    """End of the head of a simp call whose keyword ends at i: config items, `only` and one [..] list; the rest (`at h`, `using e`) is the tail."""
    n, j = len(s), i
    while True:
        k = j
        while k < n and s[k] in ' \t':
            k += 1
        m = re.compile(r'[+\-][A-Za-z_][\w.]*').match(s, k)
        if m and k > j:
            j = m.end()
        elif re.compile(r'only(?![\w\'])').match(s, k):
            j = k + 4
        elif re.compile(r'\(\s*(?:config|disch|discharger|maxSteps|maxDischargeDepth)\b').match(s, k):
            j = match_close(s, k)
        elif k < n and s[k] == '[':
            return match_close(s, k)
        else:
            return j


def lean_flags(project):
    flags = ['--tstack=400000']
    try:
        import tomllib
        lk = tomllib.load(open(os.path.join(project, 'lakefile.toml'), 'rb'))
        flags = [a for a in lk.get('moreLeanArgs', []) if not a.startswith('-Dprofiler')]

        def flat(d, pre=''):
            for k, v in d.items():
                if isinstance(v, dict):
                    yield from flat(v, pre + k + '.')
                else:
                    yield pre + k, v
        flags += ['-D%s=%s' % (k, str(v).lower() if isinstance(v, bool) else v) for k, v in flat(lk.get('leanOptions', {}))]
    except Exception:
        flags += ['-DautoImplicit=false', '-DrelaxedAutoImplicit=false', '-DmaxSynthPendingDepth=3', '-Dpp.unicode.fun=true', '-DmaxHeartbeats=4000000']
    return flags


def compile_text(project, text, timeout):
    """(messages, seconds) of `lean --json` on text, run in the built project."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'F.lean')
        open(p, 'w', encoding='utf-8').write(text)
        env = dict(os.environ, PATH=TC + ':' + os.environ['PATH'])
        t = time.time()
        r = subprocess.run(['lake', 'env', 'lean', '--json'] + lean_flags(project) + [p], cwd=project, env=env, capture_output=True, text=True, timeout=timeout)
        secs = time.time() - t
    msgs = []
    for ln in r.stdout.splitlines():
        try:
            msgs.append(json.loads(ln))
        except ValueError:
            pass
    return msgs, secs


def offsets(text):
    starts = [0]
    for m in re.finditer('\n', text):
        starts.append(m.end())
    return lambda pos: starts[pos['line'] - 1] + pos['column']


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opts = dict(a[2:].split('=', 1) if '=' in a else (a[2:], '1') for a in sys.argv[1:] if a.startswith('--'))
    if len(args) != 2:
        sys.exit(__doc__)
    project, src = args
    kinds = opts.get('kinds', 'simp,simpa,simp_all').split(',')
    timeout = int(opts.get('timeout', 1500))
    text = open(src, encoding='utf-8').read()
    found = sites(text, kinds)
    # probe; a site whose `?` does not parse (conv mode, ...) is dropped and the probe made again
    active = list(range(len(found)))
    for attempt in range(4):
        probe = text
        for i in reversed(active):
            probe = probe[:found[i][1]] + '?' + probe[found[i][1]:]
        ins = [found[i][1] + k for k, i in enumerate(active)]          # offsets of the inserted '?' in the probe
        msgs, tp = compile_text(project, probe, timeout)
        errs = [m for m in msgs if m.get('severity') == 'error']
        if not errs:
            break
        poff, bad = offsets(probe), set()
        for m in errs:
            a, b = poff(m['pos']), poff(m.get('endPos') or m['pos'])
            inside = [j for j in range(bisect.bisect_left(ins, a), bisect.bisect_left(ins, b))]      # marks inside the range of the error
            j = bisect.bisect_right(ins, a) - 1
            for j in (inside or ([j] if j >= 0 and a - ins[j] < 2000 else [])):
                bad.add(active[j])
        if not bad:
            sys.exit('probe has %d errors, first: %s' % (len(errs), json.dumps(errs[0])[:300]))
        print('probe round %d: %d errors, %d sites dropped' % (attempt, len(errs), len(bad)))
        active = [i for i in active if i not in bad]
    else:
        sys.exit('probe still has errors')
    off = offsets(probe)
    sug = {}
    for m in msgs:
        mm = re.match(r'Try this:\s*(?:\[apply\]\s*)?(simp[\s\S]*)$', m.get('data', ''))
        if m.get('severity') == 'information' and mm:
            s, e = off(m['pos']), off(m['endPos'])
            so, eo = s - bisect.bisect_left(ins, s), e - bisect.bisect_left(ins, e)
            one = re.sub(r'\s*\n\s*', ' ', mm.group(1)).strip()
            sug.setdefault((so, eo), set()).add(re.sub(r'\b(simp|simpa|simp_all)\?', r'\1', one))   # nested probe marks are not kept
    edits, last, multi, same = [], -1, 0, 0
    bl = blank(text)
    for (so, eo), ss in sorted(sug.items()):
        if len(ss) != 1:
            multi += 1
            continue
        sg = next(iter(ss))
        kw = re.match(r'simp_all|simpa|simp', sg).group(0)
        oh, sh = head_end(bl, eo), head_end(sg, len(kw))
        if so < last:
            continue                                                  # nested in an earlier edit: a later round gets it
        if text[so:oh] == sg[:sh]:
            same += 1
        elif text[so:so + len(kw)] == kw:
            edits.append((so, oh, sg[:sh]))
            last = oh
    print('%s: %d call sites, %d suggestions, %d edits (%d with several suggestions left alone, %d unchanged); probe compile %.0f s' %
          (src, len(found), len(sug), len(edits), multi, same, tp))

    def build(es):
        out, pos = [], 0
        for so, eo, new in es:
            out += [text[pos:so], new]
            pos = eo
        return ''.join(out) + text[pos:]
    base_msgs, tb = compile_text(project, text, timeout)
    base_err = sum(m.get('severity') == 'error' for m in base_msgs)
    for rnd in range(int(opts.get('rounds', 4)) + 1):
        new = build(edits)
        msgs, tn = compile_text(project, new, timeout)
        errs = [m for m in msgs if m.get('severity') == 'error']
        if not errs or rnd == int(opts.get('rounds', 4)):
            break
        noff = offsets(new)
        shift, spans = 0, []
        for so, eo, s in edits:
            spans.append((so + shift, so + shift + len(s)))
            shift += len(s) - (eo - so)
        drop = set()
        for m in errs:
            p = noff(m['pos'])
            k = max([i for i, (a, b) in enumerate(spans) if a <= p], default=None)
            if k is not None:
                drop.add(k)
        print('round %d: %d errors; reverting %d edits' % (rnd, len(errs), len(drop)))
        edits = [e for i, e in enumerate(edits) if i not in drop]
    print('original %.0f s (%d errors), result %.0f s (%d errors), %d edits kept; text %d -> %d characters' %
          (tb, base_err, tn, len(errs), len(edits), len(text), len(new)))
    if 'apply' in opts and not errs:
        open(src, 'w', encoding='utf-8').write(new)
        print('written')


if __name__ == '__main__':
    main()
