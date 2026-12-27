#!/usr/bin/env python3
"""Real Windows program under real Wine. Arguments: folder with the programs. Run it inside a desktop."""
import os, subprocess, sys, tempfile, time
from Xlib import X, display
from Xlib.ext import xtest
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); folder = sys.argv[1]
d = display.Display(); r = d.screen().root; W, H = r.get_geometry().width, r.get_geometry().height
def px(x, y):
    i = r.get_image(W - 448 + x, H - 348 + y, 1, 1, X.ZPixmap, 0xffffffff); return Image.frombytes("RGB", (1, 1), i.data, "raw", "BGRX").getpixel((0, 0))
tmp = tempfile.mkdtemp(); env = dict(os.environ, GSH_ALLOW_ROOT="1", XDG_RUNTIME_DIR=tmp, XDG_STATE_HOME=tmp, XDG_CONFIG_HOME=tmp)
wall = subprocess.Popen([sys.executable, "-c", """
from Xlib import X, display
d = display.Display(); s = d.screen(); g = s.root.get_geometry()
w = s.root.create_window(0, 0, g.width, g.height, 0, s.root_depth, X.InputOutput, X.CopyFromParent, background_pixel=0x5a783c)
w.change_property(d.intern_atom('_NET_WM_WINDOW_TYPE'), 4, 32, [d.intern_atom('_NET_WM_WINDOW_TYPE_DESKTOP')])
w.set_wm_normal_hints(flags=15, min_width=0); w.map(); d.sync()
while 1: d.next_event()"""]); time.sleep(1); WALL = px(-400, 100); bad = 0
def show(name, args, expect_repaired, helper=True):
    global bad
    h = subprocess.Popen([sys.executable, HERE + "/../game-store-helper", "run"], env=env) if helper else None; time.sleep(1)
    xtest.fake_input(d, X.MotionNotify, x=5, y=5); d.sync()
    if os.path.exists(folder + "/clicked.txt"): os.remove(folder + "/clicked.txt")
    p = subprocess.Popen([os.environ.get("WINE", "wine"), name + ".exe", *args], cwd=folder, stderr=subprocess.DEVNULL, env=dict(os.environ, WINEDEBUG="-all"))
    end = time.monotonic() + 9; seen = None
    while time.monotonic() < end and px(60, 220) != (200, 60, 40): time.sleep(.1)
    time.sleep(1.0); got = (px(60, 220), px(10, 10)); repaired = got == ((200, 60, 40), WALL)
    for w in r.query_tree().children + [d.create_resource_object("window", i) for i in (r.get_full_property(d.intern_atom("_NET_CLIENT_LIST"), 0) or type("", (), {"value": []})).value]:
        c = w.get_wm_class(); g = w.get_geometry()
        if c and c[0].lower() == name.lower() + ".exe" and g.width == 440:
            st = w.get_full_property(d.intern_atom("_NET_WM_STATE"), 0); seen = (g.depth, "unmanaged" if w.get_attributes().override_redirect else "managed", [d.get_atom_name(a)[14:] for a in (st.value if st else [])])
    click = None
    if expect_repaired:
        xtest.fake_input(d, X.MotionNotify, x=W - 448 + 60, y=H - 348 + 220); xtest.fake_input(d, X.ButtonPress, 1); xtest.fake_input(d, X.ButtonRelease, 1); d.sync(); time.sleep(.6); click = os.path.exists(folder + "/clicked.txt")
    ok = repaired == expect_repaired and click in (None, True); bad |= not ok
    print("OK  " if ok else "BAD ", name, args, "repaired" if repaired else "not repaired", got, "click works" if click else "", seen, flush=True)
    p.wait()
    if h: h.terminate(); h.wait()
show("EADesktop", [], False, helper=False)
show("EADesktop", [], True); show("EADesktop", ["alpha"], True); show("GOG Galaxy Notifications Renderer", [], True); show("GOG Galaxy Notifications Renderer", ["plain"], True)
show("EADesktop", ["plain"], True); show("Witcher3", [], False)
wall.kill(); sys.exit(bad)
