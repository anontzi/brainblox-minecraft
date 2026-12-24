#!/usr/bin/env python3
"""Turn an AI model file into a Minecraft Java world: one column of blocks for every byte.

    python3 tools/gguf2world.py SmolLM2-135M-Instruct-Q4_K_M.gguf --out "Brainblox Lite"

The layout is the one Brainblox uses (github.com/anontzi/brainblox, game.js): the file is cut into chunks of
320 x 288 bytes, laid out in a square grid with 6-block paths between them. A byte's colour picks its block
(tools/palette.py) and the byte decides how tall its column is (1 to 3 blocks). The same file always gives
the same world, block for block, so anyone can rebuild it and compare.

Needs Python 3.9+ and numpy. Writes a world for Minecraft Java 1.21.4 (newer versions upgrade it on open)."""
import argparse, gzip, hashlib, json, math, os, shutil, struct, sys, time, zlib
from multiprocessing import Pool
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nbt import Byte, Int, Long, Double, List, LongArray, dumps
from palette import BYTE_BLOCK, height

W, H, GAP = 320, 288, 6          # one Brainblox chunk, and the path between chunks
CHUNK = W * H
DATA_VERSION, VERSION_NAME = 4189, '1.21.4'
GROUND_Y = 63                    # top of the stone floor; byte columns start at y = 64
SECTION_Y = 4                    # y 64..79, the only section with bytes in it
SIGN = 'minecraft:oak_sign'

# ---------- the world as two flat maps: byte value and column height (0 = path) ----------
G = {}


def build_maps(data, chunks, cols):
    rows = math.ceil(chunks / cols)
    X = cols * (W + GAP) + GAP; Z = rows * (H + GAP) + GAP
    X16, Z16 = -(-X // 16) * 16, -(-Z // 16) * 16
    val = np.zeros((Z16, X16), np.uint8); hgt = np.zeros((Z16, X16), np.uint8)
    hl = np.array([height(b) for b in range(256)], np.uint8)
    for i in range(chunks):
        ox, oz = origin(i, cols)
        seg = data[i * CHUNK:(i + 1) * CHUNK]; n = len(seg)
        v = np.zeros(CHUNK, np.uint8); v[:n] = seg
        h = np.zeros(CHUNK, np.uint8); h[:n] = hl[v[:n]]
        val[oz:oz + H, ox:ox + W] = v.reshape(H, W); hgt[oz:oz + H, ox:ox + W] = h.reshape(H, W)
    return val, hgt, X, Z


def origin(i, cols):
    return GAP + (i % cols) * (W + GAP), GAP + (i // cols) * (H + GAP)


# ---------- blocks ----------
def block_list():
    names = ['minecraft:air', 'minecraft:stone'] + sorted(set(BYTE_BLOCK) - {'minecraft:stone'})
    states = [{'Name': n} for n in names]
    sign_id = {}
    for r in (0, 8):
        sign_id[r] = len(states); states.append({'Name': SIGN, 'Properties': {'rotation': str(r)}})
    byte_id = np.array([names.index(b) for b in BYTE_BLOCK], np.uint16)
    return states, byte_id, sign_id


def pack(ids):
    """4096 palette indexes -> the long array Minecraft stores (values never span two longs)."""
    n = int(ids.max()) + 1
    bits = max(4, (n - 1).bit_length())
    per = 64 // bits; count = -(-4096 // per)
    v = np.zeros(count * per, np.uint64); v[:4096] = ids
    v = v.reshape(count, per) << (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    longs = np.bitwise_or.reduce(v, axis=1)
    return LongArray(longs.astype('>u8').tobytes(), count)


def text(s):
    return json.dumps(s)


def sign_entity(x, y, z, lines):
    lines = (list(lines) + [''] * 4)[:4]
    side = lambda ls: {'messages': List(8, [text(t) for t in ls]), 'color': 'black', 'has_glowing_text': Byte(0)}
    return {'id': 'minecraft:sign', 'x': Int(x), 'y': Int(y), 'z': Int(z), 'keepPacked': Byte(0), 'is_waxed': Byte(1),
            'front_text': side(lines), 'back_text': side([''] * 4)}


def chunk_nbt(cx, cz):
    val, hgt, states, byte_id, signs = G['val'], G['hgt'], G['states'], G['byte_id'], G['signs']
    x0, z0 = cx * 16, cz * 16
    v = val[z0:z0 + 16, x0:x0 + 16]; h = hgt[z0:z0 + 16, x0:x0 + 16]
    ids = byte_id[v]
    sec = np.zeros((16, 16, 16), np.uint16)          # y, z, x
    for y in range(3):
        sec[y] = np.where(h > y, ids, 0)
    ents = []
    for (sx, sz), (rot, lines) in signs.items():
        if x0 <= sx < x0 + 16 and z0 <= sz < z0 + 16:
            sec[0, sz - z0, sx - x0] = G['sign_id'][rot]
            ents.append(sign_entity(sx, GROUND_Y + 1, sz, lines))
    used, local = np.unique(sec, return_inverse=True)
    top = {'palette': List(10, [states[i] for i in used])}
    if len(used) > 1:
        top['data'] = pack(local.reshape(-1))
    biomes = {'palette': List(8, ['minecraft:plains'])}
    sections = List(10, [{'Y': Byte(y), 'block_states': {'palette': List(10, [{'Name': 'minecraft:stone'}])}, 'biomes': biomes}
                         for y in range(-4, SECTION_Y)])
    sections.append({'Y': Byte(SECTION_Y), 'block_states': top, 'biomes': biomes})
    return {'DataVersion': Int(DATA_VERSION), 'xPos': Int(cx), 'zPos': Int(cz), 'yPos': Int(-4),
            'Status': 'minecraft:full', 'LastUpdate': Long(0), 'InhabitedTime': Long(0), 'isLightOn': Byte(0),
            'sections': sections, 'block_entities': List(10, ents),
            'structures': {'References': {}, 'starts': {}}, 'block_ticks': List(10), 'fluid_ticks': List(10)}


def write_region(args):
    rx, rz, out = args
    ncx, ncz = G['val'].shape[1] // 16, G['val'].shape[0] // 16
    header, stamps, body, sector = bytearray(4096), bytearray(4096), [], 2
    for lz in range(32):
        for lx in range(32):
            cx, cz = rx * 32 + lx, rz * 32 + lz
            if cx >= ncx or cz >= ncz:
                continue
            raw = zlib.compress(dumps(chunk_nbt(cx, cz)), 6)
            blob = struct.pack('>IB', len(raw) + 1, 2) + raw
            blob += b'\0' * (-len(blob) % 4096)
            n = len(blob) // 4096
            struct.pack_into('>I', header, 4 * (lz * 32 + lx), (sector << 8) | n)
            body.append(blob); sector += n
    if not body:
        return 0
    with open(os.path.join(out, 'region', f'r.{rx}.{rz}.mca'), 'wb') as f:
        f.write(header); f.write(stamps); f.writelines(body)
    return sector


# ---------- level.dat ----------
def level_dat(name, spawn):
    noise = lambda kind, src: {'type': f'minecraft:{kind}', 'generator': {'type': 'minecraft:noise', 'settings': f'minecraft:{kind.split("_")[-1]}', 'biome_source': src}}
    rules = {'doDaylightCycle': 'false', 'doWeatherCycle': 'false', 'doMobSpawning': 'false', 'doFireTick': 'false',
             'mobGriefing': 'false', 'doTraderSpawning': 'false', 'doPatrolSpawning': 'false', 'doInsomnia': 'false',
             'spawnRadius': '0', 'announceAdvancements': 'false'}
    data = {
        'DataVersion': Int(DATA_VERSION),
        'version': Int(19133),          # the Anvil storage version
        'Version': {'Id': Int(DATA_VERSION), 'Name': VERSION_NAME, 'Series': 'main', 'Snapshot': Byte(0)},
        'LevelName': name, 'GameType': Int(1), 'Difficulty': Byte(0), 'hardcore': Byte(0), 'allowCommands': Byte(1),
        'initialized': Byte(1), 'SpawnX': Int(spawn[0]), 'SpawnY': Int(spawn[1]), 'SpawnZ': Int(spawn[2]),
        'DayTime': Long(6000), 'Time': Long(6000), 'LastPlayed': Long(int(time.time() * 1000)), 'raining': Byte(0), 'thundering': Byte(0),
        'clearWeatherTime': Int(1_000_000), 'GameRules': rules,
        'DragonFight': {'NeedsStateScanning': Byte(1), 'DragonKilled': Byte(0), 'PreviouslyKilled': Byte(0)},
        'DataPacks': {'Enabled': List(8, ['vanilla']), 'Disabled': List(8)},
        'WorldGenSettings': {'seed': Long(0), 'generate_features': Byte(0), 'bonus_chest': Byte(0), 'dimensions': {
            # outside the model the world is empty: a flat world with no layers
            'minecraft:overworld': {'type': 'minecraft:overworld', 'generator': {'type': 'minecraft:flat', 'settings': {
                'biome': 'minecraft:the_void', 'layers': List(10), 'lakes': Byte(0), 'features': Byte(0), 'structure_overrides': List(8)}}},
            'minecraft:the_nether': noise('the_nether', {'type': 'minecraft:multi_noise', 'preset': 'minecraft:nether'}),
            'minecraft:the_end': noise('the_end', {'type': 'minecraft:the_end'})}},
    }
    return gzip.compress(dumps({'Data': data}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--out', default='Brainblox Lite'); ap.add_argument('--name', default='Brainblox Lite')
    ap.add_argument('--label', default='SmolLM2-135M', help='model name written on the signs')
    ap.add_argument('--piece', type=int, default=4096, help='bytes per on-chain piece, for the signs')
    ap.add_argument('--sha256', help='refuse to build unless the model has this sha256')
    ap.add_argument('--chunks', type=int, help='only the first N chunks (for a quick test)')
    ap.add_argument('--jobs', type=int, default=os.cpu_count())
    a = ap.parse_args()

    data = np.fromfile(a.model, np.uint8)
    sha = hashlib.sha256(data.tobytes()).hexdigest()
    print(f'{a.model}: {len(data):,} bytes, sha256 {sha}')
    if a.sha256 and sha != a.sha256.lower():
        sys.exit(f'This is not the expected file (wanted sha256 {a.sha256}).')
    total = math.ceil(len(data) / CHUNK)
    chunks = min(total, a.chunks or total); cols = math.ceil(math.sqrt(total))
    val, hgt, X, Z = build_maps(data, chunks, cols)
    states, byte_id, sign_id = block_list()

    # one sign on the path in front of every chunk, facing the way you walk in from spawn
    signs = {}
    for i in range(chunks):
        ox, oz = origin(i, cols)
        p0, p1 = (i * CHUNK) // a.piece, (min(len(data), (i + 1) * CHUNK) - 1) // a.piece
        signs[(ox + 1, oz - 3)] = (8, [f'Chunk {i + 1:,}', f'of {total:,}', 'pieces', f'{p0 + 1:,}-{p1 + 1:,}'])
    ox, oz = origin(0, cols)
    mb = f'{len(data) / 1e6:.1f} MB'
    for k, lines in enumerate([['BRAINBLOX', 'one block', '= one byte'], ['of a real AI:', a.label, mb],
                               ['Type /ask', 'to talk to', 'the AI'], ['brainblox', '.world']]):
        signs[(ox + 4 + k, oz - 3)] = (8, lines)
    spawn = (ox + 6, GROUND_Y + 1, oz - 5)
    G.update(val=val, hgt=hgt, states=states, byte_id=byte_id, sign_id=sign_id, signs=signs)

    if os.path.exists(a.out):
        shutil.rmtree(a.out)
    os.makedirs(os.path.join(a.out, 'region'))
    jobs = [(rx, rz, a.out) for rz in range(-(-val.shape[0] // 512)) for rx in range(-(-val.shape[1] // 512))]
    t = time.time()
    with Pool(a.jobs) as pool:
        for k, _ in enumerate(pool.imap_unordered(write_region, jobs), 1):
            print(f'\rregions {k}/{len(jobs)}', end='', flush=True)
    print(f'  ({time.time() - t:.0f}s)')
    with open(os.path.join(a.out, 'level.dat'), 'wb') as f:
        f.write(level_dat(a.name, spawn))
    icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'world-template', 'icon.png')
    if os.path.exists(icon):
        shutil.copy(icon, os.path.join(a.out, 'icon.png'))
    with open(os.path.join(a.out, 'brainblox.json'), 'w') as f:
        json.dump({'model': a.label, 'size': int(len(data)), 'sha256': sha, 'chunks': chunks, 'cols': cols, 'chunkSize': [W, H],
                   'gap': GAP, 'pieceSize': a.piece, 'spawn': spawn, 'blocks': X * Z, 'source': 'github.com/anontzi/brainblox-minecraft'}, f, indent=1)
    print(f'World written to "{a.out}" ({X:,} x {Z:,} blocks, {chunks:,} chunks). Spawn at {spawn}.')


if __name__ == '__main__':
    main()
