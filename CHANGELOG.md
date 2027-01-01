# Changelog

## 0.8.0 - not published yet

- Games from Epic start at once when Epic is already open, through a shortcut from Lutris (`shortcuts on`). Before, the first start could hang until you clicked again, for example after you closed a game and wanted to play on. On our PC the window of Kingdom Come: Deliverance II now comes after 5 seconds, 4 of 4 starts; Hogwarts Legacy starts the same way
- The cause: Lutris asks Proton to wait until every program of the store has ended, and Epic stays open next to the clock. The helper now gives the start link directly to the open Epic. This also leaves no waiting programs behind; before, one was left after every start

## 0.7.0

- GOG Galaxy, and its games, start every time. Before, a start could end after a few seconds without a word. The cause: GOG leaves its process number in a lock file, and Wine often gives the next GOG the same number, so GOG believes that it is already open. The helper removes the old lock when GOG has ended. This works by itself
- New: `shortcuts on`. The shortcuts that Lutris made on your desktop and in the start menu then start through the helper. A message tells you that the store is starting, a second click does not start it twice, and a click while it only sits next to the clock opens its window. `shortcuts off` puts them back
- If GOG is open but shows no window, such a shortcut closes it and opens it again. Never while one of its games is open
- Red Dead Redemption 2 from Epic now also starts when Epic is already open, through such a shortcut. Before, it hung without a window whenever Epic was already open, also when you had just played it. The helper closes Epic first, and the game opens it again. If another game of Epic is open, nothing is closed and a message tells you

## 0.6.0

- The icon of the Epic launcher next to the clock reacts to clicks again: double-click opens the window, right-click opens the menu. Before, every click was ignored under Wine and Proton. This works by itself at every start of Epic
- For this the helper changes one small function in the memory of the running launcher. No file is changed, and games are never touched. `tray off` switches it off, `tray on` switches it on again. [How it works](docs/HOW-IT-WORKS.md#the-tray-icon-of-epic)
- A store that only sits next to the clock uses far less memory. On our PC the EA app went from 2,370 to 57 MB, Ubisoft Connect from 1,683 to 52, Epic from 832 to 46, GOG Galaxy from 675 to 36, plus some room for the compressed copy. Their windows still open at once. Games are never squeezed. `shrink off` switches it off, `shrink on` switches it on again. [How it works](docs/HOW-IT-WORKS.md#less-memory-next-to-the-clock)
- With several screens, menus of Windows programs open where they belong. Before, the menu of Epic's icon could open in the middle of the screen. This adapts itself to any number, size, position and scaling of screens. `screens off` switches it off, `screens on` switches it on again. [How it works](docs/HOW-IT-WORKS.md#menus-and-several-screens)
- Fixed: in rare cases a new window could get the taskbar picture of a game that had just been closed

## 0.5.0

- Games get their own picture in the taskbar. Some games, for example Cyberpunk 2077, showed only a small white window there. This works by itself, for any game from any store
- A game that brings its own picture is left alone, and no file is changed. `icons off` switches it off, `icons on` switches it on again

## 0.4.0

- A stuck update of GOG Galaxy is now repaired automatically, also if GOG is in Lutris. You get a message, GOG closes, the update is finished, GOG opens again, and a second message says that it is up to date
- A game is never closed. If one is open, a message asks you to close it, and the repair waits
- `auto off` switches this off, `auto on` switches it on again
- Fixed: in rare cases the helper did not stop when it was asked to

## 0.3.0

- GOG Galaxy: repairs the update that never ends ("Update Problem", the same update is offered again and again). `check` shows it, `repair` finishes it, and `open gog` does it by itself
- Every file of that update is compared with GOG's own list (SHA-256). If anything is wrong, nothing is changed

## 0.2.0

First public version.

- `setup` installs Epic Games, GOG Galaxy, Ubisoft Connect, Battle.net, EA app and Amazon Games with tested settings
- GOG Galaxy: sharp text, tested with installing and playing a game
- Old DOS games from GOG: repairs the black picture
- `check`, `repair` and `undo` for stores in Lutris
- A warning before too many stores are open at once
- `find` no longer lists background programs

## 0.1.0

First version, not public.

- Removes the black box around messages of Epic Games and GOG Galaxy. More stores are prepared
- Clicks reach the message, and everything beside it
- `install`, `uninstall`, `start`, `stop`, `status`, `test`, `find`, `add`
