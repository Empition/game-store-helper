#!/usr/bin/env python3
"""Tests of setup, open, check, repair and undo with a pretend umu-run and a pretend download."""
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); PROGRAM = os.path.join(HERE, "..", "game-store-helper")
# runs the program with a pretend download
START = f"""
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
l = importlib.machinery.SourceFileLoader('gsh', {PROGRAM!r}); g = importlib.util.module_from_spec(importlib.util.spec_from_loader('gsh', l)); l.exec_module(g)
def download(key, folder):
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, g.RECIPES[key]['file']); open(p, 'w').write('MZ'); return p
g.download = download; g.main()
"""
YML = """game:
  exe: /x/drive_c/Program Files/GOG Galaxy/GalaxyClient.exe
  prefix: /x
name: Meine GOG ăî
system:
  env:
    QSG_RHI_BACKEND: vulkan
wine:
  version: GE-Proton11-19
"""
class Stores(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.home = self.tmp.name + "/my home"; os.makedirs(self.home + "/bin"); os.makedirs(self.home + "/run")
        shutil.copy(HERE + "/fake_umu.sh", self.home + "/bin/umu-run"); self.log = self.home + "/umu.log"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
        self.env.update(HOME=self.home, XDG_RUNTIME_DIR=self.home + "/run", GSH_ALLOW_ROOT="1", DISPLAY=":987", FAKE_LOG=self.log, PATH=self.home + "/bin:" + os.environ["PATH"])
    def tearDown(self): self.tmp.cleanup()
    def go(self, *a, **k): return subprocess.run([sys.executable, "-c", START, *a], env=self.env, capture_output=True, text=True, timeout=120, **k)
    def lutris(self, text=YML):
        d = self.home + "/.local/share/lutris/games"; os.makedirs(d, exist_ok=True); p = d + "/gog-1.yml"; open(p, "w").write(text); return p
    def test_gog(self):
        r = self.go("setup", "GOG Galaxy"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn("Done. GOG Galaxy is in your start menu", r.stdout)
        p = self.home + "/.local/share/game-store-helper/stores/gog"; calls = open(self.log).read().splitlines()
        self.assertIn("wineboot -u", calls[0]); self.assertIn("winetricks -q corefonts mfc140", calls[1]); self.assertIn("setup_galaxy.exe /VERYSILENT", calls[2])
        self.assertIn("0 1 opengl", calls[0]); self.assertEqual(os.readlink(p + "/dosdevices/g:"), self.home + "/Games/GOG Galaxy")
        j = json.load(open(p + "/drive_c/ProgramData/GOG.com/Galaxy/config.json")); self.assertEqual((j["libraryPath"], j["x"]), ("G:\\", 1))
        self.assertIn(" open gog", open(self.home + "/.local/share/applications/game-store-helper-gog.desktop").read())
        r = self.go("open", "gog"); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("GalaxyClient.exe /runWithoutUpdating /deelevated", open(self.log).read().splitlines()[-1])
        self.assertRegex(self.go("check").stdout, r"GOG Galaxy +Game Store Helper +ok"); self.assertIn("already set up", self.go("setup", "gog").stderr)
    def test_installer_that_never_ends(self):
        r = self.go("setup", "battlenet", "--to", self.home + "/Apps", "--games", self.home + "/Spiele"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); p = self.home + "/Apps/battlenet"
        self.assertEqual(json.load(open(p + "/drive_c/users/steamuser/AppData/Roaming/Battle.net/Battle.net.config"))["Client"]["Install"]["DefaultInstallPath"], "G:/")
        self.assertEqual(subprocess.run(["pgrep", "-f", "Battle.net.exe$"], capture_output=True).stdout, b"", "nothing may be left open")
    def test_failed(self):
        self.env["FAKE_FAIL"] = "1"; r = self.go("setup", "gog"); self.assertNotEqual(r.returncode, 0); self.assertIn("was not installed", r.stderr); self.assertFalse(os.path.exists(self.home + "/.config/game-store-helper/stores.json"))
        del self.env["FAKE_FAIL"]; self.assertEqual(self.go("setup", "gog").returncode, 0, "a second try must work")
    def test_foreign_folder(self):
        os.makedirs(self.home + "/Apps/gog"); open(self.home + "/Apps/gog/mine", "w").close(); r = self.go("setup", "gog", "--to", self.home + "/Apps"); self.assertIn("is not empty", r.stderr); self.assertEqual(os.listdir(self.home + "/Apps/gog"), ["mine"])
    def test_names(self):
        self.assertIn("I do not know", self.go("setup", "abc").stderr); self.assertIn("not set up yet", self.go("open", "Battle.net").stderr); r = self.go("setup", input="9\n"); self.assertIn("Nothing was installed", r.stderr); self.assertIn("6  Amazon Games", r.stdout)
    def test_no_umu(self):
        os.remove(self.home + "/bin/umu-run"); self.assertIn("umu-launcher is missing", self.go("setup", "gog").stderr)
    def test_repair_and_undo(self):
        p = self.lutris(); self.assertIn("can be better: PROTON_NO_NTSYNC, PROTON_USE_XALIA", self.go("check").stdout); r = self.go("repair"); self.assertIn("Meine GOG ăî: repaired", r.stdout, r.stderr)
        t = open(p).read(); self.assertIn("QSG_RHI_BACKEND: vulkan", t, "a choice of the user stays"); self.assertIn("PROTON_NO_NTSYNC: '1'", t); self.assertIn("ăî", t); self.assertIn("Nothing to repair", self.go("repair").stdout); self.assertRegex(self.go("check").stdout, "Lutris +ok")
        self.assertIn("Restored", self.go("undo").stdout); self.assertEqual(open(p).read(), YML); self.assertIn("nothing to undo", self.go("undo").stdout)
    def test_dos_games(self):
        self.assertEqual(self.go("setup", "gog").returncode, 0); g = self.home + "/Games/GOG Galaxy"
        def make(name, text, dosbox=True):
            os.makedirs(f"{g}/{name}/DOSBOX" if dosbox else f"{g}/{name}"); p = f"{g}/{name}/x.conf"; open(p, "wb").write(text); return p
        a = make("Old [1]", b"[sdl]\r\nfullscreen=true\r\noutput=overlay\r\n"); b = make("Fine", b"output=surface\n"); c = make("No dosbox", b"output=overlay\n", False)
        self.assertIn("black picture", self.go("check").stdout); self.assertIn("Old [1]: repaired", self.go("repair").stdout); self.assertEqual(open(a, "rb").read(), b"[sdl]\r\nfullscreen=true\r\noutput=opengl\r\n")
        self.assertEqual((open(b, "rb").read(), open(c, "rb").read()), (b"output=surface\n", b"output=overlay\n")); self.go("undo"); self.assertIn(b"overlay", open(a, "rb").read())
        self.go("open", "gog"); self.assertIn(b"opengl", open(a, "rb").read(), "opening GOG repairs new games, too")
    def test_broken_lutris_files(self):
        for t in ("", "a: [", "game: 3", "game:\n  exe:\n", "- 1", "game:\n  exe: /x/GalaxyClient.exe\nsystem: null\n"): self.lutris(t); r = self.go("check"); self.assertEqual(r.returncode, 0, r.stderr); r = self.go("repair"); self.assertEqual(r.returncode, 0, r.stderr); self.go("undo")
if __name__ == "__main__": unittest.main()
