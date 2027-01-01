# How it works

Most of this page is about the black box around messages. The [pictures in the taskbar](#pictures-in-the-taskbar) the [tray icon of Epic](#the-tray-icon-of-epic), the [memory](#less-memory-next-to-the-clock) and the [menus with several screens](#menus-and-several-screens) are at the end. For installing and repairing stores see [Stores and settings](STORES.md).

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

## Pictures in the taskbar

**The cause:** a Windows game should tell Windows which icon its window has. Some do not, for example Cyberpunk 2077. Windows then takes the icon from the `.exe`. Wine shows its general symbol, a small white window.

**The repair:** once per second the helper looks at the list of open windows (`_NET_CLIENT_LIST`).

1. The window must belong to a Windows program (`_NET_WM_PID`, `/proc/PID/cmdline`). It gets two seconds to bring its own picture.
2. The helper acts only if `_NET_WM_ICON` is missing, or if it is Wine's general symbol. To know that symbol, it reads icon 32512 from the `user32.dll` of the same Wine and compares.
3. It reads the icon from the game's `.exe` and puts it on the window in five sizes. The `.exe` is only read. If an Unreal Engine game has no icon in `Binaries/Win64`, the small starter in the main folder is used.
4. For two minutes it looks again, because a game can lose the picture while it starts. After that the window is left alone.

No file is changed, and it ends with the window. **Limits:** if a shortcut in your start menu belongs to the window (`StartupWMClass`), KDE and GNOME show the picture of the shortcut. The window manager Openbox gives such windows a symbol of its own, and the helper does not replace that. Seen with real games on KDE Plasma (Wayland): Cyberpunk 2077 repaired, Hogwarts Legacy brings its own picture and was left alone.

## The tray icon of Epic

**The cause:** the Epic launcher (2026 version) is made with Tauri. At every click on its icon next to the clock, Tauri asks Windows where that icon is (`Shell_NotifyIconGetRect` in `shell32.dll`). If there is no answer, it drops the click. In Wine this function is an empty stub that returns `E_NOTIMPL`, so left click, double-click and right-click all do nothing. You notice it most after starting a game from a shortcut, because Epic then stays hidden.

**The repair:** every three seconds the helper looks for a new process `EpicGamesLauncher.exe`. Once for each start of the launcher it

1. finds Wine's `shell32.dll` and the function in the memory of that process (`/proc/PID/maps`, `/proc/PID/mem`),
2. compares the code there with the known empty stub. Anything else is left alone, for example a later Wine that has a real answer,
3. writes 24 bytes there: *the icon is at 0, 0, 24, 24, and that is fine*. Epic uses the place of the mouse to open its menu, not this answer.

No file is changed, other programs and games are never touched, and it is gone when the launcher ends. It is the only place where the helper changes a running program: see `repair_tray()`. The log says whether it worked.

**Limits:** Linux must allow one program of yours to change another one. `cat /proc/sys/kernel/yama/ptrace_scope` must show `0`, as on Nobara. Many systems, for example Ubuntu, show `1`: then the icon stays as it is. We do not recommend to change that setting only for this. Seen with GE-Proton 11-19 on a real PC. The same stub is in GE-Proton 10-34 and 11-7 and in UMU-Proton 10.0-4.

## Less memory next to the clock

**The cause:** the stores are web browsers inside. Without a window they still hold several hundred megabytes, sometimes more than one gigabyte.

**What the helper does:**

1. Each store gets a control group of its own, `app-store-helper-PID.scope`, made by your systemd without administrator rights. What the store starts is in that group too. Parts that were started from outside are brought in, if they belong to the same store and the same Wine prefix.
2. Every program in the group that does not belong to a store is moved back to where it came from. So a game leaves the group less than a second after its start. If something cannot be moved, nothing is squeezed.
3. If the store has had no window and no work for 30 seconds, the helper asks Linux to put the unused memory of that group away (`memory.reclaim`, 32 MB at a time, with idle priority). Linux compresses it in the memory (zram, zswap) or writes it to your swap.
4. What the store needs again comes back by itself. A download or an open window stops the squeezing.

**Measured** on one PC (Nobara 44, zram): Epic's own memory was 832 MB, then 46 MB. Two things are not in that number: the compressed copy, here about 100 MB, and the program files that Linux keeps cached from the disk, here about 450 MB. Linux drops such files by itself as soon as something else needs the space, so a system monitor can show more than is really taken away from your game. The window opened again in about 0.1 seconds. The others: EA app 2,370 to 57 MB, Ubisoft Connect 1,683 to 52, GOG Galaxy 675 to 36 (GOG works for about a minute after its start, and is squeezed after that). Kingdom Come: Deliverance II had 75.7 frames per second before, 75.6 during and 75.7 after.

**Limits:** it needs systemd, Linux 5.19 or later with cgroup v2, and free swap or zram of at least 1 GB more than the store uses. Otherwise the store stays as it is. Battle.net and Amazon Games were not tested next to the clock. Steam is left alone.

## Menus and several screens

**The cause:** a Windows program asks for the free area of a screen, the part without the taskbar, to place a menu. X11 knows only one such area for all screens together (`_NET_WORKAREA`). If one screen hangs higher or has another size, this area is wrong, and a menu opens far away from its icon.

**The repair:** Wine first looks for `_GTK_WORKAREAS_D0`, one area for each screen. Some desktops set it, KDE Plasma does not. The helper asks the desktop for the real areas, on KDE from Plasma itself, elsewhere from the taskbar windows, and sets it. No size is fixed in the program. When you add, move or scale a screen, it is calculated again. Values that do not fit your screens are not used.

It does nothing with one screen, or if the desktop sets the areas itself. When the helper stops, it takes them back.

**Limits:** Wine reads the areas when a program starts, so close a store completely and open it again after you changed your screens. An open menu of a store may not react to Escape or to a click beside it: choose something in it.

## GOG that ends right after its start

**The cause:** GOG Galaxy writes its process number into `ProgramData/GOG.com/Galaxy/lock-files/GalaxyClient.exe-galaxy-client.lock` and leaves the file there when it ends. At the next start it looks whether that process still runs. Wine counts its process numbers from the start each time, so the new GOG often gets the same number. It finds itself, writes *Second client instance detected* into `GalaxyInitialization.log`, and ends. A game that is started through GOG then does not start either.

**The repair:** when no program of that GOG runs any more, the helper deletes the old lock file. `open gog` and the shortcuts do the same before the start.

**Measured** on one PC: without the repair 4 of 14 starts failed, each time with the same number as the start before. With an old lock file put there on purpose, the start with the repair worked.

## Shortcuts of Lutris

`shortcuts on` changes the line `Exec=` in the shortcuts that Lutris made, from `lutris lutris:rungameid/4` to `game-store-helper launch lutris:rungameid/4`. Lutris still does the starting. The helper only looks first:

- started in the last 30 seconds: a message, no second start. Two starts at the same time can leave GOG without a window
- a store that is open: its window comes to the front, or its icon next to the clock gets a double-click
- otherwise: a message, then Lutris
- Any other game from Epic, and Epic is open: its start link goes straight to the open Epic, see `hand_over()`. The helper repeats the command and the settings with which the open Epic was started (only if that was `umu-run` with `EpicGamesLauncher.exe`), with the link added and `PROTON_VERB=runinprefix`, so Proton does not wait. If that is not possible, the game starts through Lutris as before
- Red Dead Redemption 2 from Epic, and Epic is open: the game would hang (one thread runs for ever, no window, 5 of 5 starts here). The helper closes Epic, then the game opens it again. Nothing is closed while another game of Epic runs. Other games are not affected. A start from Epic's own window does not go through the helper

`shortcuts off` and `uninstall` put the lines back.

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

The section `[settings]` is not a store. `automatic = no` there is the same as `game-store-helper auto off`, `icons = no` the same as `game-store-helper icons off`, `tray = no` the same as `tray off`, `screens = no` the same as `screens off`, and `shrink = no` the same as `shrink off`.

After a change: `game-store-helper stop`, then `game-store-helper start`.
