#!/usr/bin/env python3
"""Tests without a desktop: the picture part, the settings, install and uninstall."""
import importlib.machinery, importlib.util, os, subprocess, sys, tempfile, time, unittest
from unittest import mock
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_exe
PROGRAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game-store-helper")
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("gsh", PROGRAM)
gsh = importlib.util.module_from_spec(importlib.util.spec_from_loader("gsh", loader)); loader.exec_module(gsh)

def picture(*cards, size=(552, 1120)):
    im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for box in cards: d.rounded_rectangle(box, 10, fill=(45, 46, 50))
    return im

class Picture(unittest.TestCase):
    def test_boxes(self):
        self.assertEqual(gsh.find_messages(picture())[1], [])
        self.assertEqual(gsh.find_messages(picture((24, 960, 513, 1075)))[1], [(24, 960, 514, 1076)])
        self.assertEqual(len(gsh.find_messages(picture((24, 960, 513, 1075), (24, 820, 513, 935)))[1]), 2)
    def test_specks(self):
        im = picture(); im.putpixel((5, 5), (255, 255, 255)); self.assertEqual(gsh.find_messages(im)[1], [])
    def test_shape(self):
        im = picture((24, 960, 513, 1075)); ImageDraw.Draw(im).rectangle((100, 990, 200, 1040), fill=(0, 0, 0))
        mask = gsh.make_shape(*gsh.find_messages(im))
        self.assertEqual(mask.getpixel((24, 960)), 0, "round corner"); self.assertEqual(mask.getpixel((150, 1010)), 255, "black inside"); self.assertEqual(mask.getpixel((300, 500)), 0)
        self.assertEqual(mask.getpixel((24, 1010)), 255)
    def test_dark_message_with_light_text(self):
        im = picture(); d = ImageDraw.Draw(im); d.rectangle((24, 960, 513, 1075), outline=(60, 60, 60)); d.rectangle((60, 1000, 200, 1012), fill=(255, 255, 255))
        mask = gsh.make_shape(*gsh.find_messages(im)); self.assertEqual(mask.crop((24, 960, 514, 1076)).getextrema(), (255, 255))
    def test_frame(self):
        self.assertTrue(gsh.black_frame(picture((24, 960, 513, 1075)))); self.assertFalse(gsh.black_frame(picture((0, 0, 552, 1120)))); self.assertFalse(gsh.black_frame(Image.new("RGB", (5, 5))))

class Icons(unittest.TestCase):
    def test_read(self):
        with tempfile.TemporaryDirectory() as t:
            exe = t + "/a.exe"; fake_exe.make(exe, (1, 2, 3), 128); im = gsh.read_icon(exe); self.assertEqual((im.size, im.getpixel((5, 5))), ((128, 128), (1, 2, 3, 255)))
            gsh.program_icon(exe, t + "/x/a.png"); self.assertEqual(Image.open(t + "/x/a.png").size, (128, 128))
    def test_damaged(self):
        """Damaged files must give a plain refusal, never a crash or an endless loop."""
        import random
        rnd = random.Random(7)
        with tempfile.TemporaryDirectory() as t:
            fake_exe.make(t + "/a.exe", size=32); good = open(t + "/a.exe", "rb").read(); refused = 0
            for i in range(3000):
                bad = bytearray(good)
                for _ in range(rnd.randint(1, 6)): bad[rnd.choice((rnd.randrange(128, 440), rnd.randrange(1024, 1400), rnd.randrange(len(bad))))] = rnd.randrange(256)
                if i % 5 == 0: del bad[rnd.randrange(len(bad)):]
                try: gsh.icons_in(bytes(bad))
                except gsh.ICON_ERRORS: refused += 1
            self.assertGreater(refused, 300)
            open(t + "/e.exe", "wb").close(); self.assertRaises(ValueError, gsh.read_icon, t + "/e.exe")
    def test_wide(self):
        d = gsh.icon_data(Image.new("RGBA", (300, 100), (9, 9, 9, 255))); self.assertEqual(d[2], 0); self.assertEqual(d[2 + 64 * 128 + 64], 0xff090909)

class Settings(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.ini = self.tmp.name + "/config.ini"; self.p = [mock.patch.object(gsh, "CONFIG", self.ini), mock.patch.object(gsh, "log", lambda *a: None)]
        for p in self.p: p.start()
    def tearDown(self):
        for p in self.p: p.stop()
        self.tmp.cleanup()
    def write(self, text): open(self.ini, "wb").write(text)
    def test_own_store(self):
        self.write(b"[My Store]\nprograms = MyStore.exe, helper.exe\ntitles = News\n[itch]\nenabled = no\n[Epic Games]\ntitles = Extra\n"); s = gsh.load_stores()
        self.assertEqual(s["My Store"], {"programs": ["mystore.exe", "helper.exe"], "always": [], "titles": ["News"]}); self.assertNotIn("itch", s); self.assertEqual(s["Epic Games"]["titles"], ["Notifications", "Extra"])
        self.assertEqual(gsh.STORES["Epic Games"]["titles"], ["Notifications"], "the built-in list must not change")
    def test_broken_file(self):
        for text in (b"no section\n", b"\xff\xfe\x00", b"[a", b"[a]\nx"): self.write(text); self.assertIn("GOG Galaxy", gsh.load_stores())
    def test_names_are_small_letters(self):
        for name, s in gsh.STORES.items():
            for p in s["programs"] + s.get("always", []): self.assertEqual(p, p.lower(), name); self.assertTrue(p.endswith(".exe"))
    def test_program_name(self):
        for shown, want in ((r"C:\Program Files\EA Games\EADesktop.exe", "eadesktop.exe"), ("Z:/games/GOG Galaxy Notifications Renderer.exe", "gog galaxy notifications renderer.exe"), ("C:\\\\A B\\\\upc.exe -x --dir=C:\\\\y\\\\z.txt".replace("\\\\", "\\"), "upc.exe"), ("/usr/bin/bash", "")):
            p = subprocess.Popen(["bash", "-c", f"exec -a '{shown}' sleep 5"])
            try:
                for _ in range(100):
                    if open(f"/proc/{p.pid}/cmdline").read().startswith(shown): break
                    time.sleep(.02)
                self.assertEqual(gsh.windows_program(p.pid), want)
            finally: p.kill(); p.wait()
        self.assertEqual(gsh.windows_program("x"), ""); self.assertEqual(gsh.windows_program(999999999), "")

class GamesFolder(unittest.TestCase):
    def test_ubisoft(self):
        for old in (None, "", "user:\n  x: 1\n", "misc:\n  a: b\nuser:\n  x: 1\n", "misc:\n  a: b\n  game_installation_path: C:/old/\n  c: d\n"):
            with tempfile.TemporaryDirectory() as t:
                p = t + "/drive_c/users/steamuser/AppData/Local/Ubisoft Game Launcher/settings.yaml"; os.makedirs(os.path.dirname(p))
                if old is not None: open(p, "w").write(old)
                self.assertTrue(gsh.set_games_folder("ubisoft", t)); new = open(p).read(); self.assertEqual(new.count("game_installation_path: G:/"), 1, new); self.assertEqual(new.count("misc:"), 1); self.assertNotIn("C:/old", new)
                for line in (old or "").splitlines():
                    if "old" not in line: self.assertIn(line, new.splitlines())

class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.home = self.tmp.name + "/my home"; os.makedirs(self.home + "/run")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}; self.env.update(HOME=self.home, XDG_RUNTIME_DIR=self.home + "/run", GSH_ALLOW_ROOT="1", DISPLAY=":987")
    def tearDown(self): self.run_it("stop"); self.tmp.cleanup()
    def run_it(self, *a): return subprocess.run([sys.executable, PROGRAM, *a], env=self.env, capture_output=True, text=True, timeout=60)
    def test_all(self):
        r = self.run_it("install"); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("Installed", r.stdout)
        entry = open(self.home + "/.config/autostart/game-store-helper.desktop").read(); self.assertIn(f'Exec="{self.home}/.local/share/game-store-helper/game-store-helper" run', entry)
        self.assertIn("yes (process", self.run_it("status").stdout); self.assertIn("already", self.run_it("start").stdout); self.assertNotEqual(self.run_it("run").returncode, 0)
        self.assertIn("Updated", self.run_it("install").stdout); self.assertEqual(self.run_it("add", "My Store", "MyStore.exe").returncode, 0); self.assertIn("My Store", self.run_it("status").stdout)
        self.assertNotEqual(self.run_it("add", "x", "../bad").returncode, 0)
        r = self.run_it("uninstall"); self.assertIn("Removed", r.stdout); left = [os.path.join(a, f) for a, _, fs in os.walk(self.home) for f in fs if not f.endswith(".lock")]
        self.assertEqual(left, [self.home + "/.config/game-store-helper/config.ini"]); self.assertIn("no ", self.run_it("status").stdout)
    def test_short_output(self):
        r = subprocess.run(["bash", "-c", f"'{sys.executable}' '{PROGRAM}' status | head -c 5"], env=self.env, capture_output=True, text=True); self.assertEqual(r.stderr, "")
    def test_other_folder(self):
        target = self.tmp.name + "/Apps/helper"; self.run_it("install", "--to", target); self.assertTrue(os.access(target + "/game-store-helper", os.X_OK)); open(target + "/keep.txt", "w").close()
        self.run_it("uninstall"); self.assertEqual(os.listdir(target), ["keep.txt"], "other files must stay")
    def test_foreign_file_stays(self):
        os.makedirs(self.home + "/.local/bin"); open(self.home + "/.local/bin/game-store-helper", "w").write("mine"); self.assertNotEqual(self.run_it("install").returncode, 0); self.assertEqual(open(self.home + "/.local/bin/game-store-helper").read(), "mine")

if __name__ == "__main__": unittest.main()
