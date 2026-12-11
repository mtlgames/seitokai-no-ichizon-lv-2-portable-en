"""The 16-byte checksum trailer the game checks on every sc.cpk and union.cpk file (not on HCA audio).

EBOOT 0x2E620 (called from the CriFs load path at 0x54B3C): two 64-bit lanes, both seeded with the u64 at EBOOT
0x1280D0 (0x1111111111111111), add the file's u64 words: lane A the even ones (offsets 0, 16, 32...), lane B the
odd ones (8, 24...), over everything but the last 16 bytes. The trailer is lane A, lane B (little-endian). A file
that fails the check is not used (verified: flipping the sc trailers hangs New Game on a black screen).

    python -X utf8 tools/datasum.py check FILE..   -> exit 1 if any file's trailer is wrong
"""
import struct
import sys

SEED = 0x1111111111111111
MASK = (1 << 64) - 1


def checksum(body):
    """Trailer for BODY (the file without its last 16 bytes); len(body) must be a multiple of 16."""
    if len(body) % 16:
        raise ValueError('body length %d is not a multiple of 16' % len(body))
    a = b = SEED
    for x, y in struct.iter_unpack('<QQ', body):
        a = (a + x) & MASK
        b = (b + y) & MASK
    return struct.pack('<QQ', a, b)


def ok(data):
    return len(data) % 16 == 0 and checksum(data[:-16]) == data[-16:]


def seal(data):
    """Return DATA with its last 16 bytes replaced by the correct trailer."""
    return data[:-16] + checksum(data[:-16])


if __name__ == '__main__':
    bad = 0
    for p in sys.argv[2:]:
        good = ok(open(p, 'rb').read())
        bad += not good
        if not good:
            print('bad trailer:', p)
    sys.exit(1 if bad else 0)
