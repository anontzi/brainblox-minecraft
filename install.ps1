# Brainblox for Minecraft Java on Windows: the world, the /ask chat mod, and the AI, with one command.
#   irm https://raw.githubusercontent.com/anontzi/brainblox-minecraft/main/install.ps1 | iex
# It adds a "Brainblox" profile to the Minecraft launcher with its own folder, so your other worlds and mods
# are not touched. Then it starts the AI on this computer; keep this window open while you play.
$ErrorActionPreference = 'Stop'
$McVersion = '1.21.4'; $Loader = '0.16.10'
$FabricInstaller = 'https://maven.fabricmc.net/net/fabricmc/fabric-installer/1.1.1/fabric-installer-1.1.1.jar'
$FabricApi = 'https://cdn.modrinth.com/data/P7dR8mSH/versions/p96k10UR/fabric-api-0.119.4%2B1.21.4.jar'
$Rel = 'https://github.com/anontzi/brainblox-minecraft/releases/latest/download'
function Say($m) { Write-Host "==> $m" -ForegroundColor Magenta }

$Mc = Join-Path $env:APPDATA '.minecraft'
if (-not (Test-Path (Join-Path $Mc 'launcher_profiles.json'))) { throw 'Minecraft Java was not found. Install it from minecraft.net, open the launcher once, then run this again.' }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw 'Brainblox needs Node.js 20 or newer for the AI: https://nodejs.org (then run this again).' }
# The launcher rewrites its profile list when it closes, so it must be closed while we add ours.
if (Get-Process -Name 'MinecraftLauncher','Minecraft' -ErrorAction SilentlyContinue) { throw 'Please close the Minecraft launcher first, then run this again.' }
$Game = Join-Path $Mc 'brainblox'
New-Item -ItemType Directory -Force (Join-Path $Game 'saves'), (Join-Path $Game 'mods') | Out-Null
$Tmp = New-Item -ItemType Directory -Force (Join-Path $env:TEMP "brainblox-$(Get-Random)")

$Java = (Get-Command java -ErrorAction SilentlyContinue).Source
if (-not $Java) { $Java = (Get-ChildItem (Join-Path $Mc 'runtime'), "$env:LOCALAPPDATA\Packages\Microsoft.4297127D64EC6_8wekyb3d8bbwe\LocalCache\Local\runtime" -Recurse -Filter java.exe -ErrorAction SilentlyContinue | Select-Object -First 1).FullName }
if (-not $Java) { throw "No Java found. Start Minecraft $McVersion once from the launcher (it downloads Java), then run this again." }

Say "Installing Fabric $Loader for Minecraft $McVersion"
Invoke-WebRequest $FabricInstaller -OutFile "$Tmp\fabric.jar"
& $Java -jar "$Tmp\fabric.jar" client -dir $Mc -mcversion $McVersion -loader $Loader -noprofile | Out-Null

Say 'Adding the Brainblox profile to the launcher'
$pf = Join-Path $Mc 'launcher_profiles.json'
$j = Get-Content $pf -Raw | ConvertFrom-Json
if (-not $j.profiles) { $j | Add-Member profiles ([pscustomobject]@{}) }
$p = [pscustomobject]@{ name = 'Brainblox'; type = 'custom'; icon = 'Grass'; lastVersionId = "fabric-loader-$Loader-$McVersion"; gameDir = $Game; lastUsed = (Get-Date).ToString('o') }
$j.profiles | Add-Member -Force brainblox $p
$j | ConvertTo-Json -Depth 20 | Set-Content $pf -Encoding UTF8

Say 'Downloading the mods (Fabric API, Brainblox Chat)'
Invoke-WebRequest $FabricApi -OutFile (Join-Path $Game 'mods\fabric-api.jar')
Invoke-WebRequest "$Rel/brainblox-chat.jar" -OutFile (Join-Path $Game 'mods\brainblox-chat.jar')

if (Test-Path (Join-Path $Game 'saves\Brainblox Lite')) { Say 'The Brainblox Lite world is already installed' }
else {
  Say 'Downloading the Brainblox Lite world'
  Invoke-WebRequest "$Rel/brainblox-lite-java.zip" -OutFile "$Tmp\world.zip"
  Expand-Archive "$Tmp\world.zip" -DestinationPath (Join-Path $Game 'saves')
}

Write-Host @'

  Minecraft is ready:
    1. Open the Minecraft launcher and pick the "Brainblox" profile
    2. Play > Singleplayer > Brainblox Lite
    3. In chat, type:  /ask what is this world?

  Now starting the AI on this computer. Keep this window open while you play.

'@
# The AI: Brainblox's own server and the model (533 MB, once), as play.sh does on macOS and Linux.
$Dir = Join-Path $HOME 'brainblox'
New-Item -ItemType Directory -Force $Dir | Out-Null
if (-not (Get-Command llama-server -ErrorAction SilentlyContinue)) { Write-Host 'Chat needs llama-server from llama.cpp: https://github.com/ggml-org/llama.cpp/releases' -ForegroundColor Yellow }
Invoke-WebRequest 'https://github.com/anontzi/brainblox/archive/refs/heads/main.zip' -OutFile "$Tmp\bb.zip"
Expand-Archive "$Tmp\bb.zip" -DestinationPath $Tmp -Force
Copy-Item "$Tmp\brainblox-main\*" $Dir -Recurse -Force
$Model = Join-Path $Dir 'model.gguf'
if (-not (Test-Path $Model)) {
  Say 'Downloading the AI model (533 MB, once)'
  Invoke-WebRequest 'https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/main/Qwen3.5-0.8B-Q4_K_M.gguf' -OutFile "$Model.part"
  Move-Item "$Model.part" $Model
}
$env:NO_OPEN = '1'
node (Join-Path $Dir 'serve.mjs') $Model
