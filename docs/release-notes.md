The Brainblox Lite world for Minecraft: Java Edition 1.21.4 (newer versions upgrade it when you open it), and the Brainblox Chat mod.

**One command (macOS, Linux):**
```
curl -fsSL https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.sh | bash
```
**Windows (PowerShell):**
```
irm https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.ps1 | iex
```
Quit the Minecraft launcher before you run it. Then open the launcher, go to Minecraft: Java Edition, pick the **Brainblox** profile, and play **Brainblox Lite**. Step by step, with fixes for common snags: [docs/player-guide.md](https://github.com/anontzi/brainblox-minecraft/blob/main/docs/player-guide.md). Type `/ask what is this world?` in chat, or look at a block and type `/tx` to get the Solana Edgenet transaction that holds it.

| File | What it is |
|---|---|
| `brainblox-lite-java.zip` | The world. Unzip it into a `saves` folder if you install by hand. |
| `brainblox-chat.jar` | The `/ask` and `/tx` mod (Fabric, client only). Needs Fabric API. |
| `SHA256SUMS.txt` | Checksums of these files. |

Built by GitHub Actions from the model file with sha256 `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`; the build read the world back, compared 20,000 random bytes with the model, and opened it in a Minecraft server without errors.

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.
