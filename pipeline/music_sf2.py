"""Tiny SoundFont 2 reader: gives raw sample data, loop points, root key and tuning per preset zone."""
import struct, numpy as np
class SF2:
    def __init__(s, path):
        s.mm = np.memmap(path, np.uint8, 'r'); s.ck = {}
        def walk(o, end):
            while o < end-8:
                i, n = bytes(s.mm[o:o+4]).decode('latin1'), struct.unpack('<I', bytes(s.mm[o+4:o+8]))[0]
                if i in ('RIFF', 'LIST'): walk(o+12, o+8+n)
                else: s.ck[i] = (o+8, n)
                o += 8+n+(n & 1)
        walk(0, len(s.mm))
        g = lambda k, f: [struct.unpack_from(f, bytes(s.mm[s.ck[k][0]:s.ck[k][0]+s.ck[k][1]]), j*struct.calcsize(f)) for j in range(s.ck[k][1]//struct.calcsize(f))]
        nm = lambda b: b.split(b'\0')[0].decode('latin1')
        s.phdr = [(nm(r[0]),)+r[1:] for r in g('phdr', '<20sHHHIII')]; s.pbag = g('pbag', '<HH'); s.pgen = g('pgen', '<Hh')
        s.inst = [(nm(r[0]), r[1]) for r in g('inst', '<20sH')]; s.ibag = g('ibag', '<HH'); s.igen = g('igen', '<Hh')
        s.shdr = [(nm(r[0]),)+r[1:] for r in g('shdr', '<20sIIIIIBbHH')]
    def presets(s): return [(p[1], p[2], p[0]) for p in s.phdr[:-1]]
    def _zones(s, bag, gen, a, b, last):
        glob, out = {}, []
        for z in range(a, b):
            d = dict(gen[bag[z][0]:bag[z+1][0]])
            if last not in d: glob = d if z == a else glob; continue
            out.append({**glob, **d})
        return out
    def zones(s, prog, bank=0):
        i = next(i for i, p in enumerate(s.phdr) if p[1] == prog and p[2] == bank); r = []
        for pz in s._zones(s.pbag, s.pgen, s.phdr[i][3], s.phdr[i+1][3], 41):
            k = pz[41]
            for z in s._zones(s.ibag, s.igen, s.inst[k][1], s.inst[k+1][1], 53):
                h = s.shdr[z[53]]; kr = z.get(43, 127 << 8) & 0xffff; vr = z.get(44, 127 << 8) & 0xffff
                r.append(dict(inst=s.inst[k][0], sample=h[0], sid=z[53], start=h[1], end=h[2], ls=h[3], le=h[4], sr=h[5],
                    root=(z.get(58, -1) if z.get(58, -1) >= 0 else h[6])-h[7]/100-z.get(52, 0)/100-z.get(51, 0), key=(kr & 255, kr >> 8), vel=(vr & 255, vr >> 8), pan=z.get(17, 0)/1000, typ=h[9], fc=z.get(8, 13500), atten=z.get(48, 0)))
        return r
    def audio(s, z):
        o = s.ck['smpl'][0]; return np.frombuffer(s.mm[o+2*z['start']:o+2*z['end']].tobytes(), '<i2').astype('f4')/32768
if __name__ == '__main__':
    import sys
    f = SF2(sys.argv[1]); print([(p, n) for p, b, n in f.presets() if b == 0])
    for p in map(int, sys.argv[2].split(',')):
        for z in f.zones(p): print(p, z['inst'], z['sample'], 'root %.2f' % z['root'], z['key'], z['vel'], 'pan', z['pan'], 'len %.2fs' % ((z['end']-z['start'])/z['sr']), 'loop %.2f-%.2f' % ((z['ls']-z['start'])/z['sr'], (z['le']-z['start'])/z['sr']), z['sr'], z['typ'])
