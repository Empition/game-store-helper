#!/usr/bin/env python3
"""Tests without a desktop: the picture part, the settings, install and uninstall."""
import importlib.machinery, importlib.util, os, subprocess, sys, tempfile, time, unittest
from unittest import mock
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_exe, fake_shell32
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

class Tray(unittest.TestCase):
    """The repair of Epic's tray icon, in a pretend launcher that has a pretend shell32.dll in its memory."""
    def launcher(self, content, program=r"C:\Epic\EpicGamesLauncher.exe"):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); os.makedirs(tmp.name + "/x86_64-windows"); self.file = tmp.name + "/x86_64-windows/shell32.dll"
        with open(self.file, "wb") as f: f.write(content)
        p = subprocess.Popen([program, fake_shell32.__file__, self.file], executable=sys.executable, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdin.close(), p.stdout.close())); self.assertEqual(p.stdout.readline(), "ready\n"); return p
    def code(self, p): p.stdin.write("\n"); p.stdin.flush(); return bytes.fromhex(p.stdout.readline())
    def watch(self, on=True):
        w = gsh.TrayWatch(); lines = []
        with mock.patch.object(gsh, "log", lambda *a: lines.append(" ".join(map(str, a)))), mock.patch.object(gsh, "switched_on", lambda n: on):
            for _ in range(3): w.next = 0; w.look()
        return lines
    def test_repair(self):
        p = self.launcher(fake_shell32.dll()); lines = self.watch(); self.assertEqual(len([x for x in lines if "repaired" in x]), 1, lines)
        code = self.code(p); self.assertEqual(code[:24].hex(), "48c7020000000048b818000000180000004889420831c0c3"); self.assertEqual(code[24:96], fake_shell32.STUB[24:96])
        with open(self.file, "rb") as f: self.assertEqual(f.read(), fake_shell32.dll(), "the file must stay as it is")
        self.assertEqual(gsh.repair_tray(p.pid), "done before")
    def test_it_runs(self):
        """The 24 bytes, run by the processor: they must fill in the place and return 0."""
        import ctypes, mmap, platform
        if platform.machine() != "x86_64": self.skipTest("only for x86-64")
        p = self.launcher(fake_shell32.dll()); gsh.repair_tray(p.pid); code = self.code(p)[:24]
        m = mmap.mmap(-1, 4096, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC); m.write(bytes.fromhex("4889f2") + code)      # Linux gives the second value in rsi, Windows in rdx
        rect = (ctypes.c_int32 * 6)(*[7] * 6); at = ctypes.addressof(ctypes.c_char.from_buffer(m))
        self.assertEqual(ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(at)(None, ctypes.addressof(rect)), 0); self.assertEqual(list(rect), [0, 0, 24, 24, 7, 7])
    def test_left_alone(self):
        for content, word in ((fake_shell32.dll(b"\x55\x48\x89\xe5" + b"\x31\xc0\x5d\xc3" * 30), "left alone"), (fake_shell32.dll(name=b"SomethingElseOfThatSize"), "missing"), (b"MZ" + bytes(0x2fff), "not a 64-bit")):
            p = self.launcher(content); before = self.code(p); lines = self.watch(); self.assertEqual(len([x for x in lines if word in x]), 1, (word, lines)); self.assertEqual(self.code(p), before); p.kill(); p.wait()
    def test_others_and_off(self):
        p = self.launcher(fake_shell32.dll(), r"C:\Games\Game.exe"); self.assertEqual(self.watch(), []); self.assertEqual(self.code(p)[:24], fake_shell32.STUB[:24])
        q = self.launcher(fake_shell32.dll()); self.assertEqual(self.watch(on=False), []); self.assertEqual(self.code(q)[:24], fake_shell32.STUB[:24])

class WindowNumbers(unittest.TestCase):
    def test_number_given_out_again(self):
        """X11 uses the number of a closed window again. The new window must not get the picture of the old one."""
        class Helper:
            root, pid = "root", [10]
            class d:
                create_resource_object = staticmethod(lambda kind, number: number)
            def prop(self, w, name): return [7] if name == "_NET_CLIENT_LIST" else self.pid
        h = Helper(); watch = gsh.IconWatch(h); seen = []; watch.repair = lambda w, k: seen.append(k["data"])
        watch.look(); watch.windows[7].update(since=-9, data="picture of the old game"); watch.next = 0; watch.look(); self.assertEqual(seen, ["picture of the old game"])
        h.pid = [11]; watch.next = 0; watch.look(); self.assertIsNone(watch.windows[7]["data"]); watch.windows[7]["since"] = -9; watch.next = 0; watch.look(); self.assertEqual(seen[1:], [None])

class Screens(unittest.TestCase):
    """The free area of every screen, for many kinds of desks. No real screen is needed."""
    def test_sizes_and_heights(self):
        for monitors, areas in (
            ([(0, 268, 2560, 1440), (2560, 0, 2560, 1440)], [(0, 268, 2560, 1384), (2560, 0, 2560, 1384)]),                          # the second screen hangs higher
            ([(0, 0, 3840, 2160), (3840, 540, 1920, 1080)], [(0, 0, 3840, 2116), (3840, 540, 1920, 1080)]),                          # 4K and Full HD, a bar on one only
            ([(0, 0, 1080, 1920), (1080, 400, 3440, 1440), (4520, 0, 1920, 1200)], [(0, 30, 1080, 1890), (1140, 400, 3380, 1440), (4520, 0, 1920, 1156)]),   # upright, ultra-wide, three screens, bars at the top, left and bottom
            ([(1920, 0, 1920, 1080), (0, 0, 1920, 1080)], [(1920, 0, 1920, 1036), (0, 0, 1920, 1036)])): self.assertEqual(gsh.fit_areas(monitors, areas), areas)
    def test_scaled_picture(self):
        """150 % and 200 %: the desktop counts in larger units than X11."""
        self.assertEqual(gsh.fit_areas([(0, 0, 3840, 2160), (3840, 0, 3840, 2160)], [(0, 0, 2560, 1396), (2560, 0, 2560, 1440)]), [(0, 0, 3840, 2094), (3840, 0, 3840, 2160)])
        self.assertEqual(gsh.fit_areas([(0, 0, 3840, 2160), (3840, 400, 2560, 1440)], [(0, 0, 1920, 1036), (1920, 200, 1280, 676)]), [(0, 0, 3840, 2072), (3840, 400, 2560, 1352)])
    def test_nonsense_is_refused(self):
        for areas in ([(0, 0, 100, 100), (0, 0, 5, 5)], [(0, 0, 0, 0), (0, 0, 0, 0)], [(5000, 0, 1920, 1080), (0, 0, 1920, 1080)]): self.assertIsNone(gsh.fit_areas([(0, 0, 1920, 1080), (1920, 0, 1920, 1080)], areas))
    def test_from_bars(self):
        bar = lambda **k: [k.get(n, 0) for n in ("left", "right", "top", "bottom", "ly1", "ly2", "ry1", "ry2", "tx1", "tx2", "bx1", "bx2")]
        desk = [(0, 268, 2560, 1440), (2560, 0, 2560, 1440)]
        self.assertEqual(gsh.areas_from_bars((5120, 1708), desk, [bar(bottom=40, bx1=0, bx2=2559), bar(bottom=268 + 40, bx1=2560, bx2=5119)]), [(0, 268, 2560, 1400), (2560, 0, 2560, 1400)])
        self.assertEqual(gsh.areas_from_bars((5120, 1708), desk, [bar(top=30, tx1=2560, tx2=5119), bar(left=60, ly1=268, ly2=1707)]), [(60, 268, 2500, 1440), (2560, 30, 2560, 1410)])
        self.assertEqual(gsh.areas_from_bars((5120, 1708), desk, []), desk)

class Memory(unittest.TestCase):
    """Stores next to the clock are squeezed, games never. The control groups are pretend folders here."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.home, self.group = tmp.name + "/home", tmp.name + "/group"; os.mkdir(self.home); os.mkdir(self.group)
        class Desk: stores = gsh.load_stores()
        self.m = gsh.MemoryWatch(Desk()); self.window, self.lines, self.started = False, [], []; self.m.has_window = lambda pids: self.window; self.now = 1000.0
        self.g = {"home": self.home, "since": self.now, "cpu": None, "next": 0, "worker": None, "squeezed": 0, "after": 0, "name": "epicgameslauncher.exe", "windows": None, "store": "Epic Games", "pids": {1}, "pure": True}
        self.put(anon=1500, cpu=0); self.swap = 7 << 30
        class Worker:
            def __init__(w, *a, **k): w.command, w.over, w.killed = a[0], None, False; self.started.append(w)
            def poll(w): return w.over
            def terminate(w): w.killed = True
        for name, new in (("log", lambda *a: self.lines.append(" ".join(map(str, a)))), ("switched_on", lambda n: True), ("swap_free", lambda: self.swap)):
            x = mock.patch.object(gsh, name, new); x.start(); self.addCleanup(x.stop)
        x = mock.patch.object(gsh.subprocess, "Popen", Worker); x.start(); self.addCleanup(x.stop)
    def put(self, anon, cpu):
        open(self.group + "/memory.stat", "w").write(f"anon {anon << 20}\nfile 5\n"); open(self.group + "/cpu.stat", "w").write(f"usage_usec {int(cpu * 1e6)}\nuser_usec 1\n")
    def wait(self, seconds, cpu=0.0):
        for _ in range(int(seconds / 5)): self.now += 5; used = gsh.group_number(self.group, "cpu.stat", "usage_usec") / 1e6 + cpu * 5; self.put(gsh.group_number(self.group, "memory.stat", "anon") >> 20, used); self.m.judge(self.group, self.g, self.now)
    def test_squeeze_once(self):
        self.wait(25); self.assertEqual(len(self.started), 0, "not at once"); self.wait(10, cpu=0.1); self.assertEqual(len(self.started), 1); self.assertEqual(self.started[0].command[2:], ["shrink", "now", self.group])
        self.put(60, 1); self.started[0].over = 0; self.wait(1200); self.assertEqual(len(self.started), 1, "once is enough"); self.assertIn("1500 MB, now 60 MB", self.lines[0])
        self.put(900, 1); self.wait(5); self.assertEqual(len(self.started), 2, "grown again")
    def test_window_stops_it(self):
        self.window = True; self.wait(300); self.assertEqual(self.started, []); self.window = False; self.wait(35); self.assertEqual(len(self.started), 1); self.window = True; self.wait(5); self.assertTrue(self.started[0].killed)
    def test_work_swap_and_foreign_program(self):
        self.wait(300, cpu=0.5); self.assertEqual(self.started, [], "a download is going on")
        for n in range(20): open(self.group + "/io.stat", "w").write(f"259:0 rbytes=1 wbytes={n * 20000000} rios=1\n253:1 wbytes=5\n"); self.wait(5)
        self.assertEqual(self.started, [], "it writes a lot"); self.swap = 1 << 30; self.wait(300); self.assertEqual(self.started, [], "no room"); self.swap = 7 << 30; self.g["pure"] = False; self.wait(300); self.assertEqual(self.started, [])
    def test_game_leaves(self):
        names = {"11": "epicgameslauncher.exe", "12": "kingdomcome.exe", "13": "msedgewebview2.exe", "14": "galaxyclient helper.exe", "15": "python.exe", "16": ""}; moved = []
        open(self.group + "/cgroup.procs", "w").write("\n".join(names)); real = open
        def spy(path, mode="r", **k):
            f = real(path, mode, **k)
            if path == self.home + "/cgroup.procs": write = f.write; f = mock.MagicMock(wraps=f); f.__enter__.return_value.write = lambda t: (moved.append(t), write(t))
            return f
        with mock.patch.object(gsh, "windows_program", lambda p: names[str(p)]), mock.patch("builtins.open", spy), mock.patch.object(self.m, "mine", lambda p, n: n in self.m.names or n in gsh.STORE_PARTS or n == "msedgewebview2.exe"): self.m.sort_out(self.group, self.g)
        self.assertEqual(moved, ["12", "15", "16"]); self.assertEqual(self.g["pids"], {11, 13, 14}); self.assertTrue(self.g["pure"])
    def test_helper_starts_again(self):
        old = "/sys/fs/cgroup/user.slice/app.slice/app-store-helper-77.scope"
        with mock.patch.object(gsh, "group_of", lambda p: "/sys/fs/cgroup/user.slice/app.slice/app-lutris.scope"): self.m.new_group(os.getpid(), old, 5)
        self.assertEqual(self.m.groups[old]["home"], "/sys/fs/cgroup/user.slice/app.slice/app-lutris.scope")
        with mock.patch.object(gsh, "group_of", lambda p: old): self.m.new_group(os.getpid(), old, 5)
        self.assertEqual(self.m.groups[old]["home"], "/nowhere")
    def test_late_parts_come_in(self):
        """A browser part that is still in the old group is brought in, a game and a part of another store are not."""
        names = {"1": "epicgameslauncher.exe", "2": "msedgewebview2.exe", "3": "game.exe", "4": "galaxyclient helper.exe"}; where = {"1": "G", "2": self.home, "3": self.home, "4": "/other"}; moved = []
        self.m.groups["G"] = self.g
        with mock.patch.object(gsh.os, "listdir", lambda p: [*names, "self"]), mock.patch.object(gsh, "windows_program", lambda p: names[p]), mock.patch.object(gsh, "group_of", lambda p: where[p]), \
             mock.patch.object(gsh, "move", lambda p, f: moved.append((p, f)) or True), mock.patch.object(self.m, "mine", lambda p, n: n != "game.exe"):
            for now in (10, 10.4, 16, 17): self.m.find(now)
        self.assertEqual(moved, [("2", "G")]); self.assertEqual(set(self.m.seen.values()), {None})
    def test_two_stores_from_one_lutris(self):
        """Seen on a real PC: parts of GOG landed in the group of Epic, because one Lutris had started both."""
        names = {"1": "epicgameslauncher.exe", "2": "galaxyclient.exe", "5": "msedgewebview2.exe", "6": "qtwebengineprocess.exe", "7": "msedgewebview2.exe"}; where = {"1": "E", "2": "G", "5": self.home, "6": self.home, "7": self.home}
        windows = {"5": "/epic", "6": "/gog", "7": "/other"}; moved = []; self.m.groups = {"E": dict(self.g, windows="/epic"), "G": dict(self.g, windows="/gog")}
        with mock.patch.object(gsh.os, "listdir", lambda p: [*names]), mock.patch.object(gsh, "windows_program", lambda p: names[p]), mock.patch.object(gsh, "group_of", lambda p: where[p]), mock.patch.object(gsh, "windows_of", lambda p: windows[p]), \
             mock.patch.object(gsh, "move", lambda p, f: moved.append((p, f)) or where.update({p: f}) or True), mock.patch.object(self.m, "mine", lambda p, n: True): self.m.find(10)
        self.assertEqual(sorted(moved), [("5", "E"), ("6", "G")])
    def test_one_store_one_group(self):
        """Seen on a real PC: Ubisoft Connect got three groups, and two of them had no window."""
        names = {"1": "upc.exe", "2": "uplaywebcore.exe", "3": "uplaywebcore.exe", "4": "epicgameslauncher.exe"}; where = dict.fromkeys(names, self.home); moved = []; made = []
        windows = {"1": "/ubi", "2": "/ubi", "3": "/second ubi", "4": "/ubi"}
        def new(pid, home, now): made.append(pid); where[pid] = "N" + pid; self.m.groups["N" + pid] = dict(self.g, home=home, windows=windows[pid], store=self.m.store_of(names[pid]))
        with mock.patch.object(gsh.os, "listdir", lambda p: [n for n in names if n in shown]), mock.patch.object(gsh, "windows_program", lambda p: names[p]), mock.patch.object(gsh, "group_of", lambda p: where[p]), mock.patch.object(gsh, "windows_of", lambda p: windows[p]), \
             mock.patch.object(gsh, "move", lambda p, f: moved.append((p, f)) or where.update({p: f}) or True), mock.patch.object(self.m, "new_group", new):
            for shown in ("1", "12", "123", "1234"): self.m.find(10)
        self.assertEqual(moved, [("2", "N1")]); self.assertEqual(made, ["1", "3", "4"])
    def test_which_windows(self):
        for given, want in (("/tmp/a/pfx", "/tmp/a"), ("/tmp/a", "/tmp/a")):
            p = os.posix_spawn("/bin/sleep", ["sleep", "30"], dict(os.environ, WINEPREFIX=given)); self.addCleanup(lambda p=p: (os.kill(p, 9), os.waitpid(p, 0))); time.sleep(0.1); self.assertEqual(gsh.windows_of(p), want)
        self.assertIsNone(gsh.windows_of(99999999))
    def test_whose_browser(self):
        for name, mine in (("EpicGamesLauncher.exe", True), ("SomeGame.exe", False)):
            p = subprocess.__dict__["run"] and os.posix_spawn("/bin/sh", ["sh", "-c", "sleep 30; :", "--webview-exe-name=" + name], os.environ); self.addCleanup(lambda p=p: (os.kill(p, 9), os.waitpid(p, 0))); time.sleep(0.2); self.assertEqual(self.m.mine(p, "msedgewebview2.exe"), mine)
        self.assertTrue(self.m.mine(1, "epicgameslauncher.exe")); self.assertFalse(self.m.mine(1, "steam.exe")); self.assertFalse(self.m.mine(1, "wineserver")); self.assertFalse(self.m.mine(1, "rdr2.exe"))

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
