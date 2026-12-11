"""Save editor (tools/debug/save.py): checksum function and fix-up, checked against values the game wrote."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'debug'))
save = pytest.importorskip('save', reason='needs the skill (psp.py) on this machine')


def test_csum_matches_game():
    empty = b'\xff' * 4 + bytes(0xFFE - 4)          # an empty slot as the game writes it
    assert save.csum(empty) == 0x9515
    assert save.csum(b'') == 0x5555 << 4 & 0xFFFF | 0x5555 >> 12


def test_fix_save_roundtrip():
    buf = bytearray(save.SAVE_SIZE)
    for i in range(save.SLOTS):
        o = save.SLOT_AT + i * save.SLOT_SIZE
        buf[o:o + 4] = b'\xff' * 4
    save.fix_save(buf)
    assert save.bad_sums(buf, None) == []
    assert struct.unpack_from('<H', buf, save.SLOT_AT + 0xFFE)[0] == 0x9515
    buf[save.SLOT_AT + 0x10] ^= 1
    assert save.bad_sums(buf, None) == ['slot 1', 'dir 1 slot sum']


def test_layout_parses():
    f = save.layout()
    assert {'msg', 'file', 'playtime'} <= set(f)
    assert f['file']['off'] == 0x112 and f['file']['type'] == 'u16'
