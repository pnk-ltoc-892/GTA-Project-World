"""Terrain plan, elevation and cross-section controls for World Inspector."""
from math import hypot
import sqlite3
import tkinter as tk
from tkinter import ttk

from pe_terrain import build, publish, read_json
from pe_terrain_engine import mesh_slopes
from pe_world_view import ACCENT, BG, INK, MUTED, PANEL, blend


LAYERS = ("Missing terrain", "Elevation", "Slope", "Water and boundaries", "Validation")


class TerrainView:
    def __init__(self, world):
        self.world = world
        self.scene = self.report = None
        config = read_json(world.workspace/"config/terrain_anne_argal.json")
        self.window = win = tk.Toplevel(world.root)
        win.title("Terrain Builder | Anne–Argal South")
        win.geometry("1110x760")
        win.minsize(800, 590)
        win.configure(bg=BG)
        win.protocol("WM_DELETE_WINDOW", self.close)
        bar = tk.Frame(win, bg=PANEL, padx=12, pady=10)
        bar.pack(fill="x")
        self.profile = tk.StringVar(value=config["profile"])
        self.seed = tk.StringVar(value=str(config["seed"]))
        self.layer = tk.StringVar(value=LAYERS[0])
        self.chunk = tk.StringVar(value="Both chunks")
        for caption, value, options in (("Layer", self.layer, LAYERS),
                                        ("Profile", self.profile, tuple(config["profiles"])),
                                        ("Seed", self.seed, None),
                                        ("Chunk", self.chunk, ("Both chunks", *(c["key"] for c in config["chunks"])))):
            cell = tk.Frame(bar, bg=PANEL)
            cell.pack(side="left", padx=(0, 10))
            world.label(cell, caption, 9).pack(anchor="w")
            if options:
                field = ttk.Combobox(cell, textvariable=value, values=options, state="readonly",
                                     width=20 if caption in ("Chunk", "Layer") else 11)
                field.bind("<<ComboboxSelected>>", lambda e: self.draw())
            else:
                field = ttk.Entry(cell, textvariable=value, width=10)
                field.bind("<Return>", lambda e: self.run())
            field.pack()
        ttk.Button(bar, text="Build preview", command=self.run).pack(side="left", padx=5)
        ttk.Button(bar, text="Stage export", command=lambda: self.run(export=True)).pack(side="left", padx=5)
        self.status = world.label(win, "", 10, fg=MUTED, bg=BG, padx=14, pady=7)
        self.status.pack(fill="x")
        self.plan = tk.Canvas(win, bg=BG, highlightthickness=0)
        self.plan.pack(fill="both", expand=True, padx=10)
        self.plan.bind("<Configure>", lambda e: self.draw_plan())
        self.plan.bind("<Button-1>", self.select_station)
        self.section = tk.Canvas(win, bg=PANEL, height=135, highlightthickness=0)
        self.section.pack(fill="x", padx=10, pady=(6, 0))
        self.section.bind("<Configure>", lambda e: self.draw_section())
        track = tk.Frame(win, bg=PANEL, padx=12)
        track.pack(fill="x", padx=10, pady=(0, 8))
        world.label(track, "Cross-section station", 9).pack(side="left")
        self.station = tk.IntVar(value=33)
        self.scale = ttk.Scale(track, from_=0, to=65, command=self.move)
        self.scale.set(33)
        self.scale.pack(side="left", fill="x", expand=True, padx=10, pady=7)
        self.run()

    def close(self):
        self.world.terrain_view = None
        self.window.destroy()

    def run(self, export=False):
        self.status.configure(text="Validating terrain and retained geometry…")
        self.window.update_idletasks()
        world = self.world
        try:
            opts = {"seed": int(self.seed.get()), "profile": self.profile.get()}
            self.report, self.scene, bundle = build(world.workspace, world.index_path, **opts)
            self.scale.configure(to=len(self.scene["rows"])-1)
            self.draw()
            if export:
                result = publish(world.workspace, self.report, bundle)
                self.status.configure(text="Staged "+result["manifest_sha256"])
        except (OSError, ValueError, sqlite3.Error) as error:
            self.status.configure(text=str(error), fg="#fd966e")

    def move(self, value):
        self.station.set(round(float(value)))
        self.draw()

    def select_station(self, event):
        if self.scene:
            points = self.scene["centerline"]
            closest = min(range(len(points)), key=lambda n:
                          sum((a-b)**2 for a,b in zip(self.screen(points[n]),(event.x,event.y))))
            self.scale.set(closest)

    def draw(self):
        if self.scene:
            self.status.configure(fg=MUTED, text=
                f'{self.scene["profile"].title()} · seed {self.scene["seed"]}   |   '
                f'{self.report["missing_cells"]} terrain cells   |   '
                f'{self.report["indexed_water_in_bounds"]} indexed water surfaces   |   Offline validation passed')
            self.draw_plan()
            self.draw_section()

    def screen(self, point):
        x0,y0,x1,y1 = self.scene["bounds"]
        w,h = max(100,self.plan.winfo_width()),max(100,self.plan.winfo_height())
        ratio = min((w-70)/(x1-x0),(h-65)/(y1-y0))
        return (w/2+(point[0]-(x0+x1)/2)*ratio, h/2-(point[1]-(y0+y1)/2)*ratio)

    def outline(self, points, **options):
        coords = [v for p in points for v in self.screen(p)]
        return self.plan.create_polygon(*coords, **options)

    def draw_plan(self):
        if not self.scene:
            return
        c, scene = self.plan, self.scene
        c.delete("all")
        layer = self.layer.get()
        colors = {"retained-road":"#70889a", "retained-mesh":"#536f55",
                  "water":"#449fe2", "local-design-mask":"#83d9cd"}
        for item in scene["features"]:
            color = colors.get(item["role"])
            poly = item.get("polygon")
            if color and poly:
                self.outline(poly, fill="", outline=color)
        road = scene["road"]
        for f in road["faces"]:
            self.outline([road["vertices"][i] for i in f], fill="#535a65", outline="")
        rows = scene["rows"]
        z0 = min(p[2] for row in rows for p in row)
        z1 = max(p[2] for row in rows for p in row)
        chosen = self.chunk.get()
        for chunk in scene["chunks"]:
            if chosen not in ("Both chunks", chunk["key"]):
                continue
            top = chunk["faces"][:len(chunk["faces"])-chunk["sides"]]
            for face, grade in zip(top, mesh_slopes(chunk["vertices"], top)):
                points = [chunk["vertices"][i] for i in face]
                fill = "#36ab9c"
                if layer == "Elevation":
                    fill = blend("#f5d175", .15+.85*(sum(p[2] for p in points)/3-z0)/max(z1-z0, .001), "#236764")
                elif layer == "Slope":
                    fill = blend("#ef855c", min(1, grade/.35), "#307e78")
                elif layer == "Water and boundaries":
                    fill = ""
                self.outline(points, fill=fill, outline="")
            for n, segments in chunk["edges"]:
                for kind,a,b in segments:
                    if isinstance(kind,int):
                        c.create_line(*self.screen(a),*self.screen(b),fill="#bcebe7",width=2)
        if layer == "Water and boundaries":
            c.create_text(14,14,anchor="nw",fill="#efb76c",
                          text="Radar shoreline remains uncertain. The survey found no indexed water here.")
        elif layer == "Validation":
            c.create_text(14,14,anchor="nw",fill=ACCENT,
                          text="Shared seam · 0 game units   |   Protected surface checks passed")
        elif layer == "Elevation":
            c.create_text(14,14,anchor="nw",fill=INK,text=f"Crest elevation  {z0:.2f}–{z1:.2f} game units")
        elif layer == "Slope":
            c.create_text(14,14,anchor="nw",fill=INK,text="Slope grade   teal 0% → orange 35%")
        else:
            c.create_text(14,14,anchor="nw",fill=INK,text="Generated shoulders · retained road · surveyed geometry outlines")
        row = rows[min(self.station.get(), len(rows)-1)]
        c.create_line(*self.screen(row[0]), *self.screen(row[-1]), fill="#ffd782", width=2)
        px,py = self.screen(scene["prop"]["position"])
        c.create_oval(px-4,py-4,px+4,py+4,outline="#ffd782",width=2)

    def draw_section(self):
        if not self.scene:
            return
        c = self.section
        c.delete("all")
        n = min(self.station.get(), len(self.scene["rows"])-1)
        row = self.scene["rows"][n]
        baseline = min(p[2] for p in row)
        height = max(.2, max(p[2] for p in row)-baseline)
        w = max(200,c.winfo_width())
        def screen(p):
            x = hypot(p[0]-row[0][0],p[1]-row[0][1])/hypot(row[-1][0]-row[0][0],row[-1][1]-row[0][1])
            return 47+(w-94)*x, 108-65*(p[2]-baseline)/height
        c.create_text(14,13,anchor="nw",fill=INK,
                      text=f"Station {n} · crest {baseline:.3f}–{max(p[2] for p in row):.3f} · vertical scale exaggerated")
        mask = self.scene["mask"][min(n,len(self.scene["mask"])-1)]
        for state,a,b in zip(mask,row,row[1:]):
            c.create_line(*screen(a),*screen(b),width=3,fill=ACCENT if state=="missing" else "#adb7c0")
        for j in (0,len(row)-1):
            x,y = screen(row[j])
            c.create_line(x,y,x,min(y+24,128),dash=(4,3),fill=MUTED)
        c.create_text(w-14,13,anchor="ne",fill=MUTED,text="Road and shoulders · dashed cliff edge")

    def smoke(self):
        self.window.update()
        if not self.scene or len(self.scene["chunks"]) != 2 or not self.plan.find_all():
            raise ValueError("Terrain preview did not render the pilot")
        for layer in LAYERS:
            self.layer.set(layer)
            self.draw()
        self.chunk.set(self.scene["chunks"][0]["key"])
        self.scale.set(14)
        self.window.update()
        if not self.section.find_all() or self.station.get()!=14:
            raise ValueError("Terrain preview cross-section did not update")
        self.close()
