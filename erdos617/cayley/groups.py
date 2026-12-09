"""Multiplication tables of small groups, written to tables/<name>.txt (first line: order, then the order x order table, identity = element 0).
Groups are built as closures of permutation generators (or fibre products); usage: python groups.py"""
import itertools, os, sys

def closure(gens):
    n = len(gens[0])
    ident = tuple(range(n))
    seen = {ident}; frontier = [ident]
    while frontier:
        nxt = []
        for x in frontier:
            for g in gens:
                y = tuple(g[x[i]] for i in range(n))      # y = g o x
                if y not in seen:
                    seen.add(y); nxt.append(y)
        frontier = nxt
    els = sorted(seen)
    els.remove(ident); els = [ident] + els
    return els

def table(els):
    idx = {e: i for i, e in enumerate(els)}
    n = len(els[0])
    return [[idx[tuple(a[b[i]] for i in range(n))] for b in els] for a in els]

def cyc(n, off, total, step=1):
    p = list(range(total))
    for i in range(n):
        p[off + i] = off + (i + step) % n
    return tuple(p)

def compose_perm(*ps):
    n = len(ps[0]); r = list(range(n))
    for p in ps:
        r = [p[x] for x in r]
    return tuple(r)

def write(name, els):
    t = table(els)
    os.makedirs("tables", exist_ok=True)
    with open(f"tables/{name}.txt", "w") as f:
        f.write(f"{len(els)}\n")
        for row in t: f.write(" ".join(map(str, row)) + "\n")
    print(name, len(els))

def direct(factors):     # factors: list of lists of generator perms (each on its own point set); returns perms on the disjoint union
    total = sum(len(g[0]) for g in factors)
    gens = []; off = 0
    for g in factors:
        m = len(g[0])
        for p in g:
            q = list(range(total))
            for i in range(m): q[off + i] = off + p[i]
            gens.append(tuple(q))
        off += m
    return gens

C = lambda n: [tuple((i + 1) % n for i in range(n))]
S3 = [(1, 2, 0), (1, 0, 2)]
D = lambda n: [tuple((i + 1) % n for i in range(n)), tuple((-i) % n for i in range(n))]
A4 = [(1, 2, 0, 3), (1, 0, 3, 2)]      # 3-cycle and double transposition generate A4 (order 12)

groups = {}
groups["Z36"] = direct([C(36)])
groups["Z2xZ18"] = direct([C(2), C(18)])
groups["Z3xZ12"] = direct([C(3), C(12)])
groups["Z6xZ6"] = direct([C(6), C(6)])
groups["D18"] = direct([D(18)])
groups["S3xS3"] = direct([S3, S3])
groups["Z6xS3"] = direct([C(6), S3])
groups["Z3xA4"] = direct([C(3), A4])
for name, gens in groups.items():
    els = closure(gens)
    assert len(els) == 36, (name, len(els))
    write(name, els)

# semidirect products given by explicit formulas
def write_formula(name, elems, mul):
    idx = {e: i for i, e in enumerate(elems)}
    t = [[idx[mul(a, b)] for b in elems] for a in elems]
    assert len(set(map(tuple, t))) == len(elems)
    os.makedirs("tables", exist_ok=True)
    with open(f"tables/{name}.txt", "w") as f:
        f.write(f"{len(elems)}\n")
        for row in t: f.write(" ".join(map(str, row)) + "\n")
    print(name, len(elems))
# Dic9 = <a, x | a^18 = 1, x^2 = a^9, x a x^-1 = a^-1>: elements a^i x^j
els = [(0, 0)] + [(i, j) for j in range(2) for i in range(18) if (i, j) != (0, 0)]
write_formula("Dic9", els, lambda p, q: ((p[0] + (q[0] if p[1] == 0 else -q[0]) + (9 if p[1] == 1 and q[1] == 1 else 0)) % 18, (p[1] + q[1]) % 2))
# (Z3 x Z3) : Z4, Z4 acting by inversion
els = [((0, 0), 0)] + [((a, b), j) for j in range(4) for a in range(3) for b in range(3) if ((a, b), j) != ((0, 0), 0)]
def mul_inv(p, q):
    s = 1 if p[1] % 2 == 0 else -1
    return (((p[0][0] + s * q[0][0]) % 3, (p[0][1] + s * q[0][1]) % 3), (p[1] + q[1]) % 4)
write_formula("Z3sq_x_Z4_inv", els, mul_inv)
# (Z3 x Z3) : Z4, Z4 acting faithfully by M = [[0,-1],[1,0]] (order 4 over F_3)
def matpow(j):
    M = ((1, 0), (0, 1))
    for _ in range(j):
        M = ((M[0][0] * 0 + M[0][1] * 1, M[0][0] * (-1) + M[0][1] * 0), (M[1][0] * 0 + M[1][1] * 1, M[1][0] * (-1) + M[1][1] * 0))
    return M
# M = [[0,-1],[1,0]]: M*(x,y) = (-y, x); M^j via repeated application
def act(j, v):
    x, y = v
    for _ in range(j % 4):
        x, y = (-y) % 3, x % 3
    return (x, y)
def mul_faith(p, q):
    av = act(p[1], q[0])
    return (((p[0][0] + av[0]) % 3, (p[0][1] + av[1]) % 3), (p[1] + q[1]) % 4)
write_formula("Z3sq_x_Z4_faithful", els, mul_faith)
# Z3 x Dic3 where Dic3 = Z3 : Z4 (Z4 acting by inversion): elements (c, a, j)
els = [(0, 0, 0)] + [(c, a, j) for c in range(3) for a in range(3) for j in range(4) if (c, a, j) != (0, 0, 0)]
def mul_z3dic(p, q):
    s = 1 if p[2] % 2 == 0 else -1
    return ((p[0] + q[0]) % 3, (p[1] + s * q[1]) % 3, (p[2] + q[2]) % 4)
write_formula("Z3xDic3", els, mul_z3dic)
# Z2 x ((Z3 x Z3) : Z2) generalised dihedral of Z3^2 times Z2
els = [(0, (0, 0), 0)] + [(c, (a, b), j) for c in range(2) for a in range(3) for b in range(3) for j in range(2) if (c, (a, b), j) != (0, (0, 0), 0)]
def mul_gd(p, q):
    s = 1 if p[2] == 0 else -1
    return ((p[0] + q[0]) % 2, ((p[1][0] + s * q[1][0]) % 3, (p[1][1] + s * q[1][1]) % 3), (p[2] + q[2]) % 2)
write_formula("Z2xGenDih_Z3sq", els, mul_gd)
# (Z2 x Z2) : Z9 with Z9 acting through Z3 (cyclic permutation of the three involutions): fibre product A4 x Z9 -> Z3 x Z3
# elements (a, c), a in A4 (as permutation), c in Z9, with image(a) in A4/V4 = Z3 equal to c mod 3 (image: parity of the 3-cycle power)
a4 = closure(direct([A4]))
tA = table(a4)
ident = a4[0]
three = (1, 2, 0, 3)
def a4_class(a):      # index j in Z3 with a in V4 * three^j
    V4 = [e for e in a4 if all(e[i] != i for i in range(4)) or e == ident]
    for j in range(3):
        tj = ident
        for _ in range(j): tj = tuple(three[tj[i]] for i in range(4))
        for v in V4:
            if tuple(v[tj[i]] for i in range(4)) == a: return j
    raise Exception("class")
cls = {a: a4_class(a) for a in a4}
els = [(a, c) for a in a4 for c in range(9) if cls[a] == c % 3]
els.remove((ident, 0)); els = [(ident, 0)] + els
assert len(els) == 36
def mul_fp(p, q):
    return (tuple(p[0][q[0][i]] for i in range(4)), (p[1] + q[1]) % 9)
write_formula("V4sA_Z9", els, mul_fp)
