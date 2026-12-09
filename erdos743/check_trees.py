"""Independent check of trees.h: parse parent arrays, rebuild each tree, compute an AHU canonical form
(from scratch, different code path from gen_trees.py: rooted at each vertex, minimum over all roots) and verify that
for every k the table contains exactly the t(k) pairwise non-isomorphic trees on k vertices, t = 1,1,2,3,6,11,23,47,106,235,551."""
import re, sys
txt = open("trees.h").read()
K = int(re.search(r"#define MAXK (\d+)", txt).group(1))
body = txt[txt.index("static const signed char TREES"):]
body = body[body.index("=") + 1:]
nums = re.findall(r"-?\d+", body)
# structure: level 0: {{0}}, level 1: {{0}} then levels 2..K each a list of NTREES[k] rows of K entries
cnt = [int(x) for x in re.search(r"NTREES\[MAXK\+1\] = \{([^}]*)\}", txt).group(1).split(",")]
pos = 0
def take(m):
    global pos
    v = [int(x) for x in nums[pos:pos + m]]; pos += m; return v
take(1); take(1)           # {{0}},{{0}}  (levels 0 and 1)
exp = {2:1,3:1,4:2,5:3,6:6,7:11,8:23,9:47,10:106,11:235,12:551}
def canon_all_roots(adj):
    n = len(adj)
    def enc(v, p):
        return "(" + "".join(sorted(enc(w, v) for w in adj[v] if w != p)) + ")"
    return min(enc(r, -1) for r in range(n))
ok = True
for k in range(2, K + 1):
    forms = set()
    for t in range(cnt[k]):
        par = take(K)[:k]
        assert par[0] == -1 and all(0 <= par[i] < i for i in range(1, k)), (k, t, par)
        adj = [[] for _ in range(k)]
        for i in range(1, k):
            adj[i].append(par[i]); adj[par[i]].append(i)
        forms.add(canon_all_roots(adj))
    print(k, "rows", cnt[k], "distinct iso classes", len(forms), "expected", exp[k])
    ok &= (len(forms) == cnt[k] == exp[k])
assert pos == len(nums), (pos, len(nums))
print("ALL OK" if ok else "MISMATCH")
