"""extract.py: dump every Japanese string to script/ JSON, keeping any English already there.

    python -X utf8 tools/extract.py            # writes script/sc/NNNN.json (32 files) and script/system.json
    python -X utf8 tools/extract.py --check    # exit 1 if a file on disk differs from a fresh dump (jp side)

Inputs: work/cpk/sc/*.bin (tools/unpack.py), work/re/eboot/EBOOT.ELF (decrypted dump, docs/re/script.md §EBOOT),
work/iso/PSP_GAME/PARAM.SFO. Codec and string finders: tools/sctext.py.

Entry fields: id (stable: file + message index, or record.option, or table.index / file offset), kind (msg, choice,
eboot, utf8, sfo), speaker (tbl/speakers.tsv; "#N" if unnamed), jp, en, status (todo, done, jp-changed), and per
kind: nowait (message ends FFFD: no key wait), max (bytes, utf8/sfo in-place room), after (the message a choice
follows). Entries of an sc file are in bytecode order; a choice sits where its FF5F shows it.

Never clobbers English: an existing file is merged by id (en, status, notes kept; a changed jp marks the entry
jp-changed). Ids that vanish are reported and dropped only with --force.
"""
import argparse
import csv
import glob
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sctext  # noqa: E402

OUT = ROOT / "script"
SC = ROOT / "work" / "cpk" / "sc"
ELF = ROOT / "work" / "re" / "eboot" / "EBOOT.ELF"
SFO = ROOT / "work" / "iso" / "PSP_GAME" / "PARAM.SFO"
KEEP = ("en", "status", "notes")


def speakers():
    with open(ROOT / "tbl" / "speakers.tsv", encoding="utf-8") as f:
        return {int(r["id"]): r["jp"] for r in csv.DictReader(f, delimiter="\t")}


def dump_sc(path, codec, names):
    data = Path(path).read_bytes()
    s, msgs, choices = sctext.sc_strings(data)
    fid = Path(path).stem
    rows = []  # (sort pc, entry)
    for _, i, a, e, msgno, spk, term in msgs:
        ent = {"id": f"{fid}:m{i:05d}", "kind": "msg", "speaker": names.get(spk, f"#{spk}"),
               "jp": codec.decode(sctext.words(data, 0x8000 + a, (e - a) // 2))}
        if msgno != i:
            raise ValueError(f"{fid} message {i}: msgno {msgno}")
        if term == sctext.NOWAIT:
            ent["nowait"] = True
        rows.append((s.msgs[i], ent))
    shown = {}
    for pc, n in s.walk():
        if s.word(pc) == 0xFF5F:
            shown[s.word(pc + 2)] = pc
    msg_pcs = sorted((pc, i) for i, pc in enumerate(s.msgs))
    for _, ri, oi, a, e, lab in choices:
        at = shown[s.recs[ri][0]]
        before = [i for pc, i in msg_pcs if pc < at]
        ent = {"id": f"{fid}:c{ri:03d}.{oi}", "kind": "choice",
               "jp": codec.decode(sctext.words(data, 0x8000 + a, (e - a) // 2))}
        if before:
            ent["after"] = f"{fid}:m{before[-1]:05d}"
        rows.append((at + oi * 1e-3, ent))
    rows.sort(key=lambda r: r[0])
    return {"file": f"sc.cpk/{fid}", "entries": [r[1] for r in rows]}


def dump_system(codec):
    elf = ELF.read_bytes()
    ents = []
    for name, i, p, o, n in sctext.eboot_glyph_strings(elf):
        ents.append({"id": f"eboot:{name}.{i:02d}", "kind": "eboot", "jp": codec.decode(sctext.words(elf, o, n))})
    for o, text, room in sctext.eboot_utf8_strings(elf):
        ents.append({"id": f"eboot:u{o:06X}", "kind": "utf8", "max": room - 1, "jp": text})
    sys.path.insert(0, str(Path(__import__("skill").SKILL) / "scripts"))
    import sfo
    fmt, ln, mx, off, val = sfo.read(SFO.read_bytes())["TITLE"]
    ents.append({"id": "sfo:TITLE", "kind": "sfo", "max": mx - 1, "jp": val})
    return {"file": "EBOOT.BIN + PARAM.SFO", "entries": ents}


def merge(new, old_path, force):
    """Carry en/status/notes over from the file on disk. Returns (doc, problems)."""
    probs = []
    for e in new["entries"]:
        e.setdefault("en", "")
        e.setdefault("status", "todo")
    if not old_path.exists():
        return new, probs
    old = {e["id"]: e for e in json.loads(old_path.read_text(encoding="utf-8"))["entries"]}
    ids = set()
    for e in new["entries"]:
        ids.add(e["id"])
        o = old.get(e["id"])
        if not o:
            continue
        for k in KEEP:
            if k in o:
                e[k] = o[k]
        if o["jp"] != e["jp"] and o.get("en"):
            e["status"] = "jp-changed"
    gone = [i for i, o in old.items() if i not in ids and o.get("en")]
    if gone and not force:
        probs.append(f"{old_path.name}: {len(gone)} translated ids vanish ({gone[:3]}...); rerun with --force")
    return new, probs


def dumps(doc):
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def all_docs():
    codec, names = sctext.Codec(), speakers()
    for p in sorted(glob.glob(str(SC / "*.bin"))):
        yield OUT / "sc" / (Path(p).stem + ".json"), dump_sc(p, codec, names)
    yield OUT / "system.json", dump_system(codec)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="compare the jp side on disk with a fresh dump")
    ap.add_argument("--force", action="store_true", help="drop translated ids that no longer exist")
    a = ap.parse_args()
    if not SC.is_dir() or not ELF.exists():
        sys.exit("need work/cpk/sc (python -X utf8 tools/unpack.py) and work/re/eboot/EBOOT.ELF")
    bad, n = [], 0
    for path, doc in all_docs():
        doc, probs = merge(doc, path, a.force)
        bad += probs
        n += len(doc["entries"])
        if a.check:
            if not path.exists():
                bad.append(f"{path.name}: missing")
                continue
            disk = json.loads(path.read_text(encoding="utf-8"))["entries"]
            if [(e["id"], e["jp"]) for e in disk] != [(e["id"], e["jp"]) for e in doc["entries"]]:
                bad.append(f"{path.name}: jp differs from a fresh dump")
            continue
        if probs:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        text = dumps(doc)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8", newline="\n")
    for b in bad:
        print(b)
    print(f"{n} entries{' checked' if a.check else ''}; {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
