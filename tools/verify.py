#!/usr/bin/env python3
"""Check a Brainblox world against the model file it was built from.

    python3 tools/verify.py SmolLM2-135M-Instruct-Q4_K_M.gguf "Brainblox Lite" [--samples 2000] [--png chunk1.png]

It reads the world's region files back with nbtlib (an independent NBT reader, `pip install nbtlib numpy`),
then, for random bytes of the model, checks that the column at that byte's place has the right block and the
right height. With --png it also draws chunk 1 from above, as the world stores it, so you can compare it with
the same chunk in Brainblox."""
import argparse, io, json, math, os, random, struct, sys, zlib
import numpy as np
import nbtlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import BYTE_BLOCK, height, game_rgb

W, H, GAP = 320, 288, 6
CHUNK = W * H


class World:
    def __init__(self, path):
        self.path, self.regions, self.chunks = path, {}, {}

    def chunk(self, cx, cz):
        if (cx, cz) in self.chunks:
            return self.chunks[(cx, cz)]
        rx, rz = cx >> 5, cz >> 5
        if (rx, rz) not in self.regions:
            p = os.path.join(self.path, 'region', f'r.{rx}.{rz}.mca')
            self.regions[(rx, rz)] = open(p, 'rb').read() if os.path.exists(p) else None
        reg = self.regions[(rx, rz)]
        out = None
        if reg:
            loc = struct.unpack_from('>I', reg, 4 * ((cz & 31) * 32 + (cx & 31)))[0]
            if loc:
                off = (loc >> 8) * 4096
                n, kind = struct.unpack_from('>IB', reg, off)
                assert kind == 2, 'expected zlib chunks'
                root = nbtlib.File.parse(io.BytesIO(zlib.decompress(reg[off + 5:off + 4 + n])))
                out = {int(s['Y']): s for s in root['sections']}, root
        if len(self.chunks) > 4096:
            self.chunks.clear()
        self.chunks[(cx, cz)] = out
        return out

    def block(self, x, y, z):
        c = self.chunk(x >> 4, z >> 4)
        if not c or (y >> 4) not in c[0]:
            return 'minecraft:air'
        st = c[0][y >> 4]['block_states']
        pal = [str(p['Name']) for p in st['palette']]
        if 'data' not in st:                      # one block fills the whole section
            return pal[0]
        bits = max(4, (len(pal) - 1).bit_length()); per = 64 // bits
        i = ((y & 15) * 16 + (z & 15)) * 16 + (x & 15)
        word = int(st['data'][i // per]) & (2 ** 64 - 1)
        return pal[(word >> ((i % per) * bits)) & ((1 << bits) - 1)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('world')
    ap.add_argument('--samples', type=int, default=2000); ap.add_argument('--png')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(a.world, 'brainblox.json')))
    data = np.fromfile(a.model, np.uint8)
    w, cols = World(a.world), meta['cols']
    org = lambda i: (GAP + (i % cols) * (W + GAP), GAP + (i // cols) * (H + GAP))
    rnd, bad = random.Random(7), 0
    for _ in range(a.samples):
        i = rnd.randrange(meta['chunks']); k = rnd.randrange(min(CHUNK, len(data) - i * CHUNK)); b = int(data[i * CHUNK + k])
        ox, oz = org(i); x, z = ox + k % W, oz + k // W
        want = [BYTE_BLOCK[b] if y < height(b) else 'minecraft:air' for y in range(4)]
        got = [w.block(x, 64 + y, z) for y in range(4)]
        if got != want or w.block(x, 63, z) != 'minecraft:stone':
            bad += 1
            if bad <= 5: print(f'mismatch at chunk {i + 1}, byte {i * CHUNK + k}: {got} != {want}')
    print(f'{a.samples} random bytes checked, {bad} wrong')
    if a.png:
        from PIL import Image
        ox, oz = org(0); img = np.zeros((H, W, 3), np.uint8)
        name_rgb = {n: game_rgb(b) for b, n in reversed(list(enumerate(BYTE_BLOCK)))}
        for z in range(H):
            for x in range(W):
                img[z, x] = name_rgb.get(w.block(ox + x, 64, oz + z), (0, 0, 0))
        Image.fromarray(img).save(a.png); print('chunk 1 drawn to', a.png)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
