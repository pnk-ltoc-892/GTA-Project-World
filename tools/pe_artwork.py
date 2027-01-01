"""Our own title, loading and menu pictures and the name "GTA Project" in the working copy: pe_artwork.py install <zip> | restore

The zip holds the folders Startup (one square logo, may be missing), First_Load or Title (one picture), Menu and Loading, each with a
number before its name; all but the logo are 16:9. They go into the loading screens
(models/txd/LOADSCS.txd: title and 14 screens, where the menu pictures show too, as the plugin's see-through menu hides
its backgrounds), the menu backgrounds (models/fronten2.txd, back2 to back8; its map stays) and the small
window the core plugin shows first. The name changes in the window title, that small window and the Discord status, never in
folder names: saved games lie in "Project Eagle User Files". The start videos play as in the original;
videos an earlier version had set aside (movies/*.mpg.off) are put back.
Everything is made from the files in game/, which are only read; restore puts those back. The game must be closed.
Afterwards run pe_map_install.py install: models/fronten2.txd also holds the overview of our pause map.
"""
from multiprocessing import Pool
from pathlib import Path
from struct import pack, unpack_from
from tempfile import TemporaryDirectory
import os
import subprocess
import sys
import zipfile
from pe_original import original_file
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
COPY = game_folder(ROOT)
KINDS = dict(startup="logo", first_load="title", title="title", menu="menu", loading="loading")
SCREENS, MENU, CORE = "models/txd/LOADSCS.txd", "models/fronten2.txd", "PECore.asi"
VIDEOS = ("movies/Logo.mpg", "movies/GTAtitles.mpg")
NAMES = {CORE: [(b"Project Eagle is loading", b"GTA Project is loading\0\0")],
         "gta_sa.exe": [(b"GTA: San Andreas\0", b"GTA Project\0\0\0\0\0\0")],
         "gta_pe.exe": [(b"GTA: Project Eagle\0", b"GTA Project\0\0\0\0\0\0\0\0")],
         "CLEO/rich_presence.cs": [(b"Project Eagle V1.0", b"GTA Project V1.0  ")]}
SCALE = r"""
param($list)
Add-Type -AssemblyName System.Drawing
foreach($line in Get-Content -Encoding UTF8 $list){
  $a=$line.Split('|'); $m=[Drawing.Image]::FromFile($a[0]); $w=[int]$a[2]; $h=[int]$a[3]
  $c=New-Object Drawing.RectangleF ([single]$a[4]*$m.Width),([single]$a[5]*$m.Height),([single]$a[6]*$m.Width),([single]$a[7]*$m.Height)
  $clear=$a[1].EndsWith('.png'); $b=New-Object Drawing.Bitmap $w,$h,([Drawing.Imaging.PixelFormat]$(if($clear){'Format32bppArgb'}else{'Format24bppRgb'}))
  $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $g.PixelOffsetMode='HighQuality'
  $g.DrawImage($m,(New-Object Drawing.RectangleF 0,0,$w,$h),$c,[Drawing.GraphicsUnit]::Pixel); $g.Dispose()
  if($clear){ $b.Save($a[1],[Drawing.Imaging.ImageFormat]::Png) }
  elseif($a[1].EndsWith('.jpg')){
    $q=New-Object Drawing.Imaging.EncoderParameters 1; $q.Param[0]=New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality),([long]88)
    $b.Save($a[1],([Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()|Where-Object{$_.MimeType -eq 'image/jpeg'}),$q)
  } else {
    $d=$b.LockBits((New-Object Drawing.Rectangle 0,0,$w,$h),'ReadOnly','Format24bppRgb'); $r=New-Object byte[] (3*$w*$h)
    for($y=0;$y -lt $h;$y++){ [Runtime.InteropServices.Marshal]::Copy([IntPtr]::Add($d.Scan0,$y*$d.Stride),$r,3*$w*$y,3*$w) }
    $b.UnlockBits($d); [IO.File]::WriteAllBytes($a[1],$r)
  }
  $b.Dispose(); $m.Dispose()
}
"""


def block(px):
    """16 colours (b, g, r) as one DXT1 block of four colours."""
    first = px[0]
    if all(p == first for p in px):
        a = b = first
    else:
        mean = [sum(p[k] for p in px)/16 for k in range(3)]
        far = lambda q: max(px, key=lambda p: (p[0]-q[0])**2+(p[1]-q[1])**2+(p[2]-q[2])**2)
        a = far(mean)
        b = far(a)
    short = lambda c: (c[2]*31+127)//255 << 11 | (c[1]*63+127)//255 << 5 | (c[0]*31+127)//255
    p, q = short(a), short(b)
    if p == q:
        return pack("<HHI", p, q, 0)
    if p < q:
        p, q, a, b = q, p, b, a
    way = [b[k]-a[k] for k in range(3)]
    size, bits = sum(v*v for v in way), 0
    for i, c in enumerate(px):
        t = 3*((c[0]-a[0])*way[0]+(c[1]-a[1])*way[1]+(c[2]-a[2])*way[2])/size
        bits |= (0 if t < .5 else 2 if t < 1.5 else 3 if t < 2.5 else 1) << 2*i
    return pack("<HHI", p, q, bits)


def dxt1(raw, w, h):
    """A picture of (b, g, r) bytes as DXT1; edges are repeated where a side is no multiple of 4."""
    out = []
    for y in range(0, h, 4):
        lines = [raw[3*w*min(y+k, h-1):3*w*(min(y+k, h-1)+1)] for k in range(4)]
        for x in range(0, w, 4):
            out.append(block([tuple(l[3*min(x+k, w-1):3*min(x+k, w-1)+3]) for l in lines for k in range(4)]))
    return b"".join(out)


def faded(raw, w, h, left=.16, bottom=.1):
    """The picture running into the menu's black at its left and lower edge."""
    out = bytearray(raw)
    for y in range(h):
        low = min(1., (h-1-y)/(bottom*h))
        for x in range(w):
            f = low*min(1., x/(left*w))
            if f < 1:
                o = 3*(y*w+x)
                out[o:o+3] = bytes(int(v*f) for v in out[o:o+3])
    return bytes(out)


def halved(raw, w, h):
    """The next smaller stored size: (raw, w, h)."""
    u, v = max(1, w//2), max(1, h//2)
    at = lambda x, y, k: raw[3*(min(y, h-1)*w+min(x, w-1))+k]
    return bytes((at(2*x, 2*y, k)+at(2*x+1, 2*y, k)+at(2*x, 2*y+1, k)+at(2*x+1, 2*y+1, k))//4 for y in range(v) for x in range(u) for k in range(3)), u, v


def stored(job):
    """(key, [DXT1 of each stored size]) of one picture file. job: (key, file, w, h, sizes, fade)."""
    key, file, w, h, sizes, fade = job
    raw, out = Path(file).read_bytes(), []
    if fade:
        raw = faded(raw, w, h)
    for _ in range(sizes):
        out.append(dxt1(raw, w, h))
        raw, w, h = halved(raw, w, h) if len(out) < sizes else (raw, w, h)
    return key, out


def pieces(data):
    """(start, end, name) of each texture in a TXD, headers included."""
    end, p = 12+unpack_from("<I", data, 4)[0], 12
    while p < end:
        kind, size = unpack_from("<2I", data, p)
        if kind == 0x15:
            yield p, p+12+size, data[p+12+12+8:p+12+12+40].split(b"\0")[0].decode("ascii")
        p += 12+size


def texture(old, w, h, levels):
    """A texture's chunk with other pixels: its name, filter and version stay."""
    version, body = old[8:12], bytearray(old[24:24+88])
    body[72:88] = pack("<I4s2H4B", 0x8200 if len(levels) > 1 else 0x200, b"DXT1", w, h, 16, len(levels), 4, 8)
    body += b"".join(pack("<I", len(v))+v for v in levels)
    inner = pack("<2I", 1, len(body))+version+bytes(body)+pack("<2I", 3, 0)+version
    return pack("<2I", 0x15, len(inner))+version+inner


def exchanged(data, new):
    """A TXD with some textures replaced. new: {name in small letters: (w, h, levels)}; each has to be there."""
    out, last, left = [], 12, set(new)
    for a, b, name in pieces(data):
        if name.lower() in new:
            out += [data[last:a], texture(data[a:b], *new[name.lower()])]
            last = b
            left.discard(name.lower())
    if left:
        raise ValueError(f"No such texture: {sorted(left)}")
    body = b"".join(out)+data[last:12+unpack_from("<I", data, 4)[0]]
    return data[:4]+pack("<I", len(body))+data[8:12]+body


def renamed(data, names):
    """Same length, so nothing in the file moves; each old name has to be there."""
    for old, new in names:
        if len(old) != len(new) or old not in data:
            raise ValueError(f"{old!r} can't be replaced")
        data = data.replace(old, new)
    return data


def room(core):
    """(start, length) of the one picture inside the plugin."""
    start = core.find(b"\x89PNG\r\n\x1a\n")
    if start < 0 or core.find(b"\x89PNG\r\n\x1a\n", start+8) >= 0:
        raise ValueError("The plugin doesn't hold exactly one picture")
    return start, core.find(b"IEND", start)+8-start


def opened(core, picture):
    """The plugin with another picture in its first window; it has to fit into the room of the old one."""
    start, most = room(core)
    end = start+most
    if len(picture) > most:
        raise ValueError(f"The first window's picture doesn't fit: {len(picture)} of {most}")
    entry = [k for k in range(0, len(core)-8, 4) if core[k:k+4] == pack("<I", most) and core[k+4:k+12] == bytes(8)]
    if len(entry) != 1:
        raise ValueError(f"The picture's length stands in {len(entry)} places")
    core = core[:start]+picture+bytes(most-len(picture))+core[end:]
    return core[:entry[0]]+pack("<I", len(picture))+core[entry[0]+4:]


def kind(name):
    """What a picture of the zip is for, by its folder: "02_Menu/x.png" is for the menu. None for other files."""
    folder, _, file = name.rpartition("/")
    return KINDS.get(folder.rpartition("/")[2].lstrip("0123456789_").lower()) if file.lower().endswith(".png") else None


def videos_back():
    for name in VIDEOS:
        if (COPY/(name+".off")).exists():
            os.replace(COPY/(name+".off"), COPY/name)


def put(files):
    """Writes everything beside its target first, so a failure leaves the game as it was."""
    for name, data in files.items():
        (COPY/(name+".new")).write_bytes(data)
    for name in files:
        os.replace(COPY/(name+".new"), COPY/name)


def install(source):
    if os.path.getsize(source) > 200 << 20:
        raise SystemExit("That zip is too large for a few pictures")
    with TemporaryDirectory() as folder, zipfile.ZipFile(source) as pack_:
        sets = {v: [] for v in KINDS.values()}
        for name in sorted(n for n in pack_.namelist() if kind(n)):
            file = Path(folder)/f"{len(list(Path(folder).iterdir()))}.png"
            file.write_bytes(pack_.read(name))
            sets[kind(name)].append(file)
        title, menu, loading, logo = (sets[k] for k in ("title", "menu", "loading", "logo"))
        if len(title) != 1 or not menu or not loading or len(logo) > 1:
            raise SystemExit("The zip needs one picture in First_Load (or Title) and some in Menu and Loading")
        whole, right, wide = (0, 0, 1, 1), (1-9/16, 0, 9/16, 1), (0, .11, 1, 8/9)
        rows, jobs = [f"{title[0]}|{folder}/first.jpg|800|450|0|0|1|1"], []
        rows += [f"{f}|{folder}/first{n}.png|{n}|{n}|0|0|1|1" for f in logo for n in range(640, 256, -32)]
        for key, file, w, h, cut, sizes, fade in [("title", title[0], 1920, 1080, whole, 1, False),
                                                  *((("load", k), f, 1920, 1080, whole, 1, False) for k, f in enumerate(loading+menu)),
                                                  *((("menu", k), f, 512, 512, right, 10, True) for k, f in enumerate(menu)),
                                                  ("wide", menu[0], 512, 256, wide, 10, True)]:
            raw = f"{folder}/{len(rows)}.raw"
            rows.append(f"{file}|{raw}|{w}|{h}|"+"|".join(map(str, cut)))
            jobs.append((key, raw, w, h, sizes, fade))
        Path(folder, "scale.ps1").write_text(SCALE, "utf-8")
        Path(folder, "list.txt").write_text("\n".join(rows), "utf-8")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f"{folder}/scale.ps1", f"{folder}/list.txt"], check=True)
        with Pool(min(6, len(jobs))) as pool:
            made = dict(pool.imap_unordered(stored, jobs))
        core = original_file(ROOT, CORE).read_bytes()  # the logo as large as the room in the plugin allows, or else the title
        choice = [Path(folder, f"first{n}.png").read_bytes() for _ in logo for n in range(640, 256, -32)]+[Path(folder, "first.jpg").read_bytes()]
        first = next(v for v in choice if len(v) <= room(core)[1])
    screens = {"title_pc_us": (1920, 1080, made["title"]), **{f"loadsc{n}": (1920, 1080, made["load", (n-1) % len(loading+menu)]) for n in range(1, 15)}}
    backs = {**{f"back{n}": (512, 512, made["menu", (n-2) % len(menu)]) for n in range(2, 8)}, "back8": (512, 256, made["wide"])}
    read = lambda name: original_file(ROOT, name).read_bytes()
    files = {SCREENS: exchanged(read(SCREENS), screens), MENU: exchanged(read(MENU), backs), **{n: renamed(read(n), v) for n, v in NAMES.items()}}
    files[CORE] = opened(files[CORE], first)
    put(files)
    videos_back()
    print(f"installed: {'logo' if logo else 'title'} of {len(first)} bytes in the first window, title, {len(loading+menu)} pictures on 14 loading screens, {len(menu)} behind the menu; name changed in {len(NAMES)} files")


def restore():
    put({name: original_file(ROOT, name).read_bytes() for name in (SCREENS, MENU, *NAMES)})
    videos_back()
    print("the original pictures, names and videos are back")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("install", "restore") or (sys.argv[1] == "install") != (len(sys.argv) == 3):
        raise SystemExit(__doc__)
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    install(sys.argv[2]) if sys.argv[1] == "install" else restore()
