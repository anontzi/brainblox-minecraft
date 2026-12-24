# Player guide: Brainblox in Minecraft Java, step by step

This is the whole path from "I don't have Minecraft" to talking to the AI inside the Brainblox world, with the snags we
hit on a real Mac and how to get past them. About 15 minutes the first time.

## What you need

- A Mac, Windows or Linux computer. A MacBook Air M2 with 8 GB of RAM is enough.
- **Minecraft: Java & Bedrock Edition for PC**, bought from minecraft.net (the Standard Edition is enough; the Deluxe
  extras are Bedrock-only). Buy it in your own country's store: codes from another region can be refused.
- **Node.js 20 or newer** ([nodejs.org](https://nodejs.org)), for the AI.
- On a Mac, the AI also needs `llama.cpp`; the installer installs it with Homebrew if you have Homebrew.

## 1. Install Minecraft and open it once

1. Download the Minecraft Launcher from [minecraft.net/download](https://www.minecraft.net/download) and install it
   (on a Mac: open `Minecraft.dmg`, drag Minecraft into Applications).
2. Open the launcher and sign in with the **email address of your Microsoft account**. Your Minecraft player name is
   not your login.
3. Choose **Minecraft: Java Edition**, press **Play**, wait until the main menu shows, then **Quit Game**.
4. **Quit the launcher completely** (Cmd+Q on a Mac, or close it on Windows). The installer refuses to run while the
   launcher is open, because the launcher rewrites its profile list when it closes and would remove ours.

> **Mac: "nativeUpdater quit unexpectedly"?** This is a known launcher bug (Mojang MCL-23206). Press OK, then open the
> launcher from Terminal without its updater:
> ```
> open -a /Applications/Minecraft.app --args --skipUpdate
> ```
> Use the same command every time you open the launcher if the bug comes back.

## 2. Install Brainblox (one command)

**macOS and Linux**, in Terminal:
```
curl -fsSL https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.sh | bash
```
**Windows**, in PowerShell:
```
irm https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.ps1 | iex
```

It installs Fabric for Minecraft 1.21.4, adds a **Brainblox** profile with its own folder (`minecraft/brainblox`, so
your other worlds and mods are untouched), puts the Brainblox Chat mod and Fabric API in it, downloads the **Brainblox
Lite** world (about 390 MB), then starts the AI. When it says `Brainblox: http://localhost:8000`, the AI is running.
**Leave that terminal window open while you play.**

## 3. Start the world

1. Open the launcher again (on a Mac, with the `--skipUpdate` command above if needed).
2. Click **Minecraft: Java Edition** in the left menu. The Home page's quick menu does not list modded profiles.
3. In the box left of **PLAY**, choose **Brainblox** (it shows `fabric-loader-0.16.10-1.21.4` and a small ⚠, which only
   means it uses mods). Not there? Open the **Installations** tab and tick **Modded**.
4. Press **PLAY**. The first time, Minecraft 1.21.4 downloads. If you see "Already joined the game as this user",
   another Minecraft window is still open: close it, or press **Start anyway**.
5. **Singleplayer → Brainblox Lite → Play Selected World.**

You start on a stone path in front of chunk 1, next to signs that explain the world. You are in creative mode: press
Space twice to fly.

## 4. Talk to it and check it

Press **T** to open chat, then:

| Type | What happens |
|---|---|
| `/ask what is this world?` | The AI answers in chat. It runs on your own computer. |
| `/tx` (while looking at a block) | Shows the block's byte number, chunk and piece, and a link to the Solana Edgenet transaction that holds it. |

Every chunk also has a sign in front of it with its number and its range of on-chain pieces.

## Playing later, and offline

Everything works without the internet once installed. To play again:

1. Start the AI in a terminal (no internet needed):
   ```
   node ~/brainblox/serve.mjs ~/brainblox/model.gguf
   ```
   With the internet you can also run `curl -fsSL https://brainblox.world/play.sh | NO_OPEN=1 bash`, which first
   fetches the newest Brainblox.
2. Open the launcher, pick the **Brainblox** profile, and play.

Only `/tx`'s explorer link needs the internet. The launcher can start the game offline after you have signed in once.

## Troubleshooting

| You see | Do this |
|---|---|
| "nativeUpdater quit unexpectedly" (Mac) | `open -a /Applications/Minecraft.app --args --skipUpdate` |
| "We couldn't find a Microsoft account" | Sign in with the email of your Microsoft account, not your player name. |
| No **Brainblox** profile | Look under Minecraft: Java Edition → Installations with **Modded** ticked. Still missing: quit the launcher (Cmd+Q) and run the install command again. |
| "Please quit the Minecraft launcher first" | Quit it (Cmd+Q), then run the command again. |
| "Already joined the game as this user" | Another Minecraft window is open. Close it, or press Start anyway. |
| `/ask` says the AI is not running | Start it: `node ~/brainblox/serve.mjs ~/brainblox/model.gguf`, keep that terminal open, ask again. |
| `/ask` answers slowly the first time | The model is loading into memory. The next answers are faster. |
| `/tx` says "That is a path" | You are looking at the stone path between chunks. Look at a coloured block. |
