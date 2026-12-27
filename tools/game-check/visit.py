"""Aimed screenshots as pe_region_views.py makes them, with the frame rate at each place: visit.py pid folder places.json"""
from time import sleep
import json
import sys

from common import fps, tour, views

seen = {}
take = tour.Game.shot


class Eye(views.Eye):
    def __init__(self, pid):
        super().__init__(pid)
        seen["eye"] = self


def shot(self, path, shrink=2):
    rates = []
    for _ in range(10):
        rates.append(fps(seen["eye"]))
        sleep(.1)
    print("   fps", round(sum(rates)/10), "player", [round(q, 1) for q in seen["eye"].place()])
    return take(self, path, shrink)


if __name__ == "__main__":
    tour.Game.shot, views.Eye = shot, Eye
    with open(sys.argv[3]) as f:
        places = json.load(f)
    views.main(int(sys.argv[1]), sys.argv[2], places)
