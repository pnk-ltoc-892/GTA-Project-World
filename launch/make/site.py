"""Makes the pictures of the website from the launch pictures: site.py   Writes launch/site/images/. Run collect, layers, closeups and pictures first."""
from pathlib import Path
import subprocess

import pictures as p

OUT = p.ROOT/"launch/site/images"
SIZE = (1200, 1398)
HERE = {"map": lambda _: p.Map(0, 0, 1200/23100, -4700, 15400).image(), "map-marked": lambda _: p.marked(p.Map(0, 0, 1200/23100, -4700, 15400), 1.5)}
NEAR = [f"04-{chr(97+n)}-{name}" for n, name in enumerate(p.NEAR)]
SMALL = """param($list)
Add-Type -AssemblyName System.Drawing
foreach($line in Get-Content -Encoding UTF8 $list){
  $a=$line.Split('|');$m=[Drawing.Image]::FromFile($a[0]);$w=[int]$a[2];$x=[int]$a[4];$y=[int]$a[5];$cw=[int]$a[6];$ch=[int]$a[7];if(-not $cw){$cw=$m.Width;$ch=$m.Height};$h=[int]($ch*$w/$cw)
  $b=New-Object Drawing.Bitmap $w,$h,([Drawing.Imaging.PixelFormat]'Format24bppRgb');$g=[Drawing.Graphics]::FromImage($b);$g.InterpolationMode='HighQualityBicubic';$g.PixelOffsetMode='HighQuality'
  $g.DrawImage($m,(New-Object Drawing.Rectangle 0,0,$w,$h),$x,$y,$cw,$ch,'Pixel')
  $q=New-Object Drawing.Imaging.EncoderParameters 1;$q.Param[0]=New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality),([long]$a[3])
  $b.Save($a[1],([Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()|Where-Object{$_.MimeType -eq 'image/jpeg'}),$q);$b.Dispose();$m.Dispose()
}"""

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    p.OUT = p.WORK/"site"
    jobs = []
    for name, draw in HERE.items():
        p.PICTURES[name] = (draw, SIZE)
        p.photograph(name)
        jobs += [(p.WORK/f"{name}.png", f"{name}.jpg", 1200, 80, 0, 0, *SIZE), (p.WORK/f"{name}.png", f"{name}-small.jpg", 720, 78, 0, 0, *SIZE)]
    for name in [*NEAR, "05-how-it-was-built"]:
        jobs += [(p.ROOT/f"launch/images/{name}.jpg", f"{name}.jpg", 1600, 80, 0, 0, 0, 0), (p.ROOT/f"launch/images/{name}.jpg", f"{name}-small.jpg", 800, 78, 0, 0, 0, 0)]
    jobs += [(p.ROOT/"launch/images/03-size.jpg", "03-size.jpg", 1600, 80, 0, 0, 0, 0), (p.ROOT/"launch/images/03-size-tall.jpg", "03-size-tall.jpg", 800, 80, 0, 0, 0, 0), (p.ROOT/"launch/images/01-hero.jpg", "preview.jpg", 1200, 82, 0, 30, 1600, 840), (p.WORK/"logo.png", "logo.jpg", 560, 86, 100, 100, 1054, 1054), (p.WORK/"logo.png", "icon.jpg", 96, 88, 100, 100, 1054, 1054)]
    (p.WORK/"small.txt").write_text("\n".join("|".join(map(str, (a, OUT/b, *rest))) for a, b, *rest in jobs), "utf-8")
    (p.WORK/"small.ps1").write_text(SMALL, "utf-8")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(p.WORK/"small.ps1"), str(p.WORK/"small.txt")], check=True)
    for f in sorted(OUT.iterdir()):
        print(f.name, f.stat().st_size//1024, "KB")
