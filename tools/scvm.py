"""Script bytecode (sc.cpk files) walker: opcode lengths, labels, messages, records.

Layout of one sc file (docs/re/script.md):
  0x00        u32 global message-number base
  0x80        u32 tableRel, msgCount, recRel, recCount
  0x80+tableRel   msgCount x u32 message offsets (relative to 0x8000)
  0x80+recRel     recCount x 32-byte records {u32 label, u32 off, u32 off2, 0 x5}
  0x8000      label table: u32 offsets relative to 0x8000; its first entry is also its size
  0x8000+lab[0]   bytecode to the end of the file

Opcodes are u16 >= 0xFEFF (VM dispatch table at EBOOT 0x113FA8); anything below is a glyph index (2 bytes).
Jumps name a label index, resolved through the label table (EBOOT 0x338), never a raw offset.
Usage: python -X utf8 tools/scvm.py work/cpk/sc   -> walks every file, exit 1 on any problem.
"""
import glob
import os
import struct
import sys

BASE = 0x8000

# Bytes per op including the op word. 'v' marks lengths read from the EBOOT handler (pc += N); 'd' marks
# lengths inferred from the data only (every file walks to its end with all label and message targets hit).
LEN = {
    0xFEFE: 2, 0xFF00: 6, 0xFF01: 2, 0xFF02: 4, 0xFF03: 4, 0xFF04: 8, 0xFF05: 4, 0xFF06: 6, 0xFF07: 2,
    0xFF08: 12, 0xFF09: 4, 0xFF0A: 2, 0xFF0B: 2, 0xFF0C: 6, 0xFF0D: 2, 0xFF0E: 6, 0xFF0F: 4,
    0xFF16: 4, 0xFF17: 14, 0xFF18: 10, 0xFF19: 12, 0xFF1A: 12, 0xFF1B: 8, 0xFF1C: 8, 0xFF1D: 8,
    0xFF1E: 10, 0xFF1F: 10, 0xFF20: 12, 0xFF26: 12, 0xFF27: 2, 0xFF28: 6, 0xFF29: 6, 0xFF2A: 2,
    0xFF2B: 4, 0xFF2C: 2, 0xFF2D: 2, 0xFF2E: 2, 0xFF2F: 2, 0xFF30: 4, 0xFF31: 4, 0xFF32: 6, 0xFF33: 6,
    0xFF34: 2, 0xFF35: 2, 0xFF36: 4, 0xFF37: 6, 0xFF38: 2, 0xFF39: 8, 0xFF3E: 6, 0xFF3F: 2, 0xFF43: 4,
    0xFF47: 2, 0xFF48: 2, 0xFF4A: 6, 0xFF4E: 12, 0xFF4F: 2, 0xFF5E: 6, 0xFF5F: 6, 0xFF66: 4, 0xFF67: 6,
    0xFF68: 6, 0xFF69: 6, 0xFF6A: 4, 0xFF6E: 4, 0xFF6F: 4, 0xFF70: 4, 0xFF71: 4, 0xFF72: 4, 0xFF73: 4,
    0xFF74: 4, 0xFF77: 6, 0xFF78: 6, 0xFF7B: 6, 0xFF7C: 6, 0xFF7D: 6, 0xFF7E: 6,
    0xFF7F: 4, 0xFF88: 4, 0xFF89: 2, 0xFF8A: 2, 0xFF8B: 4, 0xFF8D: 2, 0xFF8E: 4, 0xFF8F: 2, 0xFF90: 4,
    0xFF93: 6, 0xFF94: 6, 0xFF95: 8, 0xFF96: 6, 0xFF97: 26, 0xFFAB: 2, 0xFFAC: 2, 0xFFAD: 6, 0xFFAE: 4,
    0xFFAF: 10, 0xFFB0: 6, 0xFFB1: 4, 0xFFB2: 6, 0xFFB3: 4, 0xFFB4: 6, 0xFFB5: 6, 0xFFB6: 6, 0xFFB7: 2,
    0xFFB8: 8, 0xFFB9: 2, 0xFFBA: 4, 0xFFBB: 4, 0xFFBC: 6, 0xFFBD: 2, 0xFFBE: 4, 0xFFBF: 2, 0xFFC0: 4,
    0xFFC1: 2, 0xFFC2: 10, 0xFFC4: 4, 0xFFC6: 4, 0xFFC7: 4, 0xFFD9: 4, 0xFFDA: 2, 0xFFDB: 4, 0xFFDC: 4,
    0xFFDF: 4, 0xFFE1: 6, 0xFFE5: 6, 0xFFE8: 2, 0xFFE9: 4, 0xFFEA: 6, 0xFFEB: 6, 0xFFEC: 4, 0xFFED: 2,
    0xFFEE: 2, 0xFFEF: 6, 0xFFF0: 6, 0xFFF3: 2, 0xFFF4: 4, 0xFFF5: 4, 0xFFF6: 4, 0xFFF7: 4, 0xFFF8: 4,
    0xFFF9: 4, 0xFFFA: 6, 0xFFFB: 2, 0xFFFC: 2, 0xFFFD: 2, 0xFFFE: 2, 0xFFFF: 2,
}
# Ops followed by a condition expression: value = operand words before it. Expression = clauses
# (x, cmp, val) joined by connector words, ended by FFFF (EBOOT 0xDB44).
EXPR = {0xFFDE: 1, 0xFFDD: 1, 0xFF55: 0}
# Ops whose first operand is a label index (resolved by EBOOT 0x360). Not needed for relocation (the
# label table is rebuilt), listed for the disassembly.
MSG_START, TEXT, LINE, MSG_END = 0xFFF0, 0xFFFF, 0xFFFE, 0xFFFB


class Script:
    def __init__(self, data):
        self.d = data
        self.base_no = struct.unpack_from('<I', data, 0)[0]
        self.tab_rel, self.msg_count, self.rec_rel, self.rec_count = struct.unpack_from('<4I', data, 0x80)
        self.msgs = list(struct.unpack_from('<%dI' % self.msg_count, data, 0x80 + self.tab_rel))
        self.recs = [struct.unpack_from('<8I', data, 0x80 + self.rec_rel + 32 * i) for i in range(self.rec_count)]
        n = struct.unpack_from('<I', data, BASE)[0] // 4
        self.labels = list(struct.unpack_from('<%dI' % n, data, BASE))
        self.code_start = self.labels[0]
        self.end = len(data) - 16 - BASE   # the last 16 bytes are the checksum trailer (tools/datasum.py), not code

    def word(self, pc):
        return struct.unpack_from('<H', self.d, BASE + pc)[0]

    def oplen(self, pc):
        op = self.word(pc)
        if op < 0xFEFF:
            return 2
        if op in EXPR:
            q = pc + 2 + 2 * EXPR[op]
            while True:
                q += 6
                w = self.word(q)
                q += 2
                if w == 0xFFFF:
                    return q - pc
        if op not in LEN:
            raise ValueError('unknown op %04X at %#x' % (op, pc))
        return LEN[op]

    def walk(self):
        """Yield (pc, length) for every instruction from code start to file end."""
        pc = self.code_start
        while pc < self.end:
            n = self.oplen(pc)
            yield pc, n
            pc += n
        if pc != self.end:
            raise ValueError('walk overran the file end: %#x > %#x' % (pc, self.end))

    def messages(self):
        """Yield (index, pc, speaker_word_list, lines) for each message in the message table.
        A message is FFF0 a b FFFF <glyphs> (FFFE <glyphs>)* FFFB."""
        for i, pc in enumerate(self.msgs):
            if self.word(pc) != MSG_START:
                raise ValueError('message %d at %#x does not start with FFF0' % (i, pc))
            yield i, pc


def check(d):
    s = Script(d)
    bounds = set(pc for pc, _ in s.walk())
    problems = []
    for i, t in enumerate(s.labels):
        if t not in bounds:
            problems.append('label %d -> %#x not an instruction' % (i, t))
    for i, t in enumerate(s.msgs):
        if t not in bounds or s.word(t) != MSG_START:
            problems.append('message %d -> %#x not an FFF0' % (i, t))
    for r in s.recs:
        if s.labels[r[0]] != r[1]:
            problems.append('record %r: off != label' % (r[:3],))
        if r[2] not in bounds:
            problems.append('record %r: off2 not an instruction' % (r[:3],))
    return s, problems


def main(argv):
    files = sorted(glob.glob(os.path.join(argv[1], '*.bin')))
    bad = 0
    for f in files:
        s, problems = check(open(f, 'rb').read())
        print('%s labels=%d msgs=%d recs=%d %s' % (os.path.basename(f), len(s.labels), s.msg_count, s.rec_count,
                                                    'ok' if not problems else '%d problems' % len(problems)))
        for p in problems[:5]:
            print('   ', p)
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
