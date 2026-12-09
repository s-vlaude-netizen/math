import re


def typed(lines, c):
    """does the `have` of candidate c carry a type (a `:` outside brackets, not part of `:=`)?  An untyped `have m := by tac` has a metavariable as its
    goal, which almost any tactic (`omega`) closes by assigning something silly."""
    hdr = ' '.join(l.strip() for l in lines[c['have']:c['hdr'] + 1])
    hdr = hdr[:hdr.index(':= by')]
    m = re.match(r'(?:·\s*)?have\b', hdr)
    depth = 0
    for i in range(m.end() if m else 0, len(hdr)):
        ch = hdr[i]
        if ch in '([{⟨⦃':
            depth += 1
        elif ch in ')]}⟩⦄':
            depth -= 1
        elif ch == ':' and depth == 0 and not hdr[i + 1:i + 2] == '=':
            return True
    return False


def strict(lines, c):
    """the first `:=` outside brackets of the `have` must be the `:= by` that the scanner found as the end of the header (the scanner looks up to 8 lines
    ahead and can take the `:= by` of a nested `have` for the header of an outer one that is written `:= fun .. ↦ by`)"""
    hdr = '\n'.join(lines[c['have']:c['hdr'] + 1])
    m = re.match(r'\s*(?:·\s*)?have\b', hdr)
    depth = 0
    for i in range(m.end() if m else 0, len(hdr)):
        ch = hdr[i]
        if ch in '([{⟨⦃':
            depth += 1
        elif ch in ')]}⟩⦄':
            depth -= 1
        elif depth == 0 and hdr.startswith(':=', i):
            return hdr.startswith(':= by', i) and i == hdr.rindex(':= by')
    return False
