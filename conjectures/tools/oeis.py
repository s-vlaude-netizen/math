#!/usr/bin/env python3
"""Tiny OEIS lookup helper used for the novelty checks in this folder.

    python3 oeis.py 1,3,14,103,1236          # search by consecutive terms
    python3 oeis.py A000108                   # show one entry
    python3 oeis.py --text "pancyclic"        # free-text search

Every answer is cached in tools/.oeis_cache/ (not tracked by git) so that a
check can be repeated without hitting the server again.  Requests are spaced
at least 1.5 s apart.  Only public OEIS pages are read; nothing about the
user or the project is sent, only the sequence terms or search words.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".oeis_cache")
_last = [0.0]


def _get(url):
    os.makedirs(CACHE, exist_ok=True)
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", url)[-180:]
    path = os.path.join(CACHE, key)
    if os.path.exists(path):
        with open(path) as f:
            return f.read()
    wait = 1.5 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": "research-notes-oeis-check/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read().decode("utf-8", "replace")
            break
        except Exception as e:  # network hiccup: back off and retry
            time.sleep(2 * (attempt + 1))
            body = None
            err = e
    _last[0] = time.time()
    if body is None:
        raise RuntimeError("OEIS request failed: %s" % err)
    with open(path, "w") as f:
        f.write(body)
    return body


def search(q, start=0):
    """Return (count, [entry dicts]) for a query string."""
    url = "https://oeis.org/search?q=%s&fmt=json&start=%d" % (urllib.parse.quote(q), start)
    data = json.loads(_get(url))
    # "no match" comes back as JSON null; otherwise the format is either a list or
    # {"count":..,"results":[..]} depending on server version
    if data is None:
        return 0, []
    if isinstance(data, dict):
        return data.get("count", 0), data.get("results") or []
    return len(data), data


def show(e, full=False):
    a = "A%06d" % e["number"]
    out = ["%s  %s" % (a, e.get("name", ""))]
    out.append("      data: %s" % e.get("data", "")[:110])
    if full:
        for k in ("comment", "formula", "reference", "link", "crossrefs", "keyword"):
            v = e.get(k)
            if v:
                out.append("  %s: %s" % (k, v if isinstance(v, str) else "\n    ".join(v)[:1500]))
    return "\n".join(out)


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    full = "--full" in argv
    argv = [a for a in argv if a != "--full"]
    if argv[0] == "--text":
        q = " ".join(argv[1:])
    else:
        q = argv[0]
    cnt, res = search(q)
    print("query %r: %s result(s)" % (q, cnt))
    for e in res[:10]:
        print(show(e, full))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
