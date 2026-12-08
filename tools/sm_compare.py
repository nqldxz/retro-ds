# Compare the ROM blocks and pointer tables smmap.c / sm_map.py depend on,
# between the original Super Metroid dump and a Chinese translation ROM.
# Read-only diagnostic, mirrors the LoROM mapping in sm_map.py.
import sys, struct

def lorom(a):
    return ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)

def load(path):
    b = open(path, 'rb').read()
    # strip a 512-byte copier header the way emu_rom_read_all does
    if len(b) % 1024 == 512 and len(b) > 512:
        b = b[512:]
    return b

def r8(d, a):
    o = lorom(a)
    return d[o] if o < len(d) else 0

def r16(d, a):
    return r8(d, a) | r8(d, a + 1) << 8

def r24(d, a):
    return r16(d, a) | r8(d, a + 2) << 16

# fixed ROM blocks the second screen reads directly
BLOCKS = [
    ("bg tiles  $B6:8000", 0xB68000, 0x4000),
    ("palette   $B6:F000", 0xB6F000, 0x0200),
    ("sp tiles  $B6:C000", 0xB6C000, 0x2000),
    ("bg2 frame $B6:E000", 0xB6E000, 0x0800),
    ("equip BG1 $B6:E800", 0xB6E800, 0x0800),
]

# pointer tables in bank $82: each entry points to data the renderer reads
PTR_TABLES = [
    ("area map pointers  $82:964A", 0x82964A, 6, 3),   # 24-bit, 6 areas
    ("map reveal mask    $82:9717", 0x829717, 6, 2),   # 16-bit, 6 areas
    ("spritemap table    $82:C569", 0x82C569, 0x64, 2),
    ("boss icons          $82:C7CB", 0x82C7CB, 6, 2),
    ("missile icons       $82:C7DB", 0x82C7DB, 6, 2),
    ("energy icons        $82:C7EB", 0x82C7EB, 6, 2),
    ("map station icons   $82:C7FB", 0x82C7FB, 6, 2),
    ("save icons          $82:C80B", 0x82C80B, 6, 2),
    ("elevator dests      $82:C74D", 0x82C74D, 6, 2),
    ("equip beam masks    $82:C04C", 0x82C04C, 6, 2),
    ("equip beam names    $82:C06C", 0x82C06C, 6, 2),
    ("equip beam src      $82:C08C", 0x82C08C, 6, 2),
]

def block_bytes(d, a, n):
    o = lorom(a)
    return d[o:o+n] if o < len(d) else b''

def main():
    orig = load(sys.argv[1])
    trans = load(sys.argv[2])
    print("orig size %d, trans size %d (after header strip)" % (len(orig), len(trans)))
    print()

    print("== fixed ROM blocks ==")
    for name, a, n in BLOCKS:
        bo, bt = block_bytes(orig, a, n), block_bytes(trans, a, n)
        same = bo == bt
        diff = sum(1 for x, y in zip(bo, bt) if x != y)
        print("%-22s %s  (%d/%d bytes differ)" % (name, "SAME" if same else "DIFF", diff, min(len(bo), len(bt))))

    print()
    print("== pointer tables (values orig -> trans) ==")
    for name, a, count, width in PTR_TABLES:
        rows = []
        for i in range(count):
            ao = a + i * width
            vo = r24(orig, ao) if width == 3 else r16(orig, ao)
            vt = r24(trans, ao) if width == 3 else r16(trans, ao)
            rows.append((vo, vt))
        same = all(v == w for v, w in rows)
        print("%-22s %s" % (name, "SAME" if same else "DIFF"))
        if not same:
            for i, (vo, vt) in enumerate(rows):
                if vo != vt:
                    print("    [%d] %06X -> %06X" % (i, vo, vt))

    # follow the area map pointers: compare the 2048 tilemap words each area points to
    print()
    print("== area map tilemaps (followed pointers) ==")
    for area in range(6):
        po = r24(orig, 0x82964A + area * 3)
        pt = r24(trans, 0x82964A + area * 3)
        wo = [r16(orig, po + i * 2) for i in range(2048)]
        wt = [r16(trans, pt + i * 2) for i in range(2048)]
        same = wo == wt
        diff = sum(1 for x, y in zip(wo, wt) if x != y)
        print("area %d  ptr %06X/%06X  tilemap %s (%d words differ)" % (area, po, pt, "SAME" if same else "DIFF", diff))

    # header title / checksum
    print()
    for label, d in (("orig", orig), ("trans", trans)):
        h = d[0x7FC0:0x7FC0+21]
        title = h.decode('latin1').rstrip()
        chk = struct.unpack('<H', d[0x7FDE:0x7FE0])[0]
        comp = struct.unpack('<H', d[0x7FDC:0x7FDE])[0]
        print("%s header title=%r checksum=%04X complement=%04X sum=%04X" % (label, title, chk, comp, chk + comp))

if __name__ == '__main__':
    main()
