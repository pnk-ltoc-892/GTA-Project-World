"""Road and rail map in the browser, for this computer only. Start it with: world_inspector.py serve"""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import reload
from pathlib import Path
from threading import Lock, Thread
import json
import re
import subprocess
import sys
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pe_map_page  # noqa: E402
import pe_map_regions as regions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT/"data/road-network/viewer"
FILES = re.compile(r"/(latest|design|finished)\.json")
TILES = re.compile(r"/tiles/(latest)/(\d_\d+_\d+)\.png")
PORT = 8765
SAVING = Lock()  # one choice at a time


class Refresh:
    """Brings the data up to date in a separate process, one run at a time."""
    def __init__(self):
        self.lock, self.running, self.line, self.failed = Lock(), False, "", False

    def start(self):
        with self.lock:
            if self.running:
                return
            self.running, self.failed, self.line = True, False, "checking for changes"
        Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            with subprocess.Popen([sys.executable, "-B", "-u", str(ROOT/"tools/pe_map_build.py")], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as job:
                for line in job.stdout:
                    if line.strip():
                        self.line = line.strip()
            self.failed = job.returncode != 0
        except OSError as error:
            self.failed, self.line = True, str(error)
        finally:
            self.running = False


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    refresh = None

    def reply(self, body, kind, status=200, **headers):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        """Refuse requests that another website sends through the browser."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") in hosts and (origin is None or origin.removeprefix("http://") in hosts):
            return True
        self.reply(b"local use only", "text/plain", 403)
        return False

    def status(self):
        r = self.refresh
        self.reply(json.dumps(dict(running=r.running, line=r.line, failed=r.failed)).encode(), "application/json", Cache_Control="no-store")

    def do_GET(self):
        if not self.local():
            return
        path = self.path.split("?")[0]
        if path == "/":
            return self.reply(reload(pe_map_page).PAGE.encode(), "text/html; charset=utf-8", Cache_Control="no-store")
        if path == "/regions.json":
            return self.reply(json.dumps(dict(regions=regions.regions(), choice=regions.choice())).encode(), "application/json", Cache_Control="no-store")
        if path == "/status":
            return self.status()
        if m := FILES.fullmatch(path):
            file = STORE/f"{m[1]}.json.gz"
            if file.exists():
                return self.reply(file.read_bytes(), "application/json", Content_Encoding="gzip", Cache_Control="no-store")
        if m := TILES.fullmatch(path):
            file = STORE/f"tiles/{m[1]}/{m[2]}.png"
            if file.exists():
                return self.reply(file.read_bytes(), "image/png", Cache_Control="max-age=604800")  # the page adds the data version to the address
        self.reply(b"not found", "text/plain", 404)

    def do_POST(self):
        if not self.local():
            return
        if self.path == "/choice":
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if size > 20000:
                    raise ValueError("too long")
                with SAVING:
                    now = regions.choose(json.loads(self.rfile.read(size)))
            except (ValueError, AttributeError) as error:
                self.close_connection = True
                return self.reply(str(error).encode(), "text/plain", 400)
            return self.reply(json.dumps(now).encode(), "application/json", Cache_Control="no-store")
        if self.path != "/refresh":
            return self.reply(b"not found", "text/plain", 404)
        self.refresh.start()
        self.status()

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows, reuse would let two programs share one port
    daemon_threads = True
    request_queue_size = 128  # a page asks for many tiles at once


def open_server(port):
    """A server on the wanted port, or on the next free one."""
    for p in (*range(port, port+20), 0):
        try:
            server = Server(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    Handler.refresh = Refresh()
    return server


def main(argv=None):
    parser = ArgumentParser(prog="world_inspector.py serve", description="Open the map in the browser.")
    parser.add_argument("--port", type=int, default=PORT, help=f"wanted port (default {PORT}); the next free one is used if it is busy")
    parser.add_argument("--no-browser", action="store_true", help="only print the address")
    args = parser.parse_args(argv)
    if not (STORE/"latest.json.gz").exists():
        print("First start: preparing the map data (a few minutes)", flush=True)
        subprocess.run([sys.executable, "-B", str(ROOT/"tools/pe_map_build.py")], cwd=ROOT, check=True)
    server = open_server(args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Map viewer: {url}\nPress Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
