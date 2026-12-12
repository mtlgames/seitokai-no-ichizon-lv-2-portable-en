"""romcheck.py: ROM-level checks on a built ISO against the pinned dump (references/pipeline.md §Checks).

    python -X utf8 tools/romcheck.py [build/seitokai2_en.iso] [--debug-ok]

- ISO: the same file set; only CHANGED_OK files may differ; in union.cpk only gfx.union_fids() files (same size, sealed).
- sc.cpk: the same leaf names in the same order; prints how many leaves changed.
- EBOOT (both decrypted): same length, and `romdiff.check` finds no changed byte outside the allowed ranges: the
  script-buffer lui, the sc sector table, the glyph string tables' pointer slots and string areas, the UTF-8 string
  rooms. The QA-only debug words (eboot.DEBUG) fail unless --debug-ok.
- lt.bin: only the pair-font glyphs (enfont.FIRST..LAST) changed, and the checksum trailer seals it.
- pr.bin: only the redrawn resources (prgfx.LAYOUT) changed, same length, sealed.
- ed.pmf (credits movie, tools/edmovie.py): same size and header; packs, SCRs and audio packs in place; GOP index
  frame sizes match the video. op.pmf (opening, tools/opmovie.py): the same, and GOPs 2+ untouched.
- PARAM.SFO: only the keys the script translates (sfo:KEY in script/system.json) differ.
Exit 1 on any problem.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import cpk  # noqa: E402
import datasum  # noqa: E402
import eboot  # noqa: E402
import enfont  # noqa: E402
import iso9660  # noqa: E402
import romdiff  # noqa: E402
import sctext  # noqa: E402
import sfo  # noqa: E402

DATA = build.DATA
CHANGED_OK = {"/PSP_GAME/SYSDIR/EBOOT.BIN", "/PSP_GAME/PARAM.SFO", f"{DATA}/lt.bin", f"{DATA}/sc.cpk",
              f"{DATA}/pr.bin", f"{DATA}/union.cpk", f"{DATA}/ed.pmf", f"{DATA}/op.pmf"}


def pr_problems(old, new):
    """pr.bin: same length, only the resources tools/gfx.py redraws (prgfx.LAYOUT) changed, trailer sealed."""
    import prgfx
    errs = []
    if len(old) != len(new):
        return [f"pr.bin length {len(new)} != {len(old)}"]
    o = prgfx.offsets(old)
    changed = [i for i in range(len(o) - 1) if old[o[i]:o[i + 1]] != new[o[i]:o[i + 1]]]
    errs += [f"pr.bin resource {i} changed (not in prgfx.LAYOUT)" for i in changed if i not in prgfx.LAYOUT]
    if old[:o[0]] != new[:o[0]]:
        errs.append("pr.bin bytes before the first resource changed")
    if not datasum.ok(new):
        errs.append("pr.bin checksum trailer is not sealed")
    print(f"pr.bin: resources {changed} redrawn" if not errs else f"pr.bin: {len(errs)} problems")
    return errs


def iso_files(path):
    with open(path, "rb") as f:
        return {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}


def read(path, lba, size):
    with open(path, "rb") as f:
        f.seek(lba * 2048)
        return f.read(size)


def eboot_ranges(elf):
    """Allowed ranges (file offsets) for the patched ELF, from the original ELF."""
    s = eboot.SEG0
    out = [range(s + eboot.SCRIPT_BUF, s + eboot.SCRIPT_BUF + 4), range(s + eboot.SC_TABLE, s + eboot.SC_TABLE + 128)]
    out += [range(s + a, s + b) for a, b in eboot.NP_RANGES_VADDR]   # backlog nameplate rects
    items = sctext.eboot_glyph_strings(elf)
    for name, *_ in sctext.GLYPH_TABLES:
        tab = [(o, p, n) for nm, _i, p, o, n in items if nm == name]
        out += [range(p, p + 4) for _o, p, _n in tab]
        out.append(range(min(o for o, _p, _n in tab), max(o + 2 * n + 2 for o, _p, n in tab)))
    out += [range(o, o + room) for o, _t, room in sctext.eboot_utf8_strings(elf)]
    import pr0       # system dialog records and sprite set 4's rects
    out += pr0.RANGES
    return out


def lt_problems(old, new):
    """lt.bin: the pair font overwrites glyphs FIRST..LAST only; the game's own glyphs below FIRST (digits, symbols,
    the ids the renderer special-cases), the padding after LAST and the length stay, and the trailer seals it."""
    errs = []
    lo, hi = enfont.FIRST * enfont.CELL, (enfont.LAST + 1) * enfont.CELL
    if len(old) != len(new):
        errs.append(f"lt.bin length {len(new)} != {len(old)}")
    if old[:lo] != new[:lo]:
        errs.append(f"lt.bin glyph {next(i for i in range(lo) if old[i] != new[i]) // enfont.CELL:#x} below FIRST changed")
    if old[hi:-16] != new[hi:-16]:
        errs.append("lt.bin bytes after the last glyph changed")
    if not datasum.ok(new):
        errs.append("lt.bin checksum trailer is not sealed")
    pairs = sum(old[g * enfont.CELL:(g + 1) * enfont.CELL] != new[g * enfont.CELL:(g + 1) * enfont.CELL]
                for g in range(enfont.FIRST, enfont.LAST + 1))
    print(f"lt.bin: {pairs} pair glyphs written, glyphs below {enfont.FIRST:#x} unchanged" if not errs else
          f"lt.bin: {len(errs)} problems")
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso", nargs="?", type=Path, default=build.OUT)
    ap.add_argument("--debug-ok", action="store_true", help="allow the QA-only EBOOT debug words")
    a = ap.parse_args()
    orig, new = build.ISO, a.iso
    errs = []
    fo, fn = iso_files(orig), iso_files(new)
    if set(fo) != set(fn):
        errs.append(f"ISO file set differs: missing {sorted(set(fo) - set(fn))}, extra {sorted(set(fn) - set(fo))}")
    changed = []
    for p in sorted(set(fo) & set(fn)):
        if read(orig, *fo[p]) != read(new, *fn[p]):
            changed.append(p)
            if p not in CHANGED_OK:
                errs.append(f"ISO {p} changed (not in CHANGED_OK)")
    print(f"ISO: {len(fo)} files, changed: {', '.join(p.rsplit('/', 1)[1] for p in changed)}")

    import gfx
    union_ok = gfx.union_fids()
    for name in ("sc", "union"):
        with tempfile.TemporaryDirectory() as d:
            po, pn = Path(d) / "o.cpk", Path(d) / "n.cpk"
            po.write_bytes(read(orig, *fo[f"{DATA}/{name}.cpk"]))
            pn.write_bytes(read(new, *fn[f"{DATA}/{name}.cpk"]))
            _, eo = cpk.open_cpk(str(po))
            _, en = cpk.open_cpk(str(pn))
            if [e.name for e in eo] != [e.name for e in en]:
                errs.append(f"{name}.cpk leaf names/order differ")
                continue
            with open(po, "rb") as f1, open(pn, "rb") as f2:
                n = []
                for x, y in zip(eo, en):
                    f1.seek(x.off)
                    f2.seek(y.off)
                    ob, nb = f1.read(x.csize), f2.read(y.csize)
                    if ob != nb:
                        n.append(int(x.name))
                        if name == "union" and (int(x.name) not in union_ok or len(ob) != len(nb)
                                                or not datasum.ok(nb)):
                            errs.append(f"union.cpk file {x.name} changed (not in gfx.union_fids(), resized "
                                        f"or unsealed)")
            print(f"{name}.cpk: {len(eo)} leaves, {len(n)} changed" + (f" {n}" if name == "union" else ""))

    errs += lt_problems(read(orig, *fo[f"{DATA}/lt.bin"]), read(new, *fn[f"{DATA}/lt.bin"]))
    errs += pr_problems(read(orig, *fo[f"{DATA}/pr.bin"]), read(new, *fn[f"{DATA}/pr.bin"]))
    import edmovie
    e = edmovie.check(read(orig, *fo[f"{DATA}/ed.pmf"]), read(new, *fn[f"{DATA}/ed.pmf"]))
    errs += [f"ed.pmf: {x}" for x in e]
    print("ed.pmf: same size and header, packs / SCR / audio in place, GOP index matches" if not e else
          f"ed.pmf: {len(e)} problems")
    import opmovie
    e = opmovie.check(read(orig, *fo[f"{DATA}/op.pmf"]), read(new, *fn[f"{DATA}/op.pmf"]))
    errs += [f"op.pmf: {x}" for x in e]
    print("op.pmf: as ed.pmf, and GOPs 2+ byte-identical to the original" if not e else
          f"op.pmf: {len(e)} problems")

    elf_o = eboot.decrypt(read(orig, *fo["/PSP_GAME/SYSDIR/EBOOT.BIN"]))
    elf_n = eboot.decrypt(read(new, *fn["/PSP_GAME/SYSDIR/EBOOT.BIN"]))
    if len(elf_o) != len(elf_n):
        errs.append(f"EBOOT ELF length {len(elf_n)} != {len(elf_o)}")
    allowed = eboot_ranges(elf_o)
    if a.debug_ok:
        allowed += [range(eboot.SEG0 + v, eboot.SEG0 + v + 4) for v, *_ in eboot.DEBUG]
    log = build.writes_log(new)
    writes = romdiff.load_writes(str(log)) if log.exists() else []
    if not log.exists():
        errs.append(f"EBOOT write log {log.name} missing (build.py writes it beside the ISO)")
    for off, old, _new, by in writes:      # a logged write still has to land inside an allowed range
        if not any(r.start <= off and off + len(old) <= r.stop for r in allowed):
            errs.append(f"EBOOT write {by} at {off:#x}+{len(old)} is outside the allowed ranges")
    e, nallowed = romdiff.check(elf_o, elf_n, allowed, writes)
    errs += [f"EBOOT {x}" for x in e]
    print(f"EBOOT: {nallowed} changed bytes, all inside {len(allowed)} allowed ranges, {len(writes)} logged writes "
          f"match their original and new bytes" if not e else f"EBOOT: {len(e)} problems")

    so = sfo.read(read(orig, *fo["/PSP_GAME/PARAM.SFO"]))
    sn = sfo.read(read(new, *fn["/PSP_GAME/PARAM.SFO"]))
    keys = {x["id"][4:] for x in json.loads((ROOT / "script" / "system.json").read_text(encoding="utf8"))["entries"]
            if x["id"].startswith("sfo:")}
    for k in sorted(set(so) | set(sn)):
        if so.get(k, (None,) * 5)[4] != sn.get(k, (None,) * 5)[4] and k not in keys:
            errs.append(f"PARAM.SFO {k} changed")
    print("\n".join(errs) if errs else "romcheck: OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
