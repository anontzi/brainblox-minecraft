# Brainblox for Minecraft

A Minecraft Java world built from the bytes of a real AI model: **one block = one byte** of
[SmolLM2-135M](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), the same file and the same layout as the
Lite world in [Brainblox](https://brainblox.world). With the small Brainblox Chat mod you can also talk to the AI
from inside Minecraft. The AI runs on your own computer, with no server and no account.

![Minecraft Java with the Brainblox Lite map: /tx on a block shows byte 26,586, piece 7 of 25,746 and its Edgenet transaction](docs/img/minecraft-tx.jpg)

*Standing on the Lite map in Minecraft Java. `/tx` on the block you look at shows its byte, its piece and the Solana Edgenet transaction it came from.*

> Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.
> You need your own copy of Minecraft: Java Edition.

## Install (one command)

New to Minecraft, or stuck? **[The step-by-step player guide](docs/player-guide.md)** covers buying and setting up
Minecraft, the installer, picking the profile, the Mac launcher bug, and playing offline.

**macOS and Linux**, in Terminal:
```
curl -fsSL https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.sh | bash
```
**Windows**, in PowerShell:
```
irm https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.ps1 | iex
```

What you need first: Minecraft: Java Edition (open the launcher once, then quit it: the command refuses to run while
the launcher is open, because the launcher rewrites its profile list when it closes), and [Node.js](https://nodejs.org) 20 or newer
for the AI. On a Mac, the AI also uses `llama.cpp` (the command installs it with Homebrew if you have it).

What the command does:
1. Installs Fabric Loader 0.16.10 for Minecraft 1.21.4 and adds a **Brainblox** profile to the launcher. The profile
   has its own folder (`minecraft/brainblox`), so your other worlds and mods are not touched.
2. Puts Fabric API and `brainblox-chat.jar` in that profile's `mods` folder.
3. Downloads the **Brainblox Lite** world into that profile's `saves` folder.
4. Starts Brainblox on this computer (the same as [`play.sh`](https://github.com/anontzi/brainblox)): it downloads the
   AI model once (533 MB) and runs it locally. Keep the terminal open while you play.

Then: open the launcher → **Brainblox** profile → Play → Singleplayer → **Brainblox Lite**, and type in chat:
```
/ask what is this world?
```
Look at any block and type `/tx` to get the Solana transaction that holds it.
If the AI is not running, `/ask` tells you the command to start it. Everything works without the internet once it is
installed: start the AI with `node ~/brainblox/serve.mjs ~/brainblox/model.gguf` (that is what `play.sh` runs after it
has downloaded Brainblox and the model). Only `/tx`'s explorer link needs the internet.

**By hand, without chat:** download `brainblox-lite-java.zip` from
[Releases](https://github.com/anontzi/brainblox-minecraft/releases), unzip it into your `saves` folder
(`%appdata%\.minecraft\saves` on Windows, `~/Library/Application Support/minecraft/saves` on a Mac) and open it.

## The world

- **One column per byte.** The 105,454,432 bytes of the model file are cut into chunks of 320 × 288 bytes, laid out in
  a square grid with 6-block stone paths between them, exactly as in Brainblox. The world is about
  11,090 × 10,002 blocks.
- **Colour:** the first hex digit of a byte picks the hue and the second the lightness (the Brainblox palette), and each
  colour is the nearest solid block (concrete, wool, terracotta and a few others). Zero bytes are stone.
  See `tools/palette.py`.
- **Height:** 1 block, plus 1 if the byte is divisible by 23, plus 1 if it is divisible by 97, as in Brainblox.
- **Signs:** in front of every chunk a sign says which chunk it is and which on-chain pieces (4,096 bytes each) it holds.
  At spawn, signs explain the world.
- **Mode:** creative, peaceful, always day, no mobs, so you can fly around the model. Outside the model the world is
  empty.

The same file always gives the same world, block for block. The pieces of this file are stored on Solana Edgenet, one
transaction per 4,096 bytes (first piece:
[`a1e5a951…85f6`](https://explorer.solana.com/tx/a1e5a951fdf89263d9b96ff078c6ad9af411fdb20b49107fb408ac3f814185f6?cluster=edgenet));
`/tx` in the mod links any block to its transaction.

## Brainblox Chat (the mod)

`mod/` is a small Fabric mod for Minecraft 1.21.4 (client only, needs Fabric API). It adds one command:

| Command | What it does |
|---|---|
| `/ask <question>` | Sends the question to Brainblox on `localhost:8000` and prints the answer in chat. The last four questions and answers are sent along, so follow-ups work. |
| `/tx` | Look at a block, type `/tx`: it says which byte of the model the block is (byte number, chunk, piece) and gives a link to the Solana Edgenet transaction that holds that piece. |

`/ask` talks only to your own computer. `/tx` works offline: the 25,746 transaction ids of the Lite model ship inside
the mod (`mod/src/main/resources/brainblox/lite.txt`, from Brainblox's `txs-lite.json`); only opening the link needs the
internet. The build checks that this list belongs to the same model file (same sha256).

## Build it yourself

Every release is built by GitHub Actions (`.github/workflows/build.yml`) from the model file, and you can rebuild and
compare it:

```
pip install numpy nbtlib pillow
curl -fLO https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/main/SmolLM2-135M-Instruct-Q4_K_M.gguf
python3 tools/gguf2world.py SmolLM2-135M-Instruct-Q4_K_M.gguf --out "Brainblox Lite" \
  --sha256 2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d
python3 tools/verify.py SmolLM2-135M-Instruct-Q4_K_M.gguf "Brainblox Lite" --png chunk1.png
```

`gguf2world.py` takes any file (`--label` names it on the signs, `--chunks N` builds only the first N chunks for a quick
test). `verify.py` reads the world back with an independent NBT reader and checks random bytes against the model; with
`--png` it draws chunk 1 from above.

The build also opens the world in a real Minecraft 1.21.4 server, force-loads areas of it, and asks the server for
hundreds of random bytes whether the block at that byte's place is the right one (`tools/server_checks.py`, with
`execute if block`). It fails if any check fails or the server logs an error. The mod is built with Gradle (`cd mod && gradle build`, Java 21).

| Path | What it is |
|---|---|
| `tools/gguf2world.py` | Model file → Minecraft world (region files, level.dat, signs, spawn) |
| `tools/palette.py` | Byte → colour → block, and column height |
| `tools/nbt.py` | A small NBT writer |
| `tools/verify.py` | Reads the world back and checks it against the model |
| `tools/server_checks.py` | Commands that check the world from inside a Minecraft server |
| `mod/` | Brainblox Chat, the `/ask` and `/tx` mod |
| `install.sh`, `install.ps1` | The one-command installers |
| `world-template/icon.png` | The world's icon in the world list |
| `docs/` | The player guide, how it works, release notes |
| `CHANGELOG.md` | Points to the full changelog in the Brainblox repo |

Every change, with a link to its commit: [Brainblox changelog](https://github.com/anontzi/brainblox/blob/main/CHANGELOG.md).

## License

Scripts, mod and docs: MIT (`LICENSE`). The model: SmolLM2 by Hugging Face, Apache-2.0. See `NOTICE.md`.
