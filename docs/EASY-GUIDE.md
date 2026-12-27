# Easy guide, step by step

For everyone. You need about 5 minutes.

![Three steps](install-steps.svg)

**How to copy a command:** open the program **Terminal** (on KDE it is called **Konsole**). Copy the grey line, paste it with **Ctrl + Shift + V**, press **Enter**.

## Step 1: get the parts

Copy the line for your system. It asks for your password. You do not see it while you type, that is normal.

| Your system | Copy this |
|---|---|
| Fedora, Nobara | `sudo dnf install git python3-xlib python3-pillow python3-pyyaml umu-launcher` |
| Ubuntu, Linux Mint, Debian, Pop!_OS | `sudo apt install git python3-xlib python3-pil python3-yaml` and see below |
| Arch, CachyOS, EndeavourOS, Manjaro | `sudo pacman -S git python-xlib python-pillow python-yaml umu-launcher` |
| openSUSE | `sudo zypper install git python3-python-xlib python3-Pillow python3-PyYAML` and see below |

**Ubuntu, Mint, Debian, openSUSE:** to install stores you also need **umu-launcher**. Get the file for your system from [its download page](https://github.com/Open-Wine-Components/umu-launcher/releases). If you have Lutris, it often brings umu-launcher with it: `game-store-helper check` tells you.

Bazzite, SteamOS and similar systems are built differently. They are not tested yet.

## Step 2: get this project

Copy both lines, one after the other:

```bash
cd ~
git clone https://github.com/Empition/game-store-helper
```

## Step 3: install and test

```bash
./game-store-helper/game-store-helper install
```

It says **Installed. It starts by itself from now on.** Now test it:

```bash
game-store-helper test
```

Look at the **bottom right** of your main screen. You see a small message.

- **Only the message: it works.** Click the message to end the test. The terminal then says that clicks work.
- **A black box around it:** see below.

## Step 4: your stores

**You want a new store.** Type:

```bash
game-store-helper setup
```

You see a list. Type the number of your store and press **Enter**. Wait until it says **Done**. That takes one to five minutes. A window may open and close by itself: do not touch it. Then open the store from your **start menu** and sign in.

Your games go to the folder **Games** in your home folder. Another place, for example a second disk: `game-store-helper setup gog --games /path/to/folder`. If the store asks where to install a game, choose **drive G:**.

**You already have stores in Lutris.** Type:

```bash
game-store-helper check
```

If it says **can be better**, close the store and type `game-store-helper repair`. You do not like it? `game-store-helper undo` brings everything back.

Done. You can close the terminal.

## If something goes wrong

**GOG Galaxy says "Update Problem", or offers the same update again and again**
You do not have to do anything. After a few seconds the helper tells you **Repairing GOG Galaxy**, closes GOG, finishes the update and opens GOG again. Then it says **GOG Galaxy is up to date**. If a game is open, it asks you to close it first, and waits.

No message comes? Close your game and GOG Galaxy completely (GOG: the wheel at the top left, then **Exit**) and type `game-store-helper repair gog`.

**"command not found" after `game-store-helper test`**
Type `~/.local/bin/game-store-helper test` instead. After the next sign-in the short form usually works too.

**"Something is missing"**
The program shows you the line to copy. Copy it, then do step 3 again.

**The black box is still there**
1. Type `game-store-helper status`. Behind **Running** it must say **yes**.
2. If it says **no**, type `game-store-helper start`.
3. Do you use X11 and have switched off the desktop effects? Switch them on. Without them no window can be see-through.
4. Still black? Your store may be unknown to us, see the next part.

**A store says "was not installed"**
Close other stores and type the same line once more. The helper names a file with the reason. If it fails again, please [tell us](../CONTRIBUTING.md).

**A whole store window turns black and stays black**
If this happens when many stores are open together, your desktop may have run out of connections: old-style (X11) programs share 256 of them, and one store can use 50 to 100. Close the stores you do not need, then start the black one again.

**A store message is missing completely**
Type `game-store-helper stop`. The message part is then switched off. Please [tell us](../CONTRIBUTING.md).

## My store is missing

1. Open the store.
2. Type `game-store-helper find`. You see the open Windows programs, for example `mystore.exe`.
3. Add it: `game-store-helper add "My Store" mystore.exe`

## Update

```bash
cd ~/game-store-helper
git pull
./game-store-helper install
```

## Remove it

```bash
game-store-helper uninstall
```

You can then delete the folder `game-store-helper` in your home folder.

**Your stores stay**, but their menu entries need the helper. To remove a store as well, first uninstall its games in the store. Then delete its folder in `.local/share/game-store-helper/stores` (press **Ctrl + H** in the file manager to see it), and its entry `game-store-helper-....desktop` in `.local/share/applications`.
