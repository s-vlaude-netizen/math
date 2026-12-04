"""Independent re-derivation of the case list of L4_PROOF.md, section 2, step 6 (the 21 "profiles"), with code that shares nothing with
oddcycle_c9_cubes.profiles() and goes about it differently (stars and bars + bit masks + orbit enumeration instead of recursive compositions + a canonical maximum).

A profile is (n_0, ..., n_8), n_a >= 1, sum = 17 (n_a = number of vertices with label a, cycle vertex a has label a), such that
  (i)  34 <= c <= 41, where c = sum_a n_a n_{a+1} (indices mod 9) is the number of pairs with adjacent labels (the pullback),
  (ii) every independent set S of the 9-cycle C_9 has sum_{a in S} n_a <= 8 (vertices with labels in S are pairwise non-adjacent in the pullback, so all their pairs use the colours 1-3 only; L(3) = 5 < 9 forces <= 8 of them),
taken up to the dihedral group of C_9 (18 maps a -> +-a + s).
Compares the set of orbits with the profiles that `python oddcycle_c9_cubes.py --list` lists (imported here only to compare, after the independent computation).
usage: python check_profiles.py [--M 9] [--N 17] [--k 4]  (defaults: the real instance)"""
import sys, itertools, argparse

ap = argparse.ArgumentParser()
ap.add_argument("--M", type=int, default=9); ap.add_argument("--N", type=int, default=17); ap.add_argument("--k", type=int, default=4)
ap.add_argument("--cli", action="store_true", help="take the runner's list from `python oddcycle_c9_cubes.py --list` (its own command-line constants) instead of calling profiles() after setting the constants here")
a = ap.parse_args()
M, N, k = a.M, a.N, a.k
cap = N - 1 + (N - M + 2) ** 2 // 4                       # largest number of edges of a non-bipartite graph on N vertices with odd girth >= M (Caccetta-Jia / Lin-Ning-Wu; verified by SAT for N = 17, M = 9, 11)
edges_total = N * (N - 1) // 2
mine = -(-edges_total // k)                                # the largest of the k classes has at least this many edges
amax = 2 ** (k - 1)                                        # at most 2^(k-1) vertices can use only k-1 colours without a monochromatic odd cycle of length < M (when L(k-1) < M)

# independent sets of C_M as bit masks (nonempty)
indep = []
for mask in range(1, 1 << M):
    ok = all(not ((mask >> i) & 1 and (mask >> ((i + 1) % M)) & 1) for i in range(M))
    if ok: indep.append([i for i in range(M) if (mask >> i) & 1])

def dihedral_orbit(p):
    orb = set()
    for s in range(M):
        orb.add(tuple(p[(a + s) % M] for a in range(M)))
        orb.add(tuple(p[(s - a) % M] for a in range(M)))
    return frozenset(orb)

orbits = {}
n_comp = 0
for cuts in itertools.combinations(range(1, N), M - 1):   # stars and bars: all compositions of N into M positive parts
    n_comp += 1
    p = tuple(b - a for a, b in zip((0,) + cuts, cuts + (N,)))
    c = sum(p[i] * p[(i + 1) % M] for i in range(M))
    if not (mine <= c <= cap): continue
    if any(sum(p[i] for i in S) > amax for S in indep): continue
    orb = dihedral_orbit(p)
    orbits[orb] = c
print(f"M = {M}, N = {N}, k = {k}: {n_comp} compositions of {N} into {M} positive parts; pullback size between {mine} and {cap}; independent-set bound {amax}; {len(indep)} independent sets of C_{M}")
maxc = max(sum(p[i] * p[(i + 1) % M] for i in range(M)) for p in (tuple(b - a_ for a_, b in zip((0,) + cuts, cuts + (N,))) for cuts in itertools.combinations(range(1, N), M - 1)))
print(f"largest pullback size over ALL compositions of {N} into {M} positive parts: {maxc} (so the bound c <= {cap} in the case list never excludes anything)")
assert maxc <= cap
print(f"=> {len(orbits)} profiles up to the dihedral group")
by_c = {}
for orb, c in orbits.items(): by_c[c] = by_c.get(c, 0) + 1
print("  number of profiles by pullback size:", dict(sorted(by_c.items(), reverse=True)))
# how much each condition removes (to show that the conditions matter)
loose = set()
for cuts in itertools.combinations(range(1, N), M - 1):
    p = tuple(b - a for a, b in zip((0,) + cuts, cuts + (N,)))
    c = sum(p[i] * p[(i + 1) % M] for i in range(M))
    if mine <= c <= cap: loose.add(dihedral_orbit(p))
print(f"  without the independent-set condition (ii): {len(loose)} orbits; i.e. (ii) removes {len(loose) - len(orbits)}")

# comparison with the generator of the cube runner
import os, re, subprocess
if a.cli:
    here = os.path.dirname(os.path.abspath(__file__))
    out = subprocess.run([sys.executable, os.path.join(here, "oddcycle_c9_cubes.py"), "--k", str(k), "--N", str(N), "--M", str(M), "--list"], capture_output=True, text=True, check=True).stdout
    listed = []
    for line in out.strip().split("\n"):
        mm = re.match(r"^(\d+) \(([\d, ]+)\) (\d+)$", line)
        assert mm, "cannot parse the line " + repr(line)
        p = tuple(int(t) for t in mm.group(2).split(","))
        assert int(mm.group(3)) == sum(p[i] * p[(i + 1) % M] for i in range(M)), "pullback size printed by the runner is wrong"
        listed.append(p)
else:
    import oddcycle_c9_cubes as cc
    cc.configure(k, N, M)
    assert (cc.CAP, cc.MINE, cc.AMAX) == (cap, mine, amax), "constants of configure() differ from the ones derived here"
    listed = cc.profiles()
listed_orbits = [dihedral_orbit(p) for p in listed]
same_set = set(listed_orbits) == set(orbits)
distinct = len(set(listed_orbits)) == len(listed)
print(f"oddcycle_c9_cubes.py {'(command line) ' if a.cli else ''}lists {len(listed)} profiles; one per orbit: {distinct}; same set of orbits as above: {same_set}")
if not same_set:
    print("  only in the independent enumeration:", [sorted(o)[0] for o in set(orbits) - set(listed_orbits)])
    print("  only in the runner's list:", [sorted(o)[0] for o in set(listed_orbits) - set(orbits)])
print("AGREE" if same_set and distinct else "DISAGREE")
sys.exit(0 if same_set and distinct else 1)
