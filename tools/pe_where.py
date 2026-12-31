"""Where the game lies: game(workspace).

The one setting is "game" in config/game.json, a folder inside the project or a full path; it is "root" unless changed. The
environment variable PE_GAME goes before it, for a second checkout that uses the same game.
The unchanged original that many tools read is always <project>/game. It is empty until tools/pe_original.py fill makes it.
"""
from pathlib import Path
import json
import os


def game(workspace):
    named = os.environ.get("PE_GAME")
    setting = Path(workspace)/"config/game.json"
    if not named and setting.is_file():
        named = json.loads(setting.read_text("utf-8"))["game"]
    return Path(workspace)/(named or "root")  # a full path stays as it is


def same_game(workspace, recorded):
    """Is the game named in a receipt the one we use? Receipts name it from the project folder, so the project can move."""
    return (Path(workspace)/recorded).resolve() == game(workspace).resolve()


def recorded(workspace, target):
    """The name of a game folder for a receipt."""
    target = Path(target).resolve()
    if target == game(workspace).resolve():
        target = game(workspace)
    try:
        return target.relative_to(Path(workspace)).as_posix()
    except ValueError:
        return target.as_posix()
