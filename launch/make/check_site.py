"""Checks the website in launch/site: check_site.py [folder for pictures]

Serves it from a folder below an address, as GitHub Pages does, looks for every file it names, and photographs it at phone and desktop
widths with the browser. Also measures whether anything is wider than the screen, with and without a download address.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import urlopen
import json
import re
import shutil
import subprocess
import sys
import tempfile

from pictures import BROWSERS, ROOT

SITE, OUT = ROOT/"launch/site", Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/"artifacts/launch/site"
PROBE = """<script>addEventListener("load",()=>setTimeout(()=>{const w=innerWidth,bad=[...document.querySelectorAll("body *")].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>w+1&&!e.closest(".skip")}).map(e=>e.tagName+"."+e.className);
const im=[...document.images].filter(i=>i.getAttribute("src"));im.forEach(i=>i.loading="eager");setTimeout(()=>{const s=document.querySelector(".slider input");s.value=20;s.dispatchEvent(new Event("input"));
document.querySelector(".grid a").click();const d=document.getElementById("large");const open=d.open;d.querySelector("button").click();
document.body.innerHTML="<pre id=r>"+JSON.stringify({width:w,page:document.documentElement.scrollWidth,wide:bad.slice(0,5),broken:im.filter(i=>!i.naturalWidth).map(i=>i.src),slider:s.closest(".slider").style.getPropertyValue("--at"),opens:open,closes:!d.open,get:document.title&&window.got})+"</pre>"},2500);window.got=document.getElementById("get").textContent.trim()},300))</script>"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    html = (SITE/"index.html").read_text("utf-8")
    names = set(re.findall(r'(?:src|href)="(?!https?:|#)([^"]+)"', html)) | {p.split()[0] for s in re.findall(r'srcset="([^"]+)"', html) for p in s.split(",")} | {"images/preview.jpg"}
    there = {p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file()}
    print("files named:", len(names), "missing:", sorted(names-there) or "none", "; never used:", sorted(there-names-{"index.html"}) or "none")
    ids = set(re.findall(r'id="([^"]+)"', html))
    print("links inside the page without a target:", [a for a in re.findall(r'href="#([^"]+)"', html) if a not in ids] or "none", "; pictures without alt text:", len(re.findall(r'<img(?![^>]*alt=)', html)))
    print("addresses elsewhere:", sorted(set(re.findall(r'https?://[^"<\s]+', html))))
    browser = str(next(b for b in BROWSERS if b.exists()))
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT/"artifacts/launch") as box:
        box = Path(box)
        shutil.copytree(SITE, box/"some-repo")
        for name, page, config in (("probe", html.replace("</body>", PROBE+"</body>"), None),):
            (box/"some-repo"/f"{name}.html").write_text(page, "utf-8")
        shutil.copytree(box/"some-repo", box/"with-link")
        (box/"with-link/config.js").write_text('const DOWNLOAD_URL = "https://example.org/x.zip";', "utf-8")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(box)))
        Thread(target=server.serve_forever, daemon=True).start()
        at = f"http://127.0.0.1:{server.server_port}/"
        assert urlopen(at+"some-repo/").status == 200
        # a frame gives the exact width; a browser window without a face is never narrower than about 500
        frames = []

        def frame(path, w, h):
            frames.append(f"frame{len(frames)}.html")  # a new name each time, or the browser shows the one it knows
            (box/frames[-1]).write_text(f'<body style="margin:0"><iframe src="{path}" style="border:0;width:{w}px;height:{h}px;display:block"></iframe>', "utf-8")
            return at+frames[-1]
        run = lambda *a: subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", f"--user-data-dir={box/'browser'}", *a], capture_output=True, timeout=90).stdout.decode("utf-8", "replace")
        for folder, w in (("some-repo", 1440), ("some-repo", 820), ("with-link", 1280)):
            dom = run(f"--window-size={w},900", "--virtual-time-budget=9000", "--dump-dom", at+folder+"/probe.html")
            print(folder, json.loads(re.search(r'<pre id="r">(.*?)</pre>', dom, re.S)[1].replace("&amp;", "&")))
        (box/"some-repo/phone.html").write_text(html.replace("</body>", PROBE.replace('document.body.innerHTML="<pre id=r>"+', 'parent.document.body.innerHTML="<pre id=r>"+')+"</body>"), "utf-8")
        dom = run("--window-size=900,900", "--virtual-time-budget=9000", "--dump-dom", frame("some-repo/phone.html", 360, 800))
        print("phone", json.loads(re.search(r'<pre id="r">(.*?)</pre>', dom, re.S)[1].replace("&amp;", "&")))
        eager = html.replace('loading="lazy"', "")
        (box/"some-repo/full.html").write_text(eager, "utf-8")
        for name, w, h in (("desktop", 1440, 9000), ("phone", 390, 11000)):
            run(f"--window-size={max(w, 500)},{h}", "--virtual-time-budget=9000", f"--screenshot={OUT/(name+'.png')}", frame("some-repo/full.html", w, h))
        server.shutdown()
    print("weight of the page:", sum((SITE/n).stat().st_size for n in there)//1024, "KB with every size of every picture")


if __name__ == "__main__":
    main()
