"""Write trees_canon.txt: for every k and table row t the canonical AHU string (min over all roots) of the tree T_{k,t} of trees.h.
Used by the independent C++ checker."""
import re
txt = open("trees.h").read()
K = int(re.search(r"#define MAXK (\d+)", txt).group(1))
body = txt[txt.index("static const signed char TREES"):]
body = body[body.index("=") + 1:]
nums = [int(x) for x in re.findall(r"-?\d+", body)]
cnt = [int(x) for x in re.search(r"NTREES\[MAXK\+1\] = \{([^}]*)\}", txt).group(1).split(",")]
pos = 2
def enc(adj, v, p):
    return "(" + "".join(sorted(enc(adj, w, v) for w in adj[v] if w != p)) + ")"
out = []
for k in range(2, K + 1):
    for t in range(cnt[k]):
        par = nums[pos:pos + K][:k]; pos += K
        adj = [[] for _ in range(k)]
        for i in range(1, k):
            adj[i].append(par[i]); adj[par[i]].append(i)
        out.append(f"{k} {t} " + min(enc(adj, r, -1) for r in range(k)))
open("trees_canon.txt", "w").write("\n".join(out) + "\n")
print(len(out), "trees written")
