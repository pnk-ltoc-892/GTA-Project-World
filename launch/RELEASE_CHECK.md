# Release check

State of 1 January 2027. Nothing has been published. The owner decides.

**In short:** the package works, can be undone, and holds no original game files. But the mod itself goes against Rockstar's current mod guidelines, because it joins places and parts of several Rockstar games. No change to the package can solve that.

## 1. Rockstar's mod guidelines

Read on 1 January 2027 from the [official page](https://www.rockstargames.com/community-resources/mod-guidelines), dated 10 September 2026. This is a layman's reading, not legal advice.

| What the page says | This project | Result |
|---|---|---|
| "Do not make mods that combine maps, locations, characters, storylines, in-game assets, or other IP from one Rockstar Games title into another title." | It needs Project Eagle, which puts Vice City, Liberty City, Carcer City and Bullworth into San Andreas. Our own part also builds next to Vice City, and places 1,586 models from the Liberty City, Vice City, Carcer City and Bullworth folders | **Conflict** |
| "Do not use Rockstar Games IP or logos to promote or otherwise suggest that your mod [...] is endorsed by or affiliated with Rockstar Games." | The name and the logo contain "GTA". The site, the package and the posts say "unofficial" or "fan-made" | **Risk.** A name without "GTA" would be safer |
| "Do not use protected elements of anyone else's intellectual property in your mod, including art, [...] brands or logos, real-world locations, etc." | The AI-made loading pictures show a "Vinewood" sign, a hotel named "Ocean View", and places and cars that look like real ones. All buildings and textures come from the base mod, and who made each one is not known | **Risk** |
| "all modding must be strictly non-commercial" | No price, no advertising, no donations | Fits, as long as it stays so |
| Do not expand official storylines or missions; no voices; no multiplayer; no consoles | None of these | Fits |
| "These Mod Guidelines Are Not a License." "We reserve the right to take down any mod [...] at any time for any reason" | Also true for a mod that follows every rule | To know |

The same conflict applies to Project Eagle itself. Their permission covers their work, not Rockstar's.

**My recommendation:** keep `DOWNLOAD_URL` empty. Show the project with the site and the posts, and ask Rockstar, or someone who knows this law, before giving out a download. The posts and the site show the map as well, so they are not without risk either, but they pass on no game data. If you decide against a download, change "Download coming soon" on the site, because it promises one.

## 2. Package contents

`GTA-Project-1.1.zip`, 311 MB, SHA-256 `8d6425f02f831f3401c7fc142024637183a6aa16bf7d9c538134a67de323d870`. It lies in `artifacts/launch/package/`, which is not in Git.

| File | What it is |
|---|---|
| `Install.cmd`, `Check.cmd`, `Uninstall.cmd` | Start the installer |
| `README.txt` | Needs, steps, known problems, credits, notice |
| `program/setup.ps1` | The installer, readable text. Needs only Windows |
| `program/files.txt` | Each file with size and checksum |
| `program/data.zip` | For each of 386 files: our own bytes, and a list of places in the player's own files to copy the rest from |

| What gets installed | Files | Size | Our own bytes |
|---|---|---|---|
| Ground, roads, yards, sea floor, collision | 131 archives | 823 MB | 721 MB |
| Map pictures (`radar.img`, `ProperRadarSA.txd`, `fronten2.txd`) | 3 | 162 MB | 157 MB |
| Traffic (`paths.img`) | 1 | 37 MB | 6 MB |
| Loading pictures | 1 | 18 MB | 16 MB |
| Placement and model lists | 242 | 13 MB | 11 MB |
| Water, load list, settings, map on the screen, three small scripts | 8 | 1 MB | 0.3 MB |

**Left out on purpose:** our changes to `gta_sa.exe`, `gta_pe.exe`, `PECore.asi` and `rich_presence.cs`. They only change names and a logo, and a public package should not patch the game's program or the Project Eagle team's plugin. So the window title and the first loading window stay as they are in Project Eagle.

**It needs Project Eagle 1.3**, not San Andreas alone as the brief said: our land lies between that mod's cities and uses its textures and models.

## 3. Asset origin and proof

Made with `launch/package/scan.py` on the finished zip, against all 2,054 original files (11.1 GB: the game and Project Eagle with every mod that comes with it).

| Check | Result |
|---|---|
| Is any packed or unpacked file an original, by checksum? | None of 7 and 772 |
| Our bytes searched at every position of every original, in blocks of 64 bytes | 3,806 matches in 911 MB. All are only repetitions: one grey or zero again and again. The fullest holds 45 bytes when compressed |
| Textures | All 287 come from the player's own files. The only pictures in the package are our maps and the owner's loading pictures |
| Personal names, folders, mail addresses, keys | None |

**What this proof can't show:**
- It finds copied bytes, not copied ideas or changed shapes. 2,208 of our 17,367 models take more than half of their bytes from the player's files. Some of these are edited copies of original models, and the changes to them are in the package.
- A search in blocks of 16 bytes also finds many tiny pieces (57 MB in all, mostly under 62 bytes). Numbers and file headers that short occur everywhere.
- Project Eagle as it lies here was taken as the original. Whether it is byte for byte the public 1.3 download was not checked.

## 4. Tests

All on a separate full copy of the game (`artifacts/launch/package/testgame`), never on `root/`.

| Test | Result |
|---|---|
| Install | 18 seconds. All 2,428 files equal Version 1, apart from the four left out |
| Uninstall | All 2,054 originals back, by checksum |
| `Install.cmd`, `Check.cmd`, `Uninstall.cmd` started like a player does, in a folder with a space in its name | Work |
| Folder without the game; other game version; one changed file; installed twice | Refused, nothing changed |
| Damaged package; a file locked in the middle | Stopped, everything put back |
| Installer killed in the middle | `Uninstall.cmd` put everything back |
| A file changed by the player after the install | Kept in `gta-project-your-changes` |
| Starting the game | It starts and loads its textures. **Entering the world was not tested in this copy**, because the window did not stay in front. The same files run in `root/` |

**Not tested:** another PC, Windows 10, a slow disk, a fresh download of Project Eagle 1.3, virus scanners.

**The game's program:** the package does not contain or change it. The installer accepts any program that says it is version 1.0 US, but only one was tried.

## 5. Before a release, if you decide for one

1. Settle point 1, and get the Project Eagle team's written OK for exactly this package.
2. Enter the world once in the test copy, and try the package on a second PC with a fresh Project Eagle 1.3.
3. Upload the zip somewhere, and put its address into `launch/site/config.js`.
