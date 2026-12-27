# Stores and settings

Everything here was seen on one PC: Nobara 44, KDE Plasma 6.8 on Wayland, NVIDIA RTX 3080, GE-Proton 11-19, December 2026. Stores change often. Please [tell us](../CONTRIBUTING.md) if something is different for you.

## The settings

| Store | Setting | What was wrong | How sure |
|---|---|---|---|
| all | `PROTON_USE_XALIA=0` | GE-Proton starts Xalia, a helper to control windows with a gamepad. It takes connections to the desktop, and you do not need it with a mouse. Take it out again if you use a gamepad in the store | measured, see below |
| GOG Galaxy | `QSG_RHI_BACKEND=opengl` | Letters and edges were off by one pixel, so everything looked soft. Qt draws through Direct3D 11 by default | compared enlarged pictures: Direct3D 11 and software drawing are soft, OpenGL is sharp |
| GOG Galaxy | `PROTON_NO_NTSYNC=1` | "Installation failed". The log says `Failed to open the file ... while attempting to hash it` and `Hash mismatch count exceeded`, although the data on the disk were correct | Not proven. On one PC, one installation failed without this setting and worked with it. In a second, fresh copy an installation without it worked, too. It is kept as a precaution |
| GOG Galaxy | parts `mfc140`, `corefonts` | needed by the program | used from the start, not tested without |
| Epic Games | GE-Proton 11-19 or newer | with GE-Proton 11-7 the new launcher did not show the library | seen |
| Ubisoft Connect | parts `corefonts`, `d3dcompiler_43` | | used from the start, not tested without |
| EA app | parts `corefonts`, `d3dcompiler_47` | | used from the start, not tested without |

Install only **one store at a time**. With several stores open, an installation of the EA app failed and Epic turned black, because the 256 connections of X11 were used up. `setup` therefore refuses to start above 170 connections, and `open` warns you.

## What the stores need

Measured for 20 seconds, 50 seconds after the start, window open and nobody touching it. Processor: Ryzen 7 5800X, 100 % = one of 16 threads. Memory as PSS.

| Store | Processor | Memory | Programs | Connections |
|---|---|---|---|---|
| Epic Games, before `repair` | 26 % | 5089 MB | 24 | 38 |
| Epic Games, after | 14 % | 5018 MB | 23 | 32 |
| Ubisoft Connect, before | 48 % | 2640 MB | 25 | 33 |
| Ubisoft Connect, after | 45 % | 2269 MB | 23 | 28 |
| GOG Galaxy, with our settings | 67 % | 2325 MB | 26 | not noted |

One measurement each. The processor numbers change a lot from run to run (GOG shows a moving start page), so do not read a gain into them. What you can rely on: 5 to 6 connections and 1 to 2 programs less per store.

We have no comparison with Windows on the same PC, so we do not claim one.

## What setup does

1. Checks free space, open connections and that the folder is empty.
2. Downloads the installer over HTTPS from the maker: `epicgames.com`, `gog.com`, `ubi.com`, `battle.net`, `akamaihd.net` (EA's download server) or `amazongames.com`. The size and the kind of file are checked, for GOG also the checksum that GOG publishes.
3. Creates a prefix of its own with `umu-run`, using the newest GE-Proton on your PC. If you have none, umu-launcher downloads it.
4. Links drive `G:` to your games folder.
5. Installs fonts and parts with winetricks, then the store, without questions.
6. Tells GOG, Ubisoft and Battle.net to use drive `G:`. In the others you choose it when you install a game.
7. Adds an entry to your start menu, with the icon of the store.

The makers' terms of use apply. You accept them when you sign in.

## Files

| Place | What |
|---|---|
| `~/.local/share/game-store-helper/stores/NAME/` | the store with its own Windows folder |
| `~/.local/share/game-store-helper/stores/installers/` | the downloaded installers. You can delete them |
| `~/Games/NAME/` | your games |
| `~/.local/share/applications/game-store-helper-NAME.desktop` | start menu entry |
| `~/.config/game-store-helper/stores.json` | where your stores are |
| `~/.config/game-store-helper/before-repair/` | the Lutris files as they were before `repair` |
| `~/.local/state/game-store-helper/setup-NAME.txt` | report of the installation |

## Games

Some games need a setting of their own. We know one so far:

- **Red Dead Redemption 2 (Epic), endless loading in Red Dead Online:** run the installer `VulkanRT-....exe` from the game folder once in the store's prefix, and set the DLL override `vulkan-1` to `native, builtin`.

## GOG Galaxy: the update that never ends

**What you see:** GOG offers an update. You press **Update now**, it says "Update Problem", and later it offers the same update again.

**Why:** at the end of an update, GOG's updater starts `GalaxyClient.exe /migrateDataFrom=...`. In Wine every program runs as administrator, so the client starts itself again with other rights and ends with exit code -31, in its own log "Privilege de-elevation is needed". The updater takes that for an error (-53), takes back a part of the update and never saves the version in `selfupdate.json`. Seen with GOG Galaxy 2.1.13.83 under GE-Proton 11-19, three times out of three.

**What the helper does, only if GOG's log shows exactly this error:**

1. It reads GOG's own file lists (`cfg.gog.com`) for the five parts of GOG Galaxy. The versions must be the ones from the log.
2. It compares every file with the SHA-256 in the list, and downloads only the ones that differ, from `gog.com`.
3. When all of them are here and correct, it puts them in place and saves the versions in `selfupdate.json`. If a step fails, everything goes back.

**It happens automatically.** The running helper looks at the time of GOG's update log every five seconds. When an update got stuck, it starts the repair as a program of its own:

1. If a program is open that is neither GOG nor a part of Wine, it takes it for a game, asks you to close it, and waits. It never closes it. It also waits while GOG writes a lot to the disk, for example while it installs a game.
2. Message "Repairing GOG Galaxy". It closes GOG, does the three steps above, and opens GOG again through Lutris or `open gog`. If GOG was closed, it stays closed.
3. Message "GOG Galaxy is up to date". After a failure it says why, and tries again after an hour.

Without the automatic: `game-store-helper auto off`. Then `repair gog` does it when you ask, and GOG and its games must be closed. There is no `undo` for it, because the result is the normal new version from GOG. Your games, sign-in and settings are not touched.

## Old DOS games from GOG: black picture

Many classics on GOG run in DOSBox and are set to `output=overlay`. In our test the game ran, but its picture stayed black. With `output=opengl` the picture was there.

- `game-store-helper check` lists these games.
- `game-store-helper repair` changes only this one line. The original file is kept, and `game-store-helper undo` puts it back.
- `game-store-helper open gog` does the same for newly installed games, each time it starts the store.

Tested with one game: Dragons of Flame.
