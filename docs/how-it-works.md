# How the world is built

`tools/gguf2world.py` reads the model file as plain bytes and writes a Minecraft Java world (the Anvil format, data
version 4189, Minecraft 1.21.4). Nothing about the model is interpreted: a byte is a byte.

## From a byte to a place

Brainblox lays a file out in chunks of 320 × 288 bytes (92,160 bytes each). Chunk `i` sits in a square grid with
`cols = ceil(sqrt(chunks))` columns, and byte `k` of the chunk sits at row `k / 320`, column `k % 320`. Between chunks
there is a 6-block path. In Minecraft the whole grid is moved 6 blocks away from 0,0 so the first chunk also has a path
in front of it:

```
x = 6 + (i % cols) * 326 + k % 320
z = 6 + (i / cols) * 294 + k / 320
```

The Lite model (105,454,432 bytes) is 1,145 chunks, 34 columns wide.

## From a byte to a block

| Part | Rule |
|---|---|
| Colour | hue = first hex digit / 16, lightness = 0.32 + second hex digit × 0.032, saturation 0.65; byte 0 is grey. Same as Brainblox. |
| Block | the solid block whose average colour is nearest in CIELAB (41 different blocks are used); byte 0 is stone. |
| Height | 1 block; +1 if the byte is divisible by 23; +1 if divisible by 97. Same as Brainblox. |

Columns stand on a stone floor whose top is at y = 63, so the bytes are at y = 64 to 66. Paths are the bare floor.

## Signs and spawn

Each chunk has an oak sign on the path in front of it (3 blocks north of its first row, facing north) with its number
and the range of on-chain pieces (4,096 bytes per piece) it holds. Signs never take a byte's place. Four signs at spawn,
in front of chunk 1, explain the world. You spawn on the path just north of them.

## Region files

Each 16 × 16 column of the world is a Minecraft chunk with stone sections from y = -64 to 63 (one block each, so they
take almost no space) and one section from y = 64 to 79 that holds the bytes and signs. Lighting and height maps are
left for Minecraft to compute on first load (`isLightOn = 0`). Outside the model the world generator is a flat world
with no layers, so nothing else appears.

## Checking it

`tools/verify.py` parses the region files with nbtlib (not with the writer's own code), picks random bytes of the model,
and checks the four blocks above the floor at each byte's place: the byte's block up to its height, then air. The build
does this for 20,000 bytes. Then it starts a real Minecraft 1.21.4 server on the world, force-loads seven areas
(chunk 1 and six random ones), and runs `execute if block` for random bytes in them: the top block of each column must be
the byte's block and the block above it air. `tools/server_checks.py` writes these commands.

## From a block back to its transaction

The mod's `/tx` runs the layout backwards: from the block you look at to its byte number `k`, then to piece
`k / 4096`, then to that piece's transaction in `brainblox/lite.txt` (the list Brainblox uploaded to Solana Edgenet,
in piece order). It works offline; only the explorer link needs the internet.
