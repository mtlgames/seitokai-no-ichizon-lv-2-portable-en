"""For each stub VM handler's helper function, list pc increments (addiu r,r,N ; sw r,4(x)) and pc halfword reads."""
import re, sys
L = open('all.txt', encoding='utf8').read().splitlines()
ins = {}
for l in L:
    p = l.split(None, 2)
    if len(p) >= 3:
        ins[int(p[0], 16)] = p[2].strip()

def func(a, maxn=200):
    out = []
    x = a
    seen_jr = 0
    while len(out) < maxn:
        s = ins.get(x, '?')
        out.append((x, s))
        if s.startswith('jr') and '$ra' in s:
            seen_jr += 1
            # include delay slot then stop if next instr is a new prologue
            out.append((x + 4, ins.get(x + 4, '?')))
            nx = ins.get(x + 8, '')
            if nx.startswith('addiu    $sp, $sp, -') or x + 8 in starts:
                break
            x += 8
            continue
        x += 4
    return out

starts = set(int(a, 16) for a in sys.argv[1:])
for a in sys.argv[1:]:
    body = func(int(a, 16))
    incs = []
    for i, (x, s) in enumerate(body):
        m = re.search(r'sw\s+(\$\w+), 4\((\$\w+)\)', s)
        if m:
            r = m.group(1)
            n = None
            for _, pb in reversed(body[max(0, i - 6):i]):
                mm = re.search(r'addiu\s+%s, \$\w+, (-?0x[0-9a-f]+|-?\d+)$' % re.escape(r), pb)
                if mm:
                    n = int(mm.group(1), 0)
                    break
            incs.append(n if n is not None else '?' + s.split(None, 1)[1])
    print(a, 'n=%d' % len(body), 'incs=%s' % incs)
