"""Loader for the OEIS bulk files (stripped.gz, names.gz).  The files are NOT part of the repository
(download: https://oeis.org/stripped.gz and https://oeis.org/names.gz); set OEIS_DIR to the folder holding them."""
import gzip, os, re

OEIS_DIR = os.environ.get('OEIS_DIR', '/tmp/claude-0/s/631182517182/scratchpad/oeisdata')

def load_terms(minlen=1):
    seqs = {}
    with gzip.open(os.path.join(OEIS_DIR, 'stripped.gz'), 'rt') as f:
        for line in f:
            if line.startswith('#'): continue
            aid, _, rest = line.partition(' ')
            vals = rest.strip().strip(',')
            if not vals: continue
            try:
                t = [int(x) for x in vals.split(',')]
            except ValueError:
                continue
            if len(t) >= minlen: seqs[int(aid[1:])] = t
    return seqs

def load_names():
    names = {}
    with gzip.open(os.path.join(OEIS_DIR, 'names.gz'), 'rt') as f:
        for line in f:
            if line.startswith('#'): continue
            aid, _, rest = line.partition(' ')
            names[int(aid[1:])] = rest.strip()
    return names
