"""Put the pictures of drive.py on one sheet, _sheet.png: sheet.py [folder]"""
import os
import subprocess
import sys

from common import SHOTS

SCRIPT = r"""
$d = $env:SHEET_FOLDER
Add-Type -AssemblyName System.Drawing
$n=@(Get-ChildItem "$d\d_*.png" | sort LastWriteTime);$b=New-Object Drawing.Bitmap 1600,([int][math]::Ceiling($n.Count/2)*450);$g=[Drawing.Graphics]::FromImage($b);$f=New-Object Drawing.Font 'Segoe UI',18
for($i=0;$i -lt $n.Count;$i++){$im=[Drawing.Image]::FromFile($n[$i].FullName);$x=($i%2)*800;$y=[math]::Floor($i/2)*450;$g.DrawImage($im,$x,$y,800,450);$g.DrawString($n[$i].BaseName.Substring(2),$f,[Drawing.Brushes]::White,$x+8,$y+6);$im.Dispose()}
$b.Save("$d\_sheet.png")
"""

if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else str(SHOTS)
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", SCRIPT], env={**os.environ, "SHEET_FOLDER": folder}, check=True)
    print(os.path.join(folder, "_sheet.png"))
