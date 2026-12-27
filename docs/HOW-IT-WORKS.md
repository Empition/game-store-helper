# How it works: the messages

This page is about the black box around messages. For installing and repairing stores see [Stores and settings](STORES.md).

![Overview](how-it-works.svg)

## The cause

Stores draw a message in a window that is larger than the message and transparent around it. Under Wine or Proton with X11 (also inside a Wayland session, through Xwayland) such a window can get a 24-bit visual when it is drawn by the graphics card. A 24-bit window has no alpha channel, so transparent pixels arrive as RGB 0,0,0: a black box.

Windows that Wine creates with a 32-bit visual are fine. The message windows of Ubisoft Connect and the EA app are among them. The helper leaves all 32-bit windows alone.

## How a message is recognised

1. **The program must be a known store.** By `WM_CLASS`, or, if it was started through Steam and is called `steam_app_…`, by the program name of its process (`_NET_WM_PID`, `/proc/PID/cmdline`).
2. The window has a 24-bit visual.
3. Then one of these:
   - **Sure:** the program only draws messages (GOG's notification renderer), or the title is a known one (Epic: `Notifications`).
   - **Judged:** all of the following. It is unmanaged or not in the taskbar; it is small and close to the corner of a monitor; it did not open under the mouse, as menus do; its outer edge is black on all four sides.

Windows with a taskbar entry, windows in the middle of the screen, and programs that are not in the list are never changed.

## The repair

- The original window gets `_NET_WM_WINDOW_OPACITY = 0`. For sure windows this happens before they are mapped, so there is no black flash.
- Its **input** shape is set to the message area. Clicks on the message go to the store, clicks beside it go to the program behind.
- Our own window (32-bit visual, override-redirect, empty input shape) shows a copy of the picture. Everything outside the message has alpha 0.
- The message area is found by looking for lines that are not black. Several messages in one window are found separately. Black parts *inside* a message are kept, and round corners are copied line by line.
- The picture is read about 16 times a second while something in it moves, otherwise the helper checks 2.5 times a second and reacts to window events. An unchanged picture is not drawn again.
- When the helper stops, it puts every window back as it was.

We do not use the X11 *bounding* shape. It would cut the window, but Xwayland then no longer draws the hidden part, and the next message would be invisible to us.

**Without a compositor** (X11 with desktop effects off) nothing can be transparent. The helper then waits and changes nothing.

**Many stores at once:** X11 allows 256 connections by default, also under Xwayland. The helper needs one. On our PC GOG Galaxy with its helper programs held about 100, so with four stores, Steam and an installer open the limit was reached, and the next program that needed a connection stopped ("Maximum number of clients reached"). With Proton, `PROTON_USE_XALIA=0` saves about 5 for each store.

**Known limit on Xfce (X11):** `xfwm4` reads the opacity of unmanaged windows only when they open. Windows that are recognised by judgement, and not by name, can therefore stay black there.

**Limits everywhere:** soft shadows around a message are cut off, because they arrive as black. A pure black message without a border cannot be told from the background.

## Files and folders

| Place | What |
|---|---|
| `~/.local/share/game-store-helper/` | the program (or the folder given with `--to`) |
| `~/.local/bin/game-store-helper` | link to it |
| `~/.config/autostart/game-store-helper.desktop` | start at sign-in |
| `~/.config/game-store-helper/config.ini` | your own stores and settings, only if you add some |
| `~/.local/state/game-store-helper/log.txt` | times, store names and sizes of messages. Never their content. At most 200 KB, plus one older file |
| `$XDG_RUNTIME_DIR/game-store-helper*.lock` | keeps it from running twice |

## config.ini

```ini
[My Store]
programs = mystore.exe, mystorehelper.exe
always = mystore notifier.exe
titles = News, Friends

[itch]
enabled = no
```

- `programs`: windows of these programs are judged as described above
- `always`: every window of this program is a message
- `titles`: windows with these titles are messages
- `enabled = no`: ignore a store from the built-in list

The section `[settings]` is not a store. `automatic = no` there is the same as `game-store-helper auto off`.

After a change: `game-store-helper stop`, then `game-store-helper start`.
