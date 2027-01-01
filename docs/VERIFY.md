# How to verify it

You do not have to believe us. The program is one file: [`game-store-helper`](../game-store-helper).

## What it can see and do

It runs with your normal rights. Like every X11 program it *could* read other X11 windows. What it does:

- It asks every X11 window for its class, title and process number, to find the stores.
- It reads the **picture** only of windows that belong to a listed store and look like a message, or are a sure message window. Look for `get_image` in the source: there is one place, in `picture()`, called only from `check()`.
- For the pictures in the taskbar it reads the **program file** (`.exe`) of an open Windows program that has no icon, and Wine's `user32.dll`. It only reads them: see `IconWatch`. `game-store-helper icons off` switches this off.
- For the tray icon of Epic it **changes 24 bytes in the memory of `EpicGamesLauncher.exe`**, nowhere else. Look for `/mem` in the source: there is one place, in `repair_tray()`. No file is changed. `game-store-helper tray off` switches this off. See [how it works](HOW-IT-WORKS.md#the-tray-icon-of-epic).
- For the memory of the stores it makes a systemd scope for each open store and writes to two kinds of files in `/sys/fs/cgroup`, inside your own part: `cgroup.procs` and `memory.reclaim`. It reads names and numbers of processes, never their memory: see `MemoryWatch` and `squeeze()`. `game-store-helper shrink off` switches this off.
- For menus with several screens it sets two properties on the root window, `_GTK_WORKAREAS_D0` and `_GAME_STORE_HELPER_AREAS`: see `ScreenWatch`. `xprop -root _GTK_WORKAREAS_D0` shows them. `game-store-helper screens off` switches this off.
- It deletes one kind of file of GOG Galaxy: its old `lock-files/*.lock`, and only when nothing of that GOG is running: see `clear_gog_locks()`. `shortcuts on`, only if you type it, changes the line `Exec=` in the shortcuts of Lutris: see `change_shortcuts()`. Such a shortcut closes Epic before Red Dead Redemption 2, and no other program: see `close_store()`.
- It does not read the keyboard. It asks where the mouse is only when a possible message opens.
- Pictures stay in memory. They are never saved and never sent.
- The message helper that runs all the time never goes online itself. Its only connection is the local one to your desktop (X11).
- The helper can start two other parts of itself that go online. `setup` downloads the installer you asked for: the addresses are in `RECIPES` at the top of the file, the download is in `download()`. `repair`, `open gog` and the automatic repair download files of GOG Galaxy from `gog.com`, only if its last update got stuck: see `GogWatch`, `repair_gog_now()`, `finish_update()` and `get_gog()`. `game-store-helper auto off` switches the automatic off. Every file is compared with the SHA-256 in GOG's list, which comes over HTTPS.

## Check it yourself

```bash
grep -nE "socket|https?:|urllib|requests" game-store-helper   # only RECIPES, GOG_LISTS, download(), get_gog(), finish_update() and links in texts
ss -xtunp | grep store-helper                                 # only @/tmp/.X11-unix or nothing else
strace -f -e trace=network -p "$(pgrep -f 'game-store-helper run')"
```

## Run the tests

```bash
python3 tests/test_basic.py          # picture part, settings, install and uninstall in a test folder
python3 tests/test_stores.py         # setup, open, check, repair and undo with a pretend umu-run
tests/desktops.sh                    # simulated stores on every installed X11 desktop, inside a virtual screen
```

`tests/desktops.sh` needs Xvfb and `dbus-run-session`, and at least one of openbox with picom, xfwm4, kwin_x11 or mutter. The tests cover: one and two messages, black inside a message, clicks on and beside it, moving, resizing, closing, a stuck empty box, stopping (also at random moments), and that main windows, menus, games and other programs stay untouched.

`tests/endurance.py` opens and closes hundreds of messages inside a test desktop and watches the memory.

`tests/popup.c` is a small real Windows program with the same fault. Build it with MinGW as `EADesktop.exe`, `GOG Galaxy Notifications Renderer.exe` and `Witcher3.exe` in one folder, then run `python3 tests/wine_check.py FOLDER` inside a test desktop.
