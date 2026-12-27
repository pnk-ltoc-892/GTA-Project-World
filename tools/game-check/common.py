"""Shared by the in-game check scripts: folders, reading the running game, keys. They only read the game's memory."""
from pathlib import Path
from struct import unpack
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
os.chdir(ROOT)
import pe_game_tour as tour  # noqa: E402
import pe_region_views as views  # noqa: E402

DATA = ROOT/"analysis/game-check"  # routes and driving logs
SHOTS = ROOT/"analysis/regions/tour/drive"
PLAYER, FPS = 0xB6F5F0, 0xB7CB50  # GTA SA 1.0 US
STATE, VEHICLE, DRIVING = 0x530, 0x58C, 50


def number(eye, at):
    return unpack("<I", eye.read(at, 4))[0]


def fps(eye):
    return unpack("<f", eye.read(FPS, 4))[0]


def driving(eye):
    return number(eye, number(eye, PLAYER)+STATE) == DRIVING


def key(letter, down):
    tour.user.keybd_event(ord(letter), tour.user.MapVirtualKeyW(ord(letter), 0), 0 if down else 2, 0)
