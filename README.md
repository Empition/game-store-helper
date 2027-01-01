# Game Store Helper 🎮

**Your Windows game stores on Linux: easy to install, sharp to read, and without black boxes.** For Epic Games, GOG Galaxy, Ubisoft Connect, Battle.net, EA app and Amazon Games.

> Unofficial fan project. Not made, approved or supported by Epic Games, GOG, Ubisoft, Blizzard, EA, Amazon or Valve.

![The helper installs a new store, repairs a store that is in Lutris, and shows messages without a black box.](docs/what-it-does.svg)

## What you get

- **A new store with one command.** The helper downloads it from the maker's website, sets it up and puts it into your start menu.
- **Settings that were tested.** For example, GOG Galaxy with sharp text instead of soft text.
- **A repair for stores you already have in Lutris.** One command, and one command to undo it.
- **GOG Galaxy updates that finish.** On Linux its update can fail with "Update Problem" and come back for ever. The helper finishes it by itself and tells you when it is done. It never closes a game.
- **Games with their own picture in the taskbar**, also when Linux shows only a small white window for them. It works by itself, for any store.
- **An Epic icon that works.** A double-click on the icon next to the clock opens the Epic window again, a right-click opens its menu.
- **Stores that do not eat your memory.** A store that only sits next to the clock is squeezed. On our PC: EA app 2,370 to 57 MB, Ubisoft Connect 1,683 to 52 MB, Epic 832 to 46 MB, GOG Galaxy 675 to 36 MB. The compressed copy needs some room too, for Epic about 100 MB. It still opens at once. Your games are never squeezed.
- **Shortcuts that work every time.** GOG no longer ends right after its start, and with `shortcuts on` a second click on a shortcut from Lutris shows the store instead of starting it twice. Red Dead Redemption 2 no longer hangs when Epic is already open.
- **Menus in the right place**, also with several screens of any size.
- **No more black box** around the messages of your stores. The message stays, and you can click it.
- **Your own files are safe.** It needs no administrator rights and does not change your games. One exception: old DOS games from GOG with a black picture get one line changed in their settings file, and you can undo it.

![Before: a black box covers part of the screen. After: only the small message is visible.](docs/before-after.svg)

## Is it for me?

Yes, if you want to use a **Windows game store on Linux**. You need about **5 minutes**. You copy a few commands, you do not need to understand them.

If you only want to play and do not need the original store programs, look at [Heroic](https://heroicgameslauncher.com) first. It is a Linux program for games from Epic, GOG and Amazon.

## Install

![Three steps: get the parts, get this project, install and test](docs/install-steps.svg)

**New to this?** Follow the [easy guide, step by step](docs/EASY-GUIDE.md).

**Short version** for Fedora and Nobara ([other systems](docs/EASY-GUIDE.md#step-1-get-the-parts)):

```bash
sudo dnf install git python3-xlib python3-pillow python3-pyyaml umu-launcher
git clone https://github.com/Empition/game-store-helper
./game-store-helper/game-store-helper install
```

Now choose what you need:

```bash
game-store-helper setup      # install a store: choose it from a list
game-store-helper check      # look at your system and your stores
game-store-helper repair     # give the stores in Lutris the tested settings
```

## Which stores?

| Store | Install and open | Text | Messages |
|---|---|---|---|
| Epic Games | ✅ | ✅ sharp | ✅ repaired, tested with real messages |
| GOG Galaxy | ✅ | ✅ sharp, **repaired** | ✅ repaired, tested with real messages |
| Ubisoft Connect | ✅ | ✅ sharp | ✅ nothing to repair |
| EA app | ✅ | ✅ sharp | ✅ nothing to repair, seen with a real message |
| Battle.net | ✅ | ✅ sharp | ❔ prepared, no real message seen yet |
| Amazon Games | ✅ | ✅ sharp | ❔ prepared, no real message seen yet |
| Rockstar Games, itch, Humble App, Legacy Games, IndieGala, Playnite, Big Fish Games, Wargaming | - | - | ❔ prepared, not tested |
| Steam | not needed, it is a real Linux program | | |

✅ = seen on our PC with GE-Proton 11-19.

## And the games?

What we really played so far, on one PC:

| Game | Store | Result |
|---|---|---|
| Dragons of Flame (1989) | GOG Galaxy, set up by this helper | ✅ installs and plays. The picture was black at first, `repair` fixes that |
| Red Dead Redemption 2 | Epic Games, set up with Lutris | ✅ plays, also online, after [one extra step](docs/STORES.md#games) |

Games from the other stores: ❔ not tested yet.

**Not every game runs on Linux.** Some makers block it with their anti-cheat system, for example League of Legends. This helper cannot change that and does not try to. Look at [ProtonDB](https://www.protondb.com) and [Are We Anti-Cheat Yet](https://areweanticheatyet.com) before you buy.

## New in 0.6.0: what was tested

| Part | State |
|---|---|
| Epic's icon next to the clock | ✅ real PC |
| Less memory next to the clock | ✅ real PC with Epic, GOG Galaxy, Ubisoft Connect and the EA app. With Epic also while a game was running: no lower frame rate. ❔ Battle.net and Amazon Games: started, but not signed in, so not tested next to the clock |
| Menus with several screens | ✅ real PC with two screens (KDE Plasma). Other sizes, three screens and scaling: calculated in our automatic tests only |

## Which Linux desktops?

| Desktop | State |
|---|---|
| KDE Plasma on Wayland | ✅ works, used on a real PC (Nobara 44, Plasma 6.8, NVIDIA) |
| KDE Plasma, GNOME (Mutter), Xfce, Openbox with picom, all on X11 | ✅ the message part passes our automatic tests |
| GNOME on Wayland, Cinnamon and others | ❔ not tested |
| Steam Deck | ❔ not tested |

> **Beta.** So far used on one real PC only. It may need changes on other systems. Please [tell us](CONTRIBUTING.md) what works for you.

---

# For IT professionals

Don't trust it, check it. **One Python file**, no ready-made programs, no telemetry, no administrator rights. It goes online in two cases: when you type `setup`, and to finish a stuck update of GOG Galaxy (automatic, you can switch it off with `auto off`). Then only to the maker of the store.

![The store shows a message in a black box, the helper makes that window invisible, cuts out the message, and shows it.](docs/how-it-works.svg)

| Document | Content |
|---|---|
| [How it works](docs/HOW-IT-WORKS.md) | the cause, how a message is recognised, how it is repaired, files and folders |
| [Stores and settings](docs/STORES.md) | each setting: what was wrong, how we found it, what was measured |
| [How to verify it](docs/VERIFY.md) | what it can see, how to check that it sends nothing, how to run the tests |
| [Reporting a security problem](SECURITY.md) | privately, please |
| [Contributing](CONTRIBUTING.md) | what helps most |
| [Changelog](CHANGELOG.md) | versions |

**Stores in one paragraph:** each store gets its own prefix under GE-Proton through `umu-run`, with the settings from [Stores and settings](docs/STORES.md), and drive G: for the games. `repair` adds only missing environment settings to the entries of Lutris, keeps your own values, and saves the old file first. For GOG Galaxy the helper also finishes a [stuck update](docs/STORES.md#gog-galaxy-the-update-that-never-ends).

**Messages in one paragraph:** Wine gives some windows with per-pixel transparency a 24-bit X11 window, so the alpha channel is lost and "nothing" becomes black. The helper listens for new windows of known store programs. A window that is a message gets `_NET_WM_WINDOW_OPACITY = 0` and an input shape that covers only the message, so clicks still reach the store. A second, 32-bit window of ours shows the same picture with everything outside the message transparent. For this, nothing is injected into the store, and Wine is not changed.

**Taskbar pictures in one paragraph:** if a game names no icon, Wine puts its general symbol on the window. The helper recognises that symbol by comparing it with the one in Wine's `user32.dll`, reads the icon from the game's `.exe`, and sets it as `_NET_WM_ICON`. [More](docs/HOW-IT-WORKS.md#pictures-in-the-taskbar).

**Tray icon in one paragraph:** the Epic launcher asks for the position of its icon at every click. Wine's `Shell_NotifyIconGetRect` is an empty stub (`E_NOTIMPL`), and the launcher then drops the click. The helper writes 24 bytes into the memory of the launcher process, so that this function answers. This is the only place where it changes a running program. It checks that it is the known stub first, never touches a game or a file, and `tray off` switches it off. [More](docs/HOW-IT-WORKS.md#the-tray-icon-of-epic).

**Memory in one paragraph:** the programs of a store get a systemd scope of their own. A game that the store starts is moved out of it in less than a second. When the store has had no window and no work for 30 seconds, the helper writes to `memory.reclaim` of that group, in small steps with idle priority, and Linux moves the unused memory to zram or swap. Without swap nothing is done. [More](docs/HOW-IT-WORKS.md#less-memory-next-to-the-clock).

**Several screens in one paragraph:** X11 has one free area (`_NET_WORKAREA`) for all screens together, and Wine keeps menus inside it. The helper sets `_GTK_WORKAREAS_D0`, one area for each screen, which Wine reads first. If your desktop already sets it, it is left alone. [More](docs/HOW-IT-WORKS.md#menus-and-several-screens).

It was written with Claude and has **not** had an independent security review. If you can do one, please do.

### Commands

```text
game-store-helper install [--to FOLDER]   install or update it, start it now and at every sign-in
game-store-helper uninstall               remove it. Your stores and games stay
game-store-helper setup [STORE]           install a store: epic, gog, ubisoft, battlenet, ea, amazon
        --games FOLDER  --to FOLDER  --proton FOLDER
game-store-helper open STORE              open it (the start menu does the same)
game-store-helper check                   look at your system and your stores
game-store-helper repair [STORE]          give stores in Lutris the tested settings, finish a stuck update of GOG
game-store-helper auto [on | off]          repair stuck updates of GOG automatically (on at the beginning)
game-store-helper icons [on | off]         give games their picture in the taskbar (on at the beginning)
game-store-helper tray [on | off]          make Epic's icon next to the clock react to clicks (on at the beginning)
game-store-helper screens [on | off]       menus open where they belong, with several screens (on at the beginning)
game-store-helper shrink [on | off]        a store next to the clock uses less memory (on at the beginning)
game-store-helper shortcuts [on | off]     shortcuts of Lutris start through the helper (off at the beginning)
game-store-helper undo                    take back what repair changed
game-store-helper test                    show a test message
game-store-helper status                  the message helper: is it running, how many messages were repaired
game-store-helper start | stop            start or stop the message helper
game-store-helper find                    list the open Windows programs
game-store-helper add "Name" program.exe  add a store to the message helper
```

---

## Licence

**Free for the community. Not for sale.**

- You may use it, read the code, change it, improve it and share it, for free.
- **Nobody may sell it**, or sell a product or service that is mainly this program.
- No warranty.

The [full licence](LICENSE) is the MIT License with the Commons Clause. Because it forbids selling, it is officially "source available" and not "open source".

Made by [Empition](https://github.com/Empition) with Claude. All store names are trademarks of their owners, used here only to say what this project works with.
