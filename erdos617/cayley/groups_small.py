"""Tables of the groups of order 2, 3, 4, 6, 9, 12, 18 (all of them) in tables_sub/<name>.txt (first line: order, then the table, identity = 0).
usage: python groups_small.py"""
import os
from groups import closure, table, direct, C, S3, D, A4

os.makedirs("tables_sub", exist_ok=True)
def write_perm(name, gens, order):
    els = closure(gens); assert len(els) == order, (name, len(els))
    t = table(els)
    with open(f"tables_sub/{name}.txt", "w") as f:
        f.write(f"{order}\n")
        for row in t: f.write(" ".join(map(str, row)) + "\n")
def write_formula(name, elems, mul):
    idx = {e: i for i, e in enumerate(elems)}
    t = [[idx[mul(a, b)] for b in elems] for a in elems]
    assert len(set(map(tuple, t))) == len(elems) and all(sorted(r) == list(range(len(elems))) for r in t)
    with open(f"tables_sub/{name}.txt", "w") as f:
        f.write(f"{len(elems)}\n")
        for row in t: f.write(" ".join(map(str, row)) + "\n")

write_perm("Z2", direct([C(2)]), 2)
write_perm("Z3", direct([C(3)]), 3)
write_perm("Z4", direct([C(4)]), 4)
write_perm("Z2sq", direct([C(2), C(2)]), 4)
write_perm("Z6", direct([C(6)]), 6)
write_perm("S3", direct([S3]), 6)
write_perm("Z9", direct([C(9)]), 9)
write_perm("Z3sq", direct([C(3), C(3)]), 9)
write_perm("Z12", direct([C(12)]), 12)
write_perm("Z2xZ6", direct([C(2), C(6)]), 12)
write_perm("A4", direct([A4]), 12)
write_perm("D6", direct([D(6)]), 12)
els = [(0, 0)] + [(i, j) for j in range(2) for i in range(6) if (i, j) != (0, 0)]       # Dic3 = <a, x | a^6, x^2 = a^3, x a x^-1 = a^-1>
write_formula("Dic3", els, lambda p, q: ((p[0] + (q[0] if p[1] == 0 else -q[0]) + (3 if p[1] == 1 and q[1] == 1 else 0)) % 6, (p[1] + q[1]) % 2))
write_perm("Z18", direct([C(18)]), 18)
write_perm("Z3xZ6", direct([C(3), C(6)]), 18)
write_perm("D9", direct([D(9)]), 18)
write_perm("S3xZ3", direct([S3, C(3)]), 18)
els = [((0, 0), 0)] + [((a, b), j) for j in range(2) for a in range(3) for b in range(3) if ((a, b), j) != ((0, 0), 0)]      # Dih(Z3^2)
def mul_gd(p, q):
    s = 1 if p[1] == 0 else -1
    return (((p[0][0] + s * q[0][0]) % 3, (p[0][1] + s * q[0][1]) % 3), (p[1] + q[1]) % 2)
write_formula("GenDih_Z3sq", els, mul_gd)
print(sorted(os.listdir("tables_sub")))
