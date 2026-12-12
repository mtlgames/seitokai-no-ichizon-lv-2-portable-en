"""textsweep.py: text coverage for textcover.py (emulator-qa.md §Text coverage). PPSSPP has no Lua, so the logs
come from PPSSPP debugger breakpoints driven here; every log line is "TEXT <hex key>" for a key the game itself hit.

    python -X utf8 tools/debug/textsweep.py strings [--out work/qa/cover]       # OUT/strings.tsv from build/sc
    python -X utf8 tools/debug/textsweep.py sc FID[,FID..|all] [--jobs 6] [--resume] [--out work/qa/cover]
    python -X utf8 tools/debug/textsweep.py album [--out work/qa/cover]         # CG titles (eboot:card)
    python -X utf8 tools/debug/textsweep.py dialogs [--out work/qa/cover]       # sceUtility strings (eboot:uXXXX)
    python -X utf8 $SKILL/scripts/textcover.py work/qa/cover work/qa/cover/strings.tsv --waive docs/text_unshown.tsv

Keys (strings.tsv, one per id; they stand in for addresses, so they never go stale inside one build):
  msg     FID << 24 | pc of the message's FFF0 in the built sc file      (VM breakpoint EBOOT 0x1700 = FFF0 handler)
  choice  FID << 24 | offset of the option's text in the built sc file   (VM breakpoint 0x2B3C = FF5F, the choice
          op; its operand is the record label, the record lists every option's text offset: docs/re/script.md)
  card    0x40000000 | title index      (memory-read breakpoint on the title's first word, walking the CG album)
  utf8    0x50000000 | EBOOT file offset (memory-read breakpoint on the first byte while a sceUtility dialog is set up)
  save    0x60000000 | index; sfo 0x70000000 (never drawn by the game: waived in docs/text_unshown.tsv)

sc: per file, New Game is hijacked into the file (warp.boot_script); then for every message and choice op in pc
order the VM pc is set there and CIRCLE pressed (as warp.py does), the breakpoint proves the VM ran that op, the
message types out in the real box to its FFFB / FFFD (circle does not skip typing), a choice menu is held up and
answered (it starts with no option selected: a cursor move, then OK). After an FFFD the VM runs on by itself: what
it reaches there is real and logged too. A forced jump can leave a menu that takes no input (FF5F mode 1 whose
set-up ops were skipped): the emulator is rebooted into the file and the sweep goes on. Files past CHUNK targets
are split into jobs (--start/--limit). Run dir per job: OUT/scNN[_START]/log.txt, a shot every SHOT_EVERY targets
and at each miss, misses.txt.
album: cold boot with work/saves/cg_all, CG album, RIGHT over every cell and back; an exec breakpoint on the title
load (0x4DF60) decodes the address read. The 5 CGs no known bit unlocks: the load's base register is pointed at
their titles, so the album draws them (OUT/album/forced_cardNN.png).
dialogs: exec breakpoints where each normal-path sceUtility string is copied into its param block (boot, Install,
an in-story save, an option change). Error-dialog strings are waived in docs/text_unshown.tsv.
PPSSPPHeadless quirks met here: a breakpoint in a branch delay slot, and memory breakpoints after a few hits, kill
it; Dbg.press / wait step over breakpoints (hold keys with d.r.press and use run_until_bp).
"""
import argparse, json, os, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import warp  # noqa: E402
from pspdbg import Dbg, ROOT  # noqa: E402

BUILT_ISO = os.path.join(ROOT, 'build', 'seitokai2_en.iso')
OUT = os.path.join(ROOT, 'work', 'qa', 'cover')
H_MSG, H_CHOICE = 0x1700, 0x2B3C          # op handlers: table 0x113FA8 [op - 0xFEFF] for FFF0 / FF5F
MSG, CHOICE, WAIT, NOWAIT = 0xFFF0, 0xFF5F, 0xFFFB, 0xFFFD
SHOT_EVERY = 40
CHUNK = 800                   # sc: targets per emulator job (the big story files are split)
K_CARD, K_UTF8, K_SAVE, K_SFO = 0x40000000, 0x50000000, 0x60000000, 0x70000000


def key_msg(fid, pc): return fid << 24 | pc


def sc_targets(s):
    """[(pc, kind)] in pc order: every FFF0 (message) and FF5F (choice) the walk finds."""
    return [(pc, s.word(pc)) for pc, _ in s.walk() if s.word(pc) in (MSG, CHOICE)]


def strings(out):
    """OUT/strings.tsv: id -> key for every id in script/ (msg + choice from build/sc, system rows by kind)."""
    import sctext
    rows = []
    for fid in range(32):
        data = open(os.path.join(warp.BUILT_SC, f'{fid:04d}.bin'), 'rb').read()
        s = warp.Script(data)
        _, msgs, choices = sctext.sc_strings(data)
        for _, i, a, e, *_ in msgs:
            rows.append((f'{fid:04d}:m{i:05d}', key_msg(fid, s.msgs[i])))
        for _, ri, oi, a, e, lab in choices:
            assert a == s.recs[ri][1 + oi], (fid, ri, oi)
            rows.append((f'{fid:04d}:c{ri:03d}.{oi}', key_msg(fid, a)))
    sysj = json.load(open(os.path.join(ROOT, 'script', 'system.json'), encoding='utf-8'))
    for e in sysj['entries']:
        i = e['id']
        if i.startswith('eboot:card.'): rows.append((i, K_CARD | int(i.split('.')[1])))
        elif i.startswith('eboot:save.'): rows.append((i, K_SAVE | int(i.split('.')[1])))
        elif i.startswith('eboot:u'): rows.append((i, K_UTF8 | int(i[len('eboot:u'):], 16)))
        elif i.startswith('sfo:'): rows.append((i, K_SFO))
        else: raise ValueError(f'no key rule for {i}')
    keys = [k for _, k in rows]
    assert len(set(keys)) == len(keys), 'duplicate keys'
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, 'strings.tsv')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        for i, k in rows: f.write(f'{i}\t{k:x}\n')
    print(f'{p}: {len(rows)} strings')
    return p


class Log:
    def __init__(self, d):
        os.makedirs(d, exist_ok=True)
        self.f = open(os.path.join(d, 'log.txt'), 'w', encoding='utf-8', newline='\n')
        self.seen = set()

    def text(self, key):
        self.seen.add(key); self.f.write(f'TEXT {key:x}\n'); self.f.flush()


def step_over(d, pc):
    d.bp(pc, False); d.run_to(d.frame() + 1); d.bp(pc)


DEBUG = bool(os.environ.get('SWEEP_DEBUG'))


def sweep_sc(fid, out, limit=None, start=0):
    warp.SC_DIR = warp.BUILT_SC
    s = warp.script(fid)
    term = {}
    for _, i, a, e, *_ in __import__('sctext').sc_strings(s.d)[1]:
        term[s.msgs[i]] = e
    recs = {r[0]: [x for x in r[1:4] if x] for r in s.recs}
    targets = sc_targets(s)[start:limit]
    rd = os.path.join(out, f'sc{fid:02d}' + (f'_{start:05d}' if start or limit else ''))
    log = Log(rd)
    misses = []
    t0 = time.time()
    d = ctx = lt = B = hm = hc = None
    stuck = [False]
    reboots = [0]

    def boot():
        """(Re)start the emulator in FID: the recovery when a forced jump leaves the VM in a state no input ends
        (a choice menu whose set-up ops the jump skipped draws one bar and takes no input)."""
        nonlocal d, ctx, lt, B, hm, hc
        if d is not None:
            reboots[0] += 1
            try: d.close()
            except Exception: pass                    # a hung or dead emulator
            try: d.r.p.kill()
            except Exception: pass
        d = Dbg(BUILT_ISO, os.path.join(rd, '_run'))
        ctx = warp.boot_script(d, fid)
        lt = d.u32(ctx); B = d.base
        hm, hc = B + H_MSG, B + H_CHOICE
        d.bp(hm); d.bp(hc)
        stuck[0] = False

    def rel(): return d.u32(ctx + 4) - lt

    try:
        boot()

        def answer(at):
            """Take an option of the menu the VM waits in at AT (pc stays on the FF5F while it is up). It starts with
            no option selected: a cursor move, then OK; some menus (FF5F mode 1, options hidden by flags) need
            another direction."""
            for keys in (('down', 'circle'), ('up', 'circle'), ('down', 'down', 'circle'), ('circle',),
                         ('right', 'circle'), ('left', 'circle')):
                if rel() != at: return True
                for k in keys: d.press(k, 6); d.wait(30)
                d.wait(30)
            if rel() == at:
                if DEBUG: print(f'    menu at {at:#x} not answered: reboot', flush=True)
                stuck[0] = True
            return rel() != at

        def choice(pc, ans):
            at = rel()
            for o in recs.get(s.word(at + 2), []): log.text(key_msg(fid, o))
            step_over(d, pc); d.wait(60)
            if ans: answer(at)
            return at

        def handle(pc):
            """At a handler breakpoint: log what the VM is showing, let it show, return the op's pc. After an FFFD
            the VM runs on by itself: a message or choice it reaches there is real, so it is logged too (a choice
            is answered, else it would swallow the next jump)."""
            at = rel()
            if pc != hm:
                return choice(pc, False)
            log.text(key_msg(fid, at)); step_over(d, pc)
            end = term.get(at)
            for _ in range(120):                      # type out to the FFFB wait (or past an FFFD)
                stop = d.run_until_bp(8)
                if stop == hc:
                    choice(stop, True); break
                if stop == hm:
                    log.text(key_msg(fid, rel())); step_over(d, stop); break
                r = rel()
                if end is None or r >= end or r < at: break
            return at

        for n, (t, op) in enumerate(targets):
            got = False
            for attempt in range(4):
                try:
                    if stuck[0] or attempt == 3: boot()   # last try from a fresh boot
                    d.w32(ctx + 4, lt + t)
                    d.r.press({'circle'})
                    pc = d.run_until_bp(300)
                    d.r.press(set())
                    if DEBUG: print(f'  target {t:#x} try {attempt}: stop {pc and hex(pc - B)} rel {rel():#x}', flush=True)
                    if pc is None:   # the VM ran on by itself (after an FFFD) into a menu or a wait: answer it
                        r = rel()
                        if 0 <= r < s.end and s.word(r) == CHOICE: answer(r)
                        else: d.press('circle', 6); d.wait(60)
                        if DEBUG: print(f'    answered: rel {rel():#x}', flush=True)
                        continue
                    at = handle(pc)
                    if at == t:
                        got = True; break
                except (OSError, RuntimeError) as e:  # socket timeout / reset: the emulator hung or died
                    print(f'  {os.path.basename(rd)} target {t:#x}: {type(e).__name__} {e}: reboot', flush=True)
                    stuck[0] = True
            try:
                if n % SHOT_EVERY == 0 or not got:
                    d.shot(os.path.abspath(os.path.join(rd, f'{n:05d}_{t:06x}.png')))
                if op == CHOICE and got:              # answer our own choice; the VM runs on to our next jump
                    answer(t)
            except (OSError, RuntimeError) as e:
                print(f'  {os.path.basename(rd)} after {t:#x}: {type(e).__name__} {e}: reboot', flush=True)
                stuck[0] = True
            if not got: misses.append(f'{t:#x}\t{op:04X}')
    finally:
        if d is not None: d.close()
    with open(os.path.join(rd, 'misses.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(m + '\n' for m in misses))
    print(f'{os.path.basename(rd)}: {len(targets) - len(misses)}/{len(targets)} targets, {len(log.seen)} keys, '
          f'{len(misses)} missed, {reboots[0]} reboots, {time.time() - t0:.0f}s', flush=True)
    return not misses


LOADS = {0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26}    # lb lh lwl lw lbu lhu lwr


def load_addr(d, pc, regs):
    """The address the load at PC reads (None if PC holds no load)."""
    ins = d.u32(pc)
    if ins >> 26 not in LOADS: return None
    names = regs['_names']
    imm = ins & 0xFFFF
    return (regs[names[(ins >> 21) & 31]] + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF


def watch_reads(d, keyed, route, log, shots=None, at=None):
    """Run ROUTE (route string) with a read breakpoint on the first 2 bytes at each address of KEYED {addr: key};
    each hit logs its key once (the breakpoint is then dropped). SHOTS: a dir for a shot after every wait step.
    AT: EBOOT vaddrs of the loads that read the strings: exec breakpoints there instead (memory breakpoints
    crashed PPSSPPHeadless qa-3 after a few hits in the CG album), each hit decoded from the load's registers."""
    left = dict(keyed)
    if shots: os.makedirs(shots, exist_ok=True)
    pcs = {d.base + x for x in at or ()}
    for p in pcs: d.bp(p)
    if not at:
        for a in left: d.wbp(a, 2, read=True, write=False)
    for n, (frames, k) in enumerate(warp.psp.parse_route(route.replace(';', '\n'))):
        d.r.press(k)
        end = d.frame() + frames
        while d.frame() < end - 1:
            pc = d.run_until_bp(end - d.frame())
            if pc is None: break
            rg = d.ws.call('cpu.getAllRegs')['categories'][0]
            regs = dict(zip(rg['registerNames'], rg['uintValues'])); regs['_names'] = rg['registerNames']
            if pc in pcs:
                a = load_addr(d, pc, regs)
                if a in left:
                    if os.environ.get('SWEEP_DEBUG'): print(f'  hit {left[a]:x} f{d.frame()}', flush=True)
                    log.text(left.pop(a))
                step_over(d, pc)
                continue
            hit = None
            for p in (pc, pc - 4):
                a = load_addr(d, p, regs)
                for base in left:
                    if a is not None and a - 3 <= base < a + 4 and base + 2 > a: hit = base   # any load width
            if hit is None:                           # not one of ours (or not decodable): drop nothing, step on
                print(f'  read bp stop at {pc - d.base:#x} (load {load_addr(d, pc, regs)}): no watched address',
                      flush=True)
                for a in left: d.wbp(a, 2, on=False)
                d.run_to(d.frame() + 1)
                for a in left: d.wbp(a, 2, read=True, write=False)
                continue
            if os.environ.get('SWEEP_DEBUG'): print(f'  hit {left[hit]:x} at {pc - d.base:#x} f{d.frame()}', flush=True)
            log.text(left.pop(hit)); d.wbp(hit, 2, on=False)
        d.r.press(set())
        if shots and not k: d.shot(os.path.abspath(os.path.join(shots, f'{n:03d}.png')))
    for p in pcs: d.bp(p, False)
    if not at:
        for a in left: d.wbp(a, 2, on=False)
    return left


# CG album from a cold boot with work/saves/cg_all (80 of 85 CGs seen): title -> Continue is the cursor's start, so
# 2 downs to Extras; Extras -> CG album. Then RIGHT through every cell (the grid wraps to the next row).
ALBUM_ROUTE = '2000 -;10 start;290 -;10 start;200 -;10 down;20 -;10 down;30 -;10 circle;240 -;10 circle;240 -'
CARD_TAB, N_CARDS_T = 0x140110, 81
ALBUM_TITLE_LOAD = 0x4DF60     # the load that reads each title's first word (found with read breakpoints)


def sweep_album(out):
    import save
    rd = os.path.join(out, 'album'); os.makedirs(rd, exist_ok=True)
    log = Log(rd)
    d = save.boot(os.path.join(ROOT, 'work', 'saves', 'cg_all'), ALBUM_ROUTE, os.path.join(rd, '_run'),
                  shots=False, iso=BUILT_ISO)
    try:
        B = d.base
        keyed = {}
        for i in range(N_CARDS_T):
            v = d.u32(B + CARD_TAB + 4 * i)
            a = v if v >= 0x08800000 else B + v                  # relocated at load, or not
            if d.u16(a) != 0xFFFF: keyed[a] = K_CARD | i     # empty slots: nothing to read
        left = watch_reads(d, keyed, ';'.join(['10 right;25 -'] * 90 + ['10 left;25 -'] * 90), log, shots=rd,
                           at=[ALBUM_TITLE_LOAD])
        # CGs still locked with every known unlock bit set (session 44): at a real title read, point the load's base
        # register at a locked title, so the album's own code draws it in its title bar; one shot each
        pc = d.base + ALBUM_TITLE_LOAD
        d.bp(pc)
        for a, k in sorted(left.items()):
            d.r.press({'right'}); hit = d.run_until_bp(60); d.r.press(set())   # (press() steps over bps)
            if hit != pc: continue
            rg = d.ws.call('cpu.getAllRegs')['categories'][0]
            ins = d.u32(pc); imm = ins & 0xFFFF; imm -= 0x10000 if imm & 0x8000 else 0
            d.setreg(rg['registerNames'][(ins >> 21) & 31], a - imm)
            log.text(k); del left[a]
            step_over(d, pc); d.bp(pc, False); d.wait(20); d.bp(pc)
            d.shot(os.path.abspath(os.path.join(rd, f'forced_card{k & 0xFF:02d}.png')))
    finally:
        d.close()
    print(f'album: {len(keyed) - len(left)}/{len(keyed)} titles read; never: '
          + ' '.join(f'card.{k & 0xFF:02d}' for k in sorted(left.values())), flush=True)
    return not left


def utf8_keyed(d):
    import sctext
    return {d.base + o - 0xC0: K_UTF8 | o for o in sctext.UTF8}    # file offset -> vaddr -> RAM


# The code that builds each normal-path sceUtility string's address (the addiu of its lui pair: disasm.py xref on
# the EBOOT): the game copies the string into the utility's param block right there. Error-dialog strings (tables
# 0x128F78, 0x1294FC, picked by error code in 0x3F304 / 0x4224C) are reached only on a failing memory stick:
# docs/text_unshown.tsv.
DIALOG_REFS = {0x33018: 0x128858, 0x3EBB8: 0x128DC8, 0x3EBCC: 0x128DF0, 0x3EBE0: 0x128E08,   # title, game data
               0x40308: 0x1290B0, 0x40320: 0x1290D8, 0x40338: 0x1290F0}                     # save data (ptr cells)


def watch_exec(d, refs, route, log, shots):
    """Run ROUTE with an exec breakpoint at each EBOOT vaddr of REFS {vaddr: key}; log each key once on its hit."""
    os.makedirs(shots, exist_ok=True)

    def site(v):
        """A breakpoint in a branch delay slot kills PPSSPPHeadless: use the jump before it (it runs the slot)."""
        prev = d.u32(d.base + v - 4)
        jump = prev >> 26 in (2, 3) or (prev >> 26 == 0 and prev & 0x3F in (8, 9)) or prev >> 26 in (1, 4, 5, 6, 7)
        return d.base + v - 4 if jump else d.base + v
    left = {site(v): k for v, k in refs.items()}
    for p in left: d.bp(p)
    for n, (frames, k) in enumerate(warp.psp.parse_route(route.replace(';', '\n'))):
        d.r.press(k)
        end = d.frame() + frames
        while d.frame() < end - 1:
            pc = d.run_until_bp(end - d.frame())
            if DEBUG: print(f'  step {n} f{d.frame()} stop {pc and hex(pc - d.base)}', flush=True)
            if pc is None: break
            if pc in left: log.text(left.pop(pc)); d.bp(pc, False)
            else: step_over(d, pc)
        d.r.press(set())
        if not k: d.shot(os.path.abspath(os.path.join(shots, f'{n:03d}.png')))
    for p in left: d.bp(p, False)
    return left


def sweep_dialogs(out):
    """The sceUtility strings the game sets up on its normal paths: boot, Install from the title menu (game-data
    dialog), and a save from the in-story system menu (save-data title / detail), each a fresh plain memstick."""
    import save
    rd = os.path.join(out, 'dialogs'); os.makedirs(rd, exist_ok=True)
    log = Log(rd)
    refs = {v: K_UTF8 | o for v, o in DIALOG_REFS.items()}
    # 1. boot -> title -> Install (no save: cursor on New Game; 4 downs), the install runs
    d, _ = save.plain_dbg(os.path.join(rd, '_install'), iso=BUILT_ISO)
    try:
        left = watch_exec(d, refs, '2000 -;10 start;290 -;10 start;200 -;10 down;20 -;10 down;20 -;10 down;20 -;'
                          '10 down;30 -;10 circle;1200 -;10 circle;600 -', log, os.path.join(rd, 'install'))
    finally:
        d.close()
    left = {v - d.base: k for v, k in left.items()}
    # 2. story -> system menu -> SAVE -> slot 1
    d, _ = save.plain_dbg(os.path.join(rd, '_save'), iso=BUILT_ISO)
    try:
        for p in left: d.bp(d.base + p)          # armed before the warp: a save-data set-up at boot counts too
        warp.SC_DIR = warp.BUILT_SC
        ctx = warp.boot_script(d, 1)
        for p in left: d.bp(d.base + p, False)
        d.w32(ctx + 4, d.u32(ctx) + warp.script(1).labels[4])
        left = watch_exec(d, left, '10 circle;300 -;' + save.SAVE_KEYS.format(moves=''), log,
                          os.path.join(rd, 'save'))
    finally:
        d.close()
    left = {v - d.base: k for v, k in left.items()}
    # 3. title -> Option, change a setting, leave (the system data save, SYSTEM.BIN)
    if left:
        d, _ = save.plain_dbg(os.path.join(rd, '_option'), iso=BUILT_ISO)
        try:
            left = watch_exec(d, left, '2000 -;10 start;290 -;10 start;200 -;10 down;20 -;10 down;30 -;10 circle;240 -;'
                              '10 right;40 -;10 cross;600 -;10 circle;600 -', log, os.path.join(rd, 'option'))
        finally:
            d.close()
    print(f'dialogs: {len(refs) - len(left)}/{len(refs)} read; never: '
          + ' '.join(f'u{k & 0xFFFFFF:X}' for k in sorted(left.values())), flush=True)
    return not left


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['strings', 'sc', 'album', 'dialogs'])
    ap.add_argument('arg', nargs='?')
    ap.add_argument('--out', default=OUT); ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--limit', type=int, help='sc: stop before target N (a quick test)')
    ap.add_argument('--start', type=int, default=0, help='sc, one file: start at target N (debugging)')
    ap.add_argument('--resume', action='store_true', help='sc: rerun only the jobs with no clean misses.txt')
    a = ap.parse_args(argv)
    if a.cmd == 'strings':
        strings(a.out); return 0
    if a.cmd == 'sc':
        fids = list(range(32)) if a.arg in (None, 'all') else [int(x) for x in a.arg.split(',')]
        if len(fids) == 1:
            return 0 if sweep_sc(fids[0], a.out, a.limit, a.start) else 1
        warp.SC_DIR = warp.BUILT_SC
        jobs = []                                     # (fid, start, end): files past CHUNK targets are split
        for fid in fids:
            n = len(sc_targets(warp.script(fid)))
            if n <= CHUNK: jobs.append((fid, 0, None))
            else: jobs += [(fid, i, min(i + CHUNK, n)) for i in range(0, n, CHUNK)]
        if a.resume:                                  # skip jobs whose run finished with no miss
            def clean(j):
                p = os.path.join(a.out, f'sc{j[0]:02d}' + (f'_{j[1]:05d}' if j[2] is not None else ''), 'misses.txt')
                return os.path.exists(p) and not open(p, encoding='utf-8').read().strip()
            jobs = [j for j in jobs if not clean(j)]
            print(f'{len(jobs)} jobs to (re)run', flush=True)
        jobs.sort(key=lambda j: -((j[2] or CHUNK) - j[1]))   # biggest first
        procs, bad = [], 0
        for fid, st, en in jobs:                      # one emulator per job, JOBS at a time
            while len(procs) >= a.jobs:
                for p in procs[:]:
                    if p.poll() is not None: bad += p.returncode != 0; procs.remove(p)
                time.sleep(1)
            cmd = [sys.executable, '-X', 'utf8', os.path.abspath(__file__), 'sc', str(fid), '--out', a.out]
            if en is not None: cmd += ['--start', str(st), '--limit', str(en)]
            procs.append(subprocess.Popen(cmd))
        for p in procs: bad += p.wait() != 0
        return 1 if bad else 0
    if a.cmd == 'album':
        return 0 if sweep_album(a.out) else 1
    if a.cmd == 'dialogs':
        return 0 if sweep_dialogs(a.out) else 1


if __name__ == '__main__':
    sys.exit(main())
