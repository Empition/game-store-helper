#!/usr/bin/env python3
"""A pretend store window for the tests. Prints 'ready' and 'click x y'. Reads commands from the keyboard line by line."""
import argparse, select, sys, time
from Xlib import X, Xatom, display
from PIL import Image, ImageDraw

p = argparse.ArgumentParser()
p.add_argument("--cls", default="epicgameslauncher.exe"); p.add_argument("--title", default="")
p.add_argument("--at", default="100,100,440,300"); p.add_argument("--card", default="30,180,380,90")
p.add_argument("--managed", action="store_true"); p.add_argument("--skip", action="store_true"); p.add_argument("--fill", action="store_true")
p.add_argument("--pid", type=int)
a = p.parse_args()
d = display.Display(); s = d.screen()
x, y, w, h = map(int, a.at.split(","))
win = s.root.create_window(x, y, w, h, 0, s.root_depth, X.InputOutput, X.CopyFromParent, background_pixel=0,
                           override_redirect=0 if a.managed else 1, event_mask=X.ButtonPressMask | X.ExposureMask)
if a.cls: win.set_wm_class(a.cls, a.cls)
win.set_wm_name(a.title)
at = d.intern_atom
win.change_property(at("_MOTIF_WM_HINTS"), at("_MOTIF_WM_HINTS"), 32, [3, 62, 0, 0, 0])
win.set_wm_normal_hints(flags=0x1 | 0x4 | 0x2 | 0x8, min_width=0)
if a.pid: win.change_property(at("_NET_WM_PID"), Xatom.CARDINAL, 32, [a.pid])
if a.skip: win.change_property(at("_NET_WM_STATE"), Xatom.ATOM, 32, [at("_NET_WM_STATE_SKIP_TASKBAR")])
d.sync(); time.sleep(0.1)        # Wine also names its windows before it opens them
win.map(); d.sync()
gc = win.create_gc(); cards = []

def paint():
    win.clear_area(0, 0, 0, 0)
    if a.fill:
        win.put_pil_image(gc, 0, 0, Image.new("RGB", (w, h), (40, 90, 160)))
    for cx, cy, cw, ch, colour in cards:
        im = Image.new("RGB", (cw, ch), 0); dr = ImageDraw.Draw(im)
        dr.rounded_rectangle((0, 0, cw - 1, ch - 1), 10, fill=colour)
        dr.rectangle((cw // 2 - 20, 30, cw // 2 + 20, ch - 30), fill=(0, 0, 0))     # black inside the message must stay
        win.put_pil_image(gc, cx, cy, im)
    d.sync()

def add(text, colour=(200, 60, 40)):
    cards.append((*map(int, text.split(",")), colour)); paint()

if a.card: add(a.card)
print("ready", hex(win.id), flush=True)

while True:
    r, _, _ = select.select([sys.stdin, d.fileno()], [], [], 0.1)
    while d.pending_events():
        e = d.next_event()
        if e.type == X.ButtonPress: print("click", e.event_x, e.event_y, flush=True)
        elif e.type == X.Expose: paint()
    if sys.stdin in r:
        c = sys.stdin.readline().split()
        if not c or c[0] == "quit": break
        if c[0] == "clear": cards.clear(); paint()
        elif c[0] == "card": add(c[1], (40, 170, 90))
        elif c[0] == "unmap": win.unmap(); d.sync()
        elif c[0] == "map": win.map(); d.sync(); paint()
        elif c[0] == "move": win.configure(x=int(c[1]), y=int(c[2])); d.sync()
        elif c[0] == "size": w, h = int(c[1]), int(c[2]); win.configure(width=w, height=h); d.sync(); paint()
        elif c[0] == "fill": a.fill = True; paint()
        print("done", flush=True)
