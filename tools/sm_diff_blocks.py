# Locate where the two differing blocks actually are, and what the
# translation's differing words in the equipment BG1 point to.
import sys, struct

def lorom(a): return ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)
def load(p):
    b = open(p, 'rb').read()
    if len(b) % 1024 == 512 and len(b) > 512: b = b[512:]
    return b
def r16(d, a): o = lorom(a); return d[o] | d[o+1] << 8

orig = load(sys.argv[1]); trans = load(sys.argv[2])

def diff_runs(name, a, n):
    bo, bt = orig[lorom(a):lorom(a)+n], trans[lorom(a):lorom(a)+n]
    runs, start = [], None
    for i in range(min(len(bo), len(bt))):
        if bo[i] != bt[i]:
            if start is None: start = i
        elif start is not None:
            runs.append((start, i)); start = None
    if start is not None: runs.append((start, len(bo)))
    print("%s: %d diff runs" % (name, len(runs)))
    for s, e in runs[:12]:
        print("  off %06X-%06X (%d bytes)" % (a+s, a+e-1, e-s))

diff_runs("bg tiles $B6:8000", 0xB68000, 0x4000)
diff_runs("equip BG1 $B6:E800", 0xB6E800, 0x0800)

# equipment page name words: compare the word and its source pointer
print()
print("equipment beam/suit name words ($82:C068..) and their src ($82:C088..):")
for i in range(6):
    no = r16(orig, 0x82C068 + i*2); nt = r16(trans, 0x82C068 + i*2)
    so = r16(orig, 0x82C088 + i*2); st = r16(trans, 0x82C088 + i*2)
    print("  [%d] name %04X/%04X  src %04X/%04X" % (i, no, nt, so, st))

# where do the differing equip BG1 words land, and what tile do they use?
print()
print("differing words in equip BG1 ($B6:E800):")
for i in range(1024):
    wo, wt = r16(orig, 0xB6E800 + i*2), r16(trans, 0xB6E800 + i*2)
    if wo != wt:
        print("  word %03X  %04X -> %04X" % (i, wo, wt))
