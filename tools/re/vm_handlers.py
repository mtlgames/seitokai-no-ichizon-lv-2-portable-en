"""Summarise the script VM handlers (dispatch table 0x113FA8, ops 0xFEFF..0xFFFF) of the EBOOT dump."""
import re, struct, sys
from collections import defaultdict

T = open('eboot/text.bin', 'rb').read()
L = open('all.txt', encoding='utf8').read().splitlines()
ins = {}
for l in L:
    p = l.split(None, 2)
    if len(p) >= 3:
        ins[int(p[0], 16)] = p[2].strip()

tab = struct.unpack_from('<257I', T, 0x113FA8)
ops = defaultdict(list)
for i, a in enumerate(tab):
    ops[a].append(0xFEFF + i)
starts = sorted(ops)
DEFAULT = tab[0]  # FEFF is probably the "not an op" entry

def summary(a, end):
    out = []
    x = a
    while x < end:
        s = ins.get(x, '?')
        out.append('%06X  %s' % (x, s))
        x += 4
    return out

full = '--full' in sys.argv
for k, a in enumerate(starts):
    end = starts[k + 1] if k + 1 < len(starts) else 0x2C10
    names = ' '.join('%04X' % o for o in ops[a])
    if len(ops[a]) > 8:
        names = '%d ops (%04X..)' % (len(ops[a]), ops[a][0])
    body = summary(a, end)
    reads = sorted({int(m.group(1), 0) for b in body for m in [re.search(r'lh[u]?\s+\S+, (-?0x[0-9a-f]+|\d+)\(\$t1\)', b)] if m})
    calls = [b.split()[-1] for b in body if ' jal ' in ' ' + b.split(None, 1)[1] + ' ']
    incs, other = [], []
    for i, b in enumerate(body):
        m = re.search(r'sw\s+(\$\w+), 4\(\$s1\)', b)
        if not m:
            continue
        r = m.group(1)
        # look back for addiu r, r, N (branch-delay: sw may be in a delay slot after b)
        n = None
        for pb in reversed(body[max(0, i - 4):i]):
            mm = re.search(r'addiu\s+%s, \$\w+, (0x[0-9a-f]+|\d+)$' % re.escape(r), pb)
            if mm:
                n = int(mm.group(1), 0)
                break
        (incs if n is not None else other).append(n if n is not None else b.split(None, 1)[1])
    print('== %06X  %s  len=%d  t1reads=%s  inc=%s  otherpc=%s  calls=%s' % (a, names, len(body), reads, incs, other, calls))
    if full:
        print('\n'.join(body))
