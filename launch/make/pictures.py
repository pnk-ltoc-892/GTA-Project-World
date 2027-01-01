"""Sets the launch pictures from what collect.py and layers.py wrote: pictures.py [name ...]   Writes launch/images/*.jpg.

Each picture is a page that a browser without a window photographs (Chrome or Edge). Everything on a map comes from the current map;
only the logo is the owner's AI-made artwork.
"""
from pathlib import Path
import html
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
WORK, OUT, MAP = ROOT/"artifacts/launch", ROOT/"launch/images", ROOT/"artifacts/pause-map.png"
VIEW, SIZE = (-5000, 15500), (23500, 27000)  # upper left corner and size of the map picture in world units
WIDE, TALL = (1600, 900), (1080, 1350)
CREDIT = "Unofficial fan-made mod, built on Project Eagle"
BROWSERS = [Path(os.environ.get(v, ""))/p for v in ("ProgramFiles", "ProgramFiles(x86)") for p in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
STYLE = """
*{box-sizing:border-box;margin:0} body{width:%dpx;height:%dpx;overflow:hidden;position:relative;background:#3f7fa6;font-family:Bahnschrift,Arial,sans-serif;color:#fff}
.panel{position:absolute;background:#0b0b0d;border:0 solid #0b0b0d}
h1{font:400 92px/0.98 Impact,sans-serif;text-transform:uppercase;letter-spacing:.5px} h1 b{font-weight:400;color:#ff9a1f} h1 i{font-style:normal;color:#ff3f62} h1 u{text-decoration:none;color:#35d9c8}
p{font-size:34px;line-height:1.25;font-weight:600} .small{font-size:27px;font-weight:600;color:#d8d8dc}
.logo{position:absolute;mix-blend-mode:screen}
.name{position:absolute;transform:translate(-50%%,-50%%);font:400 32px/1 Impact,sans-serif;letter-spacing:.6px;white-space:nowrap;color:#fff;paint-order:stroke;-webkit-text-stroke:8px #0b0b0d}
.key{display:flex;align-items:center;gap:20px;font-size:34px;font-weight:600;line-height:1.15;margin-top:22px} .key s{flex:none;width:50px;height:36px;border:5px solid #fff}
svg{position:absolute;overflow:visible} .cell{position:absolute;overflow:hidden;border:10px solid #0b0b0d}
.tag{position:absolute;left:0;top:0;background:#0b0b0d;padding:12px 24px 14px 18px;font:400 50px/1 Impact,sans-serif;text-transform:uppercase}
"""


class Map:
    """The whole map in a box of the page: its corner, and pixels for each world unit."""
    def __init__(self, left, top, scale, x0=-5000, y1=15500):
        self.left, self.top, self.k, self.x0, self.y1 = left, top, scale, x0, y1

    def at(self, x, y):
        return self.left+(x-self.x0)*self.k, self.top+(self.y1-y)*self.k

    def image(self, file=MAP, extra=""):
        x, y = self.at(*VIEW)
        return f'<img src="{file.as_uri()}" style="position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{SIZE[0]*self.k:.1f}px;height:{SIZE[1]*self.k:.1f}px;{extra}">'

    def grey(self, look):
        """The map without its colours, and the same sea around it."""
        return f'<div style="position:absolute;inset:0;overflow:hidden;background:#417da6;filter:{look}">{self.image()}</div>'

    def name(self, text, x, y, style=""):
        u, v = self.at(x, y)
        return f'<div class="name" style="left:{u:.0f}px;top:{v:.0f}px;{style}">{html.escape(text)}</div>'

    def points(self, ring):
        return " ".join(f"{u:.1f},{v:.1f}" for u, v in (self.at(*p) for p in ring))


CITIES = [("San Fierro", -2050, 1750), ("Las Venturas", 1900, 3400), ("Los Santos", 1500, -2950), ("Liberty City", 14300, 5750), ("Vice City", 15950, -10500), ("Carcer City", 10300, 11750)]


def logo(left, top, size):
    return f'<img class="logo" src="{(WORK/"logo.png").as_uri()}" style="left:{left}px;top:{top}px;width:{size}px">'


def hero(size):
    wide = size == WIDE
    m = Map(790, 8, 900/26900, -4700, 15400) if wide else Map(150, 378, 905/26900, -4700, 15400)
    body = m.image()+"".join(m.name(*c) for c in CITIES)
    if wide:
        return body+f'<div class="panel" style="left:0;top:0;width:800px;height:900px;clip-path:polygon(0 0,100% 0,88% 100%,0 100%)"></div>{logo(185, 8, 400)}' \
            '<div style="position:absolute;left:60px;top:430px;width:650px"><h1>One map.<br><b>302 km²</b> of land.</h1><p style="margin-top:22px;width:620px">A fan-made map mod for<br>San Andreas on PC</p>' \
            f'<p class="small" style="margin-top:20px;width:600px">{CREDIT}.<br>Grey land is left for later.</p></div>'
    return body+f'<div class="panel" style="left:0;top:0;width:1080px;height:390px;clip-path:polygon(0 0,100% 0,100% 84%,0 100%)"></div>{logo(10, -18, 350)}' \
        '<div style="position:absolute;left:372px;top:42px;width:690px"><h1 style="font-size:82px">One map.<br><b>302 km²</b> of land.</h1><p style="margin-top:14px;font-size:33px">A fan-made map mod for San Andreas</p></div>' \
        f'<div class="panel" style="left:0;bottom:0;padding:12px 26px 14px"><p class="small">{CREDIT}. Grey land is left for later.</p></div>'


def marked(m, thick=1):
    """The map in grey with everything this project built in colour."""
    d = json.loads((WORK/"ours.json").read_text("utf-8"))
    mask = (WORK/"ours.png").as_uri()
    x, y = m.at(*VIEW)
    w, h = SIZE[0]*m.k, SIZE[1]*m.k
    line = lambda kind, colour, width: "".join(f'<polyline points="{m.points(p)}" stroke="{colour}" stroke-width="{width*thick}" fill="none"/>' for p in d["roads"][kind])
    return m.grey("grayscale(1) brightness(.62) contrast(.9)") \
        + f'<div style="position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px;background:#ff9a1f;opacity:.78;-webkit-mask:url({mask}) 0 0/100% 100%;mask-mode:luminance"></div>' \
        + f'<svg width="1" height="1" stroke-linejoin="round">{line("brown", "#ff3f62", 1.5)}{line("road", "#ff3f62", 2)}{line("paving", "#ff3f62", 3.4)}' \
        + "".join(f'<polygon points="{m.points(q)}" fill="#35f0dc" stroke="#35f0dc" stroke-width="1.6"/>' for q in d["houses"])+"</svg>"


def built(size):
    wide = size == WIDE
    body = marked(Map(790, 8, 900/26900, -4700, 15400) if wide else Map(150, 378, 905/26900, -4700, 15400))
    keys = '<div class="key"><s style="background:#ff9a1f"></s>116 km² of new ground</div><div class="key"><s style="background:#ff3f62"></s>About 370 km of roads and tracks</div><div class="key"><s style="background:#35f0dc"></s>3,164 plots with buildings</div>'
    if wide:
        return body+'<div class="panel" style="left:0;top:0;width:800px;height:900px;clip-path:polygon(0 0,100% 0,88% 100%,0 100%)"></div>' \
            f'<div style="position:absolute;left:60px;top:70px;width:680px"><h1>What I added<br>to <b>the map</b></h1><div style="margin-top:44px">{keys}</div>' \
            f'<p class="small" style="margin-top:46px;width:600px">Everything in grey was already there,<br>made by the Project Eagle team<br>and Rockstar Games.</p></div>{logo(20, 660, 240)}'
    return body+'<div class="panel" style="left:0;top:0;width:1080px;height:410px;clip-path:polygon(0 0,100% 0,100% 88%,0 100%)"></div>' \
        f'<div style="position:absolute;left:44px;top:30px;width:1000px"><h1 style="font-size:84px">What I added to <b>the map</b></h1>{keys}</div>' \
        '<div class="panel" style="left:0;bottom:0;padding:12px 26px 14px"><p class="small">Grey was there before: Project Eagle team and Rockstar Games</p></div>'


def scale(size):
    wide, d = size == WIDE, json.loads((WORK/"ours.json").read_text("utf-8"))
    m = Map(790, 8, 900/26900, -4700, 15400) if wide else Map(210, 560, 725/26900, -4700, 15400)
    look = {"San Andreas": "#ff9a1f", "Vice City": "#ff3f62", "Liberty City": "#35d9c8"}
    ring = lambda q, n, a="": f'<polygon points="{" ".join(f"{u:.1f},{v:.1f}" for u, v in (q.at(*p) for p in d["places"][n]))}" stroke="{look[n]}" stroke-width="5" {a}/>'
    defs = "".join(f'<clipPath id="c{k}"><polygon points="{m.points(d["places"][n])}"/></clipPath>' for k, n in enumerate(look))
    x, y = m.at(*VIEW)
    inside = "".join(f'<image href="{MAP.as_uri()}" x="{x:.1f}" y="{y:.1f}" width="{SIZE[0]*m.k:.1f}" height="{SIZE[1]*m.k:.1f}" clip-path="url(#c{k})"/>' for k in range(3))
    body = m.grey("grayscale(.85) brightness(.75)")+f'<svg width="1" height="1"><defs>{defs}</defs>{inside}{"".join(ring(m, n, "fill=\'none\'") for n in look)}</svg>'
    spots = {"San Andreas": (64, 350), "Vice City": (330, 350), "Liberty City": (492, 350)} if wide else {"San Andreas": (60, 245), "Vice City": (430, 245), "Liberty City": (745, 245)}
    cut = ""
    for k, n in enumerate(look):
        xs, ys = zip(*d["places"][n])
        q = Map(*spots[n], m.k, min(xs), max(ys))
        u, v = q.at(*VIEW)
        cut += f'<svg width="1" height="1"><defs><clipPath id="d{k}"><polygon points="{q.points(d["places"][n])}"/></clipPath></defs>' \
            f'<image href="{MAP.as_uri()}" x="{u:.1f}" y="{v:.1f}" width="{SIZE[0]*m.k:.1f}" height="{SIZE[1]*m.k:.1f}" clip-path="url(#d{k})"/>{ring(q, n, "fill=\'none\'")}</svg>'
    land = d["land"]
    rows = "".join(f'<div class="key" style="margin-top:12px"><s style="background:{look[n]}"></s>{n}: {land[n]:.0f} km²</div>' for n in look)
    if wide:
        return body+'<div class="panel" style="left:0;top:0;width:800px;height:900px;clip-path:polygon(0 0,100% 0,88% 100%,0 100%)"></div>' \
            '<div style="position:absolute;left:60px;top:56px;width:690px"><h1>The same scale</h1><p style="margin-top:16px;width:650px">Three classic maps, cut out of this one.<br>The whole map has <b style="color:#ff9a1f">302 km²</b> of land,<br>ten times San Andreas.</p></div>'+cut \
            + f'<div style="position:absolute;left:60px;top:590px;width:620px">{rows}<p class="small" style="margin-top:22px">Land only, as built in this map. {CREDIT}.</p></div>'
    return body+'<div class="panel" style="left:0;top:0;width:1080px;height:590px;clip-path:polygon(0 0,100% 0,100% 90%,0 100%)"></div>' \
        '<div style="position:absolute;left:60px;top:28px;width:1000px"><h1 style="font-size:84px">The same scale</h1><p style="margin-top:8px">Three classic maps, cut out of this one.<br>The whole map: <b style="color:#ff9a1f">302 km²</b> of land.</p></div>'+cut \
        + "".join(f'<p style="position:absolute;left:{spots[n][0]}px;top:{455 if n != "Liberty City" else 455}px;color:{look[n]};font-size:33px">{n}<br>{land[n]:.0f} km²</p>' for n in look) \
        + f'<div class="panel" style="left:0;bottom:0;padding:12px 26px 14px"><p class="small">Land only, as built in this map. {CREDIT}.</p></div>'


def steps(size):
    """Left city from the south-west, looked down on at an angle: ground, then roads, then the town."""
    d = json.loads((WORK/"things.json").read_text("utf-8"))
    k, tilt, unit = .62, .58, 500/256  # pixels for each world unit along the screen; how flat; world units in a pixel of the layers
    cx, cy = 4060, -3960  # the world point in the middle of each panel
    page, texts = "", ("1. Ground", "2. Roads", "3. Town")
    for n, step in enumerate(("ground", "roads", "town")):
        w, h = 520, 760
        put = lambda x, y, z=0.: (w/2+((x-cx)+(y-cy))*k*.7071, h/2+40+((x-cx)-(y-cy))*k*.7071*tilt-z*k*.9)
        u, v = put(*d["corner"])
        a = unit*k*.7071
        part = f'<img src="{(WORK/(step+".png")).as_uri()}" style="position:absolute;left:0;top:0;width:{d["size"][0]}px;height:{d["size"][1]}px;max-width:none;transform-origin:0 0;transform:matrix({a:.4f},{a*tilt:.4f},{-a:.4f},{a*tilt:.4f},{u:.1f},{v:.1f})">'
        if step == "town":
            seen, far = [], lambda p: (p[0]-cx)-(p[1]-cy)
            for quad, tall in d["house"]:
                seen.append((max(far(p) for p in quad), "house", quad, tall))
            seen += [(far(p), "plant", p, 0) for p in d["plant"]]+[(far(p), "lamp", p, 0) for p in d["lamp"]]
            art = []
            for _, kind, q, tall in sorted(seen, key=lambda t: t[0]):
                if kind == "house":
                    base, roof = [put(*p) for p in q], [put(*p, tall) for p in q]
                    if not any(-80 < x < w+80 and -40 < y < h+160 for x, y in base):
                        continue
                    walls = sorted(range(4), key=lambda i: base[i][1]+base[(i+1) % 4][1])[2:]
                    for i in walls:
                        j = (i+1) % 4
                        left = base[i][0]+base[j][0] < 2*sum(p[0] for p in base)/4
                        art.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in (base[i], base[j], roof[j], roof[i]))}" fill="{"#e9a65c" if left else "#9c5a4a"}"/>')
                    art.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in roof)}" fill="#fff0d2"/>')
                else:
                    x, y = put(*q)
                    if -5 < x < w+5 and -5 < y < h+5:
                        art.append(f'<circle cx="{x:.1f}" cy="{y-3:.1f}" r="{3.4 if kind == "plant" else 1.6}" fill="{"#2f5a33" if kind == "plant" else "#ffe27a"}" {"stroke=\'#1d3a22\' stroke-width=\'.8\'" if kind == "plant" else ""}/>')
            part += f'<svg width="1" height="1" style="left:0;top:0" stroke="#2a1a17" stroke-width=".9" stroke-linejoin="round">{"".join(art)}</svg>'
        page += f'<div class="cell" style="left:{n*530}px;top:0;width:540px;height:780px">{part}<div class="tag" style="color:{("#ff9a1f", "#ff3f62", "#35d9c8")[n]}">{texts[n]}</div></div>'
    return page+f'<div class="panel" style="left:0;top:770px;width:1600px;height:130px"><p style="position:absolute;left:30px;top:16px;font-size:36px">Left city, one of the new towns, in the order it was built</p><p class="small" style="position:absolute;left:30px;top:70px">Drawn from the current map. Buildings are simple blocks at their real size. {CREDIT}.</p></div>'


NEAR = {"right-city": ("Right city", "New ground, new roads, new town"), "left-city": ("Left city", "A new town around a bay in the south"),
        "argal-town": ("Argal town", "A new town beside the river"), "vice-highways": ("Near Vice City", "New highways and a cloverleaf in the wetlands"),
        "jackalope": ("Jackalope city", "A desert city, with buildings on its empty blocks"), "basin-town": ("Basin town", "New streets and homes below the snow")}


def near(place):
    def draw(size):
        name, line = NEAR[place]
        return f'<img src="{(WORK/f"near-{place}.png").as_uri()}" style="position:absolute;left:0;top:0">' \
            f'<div class="panel" style="left:0;bottom:0;padding:22px 90px 24px 40px;clip-path:polygon(0 0,100% 0,calc(100% - 50px) 100%,0 100%)"><h1 style="font-size:76px"><b>{name}</b></h1><p style="margin-top:8px">{line}</p></div>' \
            f'<div class="panel" style="right:0;top:0;padding:10px 22px 12px 44px;clip-path:polygon(0 0,100% 0,100% 100%,24px 100%)"><p class="small">{CREDIT}</p></div>'
    return draw


PICTURES = {"01-hero": (hero, WIDE), "01-hero-tall": (hero, TALL), "02-what-i-added": (built, WIDE), "02-what-i-added-tall": (built, TALL),
            "03-size": (scale, WIDE), "03-size-tall": (scale, TALL), "05-how-it-was-built": (steps, WIDE),
            **{f"04-{chr(97+n)}-{place}": (near(place), WIDE) for n, place in enumerate(NEAR)}}
SAVE = """param($in,$out,[int]$w,[int]$h)
Add-Type -AssemblyName System.Drawing
$m=[Drawing.Image]::FromFile($in);$b=New-Object Drawing.Bitmap $w,$h,([Drawing.Imaging.PixelFormat]'Format24bppRgb');$g=[Drawing.Graphics]::FromImage($b);$g.DrawImage($m,(New-Object Drawing.Rectangle 0,0,$w,$h),0,0,$w,$h,'Pixel')
$q=New-Object Drawing.Imaging.EncoderParameters 1;$q.Param[0]=New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality),([long]90)
$b.Save($out,([Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()|Where-Object{$_.MimeType -eq 'image/jpeg'}),$q)"""


def photograph(name):
    draw, (w, h) = PICTURES[name]
    page, shot, script = WORK/f"{name}.html", WORK/f"{name}.png", WORK/"save.ps1"
    page.write_text(f'<!doctype html><meta charset="utf-8"><style>{STYLE % (w, h)}</style><body>{draw((w, h))}</body>', "utf-8")
    script.write_text(SAVE, "utf-8")
    browser = next(b for b in BROWSERS if b.exists())
    # the window is taller than the picture, because part of it is taken up by the browser's own frame
    subprocess.run([str(browser), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--no-first-run", f"--user-data-dir={WORK/'browser'/name}",
                    f"--window-size={w},{h+200}", "--virtual-time-budget=8000", f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True, timeout=90)
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), str(shot), str(OUT/f"{name}.jpg"), str(w), str(h)], check=True)
    shutil.rmtree(WORK/"browser"/name, ignore_errors=True)
    print(name, w, "x", h, (OUT/f"{name}.jpg").stat().st_size//1024, "KB")


if __name__ == "__main__":
    for one in sys.argv[1:] or PICTURES:
        photograph(one)
