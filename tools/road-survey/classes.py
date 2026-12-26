"""Sort textures and links into kinds. Names plus how often traffic runs on them."""
from collections import Counter
import re

RAIL = re.compile(r"trax|traintr|railtrack|railway|train_?track|tramline|traxon")
TRACK = re.compile(r"dirttrack|dirttrax|mounttrail|dirt_?road|diroad|trail(?!er)|mudtrack|mudroad|tracksgrass|gravelroad|track_dirt|tyretrack")
NATURAL = re.compile(r"grass|farmland|crops|desert(?!.*road)|stones|sand|mud|plot|soil|dirt|rock|cliff|forest|bush|leaves|scrub|snow(?!.*road)|gryard|beach|gravel|desmud|bed|hedge|field|golf")
SHADOW = re.compile(r"shadow|shad\b|shade|alpha|_ao\b")
WALK = re.compile(r"kerb|curb|pave|sidew|side_?walk|sidelat|crazy|slab|flagst|tiles?\b|cobble|brick|pedtest\d_side|footpath|sidestreet|walk(?!.*cross)|sjmhoodlawn|kb_|plaza")
ROAD = re.compile(r"road|tar_|hiway|highway|freew|freeway|_rd\d|crossing_law|crosswalk|junction|asphalt|tarmac|street|slipway|snpedtest|rodovia|hwy|carpark|tarcustom")
WALL = re.compile(r"wall|concrete|conc|fence|barrier|railing|metal|bridge|girder|tunnel")


def kind(tex, votes):
    """road, track, rail, walk, natural, shadow, hard or other."""
    if SHADOW.search(tex):
        return "shadow"
    if RAIL.search(tex):
        return "rail"
    if TRACK.search(tex):
        return "track"
    if ROAD.search(tex) and not re.search(r"kerb|curb|side(?!.*road)|pave", tex):
        return "road"
    if NATURAL.search(tex):
        return "natural"
    if WALK.search(tex):
        return "walk"
    if votes.get(tex, 0) > 900:
        return "road"
    if WALL.search(tex):
        return "hard"
    return "other"


def tally(records):
    """Length of traffic link carried by each centre texture."""
    votes = Counter()
    for r in records:
        if "z" in r and r["right"]:
            votes[r["right"][0][0]] += r["length"]
    return votes
