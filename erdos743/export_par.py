"""Write trees_par.txt: for every k and table row t of trees.h the line "k t p_0 ... p_{k-1}" (parent array, p_0 = -1).
Read by the independent C++ checker check_tpc.cpp. `python3 export_par.py --check` only compares with the existing file."""
import re, sys
txt = open("trees.h").read()
K = int(re.search(r"#define MAXK (\d+)", txt).group(1))
body = txt[txt.index("static const signed char TREES"):]
body = body[body.index("=") + 1:]
nums = [int(x) for x in re.findall(r"-?\d+", body)]
cnt = [int(x) for x in re.search(r"NTREES\[MAXK\+1\] = \{([^}]*)\}", txt).group(1).split(",")]
pos = 2          # skip the two {{0}} rows for k = 0, 1
lines = []
for k in range(2, K + 1):
    for t in range(cnt[k]):
        par = nums[pos:pos + K][:k]; pos += K
        lines.append(f"{k} {t} " + " ".join(map(str, par)))
new = "\n".join(lines) + "\n"
if "--check" in sys.argv:
    old = open("trees_par.txt").read()
    print("trees_par.txt identical to the table in trees.h" if old == new else "MISMATCH between trees_par.txt and trees.h")
    sys.exit(old != new)
open("trees_par.txt", "w").write(new)
print(len(lines), "trees written")
