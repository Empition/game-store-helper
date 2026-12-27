# Game Store Helper 🎮

**No more black box around the messages of your game stores on Linux.** You keep the messages, only the black part goes away.

> Unofficial fan project. Not made, approved or supported by Epic Games, GOG, Ubisoft, EA, Blizzard, Amazon, Rockstar Games or Valve.

![Before: a black box covers part of the screen. After: only the small message is visible.](docs/before-after.svg)

Epic Games, GOG Galaxy and other Windows stores run well on Linux. But when they tell you about a finished download or a new offer, a big black box can cover the corner of your screen. Sometimes it even stays there.

## What you get

- The black box is gone. **The message stays**, in its place and with its own look.
- You can **still click the message**, and you can click everything beside it.
- It **starts by itself** when you sign in. There is nothing to set up.
- **Your games and store windows are not touched.** It only looks for these small messages in the corner.
- You can **add your own store** with one command.

## Is it for me?

Yes, if you use a **Windows game store on Linux**, through Lutris, Heroic, Bottles, Steam or plain Wine/Proton, and you see black boxes.

You need about **3 minutes**. You copy a few commands, you do not need to understand them.

## Install

![Three steps: get the parts, get this project, install and test](docs/install-steps.svg)

**New to this?** Follow the [easy guide, step by step](docs/EASY-GUIDE.md).

**Short version** for Fedora and Nobara ([other systems](docs/EASY-GUIDE.md#step-1-get-the-parts)):

```bash
sudo dnf install git python3-xlib python3-pillow
git clone https://github.com/Empition/game-store-helper
./game-store-helper/game-store-helper install
```

Try it. A test message appears at the bottom right, without a black box:

```bash
game-store-helper test
```

**Remove it:** `game-store-helper uninstall`

## Which stores?

| Store | State |
|---|---|
| Epic Games | ✅ works, tested with a real message ("All files verified") |
| GOG Galaxy | ✅ works, tested with real messages ("Installation failed", later the finished installation) |
| Ubisoft Connect | ✅ nothing to repair: its messages are already see-through (checked with GE-Proton 11-19) |
| EA app | ✅ nothing to repair: its messages are already see-through (checked with a real message, GE-Proton 11-19) |
| Battle.net, Amazon Games, Rockstar Games, itch, Humble App, Legacy Games, IndieGala, Playnite, Big Fish Games, Wargaming | ❔ prepared, tested only with a copy of the fault. Please [tell us](CONTRIBUTING.md) |
| Steam for Linux | not needed, it is a real Linux program |
| Your store is missing? | [add it yourself](docs/EASY-GUIDE.md#my-store-is-missing) with two commands |

## Which Linux desktops?

| Desktop | State |
|---|---|
| KDE Plasma on Wayland | ✅ works, used on a real PC (Nobara 44, Plasma 6.8, NVIDIA) |
| KDE Plasma, GNOME (Mutter), Xfce, Openbox with picom, all on X11 | ✅ pass our automatic tests |
| GNOME on Wayland, Cinnamon and others | ❔ not tested |
| Steam Deck in Gaming Mode | ❌ not for this. In Desktop Mode: ❔ not tested |

> **Beta.** So far used on one real PC only. It may need changes on other systems. Please [tell us](CONTRIBUTING.md) what works for you.

---

# For IT professionals

Don't trust it, check it. **One Python file**, no ready-made programs, no network code, no telemetry, no administrator rights.

![The store shows a message in a black box, the helper makes that window invisible, cuts out the message, and shows it.](docs/how-it-works.svg)

| Document | Content |
|---|---|
| [How it works](docs/HOW-IT-WORKS.md) | the cause, how a message is recognised, how it is repaired, files and folders |
| [How to verify it](docs/VERIFY.md) | what it can see, how to check that it sends nothing, how to run the tests |
| [Reporting a security problem](SECURITY.md) | privately, please |
| [Contributing](CONTRIBUTING.md) | what helps most |
| [Changelog](CHANGELOG.md) | versions |

**In one paragraph:** Wine gives some windows with per-pixel transparency a 24-bit X11 window, so the alpha channel is lost and "nothing" becomes black. The helper listens for new windows of known store programs. A window that is a message gets `_NET_WM_WINDOW_OPACITY = 0` and an input shape that covers only the message, so clicks still reach the store. A second, 32-bit window of ours shows the same picture with everything outside the message transparent. Nothing is injected into the store, and Wine is not changed.

It was written with Claude and has **not** had an independent security review. If you can do one, please do.

### Commands

```text
game-store-helper install [--to FOLDER]   install or update it, start it now and at every sign-in
game-store-helper uninstall               remove it
game-store-helper test                    show a test message
game-store-helper status                  is it running, which stores, how many messages were repaired
game-store-helper start | stop            start or stop it now
game-store-helper find                    list the open Windows programs
game-store-helper add "Name" program.exe  add a store
```

---

## Licence

**Free for the community. Not for sale.**

- You may use it, read the code, change it, improve it and share it, for free.
- **Nobody may sell it**, or sell a product or service that is mainly this program.
- No warranty.

The [full licence](LICENSE) is the MIT License with the Commons Clause. Because it forbids selling, it is officially "source available" and not "open source".

Made by [Empition](https://github.com/Empition) with Claude. All store names are trademarks of their owners, used here only to say what this project works with.
