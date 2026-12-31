#!/usr/bin/env python3
"""Tests with real windows on a real desktop (window manager + see-through effects). Run by tests/desktops.sh."""
import os, subprocess, sys, tempfile, time, unittest
from Xlib import X, display
from Xlib.ext import xtest
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fake_exe; PROGRAM = os.path.join(HERE, "..", "game-store-helper")
RED, GREEN, WALL = (200, 60, 40), (40, 170, 90), (90, 120, 60)
EPIC, GOG = "epicgameslauncher.exe", "gog galaxy notifications renderer.exe"

class Store:
    def __init__(self, *args):
        self.p = subprocess.Popen([sys.executable, HERE + "/fake_store.py", *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.p.stdout.readline(); time.sleep(1.0)
    def do(self, text, wait=0.9):
        self.p.stdin.write(text + "\n"); self.p.stdin.flush(); time.sleep(wait)
    def end(self):
        try: self.p.stdin.write("quit\n"); self.p.stdin.flush()
        except BrokenPipeError: pass
        self.p.stdin.close(); out = self.p.stdout.read(); self.p.wait(5); self.p.stdout.close(); return out

class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = dict(os.environ, GSH_ALLOW_ROOT="1", XDG_CONFIG_HOME=cls.tmp.name + "/c", XDG_STATE_HOME=cls.tmp.name + "/s", XDG_DATA_HOME=cls.tmp.name + "/d", XDG_RUNTIME_DIR=cls.tmp.name)
        cls.d = display.Display(); cls.root = cls.d.screen().root
        g = cls.root.get_geometry(); cls.W, cls.H = g.width, g.height
        cls.wall = subprocess.Popen([sys.executable, "-c", f"""
from Xlib import X, display
d = display.Display(); s = d.screen()
w = s.root.create_window(0, 0, {cls.W}, {cls.H}, 0, s.root_depth, X.InputOutput, X.CopyFromParent, background_pixel=0x5a783c, event_mask=X.ButtonPressMask)
w.change_property(d.intern_atom('_NET_WM_WINDOW_TYPE'), 4, 32, [d.intern_atom('_NET_WM_WINDOW_TYPE_DESKTOP')])
w.set_wm_normal_hints(flags=15, min_width=0); w.map(); w.configure(stack_mode=X.Below); d.sync()
while True:
    e = d.next_event()
    if e.type == X.ButtonPress: open('{cls.tmp.name}/wall', 'a').write('click ')
"""]); time.sleep(1)
        cls.start()
    @classmethod
    def start(cls):
        cls.helper = subprocess.Popen([sys.executable, PROGRAM, "run"], env=cls.env); time.sleep(1)
    @classmethod
    def tearDownClass(cls):
        cls.helper.terminate(); cls.helper.wait(5); cls.wall.kill(); cls.wall.wait(); cls.tmp.cleanup()
    def setUp(self):
        self.stores = []; self.mouse(5, 5); self.assertIsNone(self.helper.poll())
    def tearDown(self):
        for s in self.stores: s.p.poll() is None and s.end()
        time.sleep(.7); self.assertIsNone(self.helper.poll(), "the helper stopped")
        self.assertEqual(self.colour(self.W - 200, self.H - 200), WALL, "something was left on the screen")
    def store(self, *args):
        s = Store(*args); self.stores.append(s); return s
    def mouse(self, x, y, click=False):
        xtest.fake_input(self.d, X.MotionNotify, x=x, y=y)
        if click: xtest.fake_input(self.d, X.ButtonPress, 1); xtest.fake_input(self.d, X.ButtonRelease, 1)
        self.d.sync(); time.sleep(.3)
    def colour(self, x, y):
        r = self.root.get_image(x, y, 1, 1, X.ZPixmap, 0xffffffff)
        return Image.frombytes("RGB", (1, 1), r.data, "raw", "BGRX").getpixel((0, 0))
    def near(self, x, y, want, text=""):
        got = self.colour(x, y); self.assertTrue(all(abs(a - b) <= 6 for a, b in zip(got, want)), f"{text}: {got} instead of {want}")
    def corner(self, w=440, h=300): return f"{self.W - w - 8},{self.H - h - 48},{w},{h}"
    def spot(self, x, y, w=440, h=300): return self.W - w - 8 + x, self.H - h - 48 + y

    def check_message(self, colour=RED):
        self.near(*self.spot(60, 200), colour, "the message"); self.near(*self.spot(220, 225), (0, 0, 0), "black inside the message")
        for p in ((10, 10), (200, 60), (15, 290), (430, 200), (31, 181)): self.near(*self.spot(*p), WALL, f"around the message {p}")

    def test_gog(self):
        s = self.store("--cls", GOG, "--at", self.corner()); self.check_message()
        s.do("clear"); self.near(*self.spot(60, 200), WALL, "message over")
        s.do("card 30,180,380,90"); self.check_message(GREEN)
    def test_epic_title_managed(self):
        self.store("--title", "Notifications", "--managed", "--skip", "--at", self.corner()); self.check_message()
    @unittest.skipIf("xfwm4" in os.environ.get("GSH_DESKTOP", ""), "Xfce hides such a window only if its name is known before it opens")
    def test_unknown_title_unmanaged(self):
        self.store("--cls", "eadesktop.exe", "--at", self.corner()); self.check_message()
    def test_unknown_title(self):
        self.store("--cls", "eadesktop.exe", "--managed", "--skip", "--at", self.corner()); self.check_message()
    def test_two_messages(self):
        s = self.store("--cls", GOG, "--at", self.corner()); s.do("card 30,30,380,90")
        self.near(*self.spot(60, 60), GREEN); self.near(*self.spot(60, 200), RED); self.near(*self.spot(200, 150), WALL, "between the messages")
    def test_click(self):
        s = self.store("--cls", GOG, "--at", self.corner()); open(self.tmp.name + "/wall", "w").close()
        self.mouse(*self.spot(200, 60), click=True); self.assertIn("click", open(self.tmp.name + "/wall").read(), "a click beside the message must reach the program behind it")
        self.mouse(*self.spot(60, 200), click=True); self.assertIn("click 60 200", s.end())
    def test_main_window_untouched(self):
        self.store("--title", "Epic Games Launcher", "--managed", "--at", self.corner()); self.near(*self.spot(10, 10), (0, 0, 0), "a main window stays as it is")
    def test_middle_untouched(self):
        self.store("--at", "300,200,440,300"); self.near(310, 210, (0, 0, 0), "not in a corner")
    def test_menu_untouched(self):
        self.mouse(*self.spot(100, 100)); self.store("--at", self.corner()); self.near(*self.spot(10, 10), (0, 0, 0), "a menu under the mouse")
        self.mouse(5, 5); time.sleep(.6); self.near(*self.spot(10, 10), (0, 0, 0), "still a menu")
    def test_other_program_untouched(self):
        self.store("--cls", "witcher3.exe", "--at", self.corner()); self.near(*self.spot(10, 10), (0, 0, 0), "a game")
    def test_full_card_untouched(self):
        self.store("--cls", "battle.net.exe", "--fill", "--card", "", "--at", self.corner()); self.near(*self.spot(10, 10), (40, 90, 160))
    def test_becomes_full(self):
        s = self.store("--cls", "battle.net.exe", "--managed", "--skip", "--at", self.corner()); self.check_message(); s.do("fill"); self.near(*self.spot(10, 10), (40, 90, 160), "window filled later")
        self.near(*self.spot(60, 200), RED)
    def test_stuck_black(self):
        self.store("--cls", GOG, "--card", "", "--at", self.corner()); self.near(*self.spot(100, 100), WALL, "empty window")
        self.store("--cls", "eadesktop.exe", "--card", "", "--managed", "--skip", "--at", self.corner()); time.sleep(1.8); self.near(*self.spot(100, 100), WALL, "empty window, unknown store")
    def test_move_size_unmap(self):
        s = self.store("--cls", GOG, "--at", self.corner()); s.do(f"move {self.W - 440 - 8} 40"); self.near(self.W - 448 + 60, 240, RED, "moved"); self.near(*self.spot(60, 200), WALL)
        s.do("unmap"); self.near(self.W - 448 + 60, 240, WALL, "closed"); s.do("map"); self.near(self.W - 448 + 60, 240, RED, "opened again"); self.near(self.W - 448 + 10, 50, WALL)
        s.do("size 430 340"); self.near(self.W - 448 + 60, 240, RED, "resized"); self.near(self.W - 448 + 200, 330, WALL)
    def test_steam_class(self):
        fake = subprocess.Popen(["bash", "-c", r"exec -a 'C:\Program Files\EA\EADesktop.exe' sleep 60"])
        try: self.store("--cls", "steam_app_123", "--pid", str(fake.pid), "--managed", "--skip", "--at", self.corner()); self.check_message()
        finally: fake.kill(); fake.wait()
    def game(self, path, exe=True, start=None, **more):
        """A pretend game: a file in a Wine folder, a process that was started from it, and a window."""
        home = tempfile.mkdtemp(dir=self.tmp.name); real = f"{home}/drive_c/{path}"; os.makedirs(os.path.dirname(real)); os.makedirs(home + "/dosdevices"); os.symlink("../drive_c", home + "/dosdevices/c:")
        if exe: fake_exe.make(real, **more)
        else:
            with open(real, "wb") as f: f.write(b"MZ nothing in here")
        p = subprocess.Popen(["bash", "-c", 'exec -a "$0" sleep 60', start or "C:\\" + path.replace("/", "\\")], env=dict(os.environ, WINEPREFIX=home))
        self.addCleanup(lambda: (p.kill(), p.wait())); return p, home
    def icon(self, title):
        for n in self.root.get_full_property(self.d.intern_atom("_NET_CLIENT_LIST"), X.AnyPropertyType).value:
            w = self.d.create_resource_object("window", n); name = w.get_full_property(self.d.intern_atom("_NET_WM_NAME"), X.AnyPropertyType)
            if (name.value.decode() if name else w.get_wm_name()) == title:
                v = w.get_full_property(self.d.intern_atom("_NET_WM_ICON"), X.AnyPropertyType); return w, list(v.value) if v else None
        self.fail("no window " + title)
    def window(self, p, title): return self.store("--cls", "game.exe", "--title", title, "--managed", "--pid", str(p.pid), "--at", "300,200,440,300")
    @unittest.skipIf("openbox" in os.environ.get("GSH_DESKTOP", ""), "Openbox puts its own general symbol on such windows")
    def test_icon(self):
        p, _ = self.game("Games/My Game/Game.exe"); self.window(p, "One"); time.sleep(3.2); w, icon = self.icon("One")
        self.assertEqual(icon[:2], [128, 128]); self.assertEqual(icon[2 + 64 * 128 + 64], 0xffc83c28); at = 2 + 128 * 128; self.assertEqual(icon[at:at + 2], [64, 64]); self.assertEqual(len(icon), sum(n * n + 2 for n in (128, 64, 48, 32, 16)))
        w.delete_property(self.d.intern_atom("_NET_WM_ICON")); self.d.sync(); time.sleep(1.8); self.assertEqual(self.icon("One")[1], icon, "a game can lose it again while it starts")
        w.change_property(self.d.intern_atom("_NET_WM_ICON"), 6, 32, [1, 1, 5]); self.d.sync(); time.sleep(1.8); self.assertEqual(self.icon("One")[1], [1, 1, 5], "its own picture wins")
    @unittest.skipIf("openbox" in os.environ.get("GSH_DESKTOP", ""), "Openbox puts its own general symbol on such windows")
    def test_icon_wine_symbol(self):
        """Wine's own white window counts as no picture. A small picture that only looks a little like it is the game's own."""
        p, home = self.game("Games/White/White.exe"); os.makedirs(home + "/drive_c/windows/system32"); fake_exe.make(home + "/drive_c/windows/system32/user32.dll", (250, 250, 250), 32, number=32512)
        atom = self.d.intern_atom("_NET_WM_ICON"); self.window(p, "Seven"); self.icon("Seven")[0].change_property(atom, 6, 32, [32, 32] + [0xfff9fafb] * 1024); self.d.sync(); time.sleep(3.2)
        w, icon = self.icon("Seven"); self.assertEqual(icon[:2], [128, 128]); own = [32, 32] + [0xffe0e0f0] * 1024; w.change_property(atom, 6, 32, own); self.d.sync(); time.sleep(1.8); self.assertEqual(self.icon("Seven")[1], own)
    @unittest.skipIf("openbox" in os.environ.get("GSH_DESKTOP", ""), "Openbox puts its own general symbol on such windows")
    def test_icon_letters_and_options(self):
        p, _ = self.game("Games/My Game/Game.exe", start='"c:\\GAMES\\my game\\game.exe" -epicapp=1'); self.window(p, "Two"); time.sleep(3.2); self.assertTrue(self.icon("Two")[1])
    @unittest.skipIf("openbox" in os.environ.get("GSH_DESKTOP", ""), "Openbox puts its own general symbol on such windows")
    def test_icon_unreal(self):
        p, home = self.game("Games/Wizard/Phoenix/Binaries/Win64/Wizard-Win64-Shipping.exe", exe=False); fake_exe.make(home + "/drive_c/Games/Wizard/Wizard.exe", (1, 2, 3)); self.window(p, "Three"); time.sleep(3.2)
        self.assertEqual(self.icon("Three")[1][2], 0xff010203)
    @unittest.skipIf("openbox" in os.environ.get("GSH_DESKTOP", ""), "Openbox puts its own general symbol on such windows")
    def test_icon_none(self):
        p, _ = self.game("Games/Old/Old.exe", exe=False); self.window(p, "Four"); q = subprocess.Popen(["sleep", "60"]); self.addCleanup(lambda: (q.kill(), q.wait())); self.window(q, "Five"); time.sleep(3.2)
        self.assertIsNone(self.icon("Four")[1]); self.assertIsNone(self.icon("Five")[1], "a Linux program")
    @unittest.skipIf("openbox" in os.environ.get("GSH_DESKTOP", ""), "Openbox puts its own general symbol on such windows")
    def test_icon_switched_off(self):
        go = lambda *a: subprocess.run([sys.executable, PROGRAM, "icons", *a], env=self.env, check=True, stdout=subprocess.PIPE, text=True).stdout
        self.assertIn("stay as they are", go("off")); p, _ = self.game("Games/Off/Off.exe"); self.window(p, "Six"); time.sleep(3.2); self.assertIsNone(self.icon("Six")[1]); self.assertIn("get their own icon", go("on"))
    def test_no_flash(self):
        p = subprocess.Popen([sys.executable, HERE + "/fake_store.py", "--cls", GOG, "--card", "", "--at", self.corner()], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        black = n = 0; end = time.monotonic() + 1.5
        while time.monotonic() < end: n += 1; black += self.colour(*self.spot(200, 60)) == (0, 0, 0)
        p.stdin.write("quit\n"); p.stdin.close(); p.wait(); p.stdout.close(); print(f"  black in {black} of {n} looks", file=sys.stderr); self.assertLess(black / n, 0.06)
    def test_y_crash(self):
        self.store("--cls", GOG, "--at", self.corner()); self.check_message(); type(self).helper.kill(); type(self).helper.wait(5); time.sleep(.5)
        type(self).start(); time.sleep(.5); self.check_message()
    def test_z_stop_restores(self):
        s = self.store("--cls", GOG, "--at", self.corner()); self.check_message(); type(self).helper.terminate(); type(self).helper.wait(5); time.sleep(.6)
        self.near(*self.spot(10, 10), (0, 0, 0), "after stopping the window is as before"); self.near(*self.spot(60, 200), RED)
        type(self).start(); self.check_message(); s.end()
    def test_z_stop_at_any_moment(self):
        s = self.store("--cls", GOG, "--at", self.corner()); self.check_message()
        for n in range(25):
            time.sleep(n * .013); type(self).helper.terminate(); self.assertEqual(type(self).helper.wait(5), 0, n); type(self).start()
        self.check_message(); s.end()

if __name__ == "__main__": unittest.main(verbosity=1)
