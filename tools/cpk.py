"""CRI CPK archive reader/rebuilder (header, TOC and ETOC are patched in place, file data is re-laid out).
usage: cpk.py list CPK | cpk.py info CPK | cpk.py rebuild CPK OUT NAME=FILE [NAME=FILE ...]   (NAME = file name inside the CPK)
Library: open_cpk(path) -> (info, [Entry]);  rebuild(cpk_path, {name: bytes}) -> bytes
Repo copy of the skill's cpk.py plus ITOC-only rebuild (rebuild_itoc, build_itoc, build_utf); the build imports this one."""
import struct, sys
from collections import namedtuple

Entry = namedtuple('Entry', 'dir name off size csize id')
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 0xA: 4, 0xB: 8}

def utf_mask(n):
    """CRI's @UTF table mask (encrypted tables start 1F 9E F3 F5): XOR keystream m=0x655F, m *= 0x4115 per byte."""
    out = bytearray(n); m = 0x655F
    for i in range(n):
        out[i] = m & 0xFF; m = (m * 0x4115) & 0xFFFFFFFF
    return out

def _xor(a, k): return bytes(x ^ y for x, y in zip(a, k))

class Utf:
    """@UTF table. rows[i][col] = value; pos[i][col] = absolute file offset of the row cell (for in-place patching).
    Masked (encrypted) tables are unmasked for reading; set() writes masked bytes back so the file keeps its form."""
    def __init__(self, b, base=0):
        self.key = None
        if b[base:base + 4] != b'@UTF' and _xor(b[base:base + 4], utf_mask(4)) == b'@UTF':
            n = struct.unpack_from('>I', _xor(b[base:base + 8], utf_mask(8)), 4)[0] + 8
            self.key = utf_mask(n)
            b = bytes(b[:base]) + _xor(b[base:base + n], self.key) + bytes(b[base + n:])
        assert b[base:base + 4] == b'@UTF', b[base:base + 4]
        self.b = b   # unmasked; nested tables in 'data' cells parse from here: Utf(tbl.b, off)
        self.base = base; t = base + 8
        size, rows_off, str_off, data_off, name_off, ncols, rowlen, nrows = struct.unpack_from('>IIIIIHHI', b, base + 4)
        self.t = t; self.rows_off = rows_off; self.rowlen = rowlen
        strs = b[t + str_off:t + data_off]
        self.s = lambda o: strs[o:strs.index(b'\0', o)].decode('utf-8', 'replace')
        p = base + 32; self.cols = []
        for _ in range(ncols):
            flag = b[p]; p += 1
            nm = self.s(struct.unpack_from('>I', b, p)[0]); p += 4
            ty, st = flag & 0xF, flag & 0xF0
            const = None
            if st == 0x30: const, p = self.val(b, p, ty, data_off)
            self.cols.append((nm, ty, st, const))
        self.rows, self.pos = [], []
        for r in range(nrows):
            q = t + rows_off + r * rowlen; row, pos = {}, {}
            for nm, ty, st, const in self.cols:
                if st == 0x30: row[nm] = const
                elif st == 0x50:
                    pos[nm] = q; row[nm], q = self.val(b, q, ty, data_off)
                else: row[nm] = None
            self.rows.append(row); self.pos.append(pos)
        self.types = {nm: ty for nm, ty, st, c in self.cols}

    def val(self, b, p, ty, data_off):
        if ty in (0, 1): return b[p], p + 1
        if ty in (2, 3): return struct.unpack_from('>H', b, p)[0], p + 2
        if ty in (4, 5): return struct.unpack_from('>I', b, p)[0], p + 4
        if ty in (6, 7): return struct.unpack_from('>Q', b, p)[0], p + 8
        if ty == 8: return struct.unpack_from('>f', b, p)[0], p + 4
        if ty == 0xA: return self.s(struct.unpack_from('>I', b, p)[0]), p + 4
        if ty == 0xB:
            o, n = struct.unpack_from('>II', b, p); return ('data', self.t + data_off + o, n), p + 8
        raise ValueError(ty)

    def set(self, buf, i, col, v):
        """Patch row i's cell in bytearray buf (only row-stored numeric columns)."""
        ty = self.types[col]; p = self.pos[i][col]
        raw = v.to_bytes(SIZES[ty], 'big')
        if self.key: raw = _xor(raw, self.key[p - self.base:p - self.base + len(raw)])
        buf[p:p + SIZES[ty]] = raw

def utf_table(b, base=0): return Utf(b, base).rows

def parse(h, f):
    """-> info Utf, toc Utf|None, entries"""
    info = Utf(h, 16); r = info.rows[0]
    toc = None; ents = []
    if r['TocOffset']:
        f.seek(r['TocOffset']); tb = f.read(r['TocSize']); assert tb[:4] == b'TOC '
        toc = Utf(tb, 16)
        content = min(x for x in (r['ContentOffset'], r['TocOffset']) if x)  # FileOffset is relative to the lower of the two
        for t in toc.rows:
            ents.append(Entry(t['DirName'], t['FileName'], content + t['FileOffset'], t['ExtractSize'], t['FileSize'], t.get('ID')))
    elif r.get('ItocOffset'):
        ents = itoc_entries(r, itoc_tables(r, f)[1:])
    return info, toc, ents

def itoc_tables(r, f):
    """ITOC-only CPK (files by ID, no names): -> (itoc Utf, DataL Utf|None, DataH Utf|None). DataL holds files whose
    sizes fit 16 bits, DataH the rest."""
    f.seek(r['ItocOffset']); blk = f.read(r['ItocSize'] + 16); assert blk[:4] == b'ITOC'
    it = Utf(blk, 16); row = it.rows[0]; subs = []
    for k in ('DataL', 'DataH'):
        v = row.get(k); subs.append(Utf(it.b, v[1]) if v and v[0] == 'data' and v[2] else None)
    return (it, *subs)

def itoc_entries(r, subs):
    """Files sit in ID order from ContentOffset, each padded to Align. name = the decimal ID."""
    sizes = {}
    for s in subs:
        for row in (s.rows if s else ()):
            sizes[row['ID']] = (row['FileSize'], row['ExtractSize'])
    ents = []; pos = r['ContentOffset']
    for i in sorted(sizes):
        cs, xs = sizes[i]
        ents.append(Entry('', str(i), pos, xs, cs, i))
        pos += cs + (-cs % r['Align'])
    return ents

def build_utf(name, cols, rows):
    """Serialize an @UTF table the way CRI's packer lays it out (unmasked): 32-byte header, columns (all per-row,
    storage 0x50), rows, string table ('<NULL>', table name, column names), data area; the string table and every
    data blob are padded to 8 bytes. cols = [(name, type)]; row cells are ints, or bytes for type 0xB (data).
    Returns the table bytes, '@UTF' and size field included."""
    strs = bytearray(b'<NULL>\0'); soff = {}
    for s in (name, *(c for c, _ in cols)):
        soff[s] = len(strs); strs += s.encode() + b'\0'
    colb = b''.join(bytes([0x50 | ty]) + struct.pack('>I', soff[c]) for c, ty in cols)
    rowlen = sum(SIZES[ty] for _, ty in cols)
    data = bytearray(); rowb = bytearray()
    for row in rows:
        for c, ty in cols:
            v = row[c]
            if ty == 0xB:
                rowb += struct.pack('>II', len(data), len(v)); data += v + b'\0' * (-len(v) % 8)
            else:
                rowb += v.to_bytes(SIZES[ty], 'big')
    rows_off = 24 + len(colb); str_off = rows_off + len(rowb)
    strs += b'\0' * (-(str_off + len(strs)) % 8)
    data_off = str_off + len(strs); size = data_off + len(data)
    hdr = b'@UTF' + struct.pack('>IIIIIHHI', size, rows_off, str_off, data_off, soff[name], len(cols), rowlen, len(rows))
    return hdr + colb + bytes(rowb) + bytes(strs) + bytes(data)

def build_itoc(sizes):
    """ITOC block (16-byte 'ITOC' header + masked CpkItocInfo table) for {id: (FileSize, ExtractSize)}. Files whose
    sizes both fit 16 bits go in DataL, the rest in DataH. -> (block bytes, FilesL, FilesH)"""
    lo = [i for i in sorted(sizes) if max(sizes[i]) < 0x10000]
    hi = [i for i in sorted(sizes) if max(sizes[i]) >= 0x10000]
    def sub(nm, ids, ty):
        return build_utf(nm, [('ID', 2), ('FileSize', ty), ('ExtractSize', ty)],
                         [{'ID': i, 'FileSize': sizes[i][0], 'ExtractSize': sizes[i][1]} for i in ids]) if ids else b''
    t = build_utf('CpkItocInfo', [('FilesL', 4), ('FilesH', 4), ('DataL', 0xB), ('DataH', 0xB)],
                  [{'FilesL': len(lo), 'FilesH': len(hi), 'DataL': sub('CpkItocL', lo, 2), 'DataH': sub('CpkItocH', hi, 4)}])
    t = _xor(t, utf_mask(len(t)))
    return b'ITOC' + struct.pack('<III', 0, len(t), 0) + t, len(lo), len(hi)

def rebuild_itoc(path, repl):
    """ITOC-only CPK: files re-laid out in ID order from ContentOffset, each padded to Align; the ITOC is regenerated
    (a file crossing 64 KB moves between DataL and DataH) and must still fit below ContentOffset."""
    f = open(path, 'rb'); h = f.read(0x800)
    info, _, ents = parse(h, f)
    r = info.rows[0]; al = r['Align']
    f.seek(0); head = bytearray(f.read(r['ContentOffset']))
    out = bytearray(); sizes = {}
    for e in ents:
        if e.name in repl: data = repl[e.name]
        else: f.seek(e.off); data = f.read(e.csize)
        sizes[e.id] = (len(data), len(data))
        out += data + b'\0' * (-len(data) % al)
    f.close()
    itoc, nl, nh = build_itoc(sizes)
    assert r['ItocOffset'] + len(itoc) <= r['ContentOffset'], 'ITOC outgrew the space before ContentOffset'
    head[r['ItocOffset']:r['ContentOffset']] = itoc + b'\0' * (r['ContentOffset'] - r['ItocOffset'] - len(itoc))
    d_data = sum(s for s, _ in sizes.values()) - sum(e.csize for e in ents)
    info.set(head, 0, 'ItocSize', len(itoc))
    info.set(head, 0, 'ContentSize', len(out))
    for col in ('EnabledPackedSize', 'EnabledDataSize'):
        if col in info.pos[0]: info.set(head, 0, col, r[col] + d_data)
    return bytes(head) + bytes(out)

def open_cpk(path):
    with open(path, 'rb') as f:
        info, toc, ents = parse(f.read(0x800), f)
    return info.rows[0], ents

def rebuild(path, repl):
    """Return the CPK with files named in repl replaced. Files keep their order and 2048-byte alignment; the TOC offsets and
    size fields are rewritten, everything else (ACB/AWB/PMF data, GTOC, ETOC) is copied."""
    f = open(path, 'rb'); h = bytearray(f.read(0x800))
    info, toc, ents = parse(bytes(h), f)
    r = info.rows[0]
    if not r['TocOffset'] and r.get('ItocOffset'):
        f.close(); return rebuild_itoc(path, repl)
    f.seek(r['TocOffset']); tb = bytearray(f.read(r['TocSize']))
    content = min(r['ContentOffset'], r['TocOffset'])
    order = sorted(range(len(ents)), key=lambda i: ents[i].off)
    out = bytearray(); newoff = {}; pos = r['ContentOffset'] - content   # relative to `content`
    newfiles = {}
    for i in order:
        e = ents[i]
        if e.name in repl: data = repl[e.name]
        else: f.seek(e.off); data = f.read(e.csize)
        newfiles[i] = len(data)
        newoff[i] = pos; out += data
        pad = 0 if i == order[-1] else -len(data) % r['Align']; out += b'\0' * pad; pos += len(data) + pad
    for i, e in enumerate(ents):
        toc.set(tb, i, 'FileOffset', newoff[i]); toc.set(tb, i, 'FileSize', newfiles[i]); toc.set(tb, i, 'ExtractSize', newfiles[i])
    # leading region (header, TOC, GTOC, padding) copied, then the new content
    f.seek(0); head = bytearray(f.read(r['ContentOffset']))
    head[r['TocOffset']:r['TocOffset'] + len(tb)] = tb
    # size fields: keep the original's bookkeeping (padding conventions) and add the change
    f.seek(0, 2); d_content = len(out) - (f.tell() - r['ContentOffset'] - (r.get('EtocSize') or 0))
    d_data = sum(newfiles.values()) - sum(e.csize for e in ents)
    if 'ContentSize' in info.pos[0]: info.set(head, 0, 'ContentSize', r['ContentSize'] + d_content)
    for col in ('EnabledPackedSize', 'EnabledDataSize'):
        if col in info.pos[0]: info.set(head, 0, col, r[col] + d_data)
    tail = b''
    if r.get('EtocOffset'):  # ETOC (timestamps) sits after the content; carry it over unchanged
        f.seek(r['EtocOffset']); tail = f.read(r['EtocSize'])
        newetoc = r['ContentOffset'] + len(out)
        if 'EtocOffset' in info.pos[0]: info.set(head, 0, 'EtocOffset', newetoc)
    f.close()
    return bytes(head) + bytes(out) + tail

if __name__ == '__main__':
    cmd, path = sys.argv[1], sys.argv[2]
    info, ents = open_cpk(path)
    if cmd == 'info':
        for k, v in info.items(): print(k, v)
    elif cmd == 'list':
        for e in ents: print(f'{e.off:10d} {e.csize:9d} {e.size:9d} {e.dir}/{e.name}')
    elif cmd == 'rebuild':
        repl = {a.split('=')[0]: open(a.split('=', 1)[1], 'rb').read() for a in sys.argv[4:]}
        open(sys.argv[3], 'wb').write(rebuild(path, repl))
