"""PPSSPP debugger helpers on top of the skill's psp.py: module base, RAM read/write, breakpoints, run-to-frame.

    from pspdbg import Dbg
    d = Dbg(ISO, 'work/qa/x')          # boots PPSSPPHeadless stopped at the entry point
    d.run_route('tools/routes/newgame.txt')
    d.u32(d.base + 0x188C18 + 4)
"""
import atexit, base64, json, os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from skill import SKILL  # noqa: E402

sys.path.insert(0, os.path.join(SKILL, 'scripts'))
import psp  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ISO = os.path.join(ROOT, 'rom', 'Seitokai no Ichizon Lv. 2 Portable (Japan).iso')


class Dbg:
    def __init__(self, iso=ISO, out='work/qa/dbg', state=None, memstick=None, extra=()):
        self.r = psp.Run(psp.find_emu(None), iso, out, state=state, memstick=memstick, extra=extra)
        atexit.register(self._kill)   # a crashed script must not leave PPSSPPHeadless running
        self.ws = self.r.ws
        self.out = out
        self.f = 0
        mods = [m for m in self.ws.call('hle.module.list')['modules'] if m.get('address', 0) >= 0x08800000]
        self.base = min(m['address'] for m in mods)

    # ---- memory ----
    def read(self, addr, n):
        return self.ws.mem(addr, n)

    def write(self, addr, data):
        self.ws.call('memory.write', address=addr, base64=base64.b64encode(bytes(data)).decode())

    def u32(self, a): return struct.unpack('<I', self.read(a, 4))[0]
    def u16(self, a): return struct.unpack('<H', self.read(a, 2))[0]
    def u8(self, a): return self.read(a, 1)[0]
    def w32(self, a, v): self.write(a, struct.pack('<I', v & 0xFFFFFFFF))
    def w16(self, a, v): self.write(a, struct.pack('<H', v & 0xFFFF))
    def w8(self, a, v): self.write(a, bytes([v & 0xFF]))

    # ---- cpu ----
    def regs(self):
        rg = self.ws.call('cpu.getAllRegs')['categories'][0]
        return dict(zip(rg['registerNames'], rg['uintValues']))

    def setreg(self, name, value):
        self.ws.call('cpu.setReg', name=name, value=value & 0xFFFFFFFF)

    def pc(self): return self.ws.call('cpu.status')['pc']

    def frame(self): return self.r.frame()

    def run_to(self, f):
        """Run to frame F (counted from the start or the loaded state). A breakpoint hit on the way is stepped over
        (psp.Run.run_to would wait forever for the clock)."""
        target = self.r.base + round(f * psp.FRAME_US)
        while self.ws.call('cpu.status')['us'] < target - 100:
            self.ws.call('cpu.runUntilTime', us=target)
            self.ws.wait('cpu.stepping')
        self.f = max(self.f, f)

    def wait(self, n): self.run_to(self.frame() + n)

    def press(self, keys, hold=10):
        """Press KEYS (iterable or '+'-joined str) for HOLD frames, then release."""
        if isinstance(keys, str): keys = set(k for k in keys.split('+') if k and k != '-')
        self.r.press(set(keys)); self.wait(hold); self.r.press(set())

    def run_route(self, path):
        f0 = self.frame()
        for frames, keys in psp.parse_route(open(path, encoding='utf-8').read()):
            self.r.press(keys); f0 += frames; self.run_to(f0)
        self.r.press(set())

    def run_until_bp(self, frames, timeout=120):
        """Resume until a breakpoint fires or FRAMES pass. Returns the stop pc, or None when time ran out."""
        target = self.r.base + round((self.frame() + frames) * psp.FRAME_US)
        # a stale cpu.stepping (state load, an earlier run_to) would end this wait at once: the "bogus hit" at frame 1
        self.ws.events = [e for e in self.ws.events if e.get('event') != 'cpu.stepping']
        self.ws.call('cpu.runUntilTime', us=target)
        self.ws.s.settimeout(timeout)
        self.ws.wait('cpu.stepping')
        st = self.ws.call('cpu.status')
        if st['us'] >= target - 100: return None
        return st['pc']

    def bp(self, addr, on=True):
        if on: self.ws.call('cpu.breakpoint.add', address=addr, enabled=True)
        else: self.ws.call('cpu.breakpoint.remove', address=addr)

    def wbp(self, addr, size, on=True, read=False, write=True):
        if on:
            self.ws.call('memory.breakpoint.add', address=addr, size=size, read=read, write=write, change=False,
                         enabled=True, log=False)
        else:
            self.ws.call('memory.breakpoint.remove', address=addr, size=size)

    # ---- output ----
    def shot(self, name): return self.r.shot(name)
    def save_state(self, path): self.r.save_state(path)
    def close(self): self._kill()

    def _kill(self):
        if self.r.p.poll() is None:
            self.r.close()
