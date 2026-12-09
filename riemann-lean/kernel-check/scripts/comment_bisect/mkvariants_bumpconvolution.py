#!/usr/bin/env python3
"""python3 -I mkvariants_bumpconvolution.py SRC.lean report_auto.lean.in OUTDIR : writes 5 variants of one module (original, module doc removed, docstrings removed, both removed, blank lines removed), each followed by the report snippet."""
import re, sys
src_path, report_path, outdir = sys.argv[1:4]
src = open(src_path, encoding='utf-8').read()
report = open(report_path, encoding='utf-8').read()
def write(name, text):
    open(f"{outdir}/{name}.lean", "w", encoding='utf-8').write(text + "\n" + report)
write("v0_original", src)
# module doc removed
v1 = re.sub(r"/-!.*?-/\n", "", src, count=1, flags=re.S)
write("v1_no_moduledoc", v1)
# all doc comments /-- ... -/ removed (non-nested, fine for this file)
v2 = re.sub(r"/--.*?-/\n", "", src, flags=re.S)
write("v2_no_docstrings", v2)
# both
v3 = re.sub(r"/--.*?-/\n", "", v1, flags=re.S)
write("v3_no_moduledoc_no_docstrings", v3)
# blank lines removed only
v4 = "\n".join(l for l in src.split("\n") if l.strip() != "")
write("v4_no_blank_lines", v4)
