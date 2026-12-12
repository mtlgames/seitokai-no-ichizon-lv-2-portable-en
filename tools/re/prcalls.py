"""prcalls.py N: EBOOT call sites that load pr.bin resource N with a constant index (accessors 0x5443C-0x547C0,
a0 = index). python -X utf8 tools/re/prcalls.py 15   (docs/re/graphics.md §Which code loads a pr resource)"""
import sys
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN
e = open("work/re/eboot/text.bin", "rb").read()
want = int(sys.argv[1]) if len(sys.argv) > 1 else 1
md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 + CS_MODE_LITTLE_ENDIAN)
ins = {}
for i in md.disasm(e[:0x12A000], 0):
    ins[i.address] = i
out = {}
for a, i in ins.items():
    if i.mnemonic == "jal":
        t = int(i.op_str, 16)
        if 0x54400 <= t <= 0x547C0:
            # a0 set in the 4 instructions before, or the delay slot
            for b in (a + 4, a - 4, a - 8, a - 12, a - 16):
                j = ins.get(b)
                if j and j.op_str.startswith("$a0,"):
                    if j.mnemonic in ("ori", "addiu") and j.op_str.endswith(f"$zero, {want}") or \
                       j.op_str.endswith(f"$zero, {hex(want)}") or \
                       want == 0 and j.op_str in ("$a0, $zero", "$a0, $zero, $zero"):
                        out.setdefault(t, []).append(hex(a))
                    break
for t, v in sorted(out.items()):
    print(hex(t), v)
