"""Save editor: game-written saves (plain, PPSSPP EncryptSave = False), field edits, checksum fix, load test.

    python -X utf8 tools/debug/save.py make NAME --at FILE:LABEL [--slot 1] [--keys ROUTE]   # warp, save in game
    python -X utf8 tools/debug/save.py show SAVEDIR [--slot N]
    python -X utf8 tools/debug/save.py set SAVEDIR OUTDIR FIELD=VALUE.. [--slot N]           # edit + fix checksums
    python -X utf8 tools/debug/save.py fix SAVEDIR                                           # recompute checksums
    python -X utf8 tools/debug/save.py test SAVEDIR [--slot N] [--expect FIELD=VALUE..]      # boot, load, assert
    python -X utf8 tools/debug/save.py stress                                                # regen work/saves/stress_*

SAVEDIR is a save folder (work/saves/<name>/NPJH50766ICHIZON2P_DATA, or its parent). Saves are written with
PPSSPP's EncryptSave = False (passed per run with --appendconfig), so SAVE.BIN/SYSTEM.BIN are plain; boot them only
with this tool or emu.py runs that pass the same config (`run_with_save`). A sceSavedata-encrypted save from a
console or a normal PPSSPP is a different file (16 bytes longer) and is refused.

Layout (tools/debug/save_layout.tsv; docs/re/script.md §Saves):
  SAVE.BIN   0x66000 = 100 directory entries of 0x40 (0x0000-0x18FF), then 100 slots of 0x1000 from 0x2000.
             Slot csum u16 at +0xFFE = rol4((0x5555 + byte sum of +0..+0xFFD) & 0xFFFF) (EBOOT 0x3F9E4), copied to
             its directory entry +0x3C; directory entry csum at +0x3E over its +0..+0x3D.
  SYSTEM.BIN 0x2000, csum at +0x1FFE over +0..+0x1FFD (same function).
"""
import argparse, os, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
from pspdbg import Dbg, ISO, ROOT, psp  # noqa: E402

GAME_DIR = 'NPJH50766ICHIZON2P_DATA'
SAVE_SIZE, SYSTEM_SIZE = 0x66000, 0x2000
DIR_AT, DIR_SIZE, SLOT_AT, SLOT_SIZE, SLOTS = 0, 0x40, 0x2000, 0x1000, 100
SAVES = os.path.join(ROOT, 'work', 'saves')
PLAIN_INI = '[SystemParam]\nEncryptSave = False\n'
# title -> START -> system menu -> SAVE -> slot (cursor starts on slot 1) -> OK; "overwrite?" defaults to no
SAVE_KEYS = '10 start;120 -;10 circle;120 -;{moves}10 circle;300 -;10 circle;300 -'


# ---- checksums ----
def csum(data):
    s = 0x5555
    for b in data: s = (s + b) & 0xFFFF
    return ((s << 4) | (s >> 12)) & 0xFFFF


def fix_save(buf):
    """Recompute every slot and directory checksum in a SAVE.BIN bytearray."""
    for i in range(SLOTS):
        so, do = SLOT_AT + i * SLOT_SIZE, DIR_AT + i * DIR_SIZE
        c = csum(buf[so:so + 0xFFE])
        struct.pack_into('<H', buf, so + 0xFFE, c)
        struct.pack_into('<H', buf, do + 0x3C, c)
        struct.pack_into('<H', buf, do + 0x3E, csum(buf[do:do + 0x3E]))
    return buf


def fix_system(buf):
    struct.pack_into('<H', buf, 0x1FFE, csum(buf[:0x1FFE]))
    return buf


def bad_sums(save, system):
    bad = []
    for i in range(SLOTS):
        so, do = SLOT_AT + i * SLOT_SIZE, DIR_AT + i * DIR_SIZE
        c = csum(save[so:so + 0xFFE])
        if struct.unpack_from('<H', save, so + 0xFFE)[0] != c: bad.append(f'slot {i + 1}')
        if struct.unpack_from('<H', save, do + 0x3C)[0] != c: bad.append(f'dir {i + 1} slot sum')
        if struct.unpack_from('<H', save, do + 0x3E)[0] != csum(save[do:do + 0x3E]): bad.append(f'dir {i + 1}')
    if system is not None and struct.unpack_from('<H', system, 0x1FFE)[0] != csum(system[:0x1FFE]):
        bad.append('system')
    return bad


# ---- layout ----
def layout():
    """name -> (file, where, offset, type, note). where = slot (offset in a slot, mirrored into the directory entry
    when < 0x3C), dir, or system."""
    out = {}
    for ln in open(os.path.join(HERE, 'save_layout.tsv'), encoding='utf-8'):
        if ln.startswith('#') or not ln.strip(): continue
        c = ln.rstrip('\n').split('\t') + [''] * 4
        out[c[0]] = dict(name=c[0], where=c[1], off=int(c[2], 0), type=c[3], note=c[4])
    return out


FMT = {'u8': '<B', 'u16': '<H', 'u32': '<I', 's32': '<i'}


def get(save, system, f, slot):
    buf, base = where(save, system, f, slot)
    return struct.unpack_from(FMT[f['type']], buf, base + f['off'])[0]


def put(save, system, f, slot, v):
    buf, base = where(save, system, f, slot)
    struct.pack_into(FMT[f['type']], buf, base + f['off'], v)
    if f.get('name') in MIRRORED:                    # the directory entry holds the same value at the same offset
        struct.pack_into(FMT[f['type']], save, DIR_AT + (slot - 1) * DIR_SIZE + f['off'], v)


MIRRORED = {'kind', 'msg', 'playtime', 'route', 'state', 'chapter'}   # equal in slot and directory entry in every game save; the load list reads the entry


def where(save, system, f, slot):
    if f['where'] == 'slot': return save, SLOT_AT + (slot - 1) * SLOT_SIZE
    if f['where'] == 'dir': return save, DIR_AT + (slot - 1) * DIR_SIZE
    return system, 0


# ---- files ----
def game_dir(path):
    return path if os.path.basename(os.path.normpath(path)) == GAME_DIR else os.path.join(path, GAME_DIR)


def load(path):
    g = game_dir(path)
    save = bytearray(open(os.path.join(g, 'SAVE.BIN'), 'rb').read())
    sp = os.path.join(g, 'SYSTEM.BIN')
    system = bytearray(open(sp, 'rb').read()) if os.path.exists(sp) else None
    if len(save) != SAVE_SIZE or (system is not None and len(system) != SYSTEM_SIZE):
        sys.exit(f'{g}: not a plain save (SAVE.BIN {len(save):#x}, want {SAVE_SIZE:#x}); encrypted saves are refused')
    return save, system


def store(src, dst, save, system):
    gs, gd = game_dir(src), game_dir(dst)
    if os.path.abspath(gs) != os.path.abspath(gd):
        shutil.rmtree(gd, ignore_errors=True); shutil.copytree(gs, gd)
    open(os.path.join(gd, 'SAVE.BIN'), 'wb').write(fix_save(save))
    if system is not None: open(os.path.join(gd, 'SYSTEM.BIN'), 'wb').write(fix_system(system))


# ---- emulator ----
def plain_dbg(out, sav=None, iso=None):
    """A Dbg run whose memstick writes plain saves; SAV (a save folder) is copied in first. ISO: default the dump."""
    ms = os.path.abspath(os.path.join(out, 'memstick'))
    shutil.rmtree(ms, ignore_errors=True)
    os.makedirs(os.path.join(ms, 'PSP', 'SYSTEM'))
    ini = os.path.join(ms, 'PSP', 'SYSTEM', 'ppsspp.ini')
    open(ini, 'w').write(PLAIN_INI)
    if sav: shutil.copytree(game_dir(sav), os.path.join(ms, 'PSP', 'SAVEDATA', GAME_DIR))
    return Dbg(iso or ISO, os.path.join(out, 'run'), memstick=ms, extra=[f'--appendconfig={ini}']), ms


def make(name, at, slot=1, keys='', base=None, save_keys=None):
    """Warp to FILE:LABEL or FILE:@PC (warp.py), run KEYS, save in game to SLOT (or run SAVE_KEYS instead, e.g. the
    save screen after a route end); keep the save folder in work/saves/NAME."""
    import warp
    out = os.path.join(ROOT, 'work', 'qa', 'save', name)
    d, ms = plain_dbg(out, base)
    try:
        fid, _, lab = at.partition(':')
        ctx = warp.boot_script(d, int(fid))
        off = int(lab[1:], 0) if lab.startswith('@') else warp.script(int(fid)).labels[int(lab or 0)]
        d.w32(ctx + 4, d.u32(ctx) + off)
        warp.run_keys(d, '10 circle;300 -' + (';' + keys + ';300 -' if keys else ''))   # START is ignored mid-typing
        row, col = divmod(slot - 1, 2)
        if slot > 10: raise SystemExit('slots past 10 need the page tabs: not wired yet')
        moves = ''.join('10 down;20 -;' for _ in range(row)) + ('10 right;20 -;' if col else '')
        warp.run_keys(d, save_keys.format(moves=moves) if save_keys else SAVE_KEYS.format(moves=moves))
        d.shot(os.path.abspath(os.path.join(out, 'saved.png')))
        state = dict(file=d.u16(ctx + 0x14E4), pc=d.u32(ctx + 4) - d.u32(ctx))
    finally:
        d.close()
    if not os.path.exists(os.path.join(ms, 'PSP', 'SAVEDATA', GAME_DIR, 'SAVE.BIN')):
        raise SystemExit(f'{name}: the game wrote no SAVE.BIN (see {out}/saved.png)')
    save, _ = load(os.path.join(ms, 'PSP', 'SAVEDATA'))
    if save[SLOT_AT + (slot - 1) * SLOT_SIZE:][:4] == b'\xff' * 4:
        raise SystemExit(f'{name}: slot {slot} is still empty (see {out}/saved.png)')
    dst = os.path.join(SAVES, name)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(ms, 'PSP', 'SAVEDATA'), dst)
    return dst, state


def boot(sav, route, out, shots=True, iso=None):
    """Cold boot with save folder SAV, run ROUTE (a route string), shoot OUT/<n>.png after each wait step (no keys
    held) when SHOTS. Returns the Dbg (still running: close it)."""
    d, _ = plain_dbg(out, sav, iso)
    for i, (frames, k) in enumerate(psp.parse_route(route.replace(';', '\n'))):
        d.r.press(k); d.wait(frames); d.r.press(set())
        if shots and not k: d.shot(os.path.abspath(os.path.join(out, f'{i:02d}.png')))
    return d


# title menu: New Game, Continue, Option, Extra, Install; with a save the cursor starts on Continue (fresh: New
# Game); the menu wraps (UP from New Game = Install, which reinstalls). Continue -> slot list -> slot -> OK.
LOAD_KEYS = '2000 -;10 start;290 -;10 start;200 -;10 circle;240 -;' \
            '{moves}10 circle;400 -;10 up;60 -;10 circle;600 -'   # "load?" defaults to No; UP = Yes (LEFT does nothing)


def test(sav, slot=1, expect=()):
    """Boot with SAV, load SLOT from Continue, and check the VM runs the saved file (and EXPECT name=value)."""
    import warp
    save, system = load(sav)
    bad = bad_sums(save, system)
    if bad: return False, 'bad checksums: ' + ', '.join(bad[:5])
    f = layout()
    file_id = get(save, system, f['file'], slot)
    out = os.path.join(ROOT, 'work', 'qa', 'save', 'test_' + os.path.basename(os.path.normpath(sav)))
    row, col = divmod(slot - 1, 2)
    moves = ''.join('10 down;20 -;' for _ in range(row)) + ('10 right;20 -;' if col else '')
    d = boot(sav, LOAD_KEYS.format(moves=moves), out)
    try:
        ctx = d.base + 0x146CA8 + 0x188C18
        cur = d.u16(ctx + 0x14E4)
        d.shot(os.path.abspath(os.path.join(out, 'loaded.png')))
        pc = d.u32(ctx + 4) - d.u32(ctx)
    finally:
        d.close()
    msg = None
    if cur != 0xFFFF:                                # the message on screen = the last FFF0 before the VM pc
        s = warp.script(cur)
        for p, _ in s.walk():
            if p >= pc: break
            if s.word(p) == 0xFFF0: msg = s.word(p + 2)
    want = get(save, system, f['msg'], slot)
    ok = cur == file_id and msg == want
    note = f'loaded sc {cur} (save: {file_id}), message {msg if msg is None else hex(msg)} (save: {want:#x})'
    for kv in expect:
        k, _, v = kv.partition('=')
        if get(save, system, f[k], slot) != int(v, 0): ok = False; note += f'; {k} != {v}'
    return ok, note


MAX_TIME = (99 * 3600 + 59 * 60 + 59) * 60       # shows 99:59 in the load list


def stress():
    """work/saves/stress_*: the base save (made in game if missing) edited into the worst cases for the save/load
    lists. Each is load-tested. Cases: every slot full at max play time (and every sound-mode track heard); one slot
    at 0 play time."""
    base = os.path.join(SAVES, 'base_sc1')
    if not os.path.exists(os.path.join(base, GAME_DIR, 'SAVE.BIN')):
        make('base_sc1', '1:4')
    bad = 0
    full = os.path.join(SAVES, 'stress_full')
    save, system = load(base); f = layout()
    so = SLOT_AT
    for i in range(1, SLOTS):
        save[so + i * SLOT_SIZE:so + (i + 1) * SLOT_SIZE] = save[so:so + SLOT_SIZE]
        save[DIR_AT + i * DIR_SIZE:DIR_AT + (i + 1) * DIR_SIZE] = save[DIR_AT:DIR_AT + DIR_SIZE]
    for s in range(1, SLOTS + 1): put(save, system, f['playtime'], s, MAX_TIME)
    put(save, system, f['bgm'], 1, 0xFFFFFFFF)       # every sound-mode title shown
    store(base, full, save, system)
    zero = os.path.join(SAVES, 'stress_zero_time')
    save, system = load(base); put(save, system, f['playtime'], 1, 0); store(base, zero, save, system)
    for p in (full, zero):                           # test() loads slot 1 (slots past 10 need the page tabs)
        ok, note = test(p, 1)
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(p)}: {note}", flush=True)
        bad += not ok
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('make'); p.add_argument('name'); p.add_argument('--at', required=True)
    p.add_argument('--slot', type=int, default=1); p.add_argument('--keys', default='')
    p.add_argument('--base', help='start from this save folder (else a fresh memstick)')
    p.add_argument('--save-keys', help='route that saves, instead of START -> SAVE ({moves} = cursor to the slot)')
    p = sub.add_parser('fix'); p.add_argument('dir')
    p = sub.add_parser('show'); p.add_argument('dir'); p.add_argument('--slot', type=int, default=1)
    p = sub.add_parser('set'); p.add_argument('dir'); p.add_argument('out'); p.add_argument('kv', nargs='+')
    p.add_argument('--slot', type=int, default=1)
    p = sub.add_parser('test'); p.add_argument('dir'); p.add_argument('--slot', type=int, default=1)
    p.add_argument('--expect', nargs='*', default=[])
    p = sub.add_parser('shot', help='boot with a save and run a route, one shot per key press')
    p.add_argument('dir'); p.add_argument('route'); p.add_argument('--out', required=True)
    p.add_argument('--iso', help='ISO to boot (default: the original dump), e.g. build/seitokai2_en.iso')
    p = sub.add_parser('stress')
    a = ap.parse_args(argv)
    if a.cmd == 'make':
        dst, st = make(a.name, a.at, a.slot, a.keys, a.base, a.save_keys)
        print(f'{dst}: saved at sc {st["file"]} pc {st["pc"]:#x}')
    elif a.cmd == 'fix':
        save, system = load(a.dir); store(a.dir, a.dir, save, system); print('fixed')
    elif a.cmd == 'show':
        save, system = load(a.dir)
        for f in layout().values():
            if f['where'] == 'system' and system is None: continue
            print(f"{f['name']:10} {get(save, system, f, a.slot):#x}\t{f['note']}")
        print('checksums:', ', '.join(bad_sums(save, system)) or 'ok')
    elif a.cmd == 'set':
        save, system = load(a.dir); f = layout()
        for kv in a.kv:
            k, _, v = kv.partition('=')
            if k == 'from':                          # from=N: copy slot N (and its directory entry) into --slot
                n = int(v, 0) - 1; m = a.slot - 1
                sm, sn, dm, dn = (SLOT_AT + m * SLOT_SIZE, SLOT_AT + n * SLOT_SIZE, DIR_AT + m * DIR_SIZE,
                                  DIR_AT + n * DIR_SIZE)
                save[sm:sm + SLOT_SIZE] = save[sn:sn + SLOT_SIZE]
                save[dm:dm + DIR_SIZE] = save[dn:dn + DIR_SIZE]
            elif k.startswith('@'):                  # raw: @system:0x1400=0xff or @slot:0x20=1 (u8)
                w, _, o = k[1:].partition(':')
                put(save, system, dict(where=w, off=int(o, 0), type='u8'), a.slot, int(v, 0))
            else:
                put(save, system, f[k], a.slot, int(v, 0))
        store(a.dir, a.out, save, system); print(f'{a.out}: written, checksums fixed')
    elif a.cmd == 'test':
        ok, note = test(a.dir, a.slot, a.expect)
        print(('ok  ' if ok else 'FAIL'), note)
        return 0 if ok else 1
    elif a.cmd == 'shot':
        boot(a.dir, a.route, a.out, iso=a.iso and os.path.abspath(a.iso)).close()
    elif a.cmd == 'stress':
        return stress()
    return 0


if __name__ == '__main__':
    sys.exit(main())
