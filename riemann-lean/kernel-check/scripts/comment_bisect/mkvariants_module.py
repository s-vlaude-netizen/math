#!/usr/bin/env python3
"""python3 -I mkvariants_module.py SRC.lean STRIPPED.lean REPORT.lean.in OUTDIR TAG : writes TAG__a_original, TAG__b_no_moduledoc (only the first /-! ... -/ removed), TAG__c_stripped_compacter (the compacter copy of the file), each followed by the report snippet."""
import re, sys
src_path, comp_path, report_path, outdir, tag = sys.argv[1:6]
src = open(src_path, encoding='utf-8').read(); comp = open(comp_path, encoding='utf-8').read()
report = open(report_path, encoding='utf-8').read()
def write(name, text): open(f"{outdir}/{tag}__{name}.lean", "w", encoding='utf-8').write(text + "\n" + report)
write("a_original", src)
write("b_no_moduledoc", re.sub(r"/-!.*?-/\n", "", src, count=1, flags=re.S))
write("c_stripped_compacter", comp)
