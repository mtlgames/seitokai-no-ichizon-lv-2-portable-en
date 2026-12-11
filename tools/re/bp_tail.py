"""Find the code that reads the 16-byte tail of a loaded sc file (PPSSPP debugger breakpoints).
Usage: python -X utf8 work/re/bp_tail.py [ISO]"""
import json, sys, struct
sys.path.insert(0, r'C:/Users/nathan/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/scripts')
import psp

ISO = sys.argv[1] if len(sys.argv) > 1 else 'rom/Seitokai no Ichizon Lv. 2 Portable (Japan).iso'
r = psp.Run(psp.find_emu(None), ISO, 'work/qa/bp')
ws = r.ws
base = [m for m in ws.call('hle.module.list')['modules'] if m.get('address', 0) >= 0x08800000][0]['address']
print('base', hex(base))


def regs():
    rg = ws.call('cpu.getAllRegs')
    return {n: v for n, v in zip(rg['categories'][0]['registerNames'], rg['categories'][0]['uintValues'])}


def stop(timeout=120):
    ws.ticket += 1
    ws._send(1, json.dumps(dict(event='cpu.resume', ticket=ws.ticket)).encode())
    ws.s.settimeout(timeout)
    ws.wait('cpu.stepping')
    g = regs()
    st = ws.call('cpu.status')
    pc = st.get('pc', 0)
    print('stop pc rel', hex(pc - base), 'ra rel', hex(g['ra'] - base), 'us', st.get('us'))
    return g, pc


ws.call('cpu.breakpoint.add', address=base + 0x1B3C4, enabled=True)
while True:
    g, pc = stop()
    if pc - base == 0x1B3C4:
        break
B = g['v0']
print('script buffer alloc', hex(B))
ws.call('cpu.breakpoint.remove', address=base + 0x1B3C4)
for size in (0x12000, 0x11D000, 0x11000):
    ws.call('memory.breakpoint.add', address=B + size - 16, size=16, read=True, write=False, change=False,
            enabled=True, log=False)
t0 = r.base


def run_until(f):
    """Run to frame f; return regs if a breakpoint stopped us first."""
    target = t0 + round(f * psp.FRAME_US)
    ws.call('cpu.runUntilTime', us=target)
    ws.s.settimeout(120)
    while True:
        ws.wait('cpu.stepping')
        st = ws.call('cpu.status')
        if st['us'] >= target - 100:
            return None
        g = regs()
        print('BREAK pc rel', hex(st['pc'] - base), 'ra rel', hex(g['ra'] - base), 'frame',
              round((st['us'] - t0) / psp.FRAME_US))
        print({k: hex(v) for k, v in g.items() if k in ('a0', 'a1', 'a2', 'a3', 'v0', 'v1', 's0', 's1', 's2', 't0', 't1', 'sp')})
        return g


steps = [(2000, {'start'}), (2010, set()), (2300, {'start'}), (2310, set()), (2510, {'circle'}), (2520, set()),
         (3200, set())]
hits = 0
for f, keys in steps:
    while run_until(f) is not None:
        hits += 1
        if hits >= 4:
            break
    if hits >= 4:
        break
    r.press(keys)
r.close()
