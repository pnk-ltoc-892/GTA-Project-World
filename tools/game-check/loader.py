"""What the running game is loading, once a second: loader.py pid [seconds]. It only reads the game's memory.

If the world stops drawing while people still walk about, the loader hangs: "waiting" stays above zero and the same
model numbers stay in "loading".
"""
from struct import unpack
from time import sleep
import sys

from common import number, views

WAITING, USED, ALLOWED, CHANNELS, SIZE = 0x8E4CB8, 0x8E4CB4, 0x8A5A80, 0x8E4A60, 0x98  # GTA SA 1.0 US


def look(eye):
    loading = [m for c in (0, 1) for m in unpack("<16i", eye.read(CHANNELS+SIZE*c, 64)) if m != -1]
    return number(eye, WAITING), number(eye, USED) >> 20, number(eye, ALLOWED) >> 20, loading


if __name__ == "__main__":
    eye, last, same, worst = views.Eye(int(sys.argv[1])), None, 0, 0
    for _ in range(int(sys.argv[2]) if len(sys.argv) > 2 else 30):
        waiting, used, allowed, loading = look(eye)
        same = same+1 if waiting and (waiting, loading) == last else 0
        if same > worst:
            worst, stuck = same, loading
        last = waiting, loading
        sleep(1)
    print(f"memory {used} of {allowed} MB, waiting {waiting}, longest without progress {worst} s", stuck if worst > 5 else "")
