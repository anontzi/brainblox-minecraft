#!/bin/bash
# Brainblox for Minecraft Java: the world, the /ask chat mod, and the AI, with one command (macOS and Linux).
#   curl -fsSL https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.sh | bash
# It adds a "Brainblox" profile to the Minecraft launcher with its own folder, so your other worlds and mods
# are not touched. Then it starts the AI on this computer; keep this terminal open while you play.
set -e
MC_VERSION=1.21.4
LOADER=0.16.10
FABRIC_INSTALLER=https://maven.fabricmc.net/net/fabricmc/fabric-installer/1.1.1/fabric-installer-1.1.1.jar
FABRIC_API=https://cdn.modrinth.com/data/P7dR8mSH/versions/p96k10UR/fabric-api-0.119.4%2B1.21.4.jar
REL=https://github.com/anontzi/brainblox-minecraft/releases/latest/download

say() { printf '\033[1;35m==>\033[0m %s\n' "$1"; }
die() { printf '\033[1;31m%s\033[0m\n' "$1"; exit 1; }

case "$(uname)" in
  Darwin) MC="$HOME/Library/Application Support/minecraft" ;;
  Linux) MC="$HOME/.minecraft" ;;
  *) die "On Windows use PowerShell: irm https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.ps1 | iex" ;;
esac
[ -f "$MC/launcher_profiles.json" ] || die "Minecraft Java was not found. Install it from minecraft.net, open the launcher once, then run this again."
command -v node >/dev/null || die "Brainblox needs Node.js 20 or newer for the AI: https://nodejs.org (then run this again)."
# The launcher rewrites its profile list when it closes, so it must be closed while we add ours.
if pgrep -f "Minecraft.app/Contents/MacOS/launcher" >/dev/null 2>&1 || pgrep -x minecraft-launcher >/dev/null 2>&1; then
  die "Please quit the Minecraft launcher first (Cmd+Q), then run this again."
fi
GAME="$MC/brainblox"
mkdir -p "$GAME/saves" "$GAME/mods"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# Java for the Fabric installer: the system one, or the one the Minecraft launcher downloaded.
JAVA=$(command -v java || true)
[ -n "$JAVA" ] && "$JAVA" -version >/dev/null 2>&1 || JAVA=$(find "$MC/runtime" -type f -name java -perm -u+x 2>/dev/null | head -n 1)
[ -n "$JAVA" ] || die "No Java found. Start Minecraft $MC_VERSION once from the launcher (it downloads Java), then run this again."

say "Installing Fabric $LOADER for Minecraft $MC_VERSION"
curl -fsSL -o "$TMP/fabric.jar" "$FABRIC_INSTALLER"
"$JAVA" -jar "$TMP/fabric.jar" client -dir "$MC" -mcversion "$MC_VERSION" -loader "$LOADER" -noprofile >/dev/null

say "Adding the Brainblox profile to the launcher"
node - "$MC/launcher_profiles.json" "$GAME" "fabric-loader-$LOADER-$MC_VERSION" <<'JS'
const fs = require('fs'), [file, dir, version] = process.argv.slice(2)
const j = JSON.parse(fs.readFileSync(file, 'utf8')); j.profiles ||= {}
j.profiles.brainblox = { name: 'Brainblox', type: 'custom', icon: 'Grass', lastVersionId: version, gameDir: dir,
  created: j.profiles.brainblox?.created || new Date().toISOString(), lastUsed: new Date().toISOString() }
fs.writeFileSync(file, JSON.stringify(j, null, 2))
JS

say "Downloading the mods (Fabric API, Brainblox Chat)"
curl -fsSL -o "$GAME/mods/fabric-api.jar" "$FABRIC_API"
curl -fsSL -o "$GAME/mods/brainblox-chat.jar" "$REL/brainblox-chat.jar"

if [ -d "$GAME/saves/Brainblox Lite" ]; then
  say "The Brainblox Lite world is already installed"
else
  say "Downloading the Brainblox Lite world"
  curl -fL --progress-bar -o "$TMP/world.zip" "$REL/brainblox-lite-java.zip"
  unzip -q "$TMP/world.zip" -d "$GAME/saves"
fi

cat <<EOF

  Minecraft is ready:
    1. Open the Minecraft launcher and pick the "Brainblox" profile
    2. Play > Singleplayer > Brainblox Lite
    3. In chat, type:  /ask what is this world?

  Now starting the AI on this computer. Keep this terminal open while you play.

EOF
curl -fsSL https://raw.githubusercontent.com/anontzi/brainblox/main/play.sh | NO_OPEN=1 bash
