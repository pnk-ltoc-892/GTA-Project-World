"""The map on the screen in the style of GTA 5, in the working copy: pe_hud.py install | install full | restore

install makes the round map a plain rectangle that shows more of the world; everything else stays as in the original. install full
also moves the rest: health and armour as slim bars on the map, money top left, clock and wanted stars top right, the weapon
bottom right above the place where the game writes the names of cars and areas.
The display is the script hud.lua, read by SanViveLuaHudSA.asi. install makes ours from the one in game/, which is only read, by
exchanging whole functions and single lines; restore puts that one back. Sizes are in the game's units, 448 to the screen's height.
The route line of the core plugin gets its own frame in PECore.ini, so it stays on the map. The game must be closed.
"""
from pathlib import Path
import os
import re
import subprocess
import sys
from pe_original import original_file
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
COPY = game_folder(ROOT)
SCRIPT, CORE = "hud.lua", "PECore.ini"
WIDE, HIGH, LEFT, BOTTOM = 135., 90., 40., 28.  # the map
RANGE = 3.  # what the wide map shows across, in widths of the round one; it is 1.5 times as wide, so all is drawn half as large
FRAME = dict(RadarClipX=LEFT, RadarClipBottom=BOTTOM, RadarClipSize=WIDE, RadarClipExpand=0.)

SETTINGS = f"""MAP_SIZE = {WIDE}
MAP_HEIGHT = {HIGH}
MAP_RANGE = {RANGE}
BAR_HEIGHT = 6.0
WEAPON_BOTTOM = 84.0 -- room for the names of cars and areas below it"""

MAP = ("Hud.BeforeRender", "function TransformRadarPointToScreenSpace")  # of these, what the map alone needs
WHOLE = {
    "Hud.RenderClock": """Hud.RenderClock = function(hours, minutes)
	PrintBig(string.format("%02d:%02d", hours, minutes), hud_position.x, ALIGN_RIGHT, HUD_COLOR_LIGHT_GRAY);
end
""",
    "Hud.RenderMoney": """Hud.RenderMoney = function(playerId, money, alpha)
	if money < 0 then
		PrintBig(string.format("-$%d", math.abs(money)), ScreenStretchX(HUD_POSITION[1]), ALIGN_LEFT, HUD_COLOR_RED);
	else
		PrintBig(string.format("$%d", money), ScreenStretchX(HUD_POSITION[1]), ALIGN_LEFT, HUD_COLOR_LIGHT_GRAY);
	end
end

function PrintBig(text, x, side, color)
	Font.SetProportional(true);
	Font.SetBackground(false, false);
	Font.SetScale(ScreenSize(0.5), ScreenSize(1.0));
	Font.SetOrientation(side);
	Font.SetRightJustifyWrap(0.0);
	Font.SetFontStyle(FONT_PRICEDOWN);
	Font.SetDropShadowPosition(0);
	Font.SetEdge(1);
	Font.SetDropColor(RGBA(0, 0, 0, 255));
	Font.SetColor(color);
	Font.PrintString(x, hud_position.y, text);
	Font.SetEdge(0);
end
""",
    "Hud.RenderHealthBar": """Hud.RenderHealthBar = function(playerId, x, y)
	local player = PlayerPed(playerId);
	local color = RGBA(92, 164, 92);
	if player.Health * 4 < player.MaxHealth then
		color = RGBA(200, 50, 50);
	end
	local hidden = (Hud.ItemToFlash() == ITEM_HEALTH or player.Health < 10.0) and EachFrames(8);
	DrawFlatBar(0.0, 0.5, hidden and 0 or player.Health / player.MaxHealth, color);
end

-- one part of the row on top of the map; from and to are shares of its width
function DrawFlatBar(from, to, part, color)
	local gap = ScreenSize(1.0);
	local left = mapOffset.x + mapSize.x * from + (from > 0 and gap or 0);
	local right = mapOffset.x + mapSize.x * to - (to < 1 and gap or 0);
	local bottom = mapOffset.y - ScreenSize(3.0);
	local top = bottom - ScreenSize(BAR_HEIGHT);
	local edge = ScreenSize(1.5);
	part = math.max(0, math.min(1, part));

	Sprite.UseTexture();
	Sprite2d.DrawRect(left - edge, top - edge, right + edge, bottom + edge, RGBA(0, 0, 0, 150));
	Sprite2d.DrawRect(left, top, right, bottom, RGBA(math.floor(color.r * 0.4), math.floor(color.g * 0.4), math.floor(color.b * 0.4), 200));
	if part > 0 then
		Sprite2d.DrawRect(left, top, left + (right - left) * part, bottom, color);
	end
end
""",
    "Hud.RenderArmorBar": """Hud.RenderArmorBar = function(playerId, x, y)
	local player = PlayerPed(playerId);
	local hidden = (Hud.ItemToFlash() == ITEM_ARMOUR) and EachFrames(8);
	DrawFlatBar(0.5, Hud.IsBreathBarVisible(player) and 0.75 or 1.0, hidden and 0 or player.Armor / player.MaxArmor, RGBA(82, 150, 200));
end
""",
    "Hud.RenderBreathBar": """Hud.RenderBreathBar = function(playerId, x, y)
	local player = PlayerPed(playerId);
	local hidden = (Hud.ItemToFlash() == ITEM_BREATH) and EachFrames(8);
	DrawFlatBar(0.75, 1.0, hidden and 0 or player.Breath / Stats.GetFatAndMuscleModifier(8), HUD_COLOR_LIGHT_BLUE);
end
""",
    "Hud.BeforeRender": """Hud.BeforeRender = function()
	hud_position.x = ScreenStretchFromRight(HUD_POSITION[1]);
	hud_position.y = ScreenStretchY(HUD_POSITION[2]);
	weapon_top = ScreenStretchFromBottom(WEAPON_BOTTOM) - ScreenSize(WEAPON_ICON_SIZE);

	mapSize.x = ScreenSize(MAP_SIZE);
	mapSize.y = ScreenSize(MAP_HEIGHT);
	mapOffset.x = ScreenStretchX(MAP_POSITION[1]);
	mapOffset.y = ScreenStretchFromBottom(MAP_POSITION[2]) - mapSize.y;
end
""",
    "function TransformRadarPointToScreenSpace": """function TransformRadarPointToScreenSpace(x, y)
	-- signs at the rim stand on the edge of the rectangle, in their direction; the ground itself (radarFree) runs on below the mask
	if not radarFree then
		local far = math.max(1.0, math.abs(x), math.abs(y) * mapSize.x / mapSize.y);
		x = x / far;
		y = y / far;
	end
	return Vector2D(
		mapOffset.x + mapSize.x / 2.0 + (mapSize.x / 2.0) * x,
		mapOffset.y + mapSize.y / 2.0 - (mapSize.x / 2.0) * y
	);
end
""",
}

MASK = """	-- everything round the rectangle, in four parts that meet in the middle of its sides
	local x0, y0 = mapOffset.x, mapOffset.y;
	local x1, y1 = x0 + mapSize.x, y0 + mapSize.y;
	local xm, ym = (x0 + x1) / 2, (y0 + y1) / 2;
	maskOut = {
		{ { maxWidth, maxHeight }, { maxWidth, ym }, { x1, ym }, { x1, y1 }, { xm, y1 }, { xm, maxHeight } },
		{ { maxWidth, minHeight }, { maxWidth, ym }, { x1, ym }, { x1, y0 }, { xm, y0 }, { xm, minHeight } },
		{ { minWidth, minHeight }, { minWidth, ym }, { x0, ym }, { x0, y0 }, { xm, y0 }, { xm, minHeight } },
		{ { minWidth, maxHeight }, { minWidth, ym }, { x0, ym }, { x0, y1 }, { xm, y1 }, { xm, maxHeight } }
	};

"""

EDGE = """	-- a thin dark edge
	local edge = ScreenSize(1.5);
	local dark = RGBA(0, 0, 0, 170);
	local x0, y0 = mapOffset.x, mapOffset.y;
	local x1, y1 = x0 + mapSize.x, y0 + mapSize.y;
	Sprite.UseTexture();
	Sprite2d.DrawRect(x0 - edge, y0 - edge, x1 + edge, y0, dark);
	Sprite2d.DrawRect(x0 - edge, y1, x1 + edge, y1 + edge, dark);
	Sprite2d.DrawRect(x0 - edge, y0, x0, y1, dark);
	Sprite2d.DrawRect(x1, y0, x1 + edge, y1, dark);

"""


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"{old[:60]!r} stands {text.count(old)} times in the script")
    return text.replace(old, new)


def function(text, head):
    """(start, end) of a function that begins at the line's start and ends with a line of its own."""
    start = [m.start() for m in re.finditer(r"(?m)^"+re.escape(head)+r"\b", text)]
    if len(start) != 1:
        raise ValueError(f"{head} stands {len(start)} times in the script")
    return start[0], re.compile(r"(?m)^(?:end|\})[ \t]*\n").search(text, start[0]).end()


def between(text, first, last, new):
    """The text from `first` up to `last`, which stays, exchanged."""
    a = text.index(first)
    if text.count(first) != 1:
        raise ValueError(f"{first[:60]!r} is not the only one")
    return text[:a]+new+text[text.index(last, a):]


def changed(text, full=False):
    """Our script from the original one, with its Windows line ends."""
    text = text.replace("\r\n", "\n")
    for head, new in WHOLE.items():
        if not full and head not in MAP:
            continue
        a, b = function(text, head)
        text = text[:a]+new+text[b:]
    text = once(text, "MAP_SIZE = 90.0", SETTINGS)
    if full:
        text = once(text, "WEAPON_ICON_SIZE = 58", "WEAPON_ICON_SIZE = 50")
        text = once(text, "hud_position.y + halfSize", "weapon_top + halfSize")
        a, b = function(text, "Hud.RenderWeaponAmmo")
        ammo = once(text[a:b], "hud_position.x - ScreenSize(WEAPON_ICON_SIZE) / 2", "hud_position.x - ScreenSize(WEAPON_ICON_SIZE + 6)")
        ammo = once(ammo, "hud_position.y + ScreenSize(WEAPON_ICON_SIZE)", "weapon_top + ScreenSize(WEAPON_ICON_SIZE - 16)")
        ammo = once(ammo, "Font.SetOrientation(ALIGN_CENTER);", "Font.SetOrientation(ALIGN_RIGHT);\n\tFont.SetRightJustifyWrap(0.0);")
        text = text[:a]+once(ammo, "ScreenSize(0.25), ScreenSize(0.7)", "ScreenSize(0.32), ScreenSize(0.9)")+text[b:]
        text = once(text, "hud_position.y + ScreenSize(WEAPON_ICON_SIZE + 16)", "hud_position.y + ScreenSize(22)")
        text = once(text, "hud_position.y + ScreenSize(WEAPON_ICON_SIZE + 2)", "hud_position.y + ScreenSize(22)")
    text = between(text, "\tFRAC_PI_2 = 1.57079;", "\tlocal player = PlayerPed(0);\n\tlocal drawInterior", MASK)
    text = once(text, "zoomMult = zoomMult,", "zoomMult = zoomMult * MAP_RANGE,")
    text = once(text, "\tHud.DrawRadar({", "\tradarFree = true;\n\tHud.DrawRadar({")
    text = once(text, "\t\tHud.DrawGangAreas(0);", "\t\tHud.DrawGangAreas(0);\n\t\tradarFree = false;")
    text = once(text, "\tif Hud.RadarMode() ~= RADAR_BLIPS_ONLY then", "\tradarFree = false;\n\n\tif Hud.RadarMode() ~= RADAR_BLIPS_ONLY then")
    text = once(text, "mapSize.x - ScreenSize(16.0)", "mapSize.y - ScreenSize(16.0)")  # the horizon in a plane stays round
    return between(text, "\tlocal mapCenter = {", "\tHud.DrawBlips();", EDGE).replace("\n", "\r\n")


def framed(text):
    """The core plugin's settings with the frame of the route line on our map."""
    for name, value in FRAME.items():
        text, n = re.subn(rf"(?m)^({name} = )[\d.]+", rf"\g<1>{value}", text)
        if n != 1:
            raise ValueError(f"{name} stands {n} times in the settings")
    return text


def original(text, source):
    """The settings with the original's frame; every other line stays as it is."""
    for name in FRAME:
        text = re.sub(rf"(?m)^{name} = [\d.]+", re.search(rf"(?m)^{name} = [\d.]+", source)[0], text)
    return text


def main(action, full=False):
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    read = lambda folder, name: (folder/name).read_bytes().decode("latin-1")
    script, settings = original_file(ROOT, SCRIPT).read_bytes(), read(COPY, CORE)
    files = {SCRIPT: changed(script, full), CORE: framed(settings)} if action == "install" else {SCRIPT: script, CORE: original(settings, original_file(ROOT, CORE).read_bytes())}
    for name, text in files.items():
        (COPY/(name+".new")).write_bytes(text.encode("latin-1"))
    for name in files:
        os.replace(COPY/(name+".new"), COPY/name)
    print(action, "done:", ", ".join(files))


if __name__ == "__main__":
    if sys.argv[1:] not in (["install"], ["install", "full"], ["restore"]):
        raise SystemExit(__doc__)
    main(sys.argv[1], "full" in sys.argv)
