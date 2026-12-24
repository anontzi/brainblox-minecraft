"""Byte -> colour -> Minecraft block.

The colours are the ones Brainblox uses (game.js): the first hex digit of a byte picks the hue, the second the
lightness, and zero bytes are plain grey. Each colour is matched to the nearest solid block below (in CIELAB),
so the same byte is always the same block."""
import colorsys

def game_rgb(b):
    if b == 0:
        return (0x77, 0x77, 0x7F)
    r, g, bl = colorsys.hls_to_rgb((b >> 4) / 16, 0.32 + (b & 15) * 0.032, 0.65)
    return (round(r * 255), round(g * 255), round(bl * 255))

# Average colours (approximate) of solid, full blocks that never change by themselves: no light sources,
# and copper is waxed so it does not age.
BLOCKS = {
    'white_concrete': (207, 213, 214), 'orange_concrete': (224, 97, 0), 'magenta_concrete': (169, 48, 159),
    'light_blue_concrete': (35, 137, 198), 'yellow_concrete': (240, 175, 21), 'lime_concrete': (94, 168, 24),
    'pink_concrete': (213, 101, 142), 'gray_concrete': (54, 57, 61), 'light_gray_concrete': (125, 125, 115),
    'cyan_concrete': (21, 119, 136), 'purple_concrete': (100, 31, 156), 'blue_concrete': (44, 46, 143),
    'brown_concrete': (96, 59, 31), 'green_concrete': (73, 91, 36), 'red_concrete': (142, 32, 32), 'black_concrete': (8, 10, 15),
    'white_wool': (233, 236, 236), 'orange_wool': (240, 118, 19), 'magenta_wool': (189, 68, 179),
    'light_blue_wool': (58, 175, 217), 'yellow_wool': (248, 197, 39), 'lime_wool': (112, 185, 25),
    'pink_wool': (237, 141, 172), 'gray_wool': (62, 68, 71), 'light_gray_wool': (142, 142, 134),
    'cyan_wool': (21, 137, 145), 'purple_wool': (121, 42, 172), 'blue_wool': (53, 57, 157),
    'brown_wool': (114, 71, 40), 'green_wool': (84, 109, 27), 'red_wool': (160, 39, 34), 'black_wool': (20, 21, 25),
    'terracotta': (152, 94, 67), 'white_terracotta': (209, 178, 161), 'orange_terracotta': (161, 83, 37),
    'magenta_terracotta': (149, 88, 108), 'light_blue_terracotta': (113, 108, 137), 'yellow_terracotta': (186, 133, 35),
    'lime_terracotta': (103, 117, 52), 'pink_terracotta': (161, 78, 78), 'gray_terracotta': (57, 42, 35),
    'light_gray_terracotta': (135, 106, 97), 'cyan_terracotta': (86, 91, 91), 'purple_terracotta': (118, 70, 86),
    'blue_terracotta': (74, 59, 91), 'brown_terracotta': (77, 51, 35), 'green_terracotta': (76, 83, 42),
    'red_terracotta': (143, 61, 46), 'black_terracotta': (37, 22, 16),
    'stone': (125, 125, 125), 'emerald_block': (42, 203, 87), 'diamond_block': (98, 237, 228), 'lapis_block': (30, 67, 140),
    'gold_block': (246, 208, 61), 'prismarine': (99, 156, 151), 'dark_prismarine': (51, 91, 75), 'purpur_block': (169, 125, 169),
    'amethyst_block': (133, 97, 191), 'moss_block': (89, 109, 45), 'honeycomb_block': (229, 148, 29), 'redstone_block': (175, 24, 5),
    'waxed_copper_block': (192, 107, 79), 'waxed_exposed_copper': (161, 125, 103), 'waxed_weathered_copper': (108, 153, 110),
    'waxed_oxidized_copper': (82, 162, 132), 'quartz_block': (235, 229, 222), 'cherry_planks': (226, 178, 172),
    'warped_planks': (43, 104, 99), 'crimson_planks': (101, 48, 70), 'mangrove_planks': (117, 54, 48),
    'bamboo_planks': (194, 173, 80), 'acacia_planks': (168, 90, 50), 'birch_planks': (192, 175, 121),
    'spruce_planks': (114, 84, 48), 'dark_oak_planks': (66, 43, 20), 'oak_planks': (162, 130, 78),
    'nether_bricks': (44, 21, 26), 'red_nether_bricks': (69, 7, 9), 'blue_ice': (116, 167, 253), 'packed_ice': (141, 180, 250),
    'mud_bricks': (137, 103, 79), 'deepslate': (80, 80, 82), 'tuff': (108, 109, 102), 'calcite': (223, 224, 220),
}

def _lab(c):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = map(lin, c)
    x, y, z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return (116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z)))

_LAB = {name: _lab(c) for name, c in BLOCKS.items()}

def nearest(c):
    l = _lab(c)
    return min(_LAB, key=lambda n: sum((a - b) ** 2 for a, b in zip(l, _LAB[n])))

# BYTE_BLOCK[b] is the block for byte b; byte 0 is stone, like the game's grey.
BYTE_BLOCK = ['minecraft:' + ('stone' if b == 0 else nearest(game_rgb(b))) for b in range(256)]

def height(b):
    """Column height in blocks, as in game.js: 1, plus one if divisible by 23, plus one if divisible by 97."""
    return 1 if b == 0 else 1 + (b % 23 == 0) + (b % 97 == 0)

if __name__ == '__main__':
    used = sorted(set(BYTE_BLOCK))
    print(len(used), 'blocks used'); print('\n'.join(f'{b:02x} {game_rgb(b)} {BYTE_BLOCK[b]}' for b in range(0, 256, 17)))
