"""Build the inspection carpet: a CLEO script for flying anywhere on the full map.

It replaces the old carpet (CLEO/ff.cs), which turned back at 3,500 units and could not hold a height.
Only the working copy is changed. "restore" puts the original script back from game/.

  O start or land, mouse steer, W fly where you look, S back and down, A D sideways, Space up, Q down, Shift fast, E slow, J next checkpoint
"""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack
import json

from pe_prototype_patch import atomic_write, digest, walk_file
from pe_original import original_file
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = "CLEO/ff.cs"
SPEED, FAST, SLOW = 60., 250., 12.  # units a second
CARPET, TIME_STEP = 1642, 0xB7CB5C  # beach towel model; frame length in 1/50 s
# First camera's position and its recent history in GTA SA 1.0. They move with the carpet, because the
# camera otherwise lags behind and swings the flying direction round.
CAMERA = [0xB6F028+offset for offset in (0x2BC, 0x310, 0x31C, 0x34C, 0x358, 0x364, 0x370)]+[0x8CCC3C]

MOUSE_LOOK = 0xB6EC2E  # the game's "mouse turns the camera" switch; put back on landing
LEVEL = .12  # looking within about 7 degrees of level flies level


class Script:
    """Just enough of an assembler for one CLEO script."""

    def __init__(self, names):
        self.ids, self.data, self.labels, self.jumps, self.vars = names, bytearray(), {}, [], {}

    def var(self, name):
        slot = self.vars.setdefault(name, len(self.vars))
        if slot > 31:
            raise ValueError("Too many script variables")
        return b"\3"+pack("<H", slot)

    def value(self, v):
        if v is None:
            return b"\0"  # end of a variable argument list
        if isinstance(v, float):
            return b"\6"+pack("<f", v)
        if isinstance(v, int):
            return b"\4"+pack("<b", v) if -128 <= v < 128 else b"\5"+pack("<h", v) if -32768 <= v < 32768 else b"\1"+pack("<i", v)
        if v.startswith("@"):
            return self.var(v[1:])
        text = v[1:].encode("ascii") if v.startswith("'") else None
        if text is None or len(text) > 120:
            raise ValueError(f"Bad argument {v!r}")
        return b"\x0e"+bytes([len(text)])+text

    def op(self, name, *args, no=False):
        self.data += pack("<H", self.ids[name] | (0x8000 if no else 0))
        for a in args:
            self.data += self.value(a)

    def label(self, name):
        if name in self.labels:
            raise ValueError("Duplicate label "+name)
        self.labels[name] = len(self.data)

    def jump(self, label, name="GOTO"):
        self.data += pack("<H", self.ids[name])+b"\1"
        self.jumps.append((len(self.data), label))
        self.data += bytes(4)

    def unless(self, label, *conditions):
        """Jump to label unless every condition holds. A leading '!' negates one."""
        self.op("IF", len(conditions)-1)
        for name, *args in conditions:
            self.op(name.lstrip("!"), *args, no=name.startswith("!"))
        self.jump(label, "GOTO_IF_FALSE")

    def finish(self):
        for at, label in self.jumps:
            self.data[at:at+4] = pack("<i", -self.labels[label])
        return bytes(self.data)


def commands(root):
    found = {}
    for extension in json.loads(original_file(root, "CLEO/.config/sa.json").read_text("utf-8"))["extensions"]:
        for c in extension["commands"]:
            found.setdefault(c["name"], int(c["id"], 16))
    return found


def build(names, checkpoints):
    s = Script(names)
    op, unless, label, jump = s.op, s.unless, s.label, s.jump
    key = lambda k: ("IS_KEY_PRESSED", k if isinstance(k, int) else ord(k.upper()))
    copy, add = "SET_LVAR_FLOAT_TO_LVAR_FLOAT", "ADD_FLOAT_LVAR_TO_FLOAT_LVAR"
    take, times = "SUB_FLOAT_LVAR_FROM_FLOAT_LVAR", "MULT_FLOAT_LVAR_BY_FLOAT_LVAR"
    more, number = "IS_FLOAT_LVAR_GREATER_THAN_FLOAT_LVAR", "SET_LVAR_FLOAT"

    def place(z):
        """Move the player, and the camera by the same amount."""
        for old, new in (("@ox", "@x"), ("@oy", "@y"), ("@oz", z)):
            op(copy, "@"+old[2]+"shift", new)
            op(take, "@"+old[2]+"shift", old)
        for address in CAMERA:
            for n, axis in enumerate("xyz"):
                op("READ_MEMORY", address+4*n, 4, 0, "@c")
                op(add, "@c", f"@{axis}shift")
                op("WRITE_MEMORY", address+4*n, 4, "@c", 0)
        op("SET_CHAR_COORDINATES", "@me", "@x", "@y", z)
        for old, new in (("@ox", "@x"), ("@oy", "@y"), ("@oz", z)):
            op(copy, old, new)

    s.data += pack("<H", names["SCRIPT_NAME"])+b"\x0e\4FLYC"
    op("SET_LVAR_INT", "@next", 0)

    label("idle")
    op("WAIT", 0)
    unless("idle", ("IS_PLAYER_PLAYING", 0), key("o"))
    op("GET_PLAYER_CHAR", 0, "@me")
    op("GET_AREA_VISIBLE", "@area")
    unless("idle", ("IS_PLAYER_CONTROL_ON", 0), ("IS_INT_LVAR_EQUAL_TO_NUMBER", "@area", 0), ("!IS_CHAR_IN_ANY_CAR", "@me"))
    op("REQUEST_ANIMATION", "'BEACH")
    op("REQUEST_MODEL", CARPET)
    label("loading")
    op("WAIT", 0)
    unless("loading", ("HAS_ANIMATION_LOADED", "'BEACH"), ("HAS_MODEL_LOADED", CARPET))
    unless("idle", ("IS_PLAYER_PLAYING", 0), ("!IS_CHAR_IN_ANY_CAR", "@me"))
    op("GET_CHAR_COORDINATES", "@me", "@x", "@y", "@z")
    op("ADD_VAL_TO_FLOAT_LVAR", "@z", -1.)  # setting a position adds 1 to the height
    for old, new in (("@ox", "@x"), ("@oy", "@y"), ("@oz", "@z")):
        op(copy, old, new)
    op("ADD_VAL_TO_FLOAT_LVAR", "@z", 2.)
    op("FREEZE_CHAR_POSITION", "@me", 1)
    op("READ_MEMORY", MOUSE_LOOK, 1, 0, "@mouse")
    op("SET_CHAR_COLLISION", "@me", 0)
    op("CREATE_OBJECT_NO_OFFSET", CARPET, "@x", "@y", "@z", "@carpet")
    op("SET_OBJECT_SCALE", "@carpet", 2.)
    op("SET_OBJECT_COLLISION", "@carpet", 0)
    op("ATTACH_OBJECT_TO_CHAR", "@carpet", "@me", 0., 0., -1., 0., 0., 0.)
    op("MARK_MODEL_AS_NO_LONGER_NEEDED", CARPET)
    op("TASK_PLAY_ANIM_NON_INTERRUPTABLE", "@me", "'PARKSIT_M_LOOP", "'BEACH", 1., 1, 0, 0, 1, -2)
    op("PRINT_HELP_STRING", "'Mouse: steer~n~W: ahead, S: back + down~n~Space / Q: up / down~n~Shift: fast, E: slow~n~J: next place~n~O: land")
    op("SET_LVAR_INT", "@held", 1)  # O is still down from starting

    label("fly")
    op("WAIT", 0)
    unless("lost", ("IS_PLAYER_PLAYING", 0))
    unless("release", ("!IS_CHAR_IN_ANY_CAR", "@me"))
    # O and J act once per press.
    unless("not_o", key("o"))
    unless("move", ("IS_INT_LVAR_EQUAL_TO_NUMBER", "@held", 0))
    jump("land")
    label("not_o")
    unless("not_j", key("j"))
    unless("move", ("IS_INT_LVAR_EQUAL_TO_NUMBER", "@held", 0))
    op("SET_LVAR_INT", "@held", 1)
    jump("hop")
    label("not_j")
    op("SET_LVAR_INT", "@held", 0)

    label("move")
    op("WRITE_MEMORY", MOUSE_LOOK, 1, 1, 0)
    op(number, "@step", SPEED)
    unless("not_fast", key(16))
    op(number, "@step", FAST)
    label("not_fast")
    unless("not_slow", key("e"))
    op(number, "@step", SLOW)
    label("not_slow")
    op("READ_MEMORY", TIME_STEP, 4, 1, "@time")
    op(times, "@step", "@time")
    op("MULT_FLOAT_LVAR_BY_VAL", "@step", .02)
    # Level direction of the camera, scaled to this frame's step.
    op("GET_ACTIVE_CAMERA_COORDINATES", "@cx", "@cy", "@cz")
    op("GET_ACTIVE_CAMERA_POINT_AT", "@dx", "@dy", "@dz")
    op(take, "@dx", "@cx")
    op(take, "@dy", "@cy")
    op(take, "@dz", "@cz")
    op(copy, "@a", "@dx")
    op(times, "@a", "@dx")
    op(copy, "@b", "@dy")
    op(times, "@b", "@dy")
    op(add, "@a", "@b")
    op(copy, "@far", "@a")
    op("SQRT", "@a", "@a")
    unless("height", ("IS_FLOAT_LVAR_GREATER_THAN_NUMBER", "@a", .001))
    op("GET_HEADING_FROM_VECTOR_2D", "@dx", "@dy", "@heading")
    op("SET_CHAR_HEADING", "@me", "@heading")
    for v in ("@dx", "@dy"):
        op("DIV_FLOAT_LVAR_BY_FLOAT_LVAR", v, "@a")
        op(times, v, "@step")
    # Up or down share of the view direction, and what is left for moving ahead.
    op(copy, "@b", "@dz")
    op(times, "@b", "@dz")
    op(add, "@far", "@b")
    op("SQRT", "@far", "@far")
    op("DIV_FLOAT_LVAR_BY_FLOAT_LVAR", "@dz", "@far")
    op("DIV_FLOAT_LVAR_BY_FLOAT_LVAR", "@a", "@far")
    unless("tilted", ("IS_FLOAT_LVAR_GREATER_THAN_NUMBER", "@dz", -LEVEL), ("IS_NUMBER_GREATER_THAN_FLOAT_LVAR", LEVEL, "@dz"))
    op(number, "@dz", 0.)
    op(number, "@a", 1.)
    label("tilted")
    unless("not_w", key("w"))
    for v, ahead in (("@x", "@dx"), ("@y", "@dy")):
        op(copy, "@b", ahead)
        op(times, "@b", "@a")
        op(add, v, "@b")
    op(times, "@dz", "@step")
    op(add, "@z", "@dz")
    label("not_w")
    unless("not_s", key("s"))
    op(take, "@x", "@dx")
    op(take, "@y", "@dy")
    op(copy, "@b", "@step")
    op("MULT_FLOAT_LVAR_BY_VAL", "@b", .5)
    op(take, "@z", "@b")
    label("not_s")
    for k, first, second in (("d", (add, "@dy"), (take, "@dx")), ("a", (take, "@dy"), (add, "@dx"))):
        unless("not_"+k, key(k))
        op(first[0], "@x", first[1])
        op(second[0], "@y", second[1])
        label("not_"+k)
    label("height")
    unless("not_up", key(32))
    op(add, "@z", "@step")
    label("not_up")
    unless("not_down", key("q"))
    op(take, "@z", "@step")
    label("not_down")
    unless("not_high", ("IS_FLOAT_LVAR_GREATER_THAN_NUMBER", "@z", 1500.))
    op(number, "@z", 1500.)
    label("not_high")
    # Stay above ground and water; missing ground reads as zero.
    op(copy, "@a", "@z")
    op("ADD_VAL_TO_FLOAT_LVAR", "@a", 8.)
    op("GET_GROUND_Z_FOR_3D_COORD", "@x", "@y", "@a", "@b")
    op("ADD_VAL_TO_FLOAT_LVAR", "@b", 1.5)
    unless("not_low", (more, "@b", "@z"))
    op(copy, "@z", "@b")
    label("not_low")
    unless("place", ("IS_NUMBER_GREATER_THAN_FLOAT_LVAR", 1.5, "@z"))
    op(number, "@z", 1.5)
    label("place")
    place("@z")
    op("PRINT_FORMATTED_NOW", "'X %.0f  Y %.0f  Z %.0f", 200, "@x", "@y", "@z", None)
    jump("fly")

    label("hop")
    for n, (title, x, y, z) in enumerate(checkpoints):
        unless(f"hop{n+1}", ("IS_INT_LVAR_EQUAL_TO_NUMBER", "@next", n))
        for v, amount in (("@x", x), ("@y", y), ("@z", z+25)):
            op(number, v, float(amount))
        op("PRINT_HELP_STRING", "'"+title)
        op("SET_LVAR_INT", "@next", (n+1) % len(checkpoints))
        jump("arrive")
        label(f"hop{n+1}")
    label("arrive")
    op("REQUEST_COLLISION", "@x", "@y")
    op("LOAD_SCENE", "@x", "@y", "@z")
    jump("place")

    label("land")
    op("REQUEST_COLLISION", "@x", "@y")
    op("WAIT", 300)
    unless("lost", ("IS_PLAYER_PLAYING", 0))
    op(copy, "@a", "@z")
    op("ADD_VAL_TO_FLOAT_LVAR", "@a", 2.)
    op("GET_GROUND_Z_FOR_3D_COORD", "@x", "@y", "@a", "@b")
    unless("set_down", ("IS_NUMBER_GREATER_THAN_FLOAT_LVAR", .5, "@b"))
    op(number, "@b", .5)  # over water
    label("set_down")
    place("@b")
    label("release")
    op("WRITE_MEMORY", MOUSE_LOOK, 1, "@mouse", 0)
    op("DELETE_OBJECT", "@carpet")
    op("FREEZE_CHAR_POSITION", "@me", 0)
    op("SET_CHAR_COLLISION", "@me", 1)
    unless("let_go", ("!IS_CHAR_IN_ANY_CAR", "@me"))
    op("CLEAR_CHAR_TASKS_IMMEDIATELY", "@me")
    label("let_go")
    op("WAIT", 0)
    unless("let_go", ("!IS_KEY_PRESSED", ord("O")))
    jump("idle")

    label("lost")  # wasted or busted: undo everything once the player is back
    op("WRITE_MEMORY", MOUSE_LOOK, 1, "@mouse", 0)
    op("DELETE_OBJECT", "@carpet")
    label("wait_back")
    op("WAIT", 0)
    unless("wait_back", ("IS_PLAYER_PLAYING", 0))
    op("GET_PLAYER_CHAR", 0, "@me")
    op("FREEZE_CHAR_POSITION", "@me", 0)
    op("SET_CHAR_COLLISION", "@me", 1)
    jump("idle")
    return s.finish()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="dry-run", choices=("dry-run", "install", "restore"))
    action = parser.parse_args().action
    target = walk_file(game_folder(ROOT), SCRIPT)
    receipt = ROOT/"analysis/fly_mod_receipt.json"
    original = original_file(ROOT, SCRIPT).read_bytes()
    new = build(commands(ROOT), json.loads((ROOT/"config/fly_checkpoints.json").read_text("utf-8")))
    current = target.read_bytes()
    ours = json.loads(receipt.read_text())["installed"] if receipt.exists() else None
    if digest(current) not in (digest(original), ours):
        raise SystemExit("The installed carpet script is neither the original nor a build of this tool; nothing changed")
    wanted = original if action == "restore" else new
    if action != "dry-run":
        if action == "install":
            receipt.write_text(json.dumps(dict(script=SCRIPT, original=digest(original), installed=digest(new))))
        atomic_write(target, wanted)
    print(json.dumps(dict(action=action, script=SCRIPT, bytes=len(wanted), sha256=digest(wanted), changes=current != wanted)))


if __name__ == "__main__":
    main()
