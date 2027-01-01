#!/usr/bin/env python3
"""Tests of setup, open, check, repair and undo with a pretend umu-run and a pretend download."""
import glob, hashlib, io, json, os, pathlib, shutil, sqlite3, subprocess, sys, tempfile, time, unittest, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); PROGRAM = os.path.join(HERE, "..", "game-store-helper")
# runs the program with a pretend download
START = f"""
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
l = importlib.machinery.SourceFileLoader('gsh', {PROGRAM!r}); g = importlib.util.module_from_spec(importlib.util.spec_from_loader('gsh', l)); l.exec_module(g)
def download(key, folder):
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, g.RECIPES[key]['file']); open(p, 'w').write('MZ'); return p
g.download = download
if os.environ.get('FAKE_GOG'):
    def get(url, limit):
        with open(os.path.join(os.environ['FAKE_GOG'], url.replace('/', '_')), 'rb') as f: return f.read()
    g.get_gog = get
if os.environ.get('FAKE_BREAK'):
    real = os.replace
    def replace(a, b):
        if str(b).endswith('selfupdate.json'): raise OSError('disk full')
        real(a, b)
    os.replace = replace
g.main()
"""
BASE = "https://content-system.gog.com/open_link/download?path=/open/galaxy/client"
VERSIONS = {"client": "2.1.13.83", "commservice": "2.1.1.90", "overlay": "2.0.26.22", "peer": "1.2.33.1", "updater": "2.1.13.83"}
def gog_log(versions=VERSIONS, error="Which gave the exit code -31."):
    s = "x Update is starting...\n" + "".join(f"x Parsed metadata of 1 files for component 'desktop-galaxy-{c}'. Remote version: {v}, channel: 'master'. URI: {BASE}\n" for c, v in versions.items())
    return s + "x File 'https://cfg.gog.com/changelogs/8/master/2.1.13/en-US.html.zip' downloaded.\n" + (f"x Could not launch Client data migration after update! Error Message: Failed upon the process ID 424. {error}\n" if error else "")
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
    def stuck_gog(self):
        """GOG after a failed update: the client is new, the updater went back to the old version."""
        self.assertEqual(self.go("setup", "gog").returncode, 0); c = self.home + "/.local/share/game-store-helper/stores/gog/drive_c"; d = c + "/ProgramData/GOG.com/Galaxy"
        self.web = self.home + "/web"; os.makedirs(self.web); os.makedirs(d + "/logs"); os.makedirs(d + "/redists/Web"); self.env["FAKE_GOG"] = self.web
        files = {"client": {"GalaxyClient.exe": b"MZ\n"}, "commservice": {"GalaxyCommunication.exe": b"new comm"}, "overlay": {"overlay/a.pak": b"new pak"}, "peer": {"peer/GalaxyPeer.dll": b"dll"}, "updater": {"GalaxyUpdater.exe": b"new updater", "web/x.json": b"new x"}}
        for part, content in files.items():
            items = []
            for name, data in content.items():
                b = io.BytesIO(); z = zipfile.ZipFile(b, "w"); z.writestr(os.path.basename(name), data); z.close(); res = f"{part}/{name}.zip"; open(self.web + "/" + (BASE + "/" + res).replace("/", "_"), "wb").write(b.getvalue())
                items.append({"path": name, "resource": res, "sha256": hashlib.sha256(data).hexdigest(), "size": 1})
            self.listing(part, {"version": VERSIONS[part], "baseURI": BASE, "files": items, "symlinks": []})
        for n, x in (("GalaxyUpdater.exe", "old updater"), ("GalaxyCommunication.exe", "old comm"), ("Web/x.json", "old x")): open(d + "/redists/" + n, "w").write(x)
        open(d + "/selfupdate.json", "w").write('{"prefetched__desktop-galaxy-clientVersion": "2.1.13.83"}'); open(d + "/logs/GalaxyUpdater-Normal.log", "w").write(gog_log()); return d
    def listing(self, part, data=None):
        p = self.web + "/" + f"https://cfg.gog.com/desktop-galaxy-{part}/8/master/files-windows.json".replace("/", "_")
        if data is None: return json.load(open(p))
        json.dump(data, open(p, "w"))
    def state(self, d): return {os.path.relpath(os.path.join(b, f), d): pathlib.Path(b, f).read_bytes() for b, _, fs in os.walk(d) for f in fs}
    def test_stuck_update(self):
        d = self.stuck_gog(); self.assertIn("update did not finish".replace("update", "its last update"), self.go("check").stdout)
        self.assertNotIn("update", self.go("repair", "epic").stdout); r = self.go("repair"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn("update finished (5 files)", r.stdout)
        s = self.state(d); self.assertEqual((s["redists/GalaxyUpdater.exe"], s["redists/GalaxyCommunication.exe"], s["redists/Web/x.json"], s["redists/overlay/a.pak"]), (b"new updater", b"new comm", b"new x", b"new pak")); self.assertNotIn("redists/web/x.json", s)
        j = json.loads(s["selfupdate.json"]); self.assertEqual({k: j[f"desktop-galaxy-{k}Version"] for k in VERSIONS}, VERSIONS); self.assertEqual((j["desktop-galaxy-peerChannel"], j["prefetched__desktop-galaxy-clientVersion"]), ("master", "2.1.13.83"))
        self.assertFalse(os.path.exists(d + "/game-store-helper-update")); self.assertIn("Nothing to repair", self.go("repair").stdout); self.assertNotIn("did not finish", self.go("check").stdout); self.assertIn("nothing to undo", self.go("undo").stdout)
        new = dict(VERSIONS, client="2.1.14.1"); open(d + "/logs/GalaxyUpdater-Normal.log", "a").write(gog_log(new)); self.assertIn("did not finish", self.go("check").stdout, "the next update is found, too")
        r = self.go("repair"); self.assertEqual(r.returncode, 1); self.assertIn("GOG has a newer version now", r.stdout)
    def test_stuck_update_on_open(self):
        d = self.stuck_gog(); r = self.go("open", "gog"); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(self.state(d)["redists/GalaxyUpdater.exe"], b"new updater"); self.assertIn("GalaxyClient.exe", open(self.log).read().splitlines()[-1])
        shutil.rmtree(self.web); open(d + "/selfupdate.json", "w").write("{}"); r = self.go("open", "gog"); self.assertEqual(r.returncode, 0, "without internet GOG opens anyway")
    def test_stuck_update_in_lutris(self):
        d = self.stuck_gog(); p = self.home + "/.local/share/game-store-helper/stores/gog"; os.remove(self.home + "/.config/game-store-helper/stores.json")
        self.lutris(YML.replace("prefix: /x", "prefix: " + p).replace("Meine GOG ăî", "Some game")); self.assertRegex(self.go("check").stdout, "GOG Galaxy +update")
        r = self.go("repair", "gog"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn("GOG Galaxy: update finished (5 files)", r.stdout); self.assertEqual(self.state(d)["redists/GalaxyUpdater.exe"], b"new updater")
    def test_healthy_updates_stay(self):
        d = self.stuck_gog(); log = d + "/logs/GalaxyUpdater-Normal.log"; few = {k: v for k, v in VERSIONS.items() if k != "peer"}
        for text in ("", gog_log(error=""), gog_log() + gog_log(error=""), gog_log(error="Which gave the exit code -310."), gog_log(few)):
            open(log, "w").write(text); before = self.state(d); self.assertIn("Nothing to repair", self.go("repair").stdout); self.assertEqual(self.state(d), before)
        os.remove(log); self.assertIn("Nothing to repair", self.go("repair").stdout)
    def test_update_fails_without_harm(self):
        d = self.stuck_gog(); before = self.state(d); good = self.listing("updater")
        def refused(why):
            r = self.go("repair"); self.assertEqual(r.returncode, 1, r.stdout + r.stderr); self.assertIn(why, r.stdout); self.assertIn("nothing was changed", r.stdout); self.assertEqual(self.state(d), before)
        def change(**k): x = json.loads(json.dumps(good)); x["files"][1].update(k); self.listing("updater", x)
        change(sha256="0" * 64); refused("is damaged")
        for bad in ("../../../evil.exe", "/etc/evil", "C:\\evil.exe", "..\\evil.exe", "a//b"): change(path=bad); refused("strange file name")
        os.symlink(self.home, d + "/redists/out"); change(path="out/evil.exe"); refused("outside the store"); os.remove(d + "/redists/out")
        change(resource="none.zip"); refused("Reason"); self.listing("updater", dict(good, baseURI="https://example.com/gog.com/")); refused("looks different")
        self.listing("updater", dict(good, baseURI="https://evil.com/.gog.com/")); refused("looks different"); self.listing("updater", {"version": "2.1.13.83"}); refused("Reason"); self.listing("updater", good)
        self.env["FAKE_BREAK"] = "1"; refused("disk full"); del self.env["FAKE_BREAK"]; self.assertEqual(self.go("repair").returncode, 0)
    # -- the automatic repair
    def pretend(self, *names):
        """Windows programs that run in GOG's folder."""
        ps = [subprocess.Popen(["bash", "-c", f"exec -a '{n if ':' in n else 'C:' + chr(92) + 'GOG' + chr(92) + n}' sleep 90"], env=dict(self.env, WINEPREFIX=self.gog), start_new_session=True) for n in names]
        self.addCleanup(lambda: [(p.kill(), p.wait()) for p in ps]); time.sleep(.4); return ps
    def messages(self):
        try: return open(self.home + "/notes").read().splitlines()
        except OSError: return []
    def auto(self, lutris=True):
        d = self.stuck_gog(); self.gog = self.home + "/.local/share/game-store-helper/stores/gog"; self.env["GSH_PAUSE"] = "0.3"
        for name, text in (("notify-send", 'echo "${@: -2:1} | ${@: -1}" >> "$HOME/notes"'), ("lutris", 'echo "$*" >> "$HOME/lutris.log"; [ $(wc -l < "$HOME/lutris.log") -ge 2 ] && WINEPREFIX="$GOG" exec -a "C:/GOG/GalaxyClient.exe" sleep 8')):
            open(f"{self.home}/bin/{name}", "w").write("#!/bin/bash\n" + text + "\n"); os.chmod(f"{self.home}/bin/{name}", 0o755)
        if lutris:
            os.remove(self.home + "/.config/game-store-helper/stores.json"); self.env["GOG"] = self.gog; y = YML.replace("prefix: /x", "prefix: " + self.gog)
            self.lutris(y.replace("game:", "game:\n  args: /command=runGame /gameId=1")); p = self.home + "/.local/share/lutris"; os.rename(p + "/games/gog-1.yml", p + "/games/a-game.yml"); self.lutris(y)
            db = sqlite3.connect(p + "/pga.db"); db.execute("CREATE TABLE games (id INTEGER, configpath TEXT)"); db.executemany("INSERT INTO games VALUES (?, ?)", ((9, "a-game"), (4, "gog-1"))); db.commit(); db.close()
        return d
    def test_auto(self):
        d = self.auto(); ps = self.pretend("GalaxyClient.exe", "GalaxyUpdater.exe", "python.exe", "winedevice.exe", "C:\\windows\\system32\\lsass.exe", "c:/windows/notepad.exe"); r = self.go("auto", "now"); self.assertEqual(r.returncode, 0, r.stderr)
        m = self.messages(); self.assertEqual(len(m), 2, m); self.assertRegex(m[0], "^Repairing GOG Galaxy .*closes now and opens again"); self.assertRegex(m[1], r"^GOG Galaxy is up to date \| The update is finished, version 2\.1\.13\.83\.$")
        self.assertTrue(all(p.poll() is not None for p in ps)); self.assertEqual(self.state(d)["redists/GalaxyUpdater.exe"], b"new updater")
        self.assertEqual(open(self.home + "/lutris.log").read().split(), ["lutris:rungameid/4"] * 2, "the store, not the game, and a second try"); self.go("auto", "now"); self.assertEqual(len(self.messages()), 2, "nothing more to do")
    def test_auto_waits_for_the_game(self):
        d = self.auto(); before = self.state(d); client, game = self.pretend("GalaxyClient.exe", "Cyberpunk2077.exe")
        p = subprocess.Popen([sys.executable, "-c", START, "auto", "now"], env=self.env, stdout=subprocess.DEVNULL); time.sleep(4)
        m = self.messages(); self.assertEqual(len(m), 1, m); self.assertIn("Please save and close your game", m[0]); self.assertEqual((client.poll(), game.poll(), self.state(d)), (None, None, before), "game and store stay open")
        game.kill(); game.wait(); self.assertEqual(p.wait(60), 0); m = self.messages(); self.assertEqual(len(m), 3, m); self.assertIn("is up to date", m[2]); self.assertEqual(self.state(d)["redists/GalaxyUpdater.exe"], b"new updater")
    def test_auto_when_closed_and_own_store(self):
        d = self.auto(lutris=False); self.go("auto", "now"); m = self.messages(); self.assertEqual(len(m), 2, m); self.assertNotIn("closes", m[0]); self.assertNotIn("GalaxyClient", open(self.log).read(), "it was closed, so it stays closed")
        self.assertEqual(self.state(d)["redists/GalaxyUpdater.exe"], b"new updater")
    def test_auto_without_internet(self):
        d = self.auto(); before = self.state(d); shutil.rmtree(self.web); self.pretend("GalaxyClient.exe"); self.go("auto", "now"); m = self.messages()
        self.assertRegex(m[-1], "^GOG Galaxy could not be repaired .*Nothing was changed"); self.assertEqual(self.state(d), before); self.assertTrue(os.path.exists(self.home + "/lutris.log"), "GOG opens again")
    def shortcut(self):
        """GOG in Lutris with a game, and a lock file that the last GOG left behind."""
        self.auto(); p = self.home + "/.local/share/lutris/pga.db"; db = sqlite3.connect(p); db.execute("ALTER TABLE games ADD COLUMN name TEXT"); db.execute("UPDATE games SET name = 'My ' || configpath"); db.commit(); db.close()
        open(self.home + "/bin/lutris", "w").write('#!/bin/bash\necho "$*" >> "$HOME/lutris.log"\n'); self.lock = self.gog + "/drive_c/ProgramData/GOG.com/Galaxy/lock-files/GalaxyClient.exe-galaxy-client.lock"
        os.makedirs(os.path.dirname(self.lock), exist_ok=True); open(self.lock, "w").write("328")
    def starts(self):
        try: return open(self.home + "/lutris.log").read().split()
        except OSError: return []
    def test_launch(self):
        self.shortcut(); r = self.go("launch", "lutris:rungameid/4"); self.assertEqual(r.returncode, 0, r.stderr); self.assertFalse(os.path.exists(self.lock), "old lock"); self.assertEqual(self.starts(), ["lutris:rungameid/4"]); self.assertIn("My gog-1 is starting", self.messages()[-1])
        self.assertEqual(self.go("launch", "lutris:rungameid/4").returncode, 0); self.assertEqual(len(self.starts()), 1, "a second click"); self.assertIn("already starting", self.messages()[-1])
        open(self.lock, "w").write("328"); self.pretend("python.exe"); self.go("launch", "lutris:rungameid/9"); self.assertTrue(os.path.exists(self.lock), "GOG is not closed: its lock stays"); self.assertEqual(self.starts()[1:], ["lutris:rungameid/9"])
        self.assertNotEqual(self.go("launch", "rm -rf /").returncode, 0); self.go("launch", "77"); self.assertEqual(self.starts()[2:], ["lutris:rungameid/77"], "not known to us: Lutris decides")
    def test_launch_hidden_store(self):
        self.shortcut(); client, = self.pretend("GalaxyClient.exe"); self.go("launch", "lutris:rungameid/4"); self.assertIsNotNone(client.poll(), "without a window it is closed"); self.assertEqual(self.starts(), ["lutris:rungameid/4"]); self.assertFalse(os.path.exists(self.lock))
    def test_launch_never_closes_a_game(self):
        self.shortcut(); client, game = self.pretend("GalaxyClient.exe", "Cyberpunk2077.exe"); self.go("launch", "lutris:rungameid/4"); self.assertIsNone(game.poll()); self.assertEqual(self.starts(), []); self.assertIn("could not be closed", self.messages()[-1])
    def test_launch_wants_closed_store(self):
        """Red Dead Redemption 2 from Epic hangs when Epic is already open. Other games are started as before."""
        self.shortcut(); link = "'\"com.epicgames.launcher://apps/b30%3A22a%3AHeather?action=launch&silent=true\"'"; f = glob.glob(self.home + "/.local/share/lutris/games/gog-1*.yml")[0]; y = open(f).read()
        def entry(link): open(f, "w").write(y.replace("game:\n", "game:\n  args: " + link + "\n", 1).replace("GOG Galaxy/GalaxyClient.exe", "Epic/EpicGamesLauncher.exe"))
        entry(link.replace("Heather", "Heatherfield")); epic, = self.pretend("EpicGamesLauncher.exe"); self.go("launch", "4"); self.assertIsNone(epic.poll(), "another game"); self.assertEqual(len(self.starts()), 1)
        os.remove(glob.glob(self.env.get("XDG_RUNTIME_DIR", "/nowhere") + "/game-store-helper-launch-4")[0]); entry(link); game, = self.pretend("Hogwarts.exe"); self.go("launch", "4")
        self.assertIsNone(epic.poll()); self.assertIsNone(game.poll()); self.assertEqual(len(self.starts()), 1, "never closes a game"); self.assertIn("was not started", self.messages()[-1])
        game.kill(); game.wait(); self.go("launch", "4"); self.assertIsNotNone(epic.poll(), "Epic is closed first"); self.assertEqual(len(self.starts()), 2)
    def test_launch_with_epic_open(self):
        """The link goes straight to the open Epic, and not through Lutris, which would wait until Epic is closed."""
        self.shortcut(); f = glob.glob(self.home + "/.local/share/lutris/games/gog-1*.yml")[0]; y = open(f).read(); link = "com.epicgames.launcher://apps/a1%3Ab2%3Ac3?action=launch&silent=true"
        open(f, "w").write(y.replace("game:\n", "game:\n  args: '\"" + link + "\"'\n", 1).replace("GOG Galaxy/GalaxyClient.exe", "Epic/EpicGamesLauncher.exe"))
        umu = self.home + "/bin/umu-run"; exe = self.gog + "/drive_c/Epic/EpicGamesLauncher.exe"
        open(umu, "w").write('#!/bin/bash\n[ $# = 1 ] && { sleep 60; exit; }\necho "$PROTON_VERB|$PROTONPATH|$WINEPREFIX|$*" >> "$HOME/umu2.log"\n'); os.chmod(umu, 0o755)
        epic, = self.pretend("EpicGamesLauncher.exe"); env = dict(self.env, WINEPREFIX=self.gog, PROTONPATH="/proton", PROTON_VERB="waitforexitandrun")
        first = subprocess.Popen(["bash", umu, exe], env=env, start_new_session=True); self.addCleanup(lambda: (os.killpg(first.pid, 9), first.wait())); time.sleep(.4)
        self.go("launch", "4"); time.sleep(.5); self.assertEqual(open(self.home + "/umu2.log").read(), f"runinprefix|/proton|{self.gog}|{exe} {link}\n"); self.assertEqual(self.starts(), []); self.assertIn("already open", self.messages()[-1])
        self.assertIsNone(epic.poll()); self.assertIsNone(first.poll())
    def test_shortcuts(self):
        d = self.home + "/Desktop"; os.makedirs(d); t = "[Desktop Entry]\nName=GOG ăî\nExec=env LUTRIS_SKIP_INIT=1 lutris lutris:rungameid/4\nTryExec=lutris\n"; o = "[Desktop Entry]\nExec=steam %U\n"
        open(d + "/gog.desktop", "w").write(t); os.chmod(d + "/gog.desktop", 0o755); open(d + "/steam.desktop", "w").write(o)
        self.assertIn("Changed now: 1", self.go("shortcuts", "on").stdout); n = open(d + "/gog.desktop").read(); self.assertIn(f'Exec="{self.home}/.local/bin/game-store-helper" launch lutris:rungameid/4\n', n); self.assertTrue(os.access(d + "/gog.desktop", os.X_OK)); self.assertEqual(open(d + "/steam.desktop").read(), o)
        self.assertIn("1 shortcuts", self.go("shortcuts").stdout); self.go("shortcuts", "off"); self.assertEqual(open(d + "/gog.desktop").read(), t)
        self.go("shortcuts", "on"); self.go("uninstall"); self.assertEqual(open(d + "/gog.desktop").read(), t, "after uninstall it must still work")
    def test_watch_removes_old_lock(self):
        self.shortcut(); ps = self.pretend("GalaxyClient.exe"); code = START.replace("g.main()", "") + f"""
import time
w = g.GogWatch(); w.clear_lock({self.gog!r}); print(os.path.exists({self.lock!r})); input(); time.sleep(.3); w.clear_lock({self.gog!r}); print(os.path.exists({self.lock!r}))
"""
        p = subprocess.Popen([sys.executable, "-c", code], env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); self.assertEqual(p.stdout.readline(), "True\n"); ps[0].kill(); ps[0].wait(); out = p.communicate("\n")[0]; self.assertEqual(out, "False\n")
    def test_auto_switch(self):
        self.assertIn("automatically", self.go("auto").stdout); self.assertIn("only when you type", self.go("auto", "off").stdout); self.assertIn("not automatic", self.go("status").stdout); self.assertNotIn("settings", self.go("status").stdout.split("Stores:")[1].splitlines()[0]); self.assertIn("automatically", self.go("auto", "on").stdout)
    def test_watch(self):
        d = self.auto(); code = START.replace("g.main()", "") + """
import time
calls = []
class P:
    def __init__(self, c, **k): calls.append(c[-2:])
    def poll(self): return 0
g.subprocess.Popen = P; w = g.GogWatch()
def look(n=1):
    for _ in range(n): w.next = 0; w.look()
    return len(calls)
log = sys.argv[1] + '/logs/GalaxyUpdater-Normal.log'
if sys.argv[2] == 'off': assert look(3) == 0; sys.exit()
assert look(5) == 1 and calls[0] == ['auto', 'now'], calls              # once, not again and again
w.seen[list(w.folders)[0] + ' again'] = 0; assert look(3) == 2           # an hour later
text = open(log).read(); open(log, 'w').write(text.replace('-31', '-3')); assert look(5) == 2      # healthy
os.utime(log, (1, 1)); open(log, 'a').write(text); assert look(5) == 3   # the next stuck update
os.remove(log); assert look(3) == 3
w.folders = 5; assert look() == 3                                        # a fault never stops the helper
"""
        text = pathlib.Path(d, "logs/GalaxyUpdater-Normal.log").read_text()
        for arg in ("on", "off"):
            open(d + "/logs/GalaxyUpdater-Normal.log", "w").write(text); self.go("auto", arg)
            r = subprocess.run([sys.executable, "-c", code, d, arg], env=self.env, capture_output=True, text=True, timeout=60); self.assertEqual(r.returncode, 0, r.stderr)
    def test_update_waits_for_open_store(self):
        d = self.stuck_gog(); before = self.state(d); p = subprocess.Popen(["sleep", "60"], env=dict(self.env, WINEPREFIX=self.home + "/.local/share/game-store-helper/stores/gog"))
        try: r = self.go("repair"); self.assertEqual(r.returncode, 1); self.assertIn("Close the store and its games completely", r.stdout); self.assertEqual(self.state(d), before)
        finally: p.kill(); p.wait()
    def test_broken_lutris_files(self):
        for t in ("", "a: [", "game: 3", "game:\n  exe:\n", "- 1", "game:\n  exe: /x/GalaxyClient.exe\nsystem: null\n"): self.lutris(t); r = self.go("check"); self.assertEqual(r.returncode, 0, r.stderr); r = self.go("repair"); self.assertEqual(r.returncode, 0, r.stderr); self.go("undo")
if __name__ == "__main__": unittest.main()
