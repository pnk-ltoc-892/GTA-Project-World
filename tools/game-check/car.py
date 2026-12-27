"""Put the player in a car: car.py pid [x y z angle]     (with a place: go there and call up a hearse first)

The phrase must have no B in it: that key freezes the player in a pose (B again releases them).
"""
from time import sleep
import sys

from common import driving, key, tour, views

PHRASE = "WHERESTHEFUNERAL"


def main(pid, place=None):
    eye = views.Eye(pid)
    if place:
        x, y, z, angle = place
        if driving(eye):
            eye.press("enter")
            sleep(4)
        with tour.Teleporter() as teleporter:
            teleporter.set(x, y, z, angle)
            eye.press("ctrl+k", "down", "down", "space", "space", "down", "space")
            sleep(4)
        there = eye.place()
        if abs(there[0]-x)+abs(there[1]-y) > 40:
            raise SystemExit(f"The teleport landed at {[round(q) for q in there]}; look at the screen")
        eye.game.front()
        for letter in PHRASE:
            key(letter, True)
            sleep(.05)
            key(letter, False)
            sleep(.08)
        sleep(2.5)
    if not driving(eye):
        eye.press("enter")
        for _ in range(40):
            if driving(eye):
                break
            sleep(.25)
    sleep(1.5)
    if not driving(eye):
        raise SystemExit("Still on foot")
    print("in the car", [round(q, 1) for q in eye.place()])


if __name__ == "__main__":
    main(int(sys.argv[1]), tuple(map(float, sys.argv[2:6])) if len(sys.argv) > 5 else None)
