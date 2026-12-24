#!/usr/bin/env python3
"""Print Minecraft server commands that check a Brainblox world from inside the game.

    python3 tools/server_checks.py model.gguf "Brainblox Lite" > checks.txt

The commands force-load a few areas of the world, then ask the server, for random bytes of the model, whether the
block at that byte's place is the right one (`execute if block ...`, which logs "Test passed" or "Test failed"),
and read one chunk sign back. The build feeds them to a real server and counts the answers."""
import json, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import BYTE_BLOCK, height

W, H, GAP = 320, 288, 6
CHUNK = W * H


def main():
    model, world = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    meta = json.load(open(os.path.join(world, 'brainblox.json')))
    data = np.fromfile(model, np.uint8); cols = meta['cols']
    rnd = random.Random(11)
    areas = [rnd.randrange(meta['chunks']) for _ in range(6)] + [0]
    checks = []
    for i in areas:
        ox, oz = GAP + (i % cols) * (W + GAP), GAP + (i // cols) * (H + GAP)
        bx, bz = ox + rnd.randrange(W - 200), oz + rnd.randrange(H - 200)
        print(f'forceload add {bx} {bz} {bx + 199} {bz + 199}')
        for _ in range(n // len(areas)):
            x, z = bx + rnd.randrange(200), bz + rnd.randrange(200)
            k = i * CHUNK + (z - oz) * W + (x - ox)
            if k >= len(data):
                continue
            b = int(data[k])
            top = 63 + height(b)
            checks.append(f'execute if block {x} {top} {z} {BYTE_BLOCK[b]}')
            checks.append(f'execute if block {x} {top + 1} {z} minecraft:air')
    print('#wait')
    print('\n'.join(checks))
    sx, sz = GAP + 1, GAP - 3
    print(f'data get block {sx} 64 {sz} front_text')


if __name__ == '__main__':
    main()
