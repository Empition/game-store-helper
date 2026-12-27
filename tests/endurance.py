#!/usr/bin/env python3
"""Opens and closes many messages, some of them killed at once, and watches the memory of the helper. Run it inside a desktop."""
import os, random, subprocess, sys, tempfile, time
from Xlib import X, display
HERE = os.path.dirname(os.path.abspath(__file__)); rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 300
tmp = tempfile.mkdtemp(); env = dict(os.environ, GSH_ALLOW_ROOT="1", XDG_RUNTIME_DIR=tmp, XDG_STATE_HOME=tmp, XDG_CONFIG_HOME=tmp)
h = subprocess.Popen([sys.executable, HERE + "/../game-store-helper", "run"], env=env); time.sleep(2)
memory = lambda: int(next(l for l in open(f"/proc/{h.pid}/status") if l.startswith("VmRSS")).split()[1])
d = display.Display(); s = d.screen(); W, H = s.width_in_pixels, s.height_in_pixels; random.seed(1)
def windows(): return sum(1 for w in s.root.query_tree().children if (w.get_wm_class() or ("",))[0] == "game-store-helper")
first = None
for i in range(rounds):
    w, hh = random.randint(200, 550), random.randint(120, 900)
    win = s.root.create_window(W - w - 5, H - hh - 40, w, hh, 0, s.root_depth, X.InputOutput, X.CopyFromParent, background_pixel=0, override_redirect=1)
    name = random.choice(["gog galaxy notifications renderer.exe", "epicgameslauncher.exe", "eadesktop.exe"]); win.set_wm_class(name, name); win.change_property(d.intern_atom("_NET_WM_NAME"), d.intern_atom("UTF8_STRING"), 8, random.choice(["Notifications", "", "Mesaj ăîșț ✓"]).encode())
    win.map(); gc = win.create_gc(foreground=random.randint(0x202020, 0xffffff)); win.fill_rectangle(gc, 20, 20, w - 40, 70); d.sync()
    time.sleep(random.choice([0, 0.01, 0.1, 0.25])); win.destroy(); d.sync()
    if h.poll() is not None: sys.exit(f"the helper stopped in round {i}")
    if i == rounds // 4: first = memory()
time.sleep(2); last = memory(); left = windows()
print(f"{rounds} messages, memory {first} -> {last} kB, windows left: {left}, files open: {len(os.listdir(f'/proc/{h.pid}/fd'))}")
h.terminate(); h.wait(5); sys.exit(0 if last - first < 3000 and left == 0 else 1)
