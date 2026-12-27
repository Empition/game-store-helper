# Easy guide, step by step

For everyone. You need about 3 minutes.

![Three steps](install-steps.svg)

**How to copy a command:** open the program **Terminal** (on KDE it is called **Konsole**). Copy the grey line, paste it with **Ctrl + Shift + V**, press **Enter**.

## Step 1: get the parts

Copy the line for your system. It asks for your password. You do not see it while you type, that is normal.

| Your system | Copy this |
|---|---|
| Fedora, Nobara | `sudo dnf install git python3-xlib python3-pillow` |
| Ubuntu, Linux Mint, Debian, Pop!_OS | `sudo apt install git python3-xlib python3-pil` |
| Arch, CachyOS, EndeavourOS, Manjaro | `sudo pacman -S git python-xlib python-pillow` |
| openSUSE | `sudo zypper install git python3-python-xlib python3-Pillow` |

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

Done. You can close the terminal.

## If something goes wrong

**"command not found" after `game-store-helper test`**
Type `~/.local/bin/game-store-helper test` instead. After the next sign-in the short form usually works too.

**"Something is missing"**
The program shows you the line to copy. Copy it, then do step 3 again.

**The black box is still there**
1. Type `game-store-helper status`. Behind **Running** it must say **yes**.
2. If it says **no**, type `game-store-helper start`.
3. Do you use X11 and have switched off the desktop effects? Switch them on. Without them no window can be see-through.
4. Still black? Your store may be unknown to us, see the next part.

**A whole store window turns black and stays black**
That is a different fault, and this helper cannot repair it. If it happens when many stores are open together, your desktop may have run out of connections: old-style (X11) programs share 256 of them, and one store can use 50 to 100. Close the stores you do not need, then start the black one again.

**A store message is missing completely**
Type `game-store-helper stop`. Everything is then exactly as before. Please [tell us](../CONTRIBUTING.md).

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
