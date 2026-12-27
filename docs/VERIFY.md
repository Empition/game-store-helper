# How to verify it

You do not have to believe us. The program is one file: [`game-store-helper`](../game-store-helper).

## What it can see and do

It runs with your normal rights. Like every X11 program it *could* read other X11 windows. What it does:

- It asks every X11 window for its class, title and process number, to find the stores.
- It reads the **picture** only of windows that belong to a listed store and look like a message, or are a sure message window. Look for `get_image` in the source: there is one place, in `picture()`, called only from `check()`.
- It does not read the keyboard. It asks where the mouse is only when a possible message opens.
- Pictures stay in memory. They are never saved and never sent.
- It contains no network code. The only connection is the local one to your desktop (X11).

## Check it yourself

```bash
grep -nE "socket|http|urllib|requests" game-store-helper      # nothing
ss -xtunp | grep store-helper                                 # only @/tmp/.X11-unix or nothing else
strace -f -e trace=network -p "$(pgrep -f 'game-store-helper run')"
```

## Run the tests

```bash
python3 tests/test_basic.py          # picture part, settings, install and uninstall in a test folder
tests/desktops.sh                    # simulated stores on every installed X11 desktop, inside a virtual screen
```

`tests/desktops.sh` needs Xvfb and `dbus-run-session`, and at least one of openbox with picom, xfwm4, kwin_x11 or mutter. The tests cover: one and two messages, black inside a message, clicks on and beside it, moving, resizing, closing, a stuck empty box, stopping, and that main windows, menus, games and other programs stay untouched.

`tests/popup.c` is a small real Windows program with the same fault. Build it with MinGW as `EADesktop.exe`, `GOG Galaxy Notifications Renderer.exe` and `Witcher3.exe` in one folder, then run `python3 tests/wine_check.py FOLDER` inside a test desktop.
