# Notices

**Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.**
Minecraft is a trademark of Mojang Synergies AB. This repository contains no Minecraft code or textures: the world
is written block by block by `tools/gguf2world.py`, and you need your own copy of Minecraft: Java Edition to play it.

**The model.** The world is built from the bytes of SmolLM2-135M-Instruct by Hugging Face (Apache-2.0), in the
Q4_K_M GGUF file published by bartowski on Hugging Face. The file is not stored in this repository; the scripts and
the build download it and check its sha256.

**This repository** (scripts, mod and docs) is MIT licensed, see `LICENSE`.
