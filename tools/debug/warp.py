"""Warp to any scene from a cold boot (PPSSPPHeadless + WebSocket RAM pokes; PPSSPP has no Lua).

    python -X utf8 tools/debug/warp.py SCENE [SCENE..] [--iso ISO] [--out work/qa/warp] [--no-state]
    python -X utf8 tools/debug/warp.py --all            # regenerate every scene: shot + state
    python -X utf8 tools/debug/warp.py --list
    python -X utf8 tools/debug/warp.py --script 3:118 [--keys circle*2]   # any sc file:label, unnamed

Each scene writes OUT/<scene>.png and work/states/<scene>.ppst (unless --no-state), after asserting a RAM check
(script scenes: the VM runs the asked file, inside the asked section). Exit 1 if any scene fails its check.
Scene list: tools/debug/scenes.tsv (name, kind, args, keys after, what it shows). Kinds:
  route   ARGS = a psp.py route string from cold boot ("2000 -;10 start;...")
  script  ARGS = FILE:LABEL  New Game is hijacked to load sc FILE (bp on EBOOT 0x1C40C, the "set script" call
          from the New Game path, ra 0x18FAC); once the VM waits at its first message, pc = labels[LABEL].
          The game state (flags, BG) is whatever FILE's start set up; text, choices and screens are real.
  pc      ARGS = FILE:PC     same, but pc = an instruction offset (relative to 0x8000), e.g. an FFF7 0008 (card
          screen) or a choice op.
KEYS after the warp: a route string run after the jump ("10 circle;60 -;..."); default "10 circle;90 -".
Addresses (docs/re/script.md §Debug): VM context = module base + 0x146CA8 + 0x188C18 (data segment relocation).
"""
import argparse, os, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from pspdbg import Dbg, ISO, ROOT, psp  # noqa: E402
from scvm import Script  # noqa: E402

DATA = 0x146CA8              # data segment vaddr: static data addresses are relative to it at run time
CTX_S = 0x188C18             # VM context (static): +0 label table ptr, +4 pc, +0x14E4 u16 loaded sc file id
SET_SCRIPT = 0x1C40C         # set (file, mode, ?, ?) for the script mode
NEWGAME_RA = 0x18FAC         # return address of the New Game path's call
TITLE_NEWGAME = [(2000, 'start'), (2300, 'start'), (2510, 'circle')]   # cold boot -> title menu -> New Game
SC_DIR = os.path.join(ROOT, 'work', 'cpk', 'sc')
DEFAULT_KEYS = '10 circle;600 -'     # past FF69 waits and long fades (sc02 L84/L329 were black at 300) to the text
CARD_OWNED_S = 0x18CDF8      # u8[75] card owned flags (static; card screen 0x5AF44: 0 -> draws card 0x4B = pr 96 "?")
N_CARDS = 75
OWN_CARDS = False            # --own-cards: set every flag after the warp (script / pc kinds)


def scenes(extra=None):
    out = {}
    lines = list(open(os.path.join(HERE, 'scenes.tsv'), encoding='utf-8'))
    if extra: lines += list(open(extra, encoding='utf-8'))
    for ln in lines:
        if ln.startswith('#') or not ln.strip(): continue
        c = ln.rstrip('\n').split('\t')
        c += [''] * (5 - len(c))
        out[c[0]] = dict(name=c[0], kind=c[1], args=c[2], keys=c[3], what=c[4])
    for fid, lab, start, end, first in sections():
        n = f'sc{fid:02d}_L{lab:03d}'
        out[n] = dict(name=n, kind='script', args=f'{fid}:{lab}', keys='', what=f'section {start:#x}..{end:#x}: {first}')
    return out


def sections():
    """(file, label, start pc, FFF7 pc, first line) for every section that ends in FFF7 (the card screen): one per
    route body or ending branch. Sections with no message (the stub at L0-L3 of files 1-5) are left out."""
    sys.path.insert(0, HERE)
    from scdis import load_tbl
    tbl = load_tbl(); res = []
    for fid in range(32):
        p = os.path.join(SC_DIR, f'{fid:04d}.bin')
        if not os.path.exists(p): continue
        s = Script(open(p, 'rb').read())
        lab = {}
        for i, t in enumerate(s.labels): lab.setdefault(t, i)
        start = first = None
        for pc, n in s.walk():
            w = s.word(pc)
            if w == 0xFFFC and pc in lab and start is None: start = pc
            if w == 0xFFF0 and first is None and start is not None: first = pc
            if w == 0xFFF7:
                if first is not None:
                    q = first + 8; txt = []
                    while len(txt) < 16 and s.word(q) < 0xFEFF:
                        txt.append(tbl.get(s.word(q), '?')); q += 2
                    res.append((fid, lab[start], start, pc, ''.join(txt)))
                start = first = None
    return res


ORIG_SC = SC_DIR
BUILT_SC = os.path.join(ROOT, 'build', 'sc')   # tools/build.py writes the sc files of build/*.iso here


def script(fid, d=None):
    p = os.path.join(d or SC_DIR, f'{fid:04d}.bin')
    if not os.path.exists(p): sys.exit(f'{p} missing: run tools/unpack.py (or tools/build.py) first')
    return Script(open(p, 'rb').read())


def map_pc(fid, pc):
    """An instruction offset in the ORIGINAL sc file -> the same instruction in SC_DIR's (built) file. Text words
    are the only instructions insertion adds or drops, so the n-th non-text instruction maps to the n-th."""
    if SC_DIR == ORIG_SC: return pc
    def nontext(s): return [p for p, _ in s.walk() if not (s.word(p) < 0xFEFF or s.word(p) == 0xFFFE)]
    a, b = nontext(script(fid, ORIG_SC)), nontext(script(fid))
    return b[a.index(pc)]


def run_keys(d, keys, every=0, shot_base=None):
    """Run a route string. With EVERY, also shoot SHOT_BASE_<n>.png every EVERY frames (e.g. the credits roll)."""
    n = 0
    for frames, k in psp.parse_route(keys.replace(';', '\n')):
        d.r.press(k)
        if not every:
            d.wait(frames); continue
        left = frames
        while left > 0:
            step = min(every, left); d.wait(step); left -= step
            if step == every:
                d.shot(f'{shot_base}_{n:03d}.png'); n += 1
    d.r.press(set())


def boot_script(d, fid):
    """Cold boot -> New Game, with the set-script call's file id replaced by FID. Returns the ctx address."""
    B = d.base
    for f, k in TITLE_NEWGAME:
        d.run_to(f); d.press(k, 10)
    d.bp(B + SET_SCRIPT)
    for _ in range(40):
        s = d.run_until_bp(30)
        if s is None: continue
        if d.regs()['ra'] - B == NEWGAME_RA:
            d.setreg('a0', fid); break
    else:
        raise RuntimeError('New Game never called set-script')
    d.bp(B + SET_SCRIPT, False)
    ctx = B + DATA + CTX_S
    last = None
    for _ in range(120):                     # wait for the VM to idle in FID (first message or choice)
        d.wait(15)
        cur = (d.u16(ctx + 0x14E4), d.u32(ctx), d.u32(ctx + 4))
        if cur[0] == fid and cur[1] and cur == last: return ctx
        last = cur
    raise RuntimeError(f'VM never settled in sc {fid}: {last}')


def warp(sc, iso, out, save_state=True, every=0):
    d = Dbg(iso, os.path.join(out, '_run', sc['name']))
    ok, note = True, ''
    roll = os.path.abspath(os.path.join(out, sc['name']))
    try:
        if sc['kind'] == 'route':
            run_keys(d, sc['args'], every, roll)
        else:
            fid, _, x = sc['args'].partition(':')
            fid = int(fid); s = script(fid)
            if sc['kind'] == 'script':
                lab = int(x or 0); target = s.labels[lab] if x else None
            else:
                target = map_pc(fid, int(x, 0))
            ctx = boot_script(d, fid)
            lt = d.u32(ctx)
            if target is not None: d.w32(ctx + 4, lt + target)
            if OWN_CARDS:
                for c in range(N_CARDS): d.w8(d.base + DATA + CARD_OWNED_S + c, 1)
            run_keys(d, sc['keys'] or DEFAULT_KEYS, every, roll)
            pc = d.u32(ctx + 4) - d.u32(ctx); cur = d.u16(ctx + 0x14E4)
            note = f'sc {cur} pc {pc:#x}'
            if sc['kind'] == 'script' and target is not None:
                # still inside the asked section: pc past the target and before the next FFF7 0008
                end = next((p for p, n in s.walk() if p >= target and s.word(p) == 0xFFF7), s.end)
                ok = cur == fid and target <= pc <= end + 4
            elif sc['kind'] == 'script':
                ok = cur == fid
            else:                            # pc: the VM ran on from the target in FILE, or left the script
                ok = (cur == fid and pc >= target) or cur == 0xFFFF   # (save screen after a route end)
        shot = d.shot(os.path.abspath(os.path.join(out, sc['name'] + '.png')))
        if save_state and ok:
            d.save_state(os.path.join(ROOT, 'work', 'states', sc['name'] + '.ppst'))
    finally:
        d.close()
    return ok, note


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('scene', nargs='*'); ap.add_argument('--all', action='store_true')
    ap.add_argument('--list', action='store_true'); ap.add_argument('--iso', default=ISO)
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'qa', 'warp'))
    ap.add_argument('--no-state', action='store_true')
    ap.add_argument('--script', help='FILE:LABEL, an unnamed script warp'); ap.add_argument('--keys', default='')
    ap.add_argument('--scenes', help='extra scene TSV (same columns), e.g. for exploring')
    ap.add_argument('--match', help='with --all: only scenes whose name starts with this')
    ap.add_argument('--shot-every', type=int, default=0, metavar='N',
                    help='also shoot OUT/<scene>_<n>.png every N frames while the keys run (credits roll: ending)')
    ap.add_argument('--own-cards', action='store_true',
                    help='script / pc scenes: mark all 75 cards owned (card screen shows them, not "?")')
    a = ap.parse_args(argv)
    global SC_DIR, OWN_CARDS
    OWN_CARDS = a.own_cards
    if os.path.abspath(a.iso) != os.path.abspath(ISO):
        SC_DIR = BUILT_SC          # a built ISO: labels and offsets come from its own sc files
    sc = scenes(a.scenes)
    if a.list:
        for s in sc.values(): print(f"{s['name']:24} {s['kind']:6} {s['args'][:40]:40} {s['what']}")
        return 0
    todo = [s for s in sc.values() if s['name'].startswith(a.match or '')] if a.all else [sc[n] for n in a.scene]
    if a.script:
        todo.append(dict(name='sc' + a.script.replace(':', '_L'), kind='script', args=a.script, keys=a.keys, what=''))
    if not todo: ap.error('name a scene, --script, --all or --list')
    os.makedirs(a.out, exist_ok=True)
    bad = 0
    for s in todo:
        try:
            ok, note = warp(s, a.iso, a.out, not a.no_state, a.shot_every)
        except Exception as e:
            ok, note = False, f'error: {e}'
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {s['name']:24} {note}", flush=True)
    shutil.rmtree(os.path.join(a.out, '_run'), ignore_errors=True)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
