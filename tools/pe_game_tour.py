"""Visit a list of places in the working copy of the game and take a screenshot of each.

Drives only the working-copy game window, and stops if that window loses focus.
The teleporter settings are put back when the tour ends.
"""
from argparse import ArgumentParser
from ctypes import Structure, WINFUNCTYPE, byref, c_long, create_string_buffer, create_unicode_buffer, sizeof, windll
from ctypes.wintypes import BOOL, DWORD, HWND, LPARAM
from hashlib import sha256
from pathlib import Path
from struct import pack
from time import sleep, time
import json
import re
import subprocess

from pe_simple_png import png
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
GAME = game_folder(ROOT)
user, kernel, gdi = windll.user32, windll.kernel32, windll.gdi32
for call in (user.GetDC, user.GetDlgItem, user.GetForegroundWindow, gdi.CreateCompatibleDC, gdi.CreateCompatibleBitmap, gdi.SelectObject):
    call.restype = HWND
KEYS = dict(escape=27, enter=13, up=38, down=40, space=32, walk=87, back=83, left=65, right=68, ctrl=162, k=75, num4=100, num6=102)


class Rect(Structure):
    _fields_ = [(n, c_long) for n in ("left", "top", "right", "bottom")]


class Point(Structure):
    _fields_ = [("x", c_long), ("y", c_long)]


def image_path(pid):
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    text, size = create_unicode_buffer(32768), DWORD(32768)
    ok = kernel.QueryFullProcessImageNameW(HWND(handle), 0, text, byref(size))
    kernel.CloseHandle(HWND(handle))
    return Path(text.value).resolve() if ok else None


class Game:
    def __init__(self, pid):
        if image_path(pid) != (GAME/"gta_sa.exe").resolve():
            raise SystemExit("That process is not the working copy of the game")
        self.pid = pid
        user.SetProcessDPIAware()

    def windows(self):
        found = []
        @WINFUNCTYPE(BOOL, HWND, LPARAM)
        def collect(h, _):
            owner = DWORD()
            user.GetWindowThreadProcessId(HWND(h), byref(owner))
            if owner.value == self.pid and user.IsWindowVisible(HWND(h)):
                title, kind = create_unicode_buffer(256), create_unicode_buffer(256)
                user.GetWindowTextW(HWND(h), title, 256)
                user.GetClassNameW(HWND(h), kind, 256)
                found.append((h, title.value, kind.value))
            return True
        user.EnumWindows(collect, 0)
        return found

    def window(self):
        match = [h for h, _, kind in self.windows() if kind.lower() == "grand theft auto san andreas"]
        if len(match) != 1:
            raise SystemExit(f"Expected one game window, found {self.windows()}")
        return HWND(match[0])

    def front(self):
        h = self.window()
        user.ShowWindowAsync(h, 5)
        user.SetForegroundWindow(h)
        sleep(.3)
        if user.GetForegroundWindow() != h.value:
            raise SystemExit("The game is not the front window; stopping")
        return h

    def press(self, *names, hold=.12):
        h = self.front()
        for name in names:
            if user.GetForegroundWindow() != h.value:
                raise SystemExit("The game lost focus; stopping")
            if name.startswith("mouse:"):  # turn the camera, for example mouse:400,-60
                dx, dy = map(int, name[6:].split(","))
                for _ in range(20):
                    user.mouse_event(1, round(dx/20), round(dy/20), 0, 0)
                    sleep(.02)
                sleep(.3)
                continue
            chord = name.split("+")
            for key in chord:
                code = KEYS[key]
                user.keybd_event(code, user.MapVirtualKeyW(code, 0), 1 if code in (38, 40) else 0, 0)
            sleep(hold)
            for key in reversed(chord):
                code = KEYS[key]
                user.keybd_event(code, user.MapVirtualKeyW(code, 0), 3 if code in (38, 40) else 2, 0)
            sleep(.45)

    def shot(self, path, shrink=2):
        h = self.front()
        box, at = Rect(), Point()
        user.GetClientRect(h, byref(box))
        user.ClientToScreen(h, byref(at))
        w, tall = box.right, box.bottom
        screen = user.GetDC(None)
        memory = gdi.CreateCompatibleDC(HWND(screen))
        bitmap = gdi.CreateCompatibleBitmap(HWND(screen), w, tall)
        gdi.SelectObject(HWND(memory), HWND(bitmap))
        gdi.BitBlt(HWND(memory), 0, 0, w, tall, HWND(screen), at.x, at.y, 0x00CC0020)
        data = create_string_buffer(w*tall*4)
        head = create_string_buffer(pack("<IiiHHIIiiII", 40, w, -tall, 1, 32, 0, 0, 0, 0, 0, 0), 44)
        gdi.GetDIBits(HWND(memory), HWND(bitmap), 0, tall, data, head, 0)
        gdi.DeleteObject(HWND(bitmap))
        gdi.DeleteDC(HWND(memory))
        user.ReleaseDC(None, HWND(screen))
        rows = []
        for y in range(0, tall-shrink+1, shrink):
            line = data.raw[y*w*4:(y+1)*w*4]
            row = bytearray(3*(w//shrink))
            for c in range(3):
                row[c::3] = line[2-c::4*shrink][:w//shrink]
            rows.append(row)
        path.parent.mkdir(parents=True, exist_ok=True)
        png(path, rows)
        return path


class Teleporter:
    """Borrow slot 1 of the installed teleporter and restore the file afterwards."""
    path = GAME/"CLEO/MapTeleporter.ini"

    def __enter__(self):
        self.original = self.path.read_bytes()
        known = json.loads((ROOT/"config/original_files.json").read_text("utf-8"))["CLEO/MapTeleporter.ini"][1]
        if sha256(self.original).hexdigest() != known:
            raise SystemExit("The teleporter settings were changed by someone else; not touching them")
        return self

    def set(self, x, y, z, angle):
        text = self.original
        section = re.search(rb"(?ms)^\[Teleport 1\][^\[]*", text)
        block = section[0]
        for key, value in ((b"X", x), (b"Y", y), (b"Z", z), (b"Angle", angle)):
            block, n = re.subn(rb"(?m)^("+key+rb"\s*=\s*)[-.\d]+", lambda m: m[1]+f"{value:.3f}".encode(), block)
            if n != 1:
                raise SystemExit("Unexpected teleporter settings")
        self.path.write_bytes(text[:section.start()]+block+text[section.end():])

    def __exit__(self, *_):
        self.path.write_bytes(self.original)


def accept_display(game):
    """Press OK on the display-selection dialog, keeping whatever is selected."""
    for h, title, _ in game.windows():
        if title == "Device Selection":
            button = user.GetDlgItem(HWND(h), 1)
            if button and user.IsWindowEnabled(HWND(button)):
                user.PostMessageW(HWND(h), 273, 1, HWND(button))


def launch(wait):
    started = time()
    process = subprocess.Popen([str(GAME/"gta_sa.exe")], cwd=GAME, creationflags=0x208)
    print("pid", process.pid, flush=True)
    log = GAME/"PECore.log"
    while time()-started < wait:
        sleep(2)
        if process.poll() is not None:
            raise SystemExit(f"The game closed early with code {process.returncode}")
        accept_display(Game(process.pid))
        if log.exists() and log.stat().st_mtime > started and "world init" in log.read_text("utf-8", "replace"):
            print("world ready after", round(time()-started), "s")
            return
    print("still loading; windows:", Game(process.pid).windows())


def begin(pid):
    """From the intro: skip to the menu, start a new game and close the welcome notice."""
    game = Game(pid)
    log = GAME/"PECore.log"
    sleep(12)
    game.press("enter")
    sleep(7)
    game.press("enter")
    started, retried = time(), False
    while "world init" not in log.read_text("utf-8", "replace"):
        if time()-started > 100:
            raise SystemExit("The world did not finish loading")
        if not retried and time()-started > 45:  # a long intro swallowed the first key
            game.press("enter")
            retried = True
        sleep(2)
    sleep(7)
    game.press("space")
    print("in the world")


def tour(pid, places, folder, settle):
    game = Game(pid)
    with Teleporter() as slot:
        for name, x, y, z, angle in places:
            slot.set(x, y, z, angle)
            game.press("ctrl+k", "down", "down", "space", "space", "down", "space")  # Custom locations, slot 1, load
            sleep(settle)
            print(game.shot(folder/f"{name}.png"), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    act = parser.add_subparsers(dest="action", required=True)
    one = act.add_parser("launch")
    one.add_argument("--wait", type=int, default=100)
    for name in ("look", "accept", "begin", "keys", "tour", "close"):
        sub = act.add_parser(name)
        sub.add_argument("pid", type=int)
        if name == "keys":
            sub.add_argument("keys", nargs="+")
            sub.add_argument("--hold", type=float, default=.12)
        if name != "close":
            sub.add_argument("--out", type=Path, default=ROOT/"analysis/regions/tour/look.png")
        if name == "tour":
            sub.add_argument("places", type=Path)
            sub.add_argument("--settle", type=float, default=7)
    args = parser.parse_args()
    if args.action == "launch":
        launch(args.wait)
    elif args.action == "tour":
        tour(args.pid, json.loads(args.places.read_text()), args.out, args.settle)
    else:
        game = Game(args.pid)
        if args.action == "close":
            user.PostMessageW(game.window(), 16, 0, 0)
        elif args.action == "begin":
            begin(args.pid)
        elif args.action == "accept":
            accept_display(game)
        else:
            if args.action == "keys":
                game.press(*args.keys, hold=args.hold)
            print(game.shot(args.out))
